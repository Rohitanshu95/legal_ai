"""
ocr_engine.py — Tesseract-First OCR with LLM Vision Escalation

Pipeline:
  1. Tesseract OCR (Local, Free) run with 'ori+eng' language model.
  2. Confidence & Quality Evaluator inspects word confidence scores and text structure.
  3. If confidence is high (printed text), returns Tesseract text.
  4. If confidence is low or text is handwritten/garbled, ESCALATES to LLM Vision (Gemini / GPT-4o).
"""

import io
import base64
import os
import fitz  # PyMuPDF
from PIL import Image

from app.core.llm_client import get_llm
from langchain_core.messages import HumanMessage

# Try importing pytesseract gracefully
try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False


def _evaluate_tesseract_quality(img: Image.Image) -> tuple[str, float, bool]:
    """
    Runs Tesseract OCR and evaluates average confidence.
    Returns (extracted_text, avg_confidence, is_acceptable).
    """
    if not PYTESSERACT_AVAILABLE:
        return "", 0.0, False

    try:
        # Get OCR text
        text = pytesseract.image_to_string(img, lang="ori+eng")
        text_clean = text.strip()

        if not text_clean:
            return "", 0.0, False

        # Get detailed word metrics for confidence calculation
        data = pytesseract.image_to_data(img, lang="ori+eng", output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c, w in zip(data.get("conf", []), data.get("text", [])) if int(c) > 0 and w.strip()]

        avg_conf = sum(confidences) / len(confidences) if confidences else 0.0

        # Criteria for acceptable local OCR:
        # Average confidence >= 55% AND at least 5 meaningful words
        word_count = len(text_clean.split())
        is_acceptable = (avg_conf >= 55.0) and (word_count >= 5)

        return text_clean, avg_conf, is_acceptable
    except Exception as e:
        print(f"[OCR] Tesseract evaluation failed: {e}")
        return "", 0.0, False


def ocr_image_with_llm_vision(img: Image.Image) -> str:
    """
    Transcribes image text (especially handwritten Odia) using multimodal LLM Vision.
    """
    # Convert PIL Image to Base64 JPEG
    buffered = io.BytesIO()
    img_rgb = img.convert("RGB")
    img_rgb.save(buffered, format="JPEG", quality=90)
    img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

    llm = get_llm(temperature=0.0)

    prompt_text = (
        "You are an expert bilingual Document Assistant and specialized Odia (ଓଡ଼ିଆ) OCR specialist for the Government of Odisha.\n"
        "Your task is to transcribe all text from this document image with 100% accuracy into clean Unicode Odia text.\n\n"
        "RULES FOR ODIA CHARACTER INTEGRITY:\n"
        "1. Faithfully transcribe all Odia characters, vowels (ଅ-ଐ), consonants (କ-ଳ, ଡ଼, ଢ଼, ୟ, ୱ), and diacritics/matras (ା, ି, ୀ, ୁ, ୂ, ୃ, େ, ୈ, ୋ, ୌ, ୍, ଁ, ଂ, ଃ).\n"
        "2. Preserve complex Odia conjunct consonants (juktakshara: ଙ୍କ, ଞ୍ଚ, ଷ୍ଟ, ନ୍ଦ, ନ୍ଧ, ଳ, etc.).\n"
        "3. Accurately transcribe land plot numbers, Khata numbers, legal sections, party names, and dates.\n"
        "4. Preserve line breaks and paragraph structure.\n"
        "5. Output ONLY the transcribed Unicode text without preamble or commentary."
    )

    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt_text},
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"},
            },
        ]
    )

    try:
        response = llm.invoke([message])
        content = response.content if hasattr(response, "content") else str(response)
        return content.strip()
    except Exception as e:
        print(f"[OCR] LLM Vision transcription error: {e}")
        return ""


def extract_text_from_image(img_input: str | Image.Image) -> tuple[str, str]:
    """
    Main image OCR entry point.
    Returns tuple: (extracted_unicode_text, ocr_method_used)
    """
    if isinstance(img_input, str):
        try:
            img = Image.open(img_input)
        except Exception as e:
            print(f"[OCR] Failed to load image {img_input}: {e}")
            return "", "failed"
    else:
        img = img_input

    # Step 1: Attempt Tesseract local OCR
    tess_text, avg_conf, is_acceptable = _evaluate_tesseract_quality(img)

    if is_acceptable:
        print(f"[OCR] Tesseract local OCR succeeded (Avg Conf: {avg_conf:.1f}%)")
        return tess_text, "tesseract_local"

    # Step 2: Escalate to LLM Vision for low-confidence or handwritten documents
    print(f"[OCR] Local OCR confidence low ({avg_conf:.1f}%). Escalating to LLM Vision API...")
    llm_text = ocr_image_with_llm_vision(img)

    if llm_text:
        return llm_text, "llm_vision_escalation"

    # Fallback to whatever Tesseract extracted if LLM vision fails
    return tess_text if tess_text else "", "tesseract_fallback"


def ocr_pdf_pages(pdf_path: str) -> tuple[str, str]:
    """
    Renders pages of a scanned PDF into images (300 DPI) and performs OCR page by page.
    Returns (combined_text, dominant_ocr_method).
    """
    combined_text = []
    methods_used = []

    try:
        with fitz.open(pdf_path) as doc:
            for page_num in range(len(doc)):
                page = doc[page_num]
                pix = page.get_pixmap(dpi=300)
                img = Image.open(io.BytesIO(pix.tobytes("png")))

                page_text, method = extract_text_from_image(img)
                if page_text.strip():
                    combined_text.append(f"--- Page {page_num + 1} ---\n{page_text}")
                    methods_used.append(method)

        full_text = "\n\n".join(combined_text)
        dominant_method = "llm_vision_escalation" if "llm_vision_escalation" in methods_used else ("tesseract_local" if methods_used else "none")

        return full_text, dominant_method
    except Exception as e:
        print(f"[OCR] PDF rasterization failed for {pdf_path}: {e}")
        return "", "failed"
