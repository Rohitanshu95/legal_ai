import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from app.modules.odia_ai.vector_indexer import OdiaVectorIndexer
from app.modules.odia_ai.ocr_engine import HybridOCREngine
from app.modules.odia_ai.text_cleaner import OdiaTextCleaner
from app.core.config import get_settings

settings = get_settings()

def test_indexing():
    image_path = r"c:\Users\rohitanshu.dhar\Desktop\projects\01_legal_ai\page-07-5034183.jpg"
    print(f"Testing OCR + Indexing for: {image_path}")
    
    ocr = HybridOCREngine(settings.gemini_api_key)
    cleaner = OdiaTextCleaner()
    indexer = OdiaVectorIndexer()
    
    res = ocr.process_page(image_path)
    print("OCR Raw Output status:", res.get("status"))
    print("Raw text length:", len(res.get("raw_text", "")))
    
    cleaned = cleaner.clean_text(res.get("raw_text", ""))
    print("Cleaned text type:", type(cleaned))
    print("Cleaned text:", cleaned)
    
    page_data = [{
        "page_number": 1,
        "batch_index": 1,
        "raw_text": res.get("raw_text", ""),
        "cleaned_text": cleaned if isinstance(cleaned, str) else cleaned.get("cleaned_text", "")
    }]
    
    count = indexer.index_page_chunks("test_task_123", "page-07-5034183.jpg", page_data)
    print(f"Indexed chunks count: {count}")

if __name__ == "__main__":
    test_indexing()
