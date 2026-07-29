# **SYSTEM ARCHITECTURE PLAN** 

Large-Scale Handwritten Odia Document OCR & RAG Pipeline 

Architect: **ROHITANSHU DHAR** 

## **1. Executive Summary** 

This document outlines the architecture and implementation strategy for parsing 500+ page handwritten and official documents in the Odia language. The system leverages an asynchronous extraction pipeline to digitize complex ligatures and index the cleaned text into a Vector Database for highly accurate Retrieval-Augmented Generation (RAG) and document Q&A. 

## **2. System Architecture** 

Processing large PDFs with complex handwriting requires high-latency computing that cannot be handled synchronously. The architecture utilizes a microservices approach to ensure stability and scale: 

- **Frontend Application:** React-based UI for document upload and conversational Q&A interface. 

- **API Gateway & Orchestration:** FastAPI (Python) serving as the main backend service. 

- 

- **Task Queue:** Celery workers or an automated n8n workflow for background document chunking and API polling. 

- **Data Persistence:** MongoDB for managing document state, user sessions, and metadata. 

- 

- **Semantic Retrieval Layer:** A highly optimized Vector Database (such as Qdrant or ChromaDB) for embedding storage. 

## **3. OCR Model Evaluation & Strategy** 

Handwritten Odia presents a significant challenge due to complex vowel diacritics (matras) and cursive combinations. The system will adopt one of the following engines based on infrastructure readiness: 

|**Model**<br>**Engine**|**Deployment**<br>**Model**|**Primary Advantage**|**Recommendation**|
|---|---|---|---|
|||Visual Language Models<br>(VLMs) decode messy||



|**Qwen2.5-**<br>**VL**|Self-Hosted<br>(vLLM)|handwriting contextually<br>rather than pixel-by-pixel.|**Primary Choice**if<br>dedicated GPU<br>infrastructure is available.|
|---|---|---|---|
|**Google**<br>**Cloud**<br>**Vision**|Managed API<br>(Async)|Highly scalable for massive<br>500+ page batches without<br>managing local hardware.|**Primary Choice**for fast<br>deployment and cloud-<br>native scaling.|
|**Bhashini**|Government<br>API|Excellent for ofcial<br>administrative lexicons and<br>printed boilerplate text.|Secondary fallback<br>specifcally for structured<br>templates.|



## **4. Implementation Workflow** 

### **Phase 1: Ingestion & Chunking** 

The FastAPI backend accepts the massive PDF and immediately splits it into secure 15-page batches. A background worker tracks the processing status of each chunk to prevent timeout errors and ensure absolute data integrity. 

### **Phase 2: Extraction & LLM-Assisted Cleanup** 

Each chunk is processed by the selected OCR engine. Because raw handwritten Odia extraction will contain missing matras or hallucinated characters, the raw output is piped through a rapid LLM (e.g., Gemini 1.5 Flash) with a strict prompt to correct grammatical structure without altering facts. 

### **Phase 3: Vector Embedding & Indexing** 

The cleaned Odia text blocks are converted into dense mathematical vectors using an Indiclanguage optimized embedding model. These embeddings are stored in the Vector Database alongside rich metadata (Page Number, Document Type, Section). 

### **Phase 4: Retrieval & Synthesized Q&A** 

Upon user query, the question is embedded to perform a similarity search. The system retrieves only the top 3-5 most contextually relevant pages and routes them to a reasoning LLM (Gemini 1.5 Pro) to synthesize a precise answer. 

## **5. Technical Stack Summary** 

- **Backend Orchestration:** Python, FastAPI 

- **Client UI:** React 

- 

- **State & Metadata Storage:** MongoDB 

- 

- **Vector Storage:** ChromaDB / Qdrant 

- 

- **Image Processing:** OpenCV (Grayscale, Adaptive Binarization) 

- 

- **PDF Operations:** PyPDF2 / pdfplumber 

- 

Generated on July 28, 2026 | System Architecture & Implementation Plan 

graph TD
    classDef default fill:#f9f9f9,stroke:#333,stroke-width:1px;
    A[Upload 500-Page PDF] --> B[FastAPI Endpoint]
    B --> C[Task Queue]
    C --> D[Chunk into 15-Page Batches]
    
    D --> E[Cloud Vision OCR / Bhashini]
    E --> F[LLM Odia Text Cleanup]
    F --> G[Generate Embeddings]
    G --> H[(Vector Database)]
    
    I[User Asks Question] --> J[Embed Question]
    J --> K{Similarity Search}
    H -.-> K
    K --> L[Retrieve Top Relevant Pages]
    L --> M[LLM Synthesizes Final Answer]