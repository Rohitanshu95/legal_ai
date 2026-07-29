import os
import io
import math
import csv
from typing import List, Dict, Any, Tuple
import fitz  # PyMuPDF
from PIL import Image, ImageEnhance, ImageFilter

# Optional imports for Word and Excel
try:
    import docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    import openpyxl
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    import cv2
    import numpy as np
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False


SUPPORTED_EXTENSIONS = {
    "pdf": [".pdf"],
    "image": [".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"],
    "word": [".docx", ".doc"],
    "excel": [".xlsx", ".xls", ".csv"],
    "text": [".txt", ".md", ".rtf"]
}


def get_file_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    for category, extensions in SUPPORTED_EXTENSIONS.items():
        if ext in extensions:
            return category
    return "unknown"


def extract_pdf_pages_to_images(pdf_path: str, output_dir: str, dpi: int = 300) -> List[Dict[str, Any]]:
    """
    Extracts each page of a PDF document as high-resolution PNG image files (default 300 DPI for fine Odia matras).
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    page_info_list = []
    
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    
    for i, page in enumerate(doc):
        page_num = i + 1
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        image_filename = f"page_{page_num:04d}.png"
        image_path = os.path.join(output_dir, image_filename)
        pix.save(image_path)
        
        page_info_list.append({
            "page_number": page_num,
            "image_path": image_path,
            "width": pix.width,
            "height": pix.height
        })
        
    doc.close()
    return page_info_list


def preprocess_image_for_ocr(image_path: str, save_preprocessed: bool = True) -> str:
    """
    Applies edge-preserving contrast enhancement (CLAHE + Bilateral Filtering + Sharpening)
    and optional deskewing to clean Odia document images for error-free OCR character parsing.
    """
    dir_name, file_name = os.path.split(image_path)
    prep_dir = os.path.join(dir_name, "preprocessed")
    os.makedirs(prep_dir, exist_ok=True)
    output_path = os.path.join(prep_dir, f"prep_{file_name}")
    
    if HAS_OPENCV:
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image with OpenCV at {image_path}")
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 1. CLAHE Contrast Enhancement
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        
        # 2. Bilateral Filter: Reduces background paper noise while strictly preserving sharp text edges
        filtered = cv2.bilateralFilter(enhanced, d=9, sigmaColor=75, sigmaSpace=75)
        
        # 3. Unsharp Masking: Sharpens delicate Odia diacritic marks (matras)
        blurred = cv2.GaussianBlur(filtered, (0, 0), 3)
        sharpened = cv2.addWeighted(filtered, 1.5, blurred, -0.5, 0)
        
        # 4. Deskewing (if image has slight rotation tilt - computed on downsampled thumbnail for speed)
        try:
            h, w = sharpened.shape[:2]
            scale = 800.0 / max(h, w) if max(h, w) > 800 else 1.0
            if scale < 1.0:
                small = cv2.resize(sharpened, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
            else:
                small = sharpened
            
            thresh = cv2.threshold(small, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            coords = np.column_stack(np.where(thresh > 0))
            if len(coords) > 100:
                angle = cv2.minAreaRect(coords)[-1]
                if angle < -45:
                    angle = -(90 + angle)
                elif angle > 45:
                    angle = 90 - angle
                if abs(angle) > 0.5 and abs(angle) < 15.0:
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, angle, 1.0)
                    sharpened = cv2.warpAffine(sharpened, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        except Exception:
            pass  # Skip deskewing gracefully if contour estimation fails
            
        if save_preprocessed:
            cv2.imwrite(output_path, sharpened)
        return output_path
    else:
        with Image.open(image_path) as img:
            gray = img.convert("L")
            enhancer = ImageEnhance.Contrast(gray)
            enhanced = enhancer.enhance(2.0)
            sharpened = enhanced.filter(ImageFilter.SHARPEN)
            if save_preprocessed:
                sharpened.save(output_path)
            return output_path


def split_pdf_into_batches(pdf_path: str, output_dir: str, batch_size: int = 15) -> List[Dict[str, Any]]:
    """
    Splits a multi-page PDF (up to 500+ pages) into separate 15-page batch PDF files.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
    batches_dir = os.path.join(output_dir, "batches")
    os.makedirs(batches_dir, exist_ok=True)
    
    src_doc = fitz.open(pdf_path)
    total_pages = len(src_doc)
    total_batches = math.ceil(total_pages / batch_size)
    batch_metadata_list = []
    
    for b in range(total_batches):
        start_page = b * batch_size
        end_page = min((b + 1) * batch_size, total_pages)
        
        batch_doc = fitz.open()
        batch_doc.insert_pdf(src_doc, from_page=start_page, to_page=end_page - 1)
        
        batch_filename = f"batch_{b+1:03d}_p{start_page+1}_to_p{end_page}.pdf"
        batch_path = os.path.join(batches_dir, batch_filename)
        batch_doc.save(batch_path)
        batch_doc.close()
        
        batch_metadata_list.append({
            "batch_index": b + 1,
            "start_page": start_page + 1,
            "end_page": end_page,
            "page_count": end_page - start_page,
            "batch_path": batch_path
        })
        
    src_doc.close()
    return batch_metadata_list


