import os
import argparse
from pathlib import Path
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Hack: allow running as a script from project root
import sys
sys.path.append(os.path.dirname(__file__))

from app.core.config import get_settings
from app.core.parsers import extract_text, extract_documents
from app.modules.knowledge_base.embedder import get_embeddings
from app.modules.knowledge_base.retriever import client

settings = get_settings()

def get_base_vectorstore():
    """Returns the persistent Chroma collection instance without wrapping it via app.rag to avoid side-effects"""
    return Chroma(
        client=client,
        collection_name="knowledge_base",
        embedding_function=get_embeddings()
    )


def ingest_directory(directory: str):
    """
    Reads all PDF and DOCX files from the given directory.
    Parses them, chunks the text, and embeds into ChromaDB persistent 'kb' collection.
    """
    if not os.path.exists(directory):
        print(f"Directory {directory} does not exist.")
        return

    print(f"🔄 Scanning {directory} for documents...")
    all_chunks = []
    
    # Recursive folder scan
    for root, _, files in os.walk(directory):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext in [".pdf", ".docx", ".doc"]:
                file_path = os.path.join(root, file)
                print(f"   📄 Parsing {file}...")
                
                try:
                    docs = extract_documents(file_path)
                    if docs:
                        all_chunks.extend(docs)
                except Exception as e:
                    print(f"   ❌ Error parsing {file}: {e}")

    if not all_chunks:
        print("ℹ️ No readable documents found. Exiting.")
        return

    # Chunk the documents to fit context windows efficiently
    print(f"✂️  Splitting {len(all_chunks)} raw pages/sections into semantic chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True,
    )
    final_docs = text_splitter.split_documents(all_chunks)

    print(f"🧠 Embedding and storing {len(final_docs)} chunks into ChromaDB (Collection: knowledge_base)...")
    try:
        from app.modules.knowledge_base.retriever import delete_collection
        delete_collection("knowledge_base")
        print("🗑️ Existing Knowledge Base collection deleted to prevent duplicates.")
    except Exception as e:
        print(f"ℹ️ Collection clear note: {e}")

    vectorstore = get_base_vectorstore()
    
    # Add in batches to avoid overwhelming the embedder API
    batch_size = 100
    for i in range(0, len(final_docs), batch_size):
        batch = final_docs[i:i + batch_size]
        vectorstore.add_documents(batch)
        print(f"   Added batch {i // batch_size + 1} ({len(batch)} chunks)")
        
    print(f"✅ Successfully ingested {len(final_docs)} total chunks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest documents into the local ChromaDB Knowledge Base.")
    parser.add_argument(
        "--dir", 
        type=str, 
        default=settings.kb_data_dir,
        help="Directory containing PDF/DOCX files. Defaults to data/kb"
    )
    args = parser.parse_args()
    
    ingest_directory(args.dir)
