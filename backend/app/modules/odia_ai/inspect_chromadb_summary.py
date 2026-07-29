"""
Summary of all ChromaDB collections and vector counts.
"""
import sys, os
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

client = chromadb.PersistentClient(path=chroma_path)
collections = client.list_collections()

print("=" * 80)
print(f"{'COLLECTION NAME':<35} | {'VECTORS':<10} | {'DIMENSION':<10} | METADATA")
print("=" * 80)

total_vectors = 0
for col in collections:
    count = col.count()
    total_vectors += count
    dim = "N/A"
    if count > 0:
        data = col.get(include=["embeddings"], limit=1)
        embs = data.get("embeddings")
        if embs is not None and len(embs) > 0:
            dim = str(len(embs[0]))
    print(f"{col.name:<35} | {count:<10} | {dim:<10} | {col.metadata}")

print("=" * 80)
print(f"TOTAL COLLECTIONS: {len(collections)} | TOTAL VECTORS ACROSS ALL COLLECTIONS: {total_vectors}")
print("=" * 80)