def parse_text_file(file_path: str, chunk_size: int = 2000) -> List[Dict[str, Any]]:
    """
    Parses plain text (.txt, .md, .rtf) files into page chunks.
    """
    encoding = "utf-8"
    content = ""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1", errors="ignore") as f:
            content = f.read()

    pages = []
    total_len = len(content)
    total_chunks = math.ceil(total_len / chunk_size) if total_len > 0 else 1

    for i in range(total_chunks):
        start = i * chunk_size
        end = min((i + 1) * chunk_size, total_len)
        chunk_text = content[start:end].strip()
        if chunk_text:
            pages.append({
                "page_number": i + 1,
                "raw_text": chunk_text,
                "cleaned_text": chunk_text,
                "is_digital": True
            })
    return pages


def parse_word_document(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses Word (.docx) files into structured page/section text chunks.
    """
    if not HAS_DOCX:
        raise ImportError("python-docx is required for Word document parsing.")

    doc = docx.Document(file_path)
    paragraphs_text = []

    for p in doc.paragraphs:
        if p.text.strip():
            paragraphs_text.append(p.text.strip())

    for table in doc.tables:
        table_rows = []
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                table_rows.append(" | ".join(row_cells))
        if table_rows:
            paragraphs_text.append("\n".join(table_rows))

    full_text = "\n\n".join(paragraphs_text)
    return parse_text_file_content(full_text)


def parse_excel_spreadsheet(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses Excel (.xlsx, .csv) spreadsheet files into structured tabular text chunks.
    """
    ext = os.path.splitext(file_path)[1].lower()
    text_lines = []

    if ext == ".csv":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            headers = next(reader, None)
            if headers:
                text_lines.append(f"Headers: {' | '.join(headers)}")
            for idx, row in enumerate(reader):
                if any(row):
                    text_lines.append(f"Row {idx+1}: {' | '.join(row)}")
    elif ext in [".xlsx", ".xls"] and HAS_OPENPYXL:
        wb = openpyxl.load_workbook(file_path, data_only=True)
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            text_lines.append(f"=== Sheet: {sheet_name} ===")
            for row in sheet.iter_rows(values_only=True):
                row_str = [str(cell) for cell in row if cell is not None]
                if row_str:
                    text_lines.append(" | ".join(row_str))
    else:
        # Fallback reading as text if openpyxl not installed
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
            text_lines = [l.strip() for l in lines if l.strip()]

    full_text = "\n".join(text_lines)
    return parse_text_file_content(full_text)


def parse_text_file_content(content: str, chunk_size: int = 2000) -> List[Dict[str, Any]]:
    pages = []
    total_len = len(content)
    total_chunks = math.ceil(total_len / chunk_size) if total_len > 0 else 1

    for i in range(total_chunks):
        start = i * chunk_size
        end = min((i + 1) * chunk_size, total_len)
        chunk_text = content[start:end].strip()
        if chunk_text:
            pages.append({
                "page_number": i + 1,
                "raw_text": chunk_text,
                "cleaned_text": chunk_text,
                "is_digital": True
            })
    return pages
