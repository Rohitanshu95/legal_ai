import os
import sys
import docx
from PIL import Image, ImageDraw
import fitz

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app.modules.odia_ai.ingestion import (
    get_file_type,
    parse_text_file,
    parse_word_document,
    parse_excel_spreadsheet,
    extract_pdf_pages_to_images,
    preprocess_image_for_ocr
)

def run_multiformat_test():
    print("=== STARTING MULTI-FORMAT PARSING VERIFICATION TEST ===")
    
    test_dir = os.path.abspath("app/modules/odia_ai/test_output_multiformat")
    os.makedirs(test_dir, exist_ok=True)
    
    # 1. Test PDF Parsing
    print("\n1. Testing PDF Parsing...")
    pdf_path = os.path.join(test_dir, "test_doc.pdf")
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Odia PDF Test: ଓଡ଼ିଶା ରାଜସ୍ୱ ବିଭାଗ।", fontsize=16)
    doc.save(pdf_path)
    doc.close()
    assert get_file_type(pdf_path) == "pdf"
    pdf_imgs = extract_pdf_pages_to_images(pdf_path, test_dir)
    assert len(pdf_imgs) == 1
    print("   [OK] PDF parsing verified.")

    # 2. Test Image Parsing
    print("\n2. Testing Image Parsing (.png)...")
    img_path = os.path.join(test_dir, "sample_odia_scan.png")
    img = Image.new('RGB', (400, 400), color=(255, 255, 255))
    img.save(img_path)
    assert get_file_type(img_path) == "image"
    prep_path = preprocess_image_for_ocr(img_path)
    assert os.path.exists(prep_path)
    print("   [OK] Image parsing verified.")

    # 3. Test Text File Parsing (.txt)
    print("\n3. Testing Text File Parsing (.txt)...")
    txt_path = os.path.join(test_dir, "odia_notice.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("ଓଡ଼ିଶା ସରକାର ନୋଟିସ: ଜମି ଜମା ସଂକ୍ରାନ୍ତୀୟ ବିବରଣୀ। ଖାତା ନଂ ୪୫।")
    assert get_file_type(txt_path) == "text"
    txt_pages = parse_text_file(txt_path)
    assert len(txt_pages) == 1
    assert "ଓଡ଼ିଶା" in txt_pages[0]["raw_text"]
    print("   [OK] Text file parsing verified.")

    # 4. Test Word Document Parsing (.docx)
    print("\n4. Testing Word Document Parsing (.docx)...")
    docx_path = os.path.join(test_dir, "odia_court_order.docx")
    doc_word = docx.Document()
    doc_word.add_heading("ଓଡ଼ିଶା ହାଇକୋର୍ଟ ଆଦେଶ", level=1)
    doc_word.add_paragraph("ଅପିଲକାରୀ ଶ୍ରୀ ରାମଚନ୍ଦ୍ର ଦାସଙ୍କ ସ୍ୱତ୍ୱ ମାମଲା।")
    doc_word.save(docx_path)
    assert get_file_type(docx_path) == "word"
    word_pages = parse_word_document(docx_path)
    assert len(word_pages) == 1
    assert "ରାମଚନ୍ଦ୍ର" in word_pages[0]["raw_text"]
    print("   [OK] Word document parsing verified.")

    # 5. Test Excel Spreadsheet / CSV Parsing (.csv)
    print("\n5. Testing Excel/CSV Parsing (.csv)...")
    csv_path = os.path.join(test_dir, "land_records.csv")
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("PlotNo,KhataNo,OwnerName\n120,45,ରାମଚନ୍ଦ୍ର ଦାସ\n121,46,ହରିହର ସାହୁ\n")
    assert get_file_type(csv_path) == "excel"
    excel_pages = parse_excel_spreadsheet(csv_path)
    assert len(excel_pages) == 1
    assert "ରାମଚନ୍ଦ୍ର" in excel_pages[0]["raw_text"]
    print("   [OK] CSV/Excel spreadsheet parsing verified.")

    print("\n=== ALL MULTI-FORMAT PARSING TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_multiformat_test()
