import os
import shutil
import sys

def safe_move(src, dst):
    if os.path.exists(src):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        print(f"Moved {src} to {dst}")
    else:
        print(f"Skipped {src} -> {dst}")

def main():
    dirs = [
        "app/modules/knowledge_base/data",
        "app/modules/counter_affidavit/templates",
        "app/modules/writ_appeal/templates",
        "app/modules/document_assist/uploads",
        "app/core"
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)

    # Core
    safe_move("app/config.py", "app/core/config.py")
    safe_move("app/rag/llm_client.py", "app/core/llm_client.py")
    safe_move("app/utils/parsers.py", "app/core/parsers.py")

    # knowledge_base
    safe_move("app/api/kb.py", "app/modules/knowledge_base/router.py")
    safe_move("app/rag/embedder.py", "app/modules/knowledge_base/embedder.py")
    safe_move("app/rag/retriever.py", "app/modules/knowledge_base/retriever.py")
    safe_move("app/api/admin.py", "app/modules/knowledge_base/admin_router.py") # admin seems kb related? Will check.

    # counter_affidavit
    safe_move("app/api/generation.py", "app/modules/counter_affidavit/router.py")

    # writ_appeal
    safe_move("app/api/writ.py", "app/modules/writ_appeal/router.py")

    # document_assist
    safe_move("app/api/docassist.py", "app/modules/document_assist/router.py")
    safe_move("app/api/audit.py", "app/modules/document_assist/audit_router.py")
    
    # move data directories
    safe_move("data/kb", "app/modules/knowledge_base/data")
    safe_move("data/counter_affidavit_templates", "app/modules/counter_affidavit/templates")
    safe_move("data/writ_appeal_templates", "app/modules/writ_appeal/templates")

if __name__ == "__main__":
    main()
