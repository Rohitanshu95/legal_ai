import os
import sys
from fastapi.testclient import TestClient

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app.main import app
from app.modules.odia_ai.summarizer import OdiaDocumentSummarizer

client = TestClient(app)

def run_summarizer_test():
    print("=== STARTING SUMMARIZER & SUGGESTED QUESTIONS VERIFICATION TEST ===")
    
    summarizer = OdiaDocumentSummarizer()
    
    sample_pages = [
        {
            "page_number": 1,
            "cleaned_text": "ବିଶ୍ବ ପୃଥ୍ବୀ ଦିବସ। ପୃଥ୍ବୀ ହେଉଛି ସୌରମଣ୍ଡଳର ଏକମାତ୍ର ଗ୍ରହ ଯେଉଁଠାରେ ଜୀବନ ବିଦ୍ୟମାନ ଅଛି । ୧୯୭୦ ମସିହା ଏପ୍ରିଲ ୨୨ ତାରିଖରେ ପ୍ରଥମ ପୃଥ୍ବୀ ଦିବସ ପାଳନ କରାଯାଇଥିଲା । Cdt Dileswari Meher, OD21SWA673002।"
        }
    ]
    
    res = summarizer.summarize_document("earth_day_essay.pdf", sample_pages)
    print("\n1. Testing Summarizer Engine...")
    print(f"   English Summary: {res['summary_english']}")
    print(f"   Odia Summary: {res['summary_odia']}")
    print(f"   Suggested Questions Count: {len(res['suggested_questions'])}")
    for q in res['suggested_questions']:
        print(f"     - 💡 {q}")
        
    assert "summary_english" in res
    assert "summary_odia" in res
    assert len(res['suggested_questions']) >= 3
    print("   [OK] Summarizer Engine verified.")

    print("\n2. Testing GET /api/v1/odia/documents/{task_id}/summary endpoint...")
    tasks_res = client.get("/api/v1/odia/tasks")
    if tasks_res.status_code == 200 and tasks_res.json():
        task_id = tasks_res.json()[0]["task_id"]
        sum_res = client.get(f"/api/v1/odia/documents/{task_id}/summary")
        print(f"   Endpoint Status Code: {sum_res.status_code}")
        assert sum_res.status_code == 200
        sum_data = sum_res.json()
        assert "suggested_questions" in sum_data
        print("   [OK] Summary API endpoint verified.")

    print("\n=== ALL SUMMARIZER & SUGGESTED QUESTIONS TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_summarizer_test()
