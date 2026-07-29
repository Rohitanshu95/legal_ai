import os
import shutil
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.core.config import get_settings

settings = get_settings()
DB_PATH = os.path.abspath(settings.sqlite_db_path)
ENGINE = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=ENGINE)

Base = declarative_base()


class OdiaProcessingTask(Base):
    """
    Database model to track asynchronous background processing tasks
    for large-scale handwritten Odia documents.
    """
    __tablename__ = "odia_processing_tasks"

    task_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    status = Column(String(50), nullable=False, default="PENDING")
    total_pages = Column(Integer, default=0)
    processed_pages = Column(Integer, default=0)
    total_batches = Column(Integer, default=0)
    current_batch = Column(Integer, default=0)
    ocr_engine = Column(String(50), default="GEMINI_2.5_FLASH_VLM")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def get_progress_percentage(self) -> float:
        """
        Calculates dynamic stage-weighted progress percentage.
        Ensures intermediate stages (PREPROCESSING, OCR, INDEXING) show active incremental progress.
        """
        if self.status == "COMPLETED":
            return 100.0
        if self.status == "FAILED":
            return 0.0

        status_weights = {
            "PENDING": 5.0,
            "UPLOADING": 10.0,
            "PREPROCESSING": 15.0,
            "EXTRACTING_OCR": 30.0,
            "CLEANING_TEXT": 70.0,
            "INDEXING": 90.0
        }

        base = status_weights.get(self.status, 15.0)

        if self.status == "EXTRACTING_OCR":
            if self.total_pages > 0:
                incr = (self.processed_pages / self.total_pages) * 35.0
                return round(min(65.0, base + incr), 1)
            return 35.0

        if self.status == "CLEANING_TEXT":
            if self.total_pages > 0:
                incr = (self.processed_pages / self.total_pages) * 15.0
                return round(min(85.0, base + incr), 1)
            return 75.0

        return round(base, 1)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "filename": self.filename,
            "file_path": self.file_path,
            "status": self.status,
            "total_pages": self.total_pages,
            "processed_pages": self.processed_pages,
            "total_batches": self.total_batches,
            "current_batch": self.current_batch,
            "progress_percentage": self.get_progress_percentage(),
            "ocr_engine": self.ocr_engine,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# Auto-create table
Base.metadata.create_all(bind=ENGINE)


def get_db_session() -> Session:
    db = SessionLocal()
    try:
        return db
    finally:
        pass


def create_task(filename: str, file_path: str, ocr_engine: str = "GEMINI_2.5_FLASH_VLM") -> OdiaProcessingTask:
    session = SessionLocal()
    try:
        task = OdiaProcessingTask(
            filename=filename,
            file_path=file_path,
            ocr_engine=ocr_engine,
            status="PENDING",
        )
        session.add(task)
        session.commit()
        session.refresh(task)
        return task
    finally:
        session.close()


def get_task(task_id: str) -> Optional[OdiaProcessingTask]:
    session = SessionLocal()
    try:
        return session.query(OdiaProcessingTask).filter(OdiaProcessingTask.task_id == task_id).first()
    finally:
        session.close()


def update_task_status(
    task_id: str,
    status: str,
    error_message: Optional[str] = None,
    total_pages: Optional[int] = None,
    total_batches: Optional[int] = None,
) -> Optional[OdiaProcessingTask]:
    session = SessionLocal()
    try:
        task = session.query(OdiaProcessingTask).filter(OdiaProcessingTask.task_id == task_id).first()
        if task:
            task.status = status
            task.updated_at = datetime.now(timezone.utc)
            if error_message is not None:
                task.error_message = error_message
            if total_pages is not None:
                task.total_pages = total_pages
            if total_batches is not None:
                task.total_batches = total_batches
            session.commit()
            session.refresh(task)
        return task
    finally:
        session.close()


def update_task_progress(task_id: str, processed_pages: int, current_batch: int) -> Optional[OdiaProcessingTask]:
    session = SessionLocal()
    try:
        task = session.query(OdiaProcessingTask).filter(OdiaProcessingTask.task_id == task_id).first()
        if task:
            task.processed_pages = processed_pages
            task.current_batch = current_batch
            task.updated_at = datetime.now(timezone.utc)
            session.commit()
            session.refresh(task)
        return task
    finally:
        session.close()


def list_tasks(limit: int = 20) -> List[OdiaProcessingTask]:
    session = SessionLocal()
    try:
        return session.query(OdiaProcessingTask).order_by(OdiaProcessingTask.created_at.desc()).limit(limit).all()
    finally:
        session.close()


def delete_task(task_id: str) -> bool:
    """
    Deletes the task record from the SQLite database and removes saved files from disk.
    Atomic operation with rollback if DB deletion fails.
    """
    session = SessionLocal()
    try:
        task = session.query(OdiaProcessingTask).filter(OdiaProcessingTask.task_id == task_id).first()
        if not task:
            return False

        file_path = task.file_path

        # Delete record from database
        session.delete(task)
        session.commit()

        # Physical file cleanup
        try:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
            
            # Clean up task directory if exists
            task_dir = os.path.join(os.path.dirname(file_path), f"task_{task_id}")
            if os.path.exists(task_dir):
                shutil.rmtree(task_dir, ignore_errors=True)
        except Exception as file_err:
            print(f"[Warning] Physical file cleanup error for task {task_id}: {file_err}")

        return True
    except Exception as e:
        session.rollback()
        raise RuntimeError(f"Database Deletion Error: {str(e)}")
    finally:
        session.close()
