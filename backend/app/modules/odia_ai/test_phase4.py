import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app.modules.odia_ai.vector_indexer import OdiaVectorIndexer

def run_phase4_test():
    print("=== STARTING PHASE 4 VERIFICATION TEST ===")
    
    indexer = OdiaVectorIndexer()
    
    test_task_id = "test_task_phase4_123"
    test_filename = "odia_land_record_notice.pdf"
    
    sample_pages = [
        {
            "page_number": 1,
            "batch_index": 1,
            "raw_text": "ଓଡ଼ିଶା ସରକାର ରାଜସ୍ୱ ବିଭାଗ ନୋଟିସ",
            "cleaned_text": "ଓଡ଼ିଶା ସରକାର ରାଜସ୍ୱ ବିଭାଗ ନୋଟିସ। ମୌଜା: କଟକ, ଖାତା ନଂ: ୪୫, ପ୍ଲଟ ନଂ: ୧୨୦।"
        },
        {
            "page_number": 2,
            "batch_index": 1,
            "raw_text": "ଜମି ବିବାଦ ସଂକ୍ରାନ୍ତୀୟ ଆଦେଶ",
            "cleaned_text": "ଜମି ବିବାଦ ସଂକ୍ରାନ୍ତୀୟ ଆଦେଶ ପୃଷ୍ଠା ୨। ଜମିର ରାଇଟ ସ୍ୱତ୍ୱ ଆବେଦନକାରୀ ଶ୍ରୀ ରାମଚନ୍ଦ୍ର ଦାସଙ୍କ ନାମରେ।"
        }
    ]
    
    indexed_count = indexer.index_page_chunks(test_task_id, test_filename, sample_pages)
    print(f"   Indexed {indexed_count} pages into ChromaDB.")
    assert indexed_count == 2
    
    # Perform similarity search
    print("\n   Testing similarity search for query: 'ଜମି ବିବାଦ ଖାତା ନଂ'")
    search_res = indexer.search_similar_pages(query="ଜମି ବିବାଦ ଖାତା ନଂ", task_id=test_task_id, top_k=2)
    print(f"   Search Results Count: {len(search_res)}")
    for r in search_res:
        print(f"     - Page {r['metadata'].get('page_number')}: {r['text'][:50]}... (Score: {r['score']})")
        
    assert len(search_res) > 0
    assert search_res[0]["metadata"]["task_id"] == test_task_id
    
    print("\n=== ALL PHASE 4 TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_phase4_test()
