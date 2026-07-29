import os
import shutil
import fitz  # PyMuPDF
from app.modules.odia_ai.task_tracker import create_task, get_task, update_task_status, update_task_progress, list_tasks
from app.modules.odia_ai.ingestion import extract_pdf_pages_to_images, preprocess_image_for_ocr, split_pdf_into_batches

def run_phase1_test():
    print("=== STARTING PHASE 1 VERIFICATION TEST ===")
    
    # 1. Test Task Tracker DB operations
    print("\n1. Testing Task Tracker (SQLite)...")
    task = create_task(filename="sample_odia_doc.pdf", file_path="/tmp/sample_odia_doc.pdf")
    print(f"   Created Task ID: {task.task_id}, Status: {task.status}")
    assert task.status == "PENDING"
    
    updated_task = update_task_status(task.task_id, status="PREPROCESSING", total_pages=20, total_batches=2)
    print(f"   Updated Task Status: {updated_task.status}, Total Pages: {updated_task.total_pages}, Batches: {updated_task.total_batches}")
    assert updated_task.status == "PREPROCESSING"
    assert updated_task.total_pages == 20
    
    prog_task = update_task_progress(task.task_id, processed_pages=15, current_batch=1)
    print(f"   Progress: {prog_task.processed_pages}/{prog_task.total_pages} pages ({prog_task.to_dict()['progress_percentage']}%)")
    assert prog_task.processed_pages == 15
    
    tasks_list = list_tasks(limit=5)
    print(f"   Recent Tasks Count: {len(tasks_list)}")
    print("   [OK] Task Tracker verified successfully.")

    # 2. Test PDF Ingestion & Batching & Image Extraction
    print("\n2. Testing PDF Ingestion & 15-Page Batch Chunking...")
    test_dir = os.path.abspath("app/modules/odia_ai/test_output")
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)
    os.makedirs(test_dir, exist_ok=True)
    
    # Generate a dummy 20-page PDF document for testing
    dummy_pdf_path = os.path.join(test_dir, "test_20page_doc.pdf")
    doc = fitz.open()
    for i in range(20):
        page = doc.new_page(width=595, height=842)  # A4
        page.insert_text((50, 100), f"Test Odia Document - Page {i+1}", fontsize=20)
        page.insert_text((50, 150), f"ଓଡ଼ିଆ ନଥିପତ୍ର ପୃଷ୍ଠା ସଂଖ୍ୟା: {i+1}", fontsize=16)
    doc.save(dummy_pdf_path)
    doc.close()
    print(f"   Generated dummy 20-page test PDF: {dummy_pdf_path}")

    # Split into 15-page batches
    batches = split_pdf_into_batches(dummy_pdf_path, test_dir, batch_size=15)
    print(f"   Split PDF into {len(batches)} batches:")
    for b in batches:
        print(f"     - Batch {b['batch_index']}: Pages {b['start_page']} to {b['end_page']} ({b['page_count']} pages) -> {os.path.basename(b['batch_path'])}")
    assert len(batches) == 2
    assert batches[0]['page_count'] == 15
    assert batches[1]['page_count'] == 5
    print("   [OK] PDF batch splitting verified successfully.")

    # Render page images and test image preprocessing
    print("\n3. Testing Page Image Extraction & Preprocessing...")
    images = extract_pdf_pages_to_images(batches[0]['batch_path'], os.path.join(test_dir, "batch_1_images"), dpi=150)
    print(f"   Extracted {len(images)} images for Batch 1.")
    assert len(images) == 15
    
    sample_img_path = images[0]['image_path']
    prep_img_path = preprocess_image_for_ocr(sample_img_path)
    print(f"   Preprocessed image created: {prep_img_path}")
    assert os.path.exists(prep_img_path)
    print("   [OK] Page extraction & image preprocessing verified successfully.")

    print("\n=== ALL PHASE 1 TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_phase1_test()
