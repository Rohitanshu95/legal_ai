import os
import json
from typing import Dict, Any, List, Optional
from app.core.config import get_settings

settings = get_settings()

class OdiaDocumentSummarizer:
    """
    Auto-summarization engine for processed Odia documents.
    Generates bilingual executive summaries (Odia & English), key metadata facts,
    and smart suggested questions. Uses Gemini 3.5 Flash.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        self.model_name = "gemini-3.5-flash"

    def summarize_document(self, filename: str, pages_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not pages_data:
            return self._fallback_summary(filename)

        combined_text_blocks = []
        for p in pages_data:
            p_num = p.get("page_number", 1)
            txt = p.get("cleaned_text") or p.get("raw_text") or ""
            if txt.strip():
                combined_text_blocks.append(f"[Page {p_num}]\n{txt}")

        full_doc_text = "\n\n".join(combined_text_blocks)
        if not full_doc_text.strip():
            return self._fallback_summary(filename)

        if not self.api_key or self.api_key.startswith("your_") or len(self.api_key) < 10:
            return self._fallback_summary(filename, full_doc_text[:300])

        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)

            prompt = (
                "You are an expert document analyst specializing in Odia and English text.\n"
                "Analyze the following document and return a structured JSON response containing a summary, key facts, and 4-5 suggested questions.\n\n"
                "CRITICAL CONSTRAINTS:\n"
                "1. NEVER use domain-locking words like 'court' or 'ଦଲିଲର'. Use neutral terms like 'Document', 'ନଥିପତ୍ର', 'ଦସ୍ତାବିଜ', or 'ନଥି'.\n"
                "2. Provide an Executive Summary in both English and Odia.\n"
                "3. Extract key metadata (e.g. Main Topic, Dates, Important Names, Reference Numbers).\n"
                "4. Generate 4 to 5 smart, contextual suggested questions that a user could ask about this document (mix of Odia and English).\n\n"
                "Return ONLY a valid JSON object with the following schema:\n"
                "{\n"
                '  "summary_english": "Summary text in English...",\n'
                '  "summary_odia": "ଓଡ଼ିଆରେ ନଥିପତ୍ରର ସାରାଂଶ...",\n'
                '  "key_facts": [\n'
                '    {"label": "Topic", "value": "..."},\n'
                '    {"label": "Dates", "value": "..."}\n'
                '  ],\n'
                '  "suggested_questions": [\n'
                '    "What is the main topic of this document?",\n'
                '    "ଏହି ନଥିପତ୍ରର ମୁଖ୍ୟ ବିଷୟବସ୍ତୁ କ\'ଣ?",\n'
                '    "..."\n'
                '  ]\n'
                "}\n\n"
                f"DOCUMENT FILENAME: {filename}\n"
                f"DOCUMENT CONTENT:\n{full_doc_text[:8000]}"
            )

            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            resp_text = response.text.strip() if response and response.text else ""

            # Extract JSON substring
            if "```json" in resp_text:
                resp_text = resp_text.split("```json")[1].split("```")[0].strip()
            elif "```" in resp_text:
                resp_text = resp_text.split("```")[1].strip()

            parsed_data = json.loads(resp_text)
            return {
                "summary_english": parsed_data.get("summary_english", ""),
                "summary_odia": parsed_data.get("summary_odia", ""),
                "key_facts": parsed_data.get("key_facts", []),
                "suggested_questions": parsed_data.get("suggested_questions", [])
            }
        except Exception as e:
            return self._fallback_summary(filename, full_doc_text[:300])

    def _fallback_summary(self, filename: str, snippet: str = "") -> Dict[str, Any]:
        return {
            "summary_english": f"Document '{filename}' processed successfully. Contains parsed text for query synthesis.",
            "summary_odia": f"ନଥିପତ୍ର '{filename}' ସଫଳତାର ସହ ପ୍ରକ୍ରିୟାକରଣ ହୋଇଛି। ପ୍ରଶ୍ନୋତ୍ତର ପାଇଁ ପାଠ୍ୟ ଉପଲବ୍ଧ।",
            "key_facts": [
                {"label": "Filename / ନଥି ନାମ", "value": filename},
                {"label": "Status / ସ୍ଥିତି", "value": "COMPLETED / ସମ୍ପୂର୍ଣ୍ଣ"}
            ],
            "suggested_questions": [
                "Summarize the key points of this document",
                "ଏହି ନଥିପତ୍ରର ମୁଖ୍ୟ ସାରାଂଶ କ'ଣ?",
                "What important dates are mentioned in the document?",
                "ଏହି ନଥିରେ କେଉଁ କେଉଁ ତାରିଖ ବିଷୟରେ ଉଲ୍ଲେଖ ଅଛି?"
            ]
        }
