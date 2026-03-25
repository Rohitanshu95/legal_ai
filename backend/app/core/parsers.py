import os
import fitz  # PyMuPDF
import docx
from langchain_core.documents import Document

def parse_pdf(file_path: str) -> str:
    """Extracts text from a PDF file."""
    text = ""
    try:
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text() + "\n"
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
    return text

def parse_docx(file_path: str) -> str:
    """Extracts text from a DOCX file."""
    text = ""
    try:
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
    return text

def extract_text(file_path: str) -> str:
    """Extracts text from a given file path based on its extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return parse_docx(file_path)
    elif ext == ".txt":
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"Error reading TXT {file_path}: {e}")
            return ""
    else:
        raise ValueError(f"Unsupported file format: {ext}")

def parse_pdf_docs(file_path: str) -> list[Document]:
    """Extracts text from a PDF file page by page into Documents."""
    docs = []
    try:
        with fitz.open(file_path) as doc:
            for i, page in enumerate(doc):
                text = page.get_text()
                if text.strip():
                    docs.append(Document(page_content=text, metadata={"source": file_path, "page": i + 1}))
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
    return docs

def parse_docx_docs(file_path: str) -> list[Document]:
    """Extracts text from a DOCX file into a single Document."""
    docs = []
    try:
        doc = docx.Document(file_path)
        text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
        if text.strip():
            docs.append(Document(page_content=text, metadata={"source": file_path}))
    except Exception as e:
        print(f"Error reading DOCX {file_path}: {e}")
    return docs

def extract_documents(file_path: str) -> list[Document]:
    """Extracts text from a given file path as LangChain Documents."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return parse_pdf_docs(file_path)
    elif ext in [".docx", ".doc"]:
        return parse_docx_docs(file_path)
    elif ext == ".txt":
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
                if text.strip():
                    return [Document(page_content=text, metadata={"source": file_path})]
        except Exception as e:
            print(f"Error reading TXT {file_path}: {e}")
            return []
    else:
        raise ValueError(f"Unsupported file format: {ext}")

