import os
import sys
from PIL import Image, ImageDraw

# Configure stdout for Odia Unicode printing on Windows terminal
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app.modules.odia_ai.ocr_engine import GeminiVLMOCREngine, GoogleCloudVisionOCREngine, HybridOCREngine

def run_phase2_test():
    print("=== STARTING PHASE 2 VERIFICATION TEST ===")
    
    test_dir = os.path.abspath("app/modules/odia_ai/test_output")
    os.makedirs(test_dir, exist_ok=True)
    sample_img_path = os.path.join(test_dir, "sample_odia_page.png")
    
    # Create sample image
    img = Image.new('RGB', (600, 800), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((50, 50), "Odia Document Test Page", fill=(0, 0, 0))
    img.save(sample_img_path)
    print(f"Created sample test page image at {sample_img_path}")
    
    # 1. Test Gemini 2.5 Flash VLM Engine
    print("\n1. Testing Gemini 2.5 Flash VLM OCR Engine...")
    vlm_engine = GeminiVLMOCREngine()
    vlm_result = vlm_engine.extract_text_from_image(sample_img_path, is_handwritten=True)
    print(f"   VLM Engine: {vlm_result['engine']}")
    print(f"   Status: {vlm_result['status']}")
    raw_text = vlm_result.get('raw_text', '')
    print(f"   Raw Text Snippet: {raw_text[:80]}...")
    assert "status" in vlm_result
    assert len(raw_text) > 0
    print("   [OK] Gemini VLM OCR Engine verified successfully.")
    
    # 2. Test Google Cloud Vision Engine
    print("\n2. Testing Google Cloud Vision OCR Engine...")
    vision_engine = GoogleCloudVisionOCREngine()
    vision_result = vision_engine.extract_text_from_image(sample_img_path, is_handwritten=False)
    print(f"   Vision Engine: {vision_result['engine']}")
    print(f"   Status: {vision_result['status']}")
    print(f"   Raw Text Snippet: {vision_result.get('raw_text', '')[:80]}...")
    assert "status" in vision_result
    assert len(vision_result.get('raw_text', '')) > 0
    print("   [OK] Google Cloud Vision Engine verified successfully.")

    # 3. Test Hybrid OCR Router
    print("\n3. Testing Hybrid OCR Router...")
    hybrid_router = HybridOCREngine()
    
    hw_res = hybrid_router.process_page(sample_img_path, is_handwritten=True)
    print(f"   Handwritten Page Result Engine: {hw_res['engine']}")
    assert len(hw_res.get("raw_text", "")) > 0
    
    printed_res = hybrid_router.process_page(sample_img_path, is_handwritten=False)
    print(f"   Printed Page Result Engine: {printed_res['engine']}")
    assert len(printed_res.get("raw_text", "")) > 0
    print("   [OK] Hybrid OCR Router verified successfully.")

    print("\n=== ALL PHASE 2 TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_phase2_test()
