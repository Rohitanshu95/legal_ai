import os

# Disable ChromaDB Telemetry globally to prevent Posthog capture() crash
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"] = "False"

from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models.db import init_db
from app.core.config import get_settings
from app.api import kb, docassist, audit, writ, generation
from app.modules.odia_ai.router import router as odia_router

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Auto-create all local folders on startup
    for folder in [
        settings.upload_dir,
        settings.chroma_db_path,
        settings.kb_data_dir,
        settings.ca_templates_dir,
        settings.writ_templates_dir,
    ]:
        Path(folder).mkdir(parents=True, exist_ok=True)

    # Auto-create SQLite tables
    init_db()
    yield

app = FastAPI(
    title="Legal AI Assistant — POC",
    description="Knowledge Base · Document Assist · Writ Appeal Generator · Odia Document AI",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(kb.router, prefix="/api/kb", tags=["Knowledge Base"])
app.include_router(docassist.router, prefix="/api/docassist", tags=["Document Assist"])
app.include_router(writ.router, prefix="/api/writ", tags=["Writ Appeal"])
app.include_router(generation.router, prefix="/api/generation", tags=["Counter Affidavit"])
app.include_router(audit.router, prefix="/api/audit", tags=["Audit"])
app.include_router(odia_router, prefix="/api/v1", tags=["Odia Document AI"])

@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "llm_provider": settings.llm_provider}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
