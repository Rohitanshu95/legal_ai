import os
import shutil

def delete_if_exists(path):
    if os.path.exists(path):
        if os.path.isdir(path):
            try:
                shutil.rmtree(path)
                print(f"Deleted directory {path}")
            except Exception as e:
                print(f"Failed to delete {path}: {e}")
        else:
            os.remove(path)
            print(f"Deleted file {path}")

dirs_to_delete = [
    "app/api",
    "app/rag",
    "app/utils",
    "app/parsers",
    "data"
]

for d in dirs_to_delete:
    delete_if_exists(d)
