from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.models.db import get_db, AuditLog

router = APIRouter()

class LogRequest(BaseModel):
    action: str
    detail: str

@router.post("/log")
def create_audit_log(req: LogRequest, db: Session = Depends(get_db)):
    # Simple append-only logger
    new_log = AuditLog(action=req.action, detail=req.detail)
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return {"status": "success", "id": new_log.id}

@router.get("/list")
def list_logs(limit: int = 50, db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return logs
