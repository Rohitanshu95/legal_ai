import os
import sys
from PIL import Image

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

from app.modules.odia_ai.ocr_engine import HybridOCREngine
from app.modules.odia_ai.text_cleaner import OdiaTextCleaner
from app.core.config import get_settings

settings = get_settings()

def parse_image(image_path: str):
    print(f"Parsing image: {image_path}")
    
    ocr_engine = HybridOCREngine(settings.gemini_api_key)
    text_cleaner = OdiaTextCleaner()
    
    img = Image.open(image_path)
    
    # Process using Gemini
    print("Running OCR...")
    result = ocr_engine.process_page(image_path)
    raw_text = result.get("raw_text", "")
    
    print("\n--- RAW OCR TEXT ---")
    print(raw_text)
    
    # Clean text
    print("\nRunning Text Cleaner...")
    cleaned_text = text_cleaner.clean_text(raw_text)
    
    print("\n--- CLEANED TEXT ---")
    print(cleaned_text)
    
    return cleaned_text

if __name__ == "__main__":
    image_path = r"c:\Users\rohitanshu.dhar\Desktop\projects\01_legal_ai\page-07-5034183.jpg"
    parse_image(image_path)
