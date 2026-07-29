import os
import shutil
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import get_settings
from app.core.parsers import extract_text_with_metadata
from app.core.retriever import get_vectorstore, delete_collection
from app.core.llm_client import get_llm
from app.core.language_utils import (
    detect_language,
    classify_prompt_intent,
    build_system_prompt,
    get_language_label,
)

settings = get_settings()
router = APIRouter()

ALLOWED_EXTENSIONS = ('.pdf', '.docx', '.doc', '.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp')


class AskRequest(BaseModel):
    session_id: str
    question: str
    doc_language: str = "en"  # primary language of the uploaded document


def get_ocr_label(ocr_used: bool, ocr_method: str) -> str | None:
    if not ocr_used:
        return None
    if ocr_method == "tesseract_local":
        return "Tesseract OCR"
    elif ocr_method == "llm_vision_escalation":
        return "LLM Vision OCR (Handwritten Odia)"
    return "OCR Extracted"


@router.post("/upload")
async def docassist_upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail="Supported formats: PDF, DOCX, DOC, PNG, JPG, JPEG, BMP, TIFF, WEBP"
        )
        
    session_id = f"session_{uuid.uuid4().hex[:8]}"
    file_path = os.path.join(settings.upload_dir, f"{session_id}_{file.filename}")
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Parse and chunk with OCR support
    try:
        text, ocr_meta = extract_text_with_metadata(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {str(e)}")
        
    docs = [Document(page_content=text, metadata={"source": file_path})] if text.strip() else []
    
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(docs)
    
    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="Could not extract any text from the document. The image or document may be blank, unreadable, or blurry."
        )
    
    # Detect primary document language from extracted text
    doc_language = detect_language(text)
    ocr_used = ocr_meta.get("ocr_used", False)
    ocr_method = ocr_meta.get("ocr_method", "none")
    ocr_label = get_ocr_label(ocr_used, ocr_method)

    # Store in temporary ChromaDB collection named after the session_id
    vectorstore = get_vectorstore(session_id)
    vectorstore.add_documents(chunks)
    
    return {
        "status": "success",
        "session_id": session_id, 
        "filename": file.filename,
        "chunks": len(chunks),
        "doc_language": doc_language,
        "doc_language_label": get_language_label(doc_language),
        "ocr_used": ocr_used,
        "ocr_method": ocr_method,
        "ocr_label": ocr_label,
    }


@router.post("/ask")
def docassist_ask(req: AskRequest):
    llm = get_llm(temperature=0.0)
    
    try:
        vectorstore = get_vectorstore(req.session_id)
        retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
    except Exception:
        raise HTTPException(status_code=404, detail="Session expired or document not indexed properly")

    # Retrieve documents
    retrieved_docs = retriever.invoke(req.question)
    
    # Format context from retrieved documents
    context = "\n\n".join([doc.page_content for doc in retrieved_docs])
    
    # Resolve target output language using bilingual language engine
    target_lang = classify_prompt_intent(req.question, doc_language=req.doc_language)
    system_prompt = build_system_prompt(target_lang)

    # Build chain using LCEL (pipe operator)
    rag_prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{input}"),
    ])
    chain = rag_prompt | llm | StrOutputParser()
    
    # Execute chain with context and question
    answer = chain.invoke({
        "input": req.question,
        "context": context
    })
    
    # Get snippet for verification
    snippet = ""
    if retrieved_docs:
        snippet = retrieved_docs[0].page_content[:200] + "..."

    return {
        "answer": answer, 
        "snippet": snippet,
        "response_language": target_lang,
        "response_language_label": get_language_label(target_lang),
    }
