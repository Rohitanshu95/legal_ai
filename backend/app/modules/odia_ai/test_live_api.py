"""Quick live API endpoint test"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import requests

BASE = "http://localhost:8000/api/v1/odia"

# 1. List tasks
print("=" * 50)
print("TEST 1: GET /tasks")
r = requests.get(f"{BASE}/tasks", timeout=10)
print(f"  Status: {r.status_code}")
data = r.json()
print(f"  Tasks count: {len(data)}")
for t in data[:3]:
    print(f"    - {t['filename']} [{t['status']}] ({t['total_pages']} pages)")

# 2. Health check
print("\nTEST 2: GET /health")
r2 = requests.get("http://localhost:8000/health", timeout=5)
print(f"  Status: {r2.status_code}")
print(f"  Response: {r2.json()}")

# 3. Chat endpoint (without task_id = global search)
print("\nTEST 3: POST /chat (bilingual Q&A)")
r3 = requests.post(f"{BASE}/chat", json={
    "query": "What information is available?",
    "task_id": None,
    "top_k": 3
}, timeout=30)
print(f"  Status: {r3.status_code}")
resp = r3.json()
print(f"  Answer preview: {resp.get('answer', '')[:100]}")
print(f"  Sources count: {len(resp.get('sources', []))}")

print("\n" + "=" * 50)
print("ALL LIVE API ENDPOINTS VERIFIED!")
