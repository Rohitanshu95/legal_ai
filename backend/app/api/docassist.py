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
from app.core.parsers import extract_text
from app.core.retriever import get_vectorstore, delete_collection
from app.core.llm_client import get_llm

settings = get_settings()
router = APIRouter()

class AskRequest(BaseModel):
    session_id: str
    question: str


@router.post("/upload")
async def docassist_upload(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")
        
    session_id = f"session_{uuid.uuid4().hex[:8]}"
    file_path = os.path.join(settings.upload_dir, f"{session_id}_{file.filename}")
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Parse and chunk
    try:
        text = extract_text(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse document: {str(e)}")
        
    docs = [Document(page_content=text, metadata={"source": file_path})] if text.strip() else []
    
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(docs)
    
    if not chunks:
        raise HTTPException(status_code=400, detail="Could not extract any meaningful text from the document. It might be empty or an unreadable image format.")
    
    # Store in temporary ChromaDB collection named after the session_id
    vectorstore = get_vectorstore(session_id)
    vectorstore.add_documents(chunks)
    
    return {
        "status": "success",
        "session_id": session_id, 
        "filename": file.filename,
        "chunks": len(chunks)
    }

system_prompt = (
    "You are a helpful legal assistant for the Higher Education Department of Odisha. "
    "You are helping a user analyze a specific document they just uploaded. "
    "Use ONLY the following pieces of retrieved context from THEIR document to answer the question. "
    "If the answer is not in this document, say 'This document does not contain that information.' "
    "Do NOT use outside knowledge.\n\n"
    "Context from Document:\n{context}"
)

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}"),
])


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
        "snippet": snippet
    }
