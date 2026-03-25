from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.core.retriever import get_vectorstore
from app.core.llm_client import get_llm

router = APIRouter()

class AskRequest(BaseModel):
    question: str

system_prompt = (
    "You are a helpful legal assistant for the Higher Education Department of Odisha. "
    "Use the following pieces of retrieved context to answer the question. "
    "If you don't know the answer or the context doesn't contain the answer, "
    "just say 'I cannot find the answer in the provided knowledge base.' Do NOT make up facts. "
    "Always cite your sources if possible based on the metadata in the context.\n\n"
    "Context:\n{context}"
)

prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}"),
])


@router.post("/ask")
def ask_kb(req: AskRequest):
    import os
    
    # Initialize RAG components
    llm = get_llm(temperature=0.0)  # Keep factual
    vectorstore = get_vectorstore("knowledge_base")
    retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

    # Retrieve documents
    retrieved_docs = retriever.invoke(req.question)
    
    # Format context from retrieved documents
    context = "\n\n".join([doc.page_content for doc in retrieved_docs])
    
    # Create a prompt with the retrieved context
    rag_prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{input}"),
    ])
    
    # Build chain using LCEL (pipe operator)
    chain = rag_prompt | llm | StrOutputParser()
    
    # Execute chain with context and question
    answer = chain.invoke({
        "input": req.question,
        "context": context
    })
    
    # Format sources for frontend
    sources = []
    for doc in retrieved_docs:
        meta = doc.metadata
        source_name = meta.get("source", "Unknown Document")
        # Extract just the filename for cleaner UI
        filename = os.path.basename(source_name)
        page = meta.get("page", "")
        
        source_str = f"{filename}"
        if page:
            source_str += f" (Page {page})"
            
        if source_str not in sources:
            sources.append(source_str)

    return {
        "answer": answer,
        "sources": sources
    }
