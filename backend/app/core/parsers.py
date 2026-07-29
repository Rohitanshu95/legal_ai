import os
import fitz  # PyMuPDF
import docx
from langchain_core.documents import Document
from app.core.ocr_engine import extract_text_from_image, ocr_pdf_pages

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}


def parse_pdf(file_path: str) -> tuple[str, bool, str]:
    """
    Extracts text from a PDF file.
    If text extraction returns minimal content (scanned PDF), triggers OCR fallback.
    Returns (text, ocr_used, ocr_method).
    """
    text = ""
    try:
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text() + "\n"
    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")

    # Check if PDF contains selectable text
    if len(text.strip()) >= 30:
        return text, False, "direct_extraction"

    # Scanned PDF fallback -> OCR
    print(f"[Parser] Minimal text extracted from {file_path}. Triggering OCR pipeline...")
    ocr_text, method = ocr_pdf_pages(file_path)
    return ocr_text, True, method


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


def parse_image(file_path: str) -> tuple[str, bool, str]:
    """Extracts text from an image file using OCR (Tesseract -> LLM Vision fallback)."""
    ocr_text, method = extract_text_from_image(file_path)
    return ocr_text, True, method


def extract_text_with_metadata(file_path: str) -> tuple[str, dict]:
    """
    Extracts text from a file and returns (text, metadata_dict).
    Metadata contains: ocr_used (bool), ocr_method (str).
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        text, ocr_used, ocr_method = parse_pdf(file_path)
        return text, {"ocr_used": ocr_used, "ocr_method": ocr_method}
    elif ext in [".docx", ".doc"]:
        text = parse_docx(file_path)
        return text, {"ocr_used": False, "ocr_method": "direct_extraction"}
    elif ext in IMAGE_EXTENSIONS:
        text, ocr_used, ocr_method = parse_image(file_path)
        return text, {"ocr_used": ocr_used, "ocr_method": ocr_method}
    elif ext == ".txt":
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read(), {"ocr_used": False, "ocr_method": "direct_extraction"}
        except Exception as e:
            print(f"Error reading TXT {file_path}: {e}")
            return "", {"ocr_used": False, "ocr_method": "failed"}
    else:
        raise ValueError(f"Unsupported file format: {ext}")


def extract_text(file_path: str) -> str:
    """Extracts text from a given file path based on its extension."""
    text, _ = extract_text_with_metadata(file_path)
    return text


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
