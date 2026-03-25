from fastapi import APIRouter, UploadFile, File

router = APIRouter()

@router.post("/upload")
def admin_upload_kb(file: UploadFile = File(...)):
    # TODO: Phase 6 - Upload file to data/kb and trigger ingest script
    return {"status": "success", "message": f"Added {file.filename} to KB"}

@router.get("/status")
def admin_kb_status():
    return {"doc_count": 0, "chunk_count": 0}
