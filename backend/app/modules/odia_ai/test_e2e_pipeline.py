"""
End-to-End Integration Test for the Odia Document AI Pipeline.
Tests the full flow: Ingest → OCR → Clean → Index → Search → Q&A
"""
import sys
import os
import time

# Ensure Odia Unicode prints correctly on Windows
sys.stdout.reconfigure(encoding='utf-8')

# Add backend root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

# Disable ChromaDB telemetry
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"] = "False"

from app.modules.odia_ai.ingestion import get_file_type, parse_text_file, parse_text_file_content
from app.modules.odia_ai.text_cleaner import OdiaTextCleaner
from app.modules.odia_ai.vector_indexer import OdiaVectorIndexer
from app.modules.odia_ai.retrieval import OdiaRAGRetriever
from app.modules.odia_ai.summarizer import OdiaDocumentSummarizer

PASS = 0
FAIL = 0

def test(name, condition):
    global PASS, FAIL
    if condition:
        print(f"  ✅ PASS: {name}")
        PASS += 1
    else:
        print(f"  ❌ FAIL: {name}")
        FAIL += 1


print("=" * 70)
print("  END-TO-END INTEGRATION TEST: Odia Document AI Pipeline")
print("=" * 70)

# --- 1. FILE TYPE DETECTION ---
print("\n🔹 TEST 1: File Type Detection")
test("PDF detection", get_file_type("report.pdf") == "pdf")
test("Image PNG detection", get_file_type("scan.png") == "image")
test("Image JPG detection", get_file_type("photo.jpg") == "image")
test("Word DOCX detection", get_file_type("letter.docx") == "word")
test("Excel XLSX detection", get_file_type("data.xlsx") == "excel")
test("CSV detection", get_file_type("log.csv") == "excel")
test("Text TXT detection", get_file_type("notes.txt") == "text")
test("Unknown detection", get_file_type("archive.zip") == "unknown")

# --- 2. TEXT PARSING ---
print("\n🔹 TEST 2: Text Content Parsing into Page Chunks")
sample_odia_text = (
    "ବିଶ୍ବ ପୃଥ୍ବୀ ଦିବସ ପ୍ରତିବର୍ଷ ଏପ୍ରିଲ ୨୨ ତାରିଖରେ ପାଳନ କରାଯାଇଥାଏ। "
    "ଏହାର ଉଦ୍ଦେଶ୍ୟ ହେଲା ପରିବେଶ ସୁରକ୍ଷା ପ୍ରତି ସଚେତନତା ସୃଷ୍ଟି କରିବା। "
    "୧୯୭୦ ମସିହାରେ ପ୍ରଥମ ପୃଥ୍ବୀ ଦିବସ ପାଳନ ହୋଇଥିଲା ଏବଂ ସେହିଦିନ ୨ କୋଟି ଲୋକ ପରିବେଶ ସୁରକ୍ଷା ପାଇଁ ଏକତ୍ର ହୋଇଥିଲେ। "
    "ପରିବେଶ ପ୍ରଦୂଷଣ ଏକ ବଡ଼ ସମସ୍ୟା ଯାହା ଆମ ପୃଥ୍ବୀକୁ ବିପଦରେ ପକାଉଛି। "
    "ବୃକ୍ଷ ରୋପଣ, ଜଳ ସଂରକ୍ଷଣ ଓ ପ୍ଲାଷ୍ଟିକ ବ୍ୟବହାର ହ୍ରାସ ଦ୍ୱାରା ଆମେ ପୃଥ୍ବୀକୁ ରକ୍ଷା କରିପାରିବା।"
)

pages = parse_text_file_content(sample_odia_text, chunk_size=200)
test("Text parsed into multiple page chunks", len(pages) >= 2)
test("Each page has page_number", all("page_number" in p for p in pages))
test("Each page has raw_text", all("raw_text" in p for p in pages))
test("Each page has cleaned_text", all("cleaned_text" in p for p in pages))
test("First page contains Odia text", "ବିଶ୍ବ" in pages[0]["raw_text"])

# --- 3. TEXT CLEANING (LLM / Mock) ---
print("\n🔹 TEST 3: Odia Text Cleaning (Gemini 2.5 Flash / Mock)")
cleaner = OdiaTextCleaner()
clean_res = cleaner.clean_text(sample_odia_text)
test("Cleaner returns status", "status" in clean_res)
test("Cleaner returns cleaned_text", "cleaned_text" in clean_res)
test("Cleaned text is not empty", len(clean_res["cleaned_text"]) > 0)
print(f"    Cleaner status: {clean_res['status']}")

# --- 4. VECTOR INDEXING (ChromaDB) ---
print("\n🔹 TEST 4: Page-Indexed ChromaDB Vector Storage")
TEST_TASK_ID = "e2e_test_001"
indexer = OdiaVectorIndexer()

# Clear any previous test entries
try:
    existing = indexer.collection.get(where={"task_id": TEST_TASK_ID})
    if existing and existing.get("ids"):
        indexer.collection.delete(ids=existing["ids"])
        print(f"    Cleaned {len(existing['ids'])} previous test entries.")
except Exception:
    pass

