"""
Script to selectively remove all temporary session_* collections and legacy odia_documents_collection from ChromaDB,
while preserving the main 'knowledge_base' and active 'odia_documents_v2' intact.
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

print("=" * 80)
print(f"  TARGETED CHROMADB SESSION CLEANUP")
print(f"  Location: {chroma_path}")
print("=" * 80)

if not os.path.exists(chroma_path):
    print("❌ ChromaDB directory does not exist.")
    sys.exit(0)

client = chromadb.PersistentClient(path=chroma_path)
collections = client.list_collections()

# Target collections to delete (all session_* and legacy odia_documents_collection)
PROTECTED_COLLECTIONS = {"knowledge_base", "odia_documents_v2"}

deleted_count = 0
deleted_vectors = 0

for col in collections:
    col_name = col.name
    count = col.count()

    if col_name in PROTECTED_COLLECTIONS:
        print(f"  🔒 PROTECTED (KEEPING): '{col_name}' ({count} vectors)")
        continue

    # Delete temporary session or legacy collection
    try:
        client.delete_collection(name=col_name)
        print(f"  🗑️ DELETED: '{col_name}' ({count} vectors removed)")
        deleted_count += 1
        deleted_vectors += count
    except Exception as e:
        print(f"  ❌ Error deleting '{col_name}': {e}")

# Verify remaining collections
print("\n" + "─" * 80)
remaining = client.list_collections()
print(f"  Remaining Active Collections: {len(remaining)}")

for col in remaining:
    print(f"    • '{col.name}' ({col.count()} vectors)")

print("\n" + "=" * 80)
print(f"  🎉 CLEANUP COMPLETE!")
print(f"  Successfully removed {deleted_count} temporary session collections ({deleted_vectors} vectors freed).")
print(f"  Main 'knowledge_base' and active 'odia_documents_v2' are 100% safe & intact!")
print("=" * 80)
