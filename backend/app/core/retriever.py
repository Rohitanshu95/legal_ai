"""
ChromaDB retriever component. Defines collections for KB and dynamic sessions.
"""
from langchain_chroma import Chroma
from app.core.config import get_settings
from app.core.embedder import get_embeddings
import chromadb
from chromadb.config import Settings as ChromaSettings

settings = get_settings()

client = chromadb.PersistentClient(
    path=settings.chroma_db_path,
    settings=chromadb.config.Settings(anonymized_telemetry=False)
)

def get_vectorstore(collection_name: str = "knowledge_base"):
    """
    Returns a LangChain Chroma vector store instance connected to the specified collection.
    By default, uses the persistent 'knowledge_base' collection.
    For Document Assist, pass a unique session ID as collection_name.
    """
    return Chroma(
        client=client,
        collection_name=collection_name,
        embedding_function=get_embeddings()
    )


def delete_collection(collection_name: str):
    """
    Deletes the ephemeral session collection from ChromaDB when no longer needed.
    """
    try:
        client.delete_collection(collection_name)
    except ValueError:
        pass  # Collection didn't exist
