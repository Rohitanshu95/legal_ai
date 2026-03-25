from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

router = APIRouter()

class GenerateDraftRequest(BaseModel):
    case_metadata: dict
    session_id: str = None  # Optional DOCX/PDF uploads temp collection

@router.post("/generate")
def writ_generate_draft(req: GenerateDraftRequest):
    # TODO: Phase 5 - Build few-shot prompt + call LLM + struct JSON
    return {"draft_json": "Not implemented yet"}

@router.post("/export")
def writ_export_docx(draft_json: dict):
    # TODO: Phase 5 - Fill docx template
    return {"download_url": "/path/to/generated.docx"}
