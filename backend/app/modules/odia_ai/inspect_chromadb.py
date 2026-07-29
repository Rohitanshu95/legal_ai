"""
Script to inspect and print all collections and documents in ChromaDB.
"""
import sys
import os

backend_dir = r"c:\Users\rohitanshu.dhar\Desktop\projects\01_legal_ai\backend"
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

sys.stdout.reconfigure(encoding='utf-8')

os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["CHROMA_TELEMETRY"] = "False"

import chromadb
from app.core.config import get_settings

settings = get_settings()
chroma_path = os.path.abspath(settings.chroma_db_path)

print("=" * 70)
print(f"  CHROMADB INSPECTION REPORT")
print(f"  Location: {chroma_path}")
print("=" * 70)

if not os.path.exists(chroma_path):
    print("❌ ChromaDB directory does not exist.")
    sys.exit(0)

client = chromadb.PersistentClient(path=chroma_path)
collections = client.list_collections()

print(f"\n📁 Total Collections Found: {len(collections)}")

for col in collections:
    col_name = col.name
    count = col.count()
    print("\n" + "─" * 60)
    print(f"  Collection Name : '{col_name}'")
    print(f"  Total Vectors   : {count}")
    print(f"  Collection Meta : {col.metadata}")
    
    if count > 0:
        data = col.get(include=["documents", "metadatas", "embeddings"])
        ids = data.get("ids", [])
        docs = data.get("documents", [])
        metas = data.get("metadatas", [])
        embs = data.get("embeddings", [])
        
        if embs is not None and len(embs) > 0 and len(embs[0]) > 0:
            print(f"  Embedding Dim   : {len(embs[0])} dimensions")
            
        print(f"\n  Document Entries:")
        for idx in range(min(count, 10)):  # Show up to 10 entries
            entry_id = ids[idx] if idx < len(ids) else "N/A"
            meta = metas[idx] if idx < len(metas) else {}
            doc_snippet = docs[idx][:120].replace("\n", " ") if idx < len(docs) and docs[idx] else "N/A"
            
            print(f"    [{idx + 1}] ID: {entry_id}")
            print(f"        Filename   : {meta.get('filename', 'N/A')}")
            print(f"        Task ID    : {meta.get('task_id', 'N/A')}")
            print(f"        Page Number: {meta.get('page_number', 'N/A')}")
            print(f"        Text Snippet: \"{doc_snippet}...\"")
            print()
        if count > 10:
            print(f"    ... and {count - 10} more entries.")

print("=" * 70)
