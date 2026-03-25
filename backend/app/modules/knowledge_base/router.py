from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate

from app.modules.knowledge_base.retriever import get_vectorstore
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
    # Initialize RAG components
    llm = get_llm(temperature=0.0)  # Keep factual
    vectorstore = get_vectorstore("knowledge_base")
    retriever = vectorstore.as_retriever(search_kwargs={"k": 15})

    # Build chain
    question_answer_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(retriever, question_answer_chain)

    # Execute
    response = rag_chain.invoke({"input": req.question})
    
    # Format sources for frontend
    sources = []
    for doc in response.get("context", []):
        meta = doc.metadata
        source_name = meta.get("source", "Unknown Document")
        # Extract just the filename for cleaner UI
        import os
        filename = os.path.basename(source_name)
        page = meta.get("page", "")
        
        source_str = f"{filename}"
        if page:
            source_str += f" (Page {page})"
            
        if source_str not in sources:
            sources.append(source_str)

    return {
        "answer": response["answer"],
        "sources": sources
    }
