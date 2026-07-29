"""
Deletion Flow Integration Test.
Tests complete document deletion across SQLite DB, ChromaDB vector store, file system, and API.
"""
import sys
import os
import requests

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"] = "False"

from app.modules.odia_ai.task_tracker import create_task, get_task, delete_task, list_tasks
from app.modules.odia_ai.vector_indexer import OdiaVectorIndexer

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
print("  DOCUMENT DELETION FLOW INTEGRATION TEST")
print("=" * 70)

# --- 1. SETUP DUMMY TASK & EMBEDDINGS ---
print("\n🔹 Step 1: Creating test task & vectors in ChromaDB...")
TEST_TASK_ID = "test_del_9999"
dummy_file = os.path.abspath("app/uploads/test_del_file.txt")
with open(dummy_file, "w", encoding="utf-8") as f:
    f.write("This is temporary text for deletion testing.")

task = create_task(filename="test_del_file.txt", file_path=dummy_file)
indexer = OdiaVectorIndexer()

indexed_count = indexer.index_page_chunks(
    task_id=task.task_id,
    filename="test_del_file.txt",
    pages_data=[{
        "page_number": 1,
        "batch_index": 1,
        "raw_text": "This is temporary text for deletion testing.",
        "cleaned_text": "This is temporary text for deletion testing."
    }]
)
print(f"  Created Task ID: {task.task_id}, Indexed {indexed_count} vector chunks.")

# Verify created
task_in_db = get_task(task.task_id)
test("Task exists in SQLite DB before deletion", task_in_db is not None)

vecs_before = indexer.collection.get(where={"task_id": task.task_id})
test("Vectors exist in ChromaDB before deletion", len(vecs_before["ids"]) > 0)

# --- 2. TEST DELETE API ENDPOINT ---
print(f"\n🔹 Step 2: Calling DELETE /api/v1/odia/documents/{task.task_id}...")
BASE_URL = "http://localhost:8000/api/v1/odia"

try:
    response = requests.delete(f"{BASE_URL}/documents/{task.task_id}", timeout=10)
    test("DELETE endpoint returned 200 OK", response.status_code == 200)
    res_data = response.json()
    test("Response message confirms deletion", res_data.get("deleted") == True)
    print(f"  API Response: {res_data}")
except Exception as e:
    print(f"  API call failed (server running?): {e}")

# --- 3. VERIFY SYNCHRONIZATION AFTER DELETION ---
print("\n🔹 Step 3: Verifying SQLite DB and ChromaDB vector synchronization...")
task_after = get_task(task.task_id)
test("Task deleted from SQLite DB (no orphaned metadata)", task_after is None)

vecs_after = indexer.collection.get(where={"task_id": task.task_id})
test("Vectors deleted from ChromaDB (no orphaned vectors)", len(vecs_after["ids"]) == 0)

test("Physical dummy file removed from disk", not os.path.exists(dummy_file))

# --- 4. TEST DELETE NON-EXISTENT TASK ---
print("\n🔹 Step 4: Testing DELETE non-existent document (404 Error handling)...")
try:
    err_res = requests.delete(f"{BASE_URL}/documents/non_existent_id_000", timeout=10)
    test("Deleting non-existent item returns 404", err_res.status_code == 404)
except Exception as e:
    print(f"  API test error: {e}")

print("\n" + "=" * 70)
print(f"  RESULTS: {PASS} passed, {FAIL} failed, {PASS + FAIL} total")
if FAIL == 0:
    print("  🎉 ALL DELETION TESTS PASSED — Full-stack deletion flow is 100% verified!")
else:
    print(f"  ⚠️  {FAIL} test(s) failed — review log output above.")
print("=" * 70)
