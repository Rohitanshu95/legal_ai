import os
import sys
from fastapi.testclient import TestClient
from app.main import app

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

client = TestClient(app)

def run_phase5_test():
    print("=== STARTING PHASE 5 VERIFICATION TEST ===")
    
    # 1. Test Task Listing
    print("\n1. Testing GET /api/v1/odia/tasks ...")
    res = client.get("/api/v1/odia/tasks")
    print(f"   Status Code: {res.status_code}")
    assert res.status_code == 200
    tasks_list = res.json()
    print(f"   Tasks Count: {len(tasks_list)}")
    print("   [OK] Task listing endpoint verified successfully.")

    # 2. Test Chat RAG Query
    print("\n2. Testing POST /api/v1/odia/chat ...")
    chat_payload = {
        "query": "ଓଡ଼ିଶା ରାଜସ୍ୱ ବିଭାଗ ନୋଟିସ ବିଷୟରେ କ’ଣ କୁହାଯାଇଛି?",
        "top_k": 3
    }
    chat_res = client.post("/api/v1/odia/chat", json=chat_payload)
    print(f"   Status Code: {chat_res.status_code}")
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    print(f"   Response Answer: {chat_data.get('answer')[:100]}...")
    print(f"   Sources Count: {len(chat_data.get('sources', []))}")
    assert "answer" in chat_data
    print("   [OK] RAG Chat query endpoint verified successfully.")

    print("\n=== ALL PHASE 5 TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_phase5_test()
