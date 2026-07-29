import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app.modules.odia_ai.text_cleaner import OdiaTextCleaner

def run_phase3_test():
    print("=== STARTING PHASE 3 VERIFICATION TEST ===")
    
    cleaner = OdiaTextCleaner()
    sample_raw_ocr = "ଓଡ଼ଆ ହାତଲେଖା ଦଲଲ ନମୁନା ପୃଷ୍ଠା - ଜମ ଜମା ସଂକ୍ରାନ୍ତୀୟ ବବରଣୀ। ଖାତା ନଂ: ୪୫, ପ୍ଲଟ ନଂ: ୧୨୦।"
    print("Input Raw OCR Text:")
    print(f"   {sample_raw_ocr}")
    
    res = cleaner.clean_text(sample_raw_ocr)
    print("\nCleaned Text Output:")
    print(f"   Status: {res['status']}")
    print(f"   Cleaned Text: {res['cleaned_text']}")
    
    assert "status" in res
    assert len(res["cleaned_text"]) > 0
    print("\n=== ALL PHASE 3 TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_phase3_test()
