import os
from typing import Dict, Any, List, Optional
from app.core.config import get_settings
from app.modules.odia_ai.vector_indexer import OdiaVectorIndexer

settings = get_settings()

SUMMARY_KEYWORDS = [
    "summarize", "summary", "overview", "main points", "key points", "what is this document about",
    "ସାରାଂଶ", "ବିବରଣୀ", "ମୁଖ୍ୟ ତଥ୍ୟ", "ବିଷୟବସ୍ତୁ", "ସଂକ୍ଷେପରେ"
]

def is_odia_query(query: str) -> bool:
    """
    Detects if query contains Odia Unicode characters (\u0B00-\u0B7F)
    or transliterated Odia terms ('odia', 'kuha', 'achii', etc.)
    """
    if any('\u0b00' <= char <= '\u0b7f' for char in query):
        return True
    odia_keywords = {"odia", "odiare", "kuha", "achii", "saramsa", "saransa", "visaya", "bhabare", "nathi", "dalila", "kn", "kaana"}
    words = set(query.lower().split())
    return bool(odia_keywords.intersection(words))


class OdiaRAGRetriever:
    """
    RAG Query Engine for synthesized bilingual (Odia/English) Q&A over indexed Odia documents.
    Uses Gemini 3.5 Flash for answer synthesis and gemini-embedding-001 for vector search.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        self.model_name = "gemini-3.5-flash"
        self.indexer = OdiaVectorIndexer(api_key=self.api_key)

    def answer_question(self, query: str, task_id: Optional[str] = None, top_k: int = 5) -> Dict[str, Any]:
        if not query or not query.strip():
            return {
                "answer": "Please provide a valid question.",
                "sources": [],
                "confidence": 0.0,
                "is_fallback": False
            }

        # Check if query is asking for a global document summary
        is_summary_request = any(kw in query.lower() for kw in SUMMARY_KEYWORDS)
        effective_top_k = 10 if is_summary_request else top_k

        # Retrieve relevant page chunks from ChromaDB
        search_results = self.indexer.search_similar_pages(query=query, task_id=task_id, top_k=effective_top_k)

        if not search_results:
            return {
                "answer": "No relevant document context found matching your query. Please upload a document first.",
                "sources": [],
                "confidence": 0.0,
                "is_fallback": False
            }

        context_blocks = []
        sources = []

        for item in search_results:
            meta = item.get("metadata", {})
            page_num = meta.get("page_number", 1)
            filename = meta.get("filename", "Document")
            text = item.get("text", "")

            sources.append({
                "page_number": page_num,
                "filename": filename,
                "score": item.get("score", 0.0),
                "text_snippet": text[:800]
            })

            context_blocks.append(f"[Source: Page {page_num} of {filename}]\n{text}")

        full_context = "\n\n".join(context_blocks)

        if not self.api_key or self.api_key.startswith("your_") or len(self.api_key) < 10:
            first_src = sources[0]
            return {
                "answer": f"[Mock mode - no API key]\nContext from Page {first_src['page_number']}:\n{first_src['text_snippet']}",
                "sources": sources,
                "confidence": 0.50,
                "is_fallback": True
            }

        try:
            import time
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=self.api_key, http_options=types.HttpOptions(timeout=30000))

            prompt = (
                "You are an expert bilingual document assistant for Odia and English documents.\n"
                "Answer the user's question accurately based strictly on the provided document context.\n\n"
                "RULES:\n"
                "1. If the user asks in Odia or Odia script, answer in fluent Odia. If asked in English, answer in English.\n"
                "2. Explicitly cite the page numbers used for your answer (e.g. '[Page 1]', '[Page 2]').\n"
                "3. Never use domain-locking words like 'court' or 'ଦଲିଲର'. Use neutral terms like 'Document', 'ନଥିପତ୍ର', 'ଦସ୍ତାବିଜ', or 'ନଥି'.\n"
                "4. If the answer is not supported by the context, state that clearly.\n"
                "5. Provide thorough, well-structured, and factually accurate answers.\n\n"
                f"DOCUMENT CONTEXT:\n{full_context}\n\n"
                f"USER QUESTION: {query}\n"
            )

            # Updated list of ACTIVE working Gemini 3.x Flash models (avoiding deprecated 1.5/2.5 models)
            candidate_models = ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3-flash-preview"]
            response = None

            for model in candidate_models:
                for attempt in range(3):
                    try:
                        resp = client.models.generate_content(
                            model=model,
                            contents=prompt
                        )
                        if resp and resp.text:
                            response = resp
                            break
                    except Exception as err:
                        err_msg = str(err).lower()
                        if ("503" in err_msg or "unavailable" in err_msg or "429" in err_msg or "resource" in err_msg) and attempt < 2:
                            time.sleep(2.0 * (attempt + 1))
                            continue
                        break
                if response:
                    break


            if not response or not response.text:
                raise Exception("Service temporarily busy after retries.")

            synthesized_answer = response.text.strip()

            return {
                "answer": synthesized_answer,
                "sources": sources,
                "confidence": 0.92,
                "is_fallback": False
            }
        except Exception as e:
            # On API failure, return raw context gracefully as a bilingual best-effort fallback answer
            first_src = sources[0] if sources else {"page_number": 1, "text_snippet": ""}
            snippet = first_src.get("text_snippet", "")
            page_num = first_src.get("page_number", 1)

            if is_odia_query(query):
                fallback_answer = (
                    f"AI ସେବା ବର୍ତ୍ତମାନ ଅଧିକ traffic/demand ଯୋଗୁଁ ବ୍ୟସ୍ତ ଅଛି। "
                    f"ଦୟାକରି କିଛି ସମୟ ପରେ ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ। ନିମ୍ନରେ ପୃଷ୍ଠା {page_num} ରୁ ପ୍ରାସଙ୍ଗିକ ଦଲିଲ ତଥ୍ୟ ଦିଆଗଲା:\n\n{snippet}"
                )
            else:
                fallback_answer = (
                    f"The AI service is currently experiencing high demand. "
                    f"Please try again in a few moments. Below is the relevant text snippet from Page {page_num}:\n\n{snippet}"
                )

            return {
                "answer": fallback_answer,
                "sources": sources,
                "error": str(e),
                "confidence": 0.30,
                "is_fallback": True
            }