# Prepare page data matching what the pipeline produces
test_pages = []
for p in pages:
    test_pages.append({
        "page_number": p["page_number"],
        "batch_index": 1,
        "raw_text": p["raw_text"],
        "cleaned_text": clean_res["cleaned_text"][:200] if p["page_number"] == 1 else p["cleaned_text"]
    })

indexed_count = indexer.index_page_chunks(
    task_id=TEST_TASK_ID,
    filename="e2e_test_odia_document.txt",
    pages_data=test_pages
)
test("Indexed page count > 0", indexed_count > 0)
print(f"    Indexed {indexed_count} page chunks into ChromaDB")

# Verify metadata stored correctly
stored = indexer.collection.get(where={"task_id": TEST_TASK_ID})
test("ChromaDB contains indexed documents", len(stored["ids"]) > 0)
test("Metadata has task_id", all(m.get("task_id") == TEST_TASK_ID for m in stored["metadatas"]))
test("Metadata has filename", all(m.get("filename") == "e2e_test_odia_document.txt" for m in stored["metadatas"]))
test("Metadata has page_number", all("page_number" in m for m in stored["metadatas"]))
print(f"    ChromaDB stored {len(stored['ids'])} entries with page metadata")

# --- 5. SIMILARITY SEARCH ---
print("\n🔹 TEST 5: Vector Similarity Search")
# English query
en_results = indexer.search_similar_pages(query="When was Earth Day first celebrated?", task_id=TEST_TASK_ID, top_k=3)
test("English query returns results", len(en_results) > 0)
if en_results:
    test("Result has text field", "text" in en_results[0])
    test("Result has metadata with page_number", "page_number" in en_results[0].get("metadata", {}))
    test("Result has score", "score" in en_results[0])
    print(f"    Top result score: {en_results[0].get('score')}, Page: {en_results[0].get('metadata', {}).get('page_number')}")

# Odia query
od_results = indexer.search_similar_pages(query="ପ୍ରଥମ ପୃଥ୍ବୀ ଦିବସ କେବେ ପାଳନ ହୋଇଥିଲା?", task_id=TEST_TASK_ID, top_k=3)
test("Odia query returns results", len(od_results) > 0)
if od_results:
    print(f"    Odia query top result score: {od_results[0].get('score')}, Page: {od_results[0].get('metadata', {}).get('page_number')}")

# --- 6. RAG Q&A ---
print("\n🔹 TEST 6: Bilingual RAG Q&A (Gemini 2.5 Flash / Mock)")
retriever = OdiaRAGRetriever()

# English question
en_answer = retriever.answer_question(query="When was Earth Day first celebrated?", task_id=TEST_TASK_ID, top_k=3)
test("English Q&A returns answer", "answer" in en_answer and len(en_answer["answer"]) > 0)
test("English Q&A returns sources", "sources" in en_answer and len(en_answer["sources"]) > 0)
test("Source has page_number", "page_number" in en_answer["sources"][0] if en_answer.get("sources") else False)
print(f"    English answer preview: {en_answer['answer'][:120]}...")

# Odia question
od_answer = retriever.answer_question(query="ଏହି ନଥିପତ୍ରର ମୁଖ୍ୟ ସାରାଂଶ କ'ଣ?", task_id=TEST_TASK_ID, top_k=3)
test("Odia Q&A returns answer", "answer" in od_answer and len(od_answer["answer"]) > 0)
test("Odia Q&A returns sources", "sources" in od_answer and len(od_answer["sources"]) > 0)
print(f"    Odia answer preview: {od_answer['answer'][:120]}...")

# --- 7. AUTO-SUMMARIZER ---
print("\n🔹 TEST 7: Auto-Summarization & Suggested Questions")
summarizer = OdiaDocumentSummarizer()
summary = summarizer.summarize_document(filename="e2e_test_odia_document.txt", pages_data=test_pages)
test("Summary has summary_english", "summary_english" in summary and len(summary["summary_english"]) > 0)
test("Summary has summary_odia", "summary_odia" in summary and len(summary["summary_odia"]) > 0)
test("Summary has key_facts", "key_facts" in summary and len(summary["key_facts"]) > 0)
test("Summary has suggested_questions", "suggested_questions" in summary and len(summary["suggested_questions"]) >= 2)
print(f"    English summary preview: {summary['summary_english'][:100]}...")
print(f"    Odia summary preview: {summary['summary_odia'][:100]}...")
print(f"    Suggested questions count: {len(summary.get('suggested_questions', []))}")

# --- CLEANUP ---
print("\n🔹 CLEANUP: Removing test data from ChromaDB")
try:
    stored_after = indexer.collection.get(where={"task_id": TEST_TASK_ID})
    if stored_after and stored_after.get("ids"):
        indexer.collection.delete(ids=stored_after["ids"])
        print(f"    Removed {len(stored_after['ids'])} test entries from ChromaDB")
except Exception as e:
    print(f"    Cleanup warning: {e}")

# --- SUMMARY ---
print("\n" + "=" * 70)
print(f"  RESULTS: {PASS} passed, {FAIL} failed, {PASS + FAIL} total")
if FAIL == 0:
    print("  🎉 ALL TESTS PASSED — Pipeline is fully operational!")
else:
    print(f"  ⚠️  {FAIL} test(s) failed — review output above.")
print("=" * 70)
