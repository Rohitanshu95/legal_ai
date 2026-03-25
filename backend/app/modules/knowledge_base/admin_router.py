import os
import shutil
from fastapi import APIRouter, UploadFile, File, BackgroundTasks

from app.core.config import get_settings
from ingest_kb import ingest_directory
from app.modules.knowledge_base.retriever import get_vectorstore

router = APIRouter()
settings = get_settings()

@router.post("/upload")
def admin_upload_kb(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    kb_dir = settings.kb_data_dir
    os.makedirs(kb_dir, exist_ok=True)
    
    file_path = os.path.join(kb_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    background_tasks.add_task(ingest_directory, kb_dir)
    return {"status": "success", "message": f"Added {file.filename} to KB and started ingestion in background"}

@router.post("/refresh")
def admin_refresh_kb(background_tasks: BackgroundTasks):
    kb_dir = settings.kb_data_dir
    background_tasks.add_task(ingest_directory, kb_dir)
    return {"status": "success", "message": "Started KB ingestion in background"}

@router.get("/status")
def admin_kb_status():
    try:
        vs = get_vectorstore("knowledge_base")
        count = vs._collection.count()
        return {"doc_count": 0, "chunk_count": count}
    except Exception as e:
        return {"doc_count": 0, "chunk_count": 0, "error": str(e)}
