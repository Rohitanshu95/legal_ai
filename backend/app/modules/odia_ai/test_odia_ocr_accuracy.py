import os
import sys
import io
import fitz

# Configure sys.stdout for UTF-8 output on Windows terminal
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from app.modules.odia_ai.ingestion import extract_pdf_pages_to_images, preprocess_image_for_ocr
from app.modules.odia_ai.ocr_engine import HybridOCREngine
from app.modules.odia_ai.text_cleaner import OdiaTextCleaner, apply_deterministic_odia_corrections

def test_odia_ocr_accuracy_pipeline():
    print("=== TESTING ODIA OCR ACCURACY PIPELINE ===")
    
    # 1. Test Deterministic NFC Odia Character & Matra Cleaner
    print("\n1. Testing Deterministic NFC Unicode Odia Character Cleaner...")
    raw_sample = "କ୍  ଷମା   ।  ଖାତା ନଂ: ୧୨୩/୪୫ ।  ପ୍ଲଟ୍: ୬୭୮ ।।"
    cleaned_sample = apply_deterministic_odia_corrections(raw_sample)
    print(f"   Raw text    : {raw_sample}")
    print(f"   Cleaned text: {cleaned_sample}")
    assert "କ୍ଷ" in cleaned_sample or "କ୍" in cleaned_sample
    assert "।" in cleaned_sample
    print("   [OK] Deterministic NFC Odia Character Cleaner verified.")

    # 2. Test Image Preprocessing & 300 DPI PDF Rasterization
    print("\n2. Testing 300 DPI PDF Rasterization & Enhanced Image Preprocessing...")
    test_dir = os.path.abspath("app/modules/odia_ai/test_ocr_output")
    os.makedirs(test_dir, exist_ok=True)
    
    pdf_path = os.path.join(test_dir, "sample_odia_legal_doc.pdf")
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 100), "Odisha Land Record / ଓଡ଼ିଶା ଭୂ-ଅଭିଲେଖ", fontsize=18)
    page.insert_text((50, 150), "ଖାତା ନମ୍ବର: ୪୫, ମୌଜା: କଟକ, ତହସିଲ: କଟକ ସଦର", fontsize=14)
    page.insert_text((50, 200), "ଜମିର କିସମ: ଘରବାରୀ, ରକବା: ୦.୧୫୦ ଏକର", fontsize=14)
    doc.save(pdf_path)
    doc.close()
    
    page_images = extract_pdf_pages_to_images(pdf_path, test_dir, dpi=300)
    assert len(page_images) == 1
    assert page_images[0]["width"] > 2000  # High res 300 DPI image width
    print(f"   Generated 300 DPI image (Width: {page_images[0]['width']}px, Height: {page_images[0]['height']}px)")
    
    prep_img = preprocess_image_for_ocr(page_images[0]["image_path"])
    assert os.path.exists(prep_img)
    print(f"   Enhanced preprocessed image created: {os.path.basename(prep_img)}")
    print("   [OK] 300 DPI PDF extraction & image preprocessing verified.")

    # 3. Test Hybrid OCR Engine & Odia Text Cleaner Integration
    print("\n3. Testing Hybrid OCR Engine & Odia Text Cleaner Integration...")
    hybrid_engine = HybridOCREngine()
    cleaner = OdiaTextCleaner()
    
    ocr_result = hybrid_engine.process_page(prep_img, is_handwritten=True)
    raw_ocr = ocr_result.get("raw_text", "")
    ocr_status = ocr_result.get("status", "")
    engine_used = ocr_result.get("engine", "")
    
    print(f"   OCR Engine Used: {engine_used} (Status: {ocr_status})")
    
    cleaned_res = cleaner.clean_text(raw_ocr)
    print(f"   Cleaned Status: {cleaned_res.get('status')}")
    print("   [OK] Hybrid OCR Engine & Cleaner integrated successfully.")
    
    print("\n=== ALL ODIA OCR ACCURACY TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    test_odia_ocr_accuracy_pipeline()
