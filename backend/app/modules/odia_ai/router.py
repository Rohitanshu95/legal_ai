import os
import shutil
import uuid
from typing import Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException, Query
from pydantic import BaseModel

from app.core.config import get_settings
from app.modules.odia_ai.task_tracker import (
    create_task, get_task, update_task_status, update_task_progress, list_tasks, delete_task
)
from app.modules.odia_ai.ingestion import (
    extract_pdf_pages_to_images,
    preprocess_image_for_ocr,
    split_pdf_into_batches,
    get_file_type,
    parse_text_file,
    parse_word_document,
    parse_excel_spreadsheet
)
from app.modules.odia_ai.ocr_engine import HybridOCREngine
from app.modules.odia_ai.text_cleaner import OdiaTextCleaner
from app.modules.odia_ai.vector_indexer import OdiaVectorIndexer
from app.modules.odia_ai.retrieval import OdiaRAGRetriever
from app.modules.odia_ai.summarizer import OdiaDocumentSummarizer

settings = get_settings()
router = APIRouter(prefix="/odia", tags=["Odia Document AI"])

UPLOAD_DIR = os.path.abspath(os.path.join(settings.upload_dir, "odia_docs"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

# In-memory summary cache for tasks
SUMMARY_CACHE: Dict[str, Dict[str, Any]] = {}

ALLOWED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp",
    ".docx", ".doc", ".xlsx", ".xls", ".csv", ".txt", ".md", ".rtf"
}


class ChatQueryRequest(BaseModel):
    query: str
    task_id: Optional[str] = None
    top_k: int = 5


def run_async_odia_pipeline(task_id: str, file_path: str, filename: str):
    """
    Universal background worker task supporting PDF, Image, Word (.docx),
    Excel (.xlsx/.csv), and Text (.txt) Odia documents with auto-summarization.
    """
    try:
        task_dir = os.path.join(UPLOAD_DIR, f"task_{task_id}")
        os.makedirs(task_dir, exist_ok=True)

        file_cat = get_file_type(filename)
        update_task_status(task_id, status="PREPROCESSING")

        hybrid_ocr = HybridOCREngine()
        text_cleaner = OdiaTextCleaner()
        vector_indexer = OdiaVectorIndexer()
        summarizer = OdiaDocumentSummarizer()

        all_indexed_pages = []

        if file_cat == "pdf":
            batches = split_pdf_into_batches(file_path, task_dir, batch_size=15)
            total_batches = len(batches)
            total_pages = sum(b["page_count"] for b in batches)
            update_task_status(task_id, status="EXTRACTING_OCR", total_pages=total_pages, total_batches=total_batches)

            processed_page_count = 0

            from concurrent.futures import ThreadPoolExecutor

            def process_single_page(img_info: Dict[str, Any], batch_idx: int, base_page_count: int) -> Dict[str, Any]:
                page_num = img_info["page_number"]
                raw_img_path = img_info["image_path"]
                prep_img_path = preprocess_image_for_ocr(raw_img_path)

                ocr_res = hybrid_ocr.process_page(prep_img_path, is_handwritten=True)
                raw_text = ocr_res.get("raw_text", "")

                # Fast path: Gemini VLM output is already high-fidelity Unicode Odia text.
                # Use local NFC cleaner to save redundant second LLM API call latency per page.
                if ocr_res.get("engine") == "GEMINI_3.5_FLASH_VLM":
                    from app.modules.odia_ai.text_cleaner import apply_deterministic_odia_corrections
                    cleaned_text = apply_deterministic_odia_corrections(raw_text)
                else:
                    clean_res = text_cleaner.clean_text(raw_text)
                    cleaned_text = clean_res.get("cleaned_text", raw_text)

                return {
                    "page_number": base_page_count + page_num,
                    "batch_index": batch_idx,
                    "raw_text": raw_text,
                    "cleaned_text": cleaned_text
                }

            for b in batches:
                batch_idx = b["batch_index"]
                update_task_progress(task_id, processed_pages=processed_page_count, current_batch=batch_idx)

                batch_img_dir = os.path.join(task_dir, f"batch_{batch_idx}_images")
                images = extract_pdf_pages_to_images(b["batch_path"], batch_img_dir, dpi=300)

                # Process pages in parallel using 5 worker threads
                with ThreadPoolExecutor(max_workers=5) as executor:
                    futures = [
                        executor.submit(process_single_page, img_info, batch_idx, processed_page_count)
                        for img_info in images
                    ]
                    batch_pages = [f.result() for f in futures]
                    # Preserve original page order
                    batch_pages.sort(key=lambda p: p["page_number"])
                    all_indexed_pages.extend(batch_pages)

                processed_page_count += len(images)
                update_task_progress(task_id, processed_pages=processed_page_count, current_batch=batch_idx)

        elif file_cat == "image":
            update_task_status(task_id, status="EXTRACTING_OCR", total_pages=1, total_batches=1)
            prep_img_path = preprocess_image_for_ocr(file_path)

            ocr_res = hybrid_ocr.process_page(prep_img_path, is_handwritten=True)
            raw_text = ocr_res.get("raw_text", "")

            if ocr_res.get("engine") == "GEMINI_3.5_FLASH_VLM":
                from app.modules.odia_ai.text_cleaner import apply_deterministic_odia_corrections
                cleaned_text = apply_deterministic_odia_corrections(raw_text)
            else:
                clean_res = text_cleaner.clean_text(raw_text)
                cleaned_text = clean_res.get("cleaned_text", raw_text)

            all_indexed_pages.append({
                "page_number": 1,
                "batch_index": 1,
                "raw_text": raw_text,
                "cleaned_text": cleaned_text
            })
            update_task_progress(task_id, processed_pages=1, current_batch=1)

        elif file_cat in ["word", "excel", "text"]:
            update_task_status(task_id, status="CLEANING_TEXT")
            if file_cat == "word":
                pages = parse_word_document(file_path)
            elif file_cat == "excel":
                pages = parse_excel_spreadsheet(file_path)
            else:
                pages = parse_text_file(file_path)

            total_pages = len(pages)
            update_task_status(task_id, status="CLEANING_TEXT", total_pages=total_pages, total_batches=1)

            for idx, p in enumerate(pages):
                clean_res = text_cleaner.clean_text(p["raw_text"])
                p["cleaned_text"] = clean_res.get("cleaned_text", p["raw_text"])
                all_indexed_pages.append(p)
                update_task_progress(task_id, processed_pages=idx + 1, current_batch=1)

        # Vector Indexing in ChromaDB
        update_task_status(task_id, status="INDEXING")
        indexed_count = vector_indexer.index_page_chunks(task_id=task_id, filename=filename, pages_data=all_indexed_pages)

        if indexed_count == 0:
            update_task_status(
                task_id,
                status="FAILED",
                error_message="No readable Odia or English text could be extracted from this document. Please check if the document image quality is readable or try re-uploading."
            )
            return

        # Generate Auto-Summary & Suggested Questions
        summary_res = summarizer.summarize_document(filename=filename, pages_data=all_indexed_pages)
        SUMMARY_CACHE[task_id] = summary_res

        # Complete task
        update_task_status(task_id, status="COMPLETED")

    except Exception as e:
        update_task_status(task_id, status="FAILED", error_message=str(e))


@router.post("/upload")
async def upload_odia_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'."
        )

    file_id = str(uuid.uuid4())[:8]
    saved_filename = f"{file_id}_{file.filename}"
    saved_file_path = os.path.join(UPLOAD_DIR, saved_filename)

    with open(saved_file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    task = create_task(filename=file.filename, file_path=saved_file_path)
    background_tasks.add_task(run_async_odia_pipeline, task.task_id, saved_file_path, file.filename)

    return {
        "message": f"Document '{file.filename}' uploaded successfully.",
        "task_id": task.task_id,
        "filename": file.filename,
        "status": task.status
    }


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task ID not found.")
    res = task.to_dict()
    if task_id in SUMMARY_CACHE:
        res["summary"] = SUMMARY_CACHE[task_id]
    return res


@router.get("/documents/{task_id}/summary")
async def get_document_summary(task_id: str):
    """
    Returns auto-generated document summary and suggested questions for a task.
    """
    if task_id in SUMMARY_CACHE:
        return SUMMARY_CACHE[task_id]

    task = get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task ID not found.")

    summarizer = OdiaDocumentSummarizer()
    fallback = summarizer._fallback_summary(task.filename)
    return fallback


@router.get("/tasks")
async def list_recent_tasks(limit: int = Query(20, ge=1, le=100)):
    tasks = list_tasks(limit=limit)
    return [t.to_dict() for t in tasks]


@router.delete("/documents/{doc_id}")
@router.delete("/tasks/{doc_id}")
async def delete_document(doc_id: str):
    """
    Deletes a document completely across main database (SQLite), vector store (ChromaDB),
    file system, and in-memory cache with fallback consistency.
    """
    task = get_task(doc_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Document with ID '{doc_id}' not found.")

    vector_indexer = OdiaVectorIndexer()

    # Step 1: Vector Store Deletion (ChromaDB)
    try:
        vector_indexer.delete_document_embeddings(task_id=doc_id)
    except Exception as vec_err:
        raise HTTPException(
            status_code=500,
            detail=f"Vector store deletion failed for '{doc_id}'. Main database deletion aborted to maintain data consistency: {str(vec_err)}"
        )

    # Step 2: Main Database Deletion (SQLite) & Disk File Cleanup
    try:
        delete_task(task_id=doc_id)
    except Exception as db_err:
        raise HTTPException(
            status_code=500,
            detail=f"Main database record deletion failed for '{doc_id}': {str(db_err)}"
        )

    # Step 3: Remove from Memory Cache
    SUMMARY_CACHE.pop(doc_id, None)

    return {
        "message": f"Document '{task.filename}' (ID: {doc_id}) deleted successfully.",
        "task_id": doc_id,
        "deleted": True
    }


@router.post("/chat")
async def chat_with_odia_document(request: ChatQueryRequest):
    retriever = OdiaRAGRetriever()
    response = retriever.answer_question(query=request.query, task_id=request.task_id, top_k=request.top_k)
    return response
