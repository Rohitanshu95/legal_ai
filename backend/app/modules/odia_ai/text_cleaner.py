import os
import re
import unicodedata
from typing import Dict, Any, Optional
from app.core.config import get_settings

settings = get_settings()


def apply_deterministic_odia_corrections(text: str) -> str:
    """
    Applies deterministic Unicode normalization and regex cleaning to fix common Odia OCR mistakes.
    """
    if not text:
        return ""
        
    # 1. NFC Unicode Normalization (composes canonical Odia characters and diacritics)
    normalized = unicodedata.normalize("NFC", text)
    
    # 2. Fix detached halant spaces (e.g., "କ୍  ଷ" -> "କ୍ଷ")
    normalized = re.sub(r'(\u0B4D)\s+', r'\1', normalized)
    
    # 3. Clean duplicate consecutive matras
    normalized = re.sub(r'([\u0B3E-\u0B4C])\1+', r'\1', normalized)
    
    # 4. Standardize Odia purna virama punctuation
    normalized = re.sub(r'\s*।\s*', ' । ', normalized)
    normalized = re.sub(r'\s+।', ' ।', normalized)
    
    # 5. Clean stray non-printable control characters while preserving linebreaks
    normalized = "".join(ch for ch in normalized if unicodedata.category(ch)[0] != "C" or ch in "\n\r\t")
    
    return normalized.strip()


class OdiaTextCleaner:
    """
    Post-processing engine leveraging Unicode NFC normalization and Gemini 3.5 Flash
    to clean raw Odia OCR output. Restores missing diacritics (matras), conjuncts (juktakshara),
    and fixes OCR noise while strictly preserving factual details, land plot numbers, party names, and dates.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        self.model_name = "gemini-3.5-flash"
        
    def clean_text(self, raw_ocr_text: str, document_context: Optional[str] = None) -> Dict[str, Any]:
        if not raw_ocr_text or not raw_ocr_text.strip():
            return {
                "status": "EMPTY",
                "cleaned_text": "",
                "corrections_made": False
            }
            
        pre_cleaned = apply_deterministic_odia_corrections(raw_ocr_text)
            
        if not self.api_key or self.api_key.startswith("your_") or len(self.api_key) < 10:
            return {
                "status": "DETERMINISTIC_ONLY",
                "cleaned_text": pre_cleaned,
                "model_used": "none (deterministic nfc cleaner)",
                "corrections_made": True
            }
            
        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            
            prompt = (
                "You are an expert Odia linguist and legal document post-processor.\n"
                "Refine the following raw OCR-extracted Odia text to ensure zero character errors.\n\n"
                "Rules:\n"
                "1. Restore missing or broken Odia vowel diacritics (matras: ା, ି, ୀ, ୁ, ୂ, ୃ, େ, ୈ, ୋ, ୌ) and conjunct consonants (juktakshara: ଙ୍କ, ଞ୍ଚ, ଷ୍ଟ, ନ୍ଦ, ନ୍ଧ, ଳ, etc.).\n"
                "2. Correct mistransliterated Unicode characters into valid Odia text.\n"
                "3. Strictly preserve all factual details: party names, land plot/khata numbers, dates, monetary amounts, case numbers, and reference sections.\n"
                "4. Do NOT summarize, shorten, translate, or omit content. Output ONLY the cleaned Odia text.\n\n"
                f"RAW OCR TEXT:\n{pre_cleaned}"
            )
            
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            cleaned_result = response.text.strip() if response and response.text else pre_cleaned
            final_text = apply_deterministic_odia_corrections(cleaned_result)
            
            return {
                "status": "SUCCESS",
                "cleaned_text": final_text,
                "model_used": self.model_name,
                "corrections_made": True
            }
        except Exception as e:
            # On API failure, return deterministically cleaned text
            return {
                "status": "FALLBACK",
                "cleaned_text": pre_cleaned,
                "model_used": "deterministic_nfc_fallback",
                "error": str(e),
                "corrections_made": True
            }
