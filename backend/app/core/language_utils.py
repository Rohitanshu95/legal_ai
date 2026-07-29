"""
language_utils.py — Bilingual Language Detection & Dynamic Prompt Builder

Handles:
  1. Odia / English detection for document text and user prompts.
  2. Prompt intent classification (explicit Odia, explicit English, agnostic, cross-lingual).
  3. Dynamic system-prompt construction for the Document Assist RAG pipeline.
"""

import re
import unicodedata

# ---------------------------------------------------------------------------
# Unicode-based language detection
# ---------------------------------------------------------------------------

# Odia script Unicode block: U+0B00 – U+0B7F
_ODIA_RANGE = re.compile(r"[\u0B00-\u0B7F]")

# Minimum ratio of Odia characters (of all alpha chars) to classify as Odia.
_ODIA_THRESHOLD = 0.05  # 5 %


def count_odia_chars(text: str) -> int:
    """Return the number of Odia-script characters in *text*."""
    return len(_ODIA_RANGE.findall(text))


def detect_language(text: str) -> str:
    """
    Classify *text* as ``"or"`` (Odia) or ``"en"`` (English).

    The heuristic counts Odia-script characters vs total alphabetic characters.
    If the Odia ratio exceeds `_ODIA_THRESHOLD` the text is classified as Odia.
    """
    if not text or not text.strip():
        return "en"

    odia_count = count_odia_chars(text)
    alpha_count = sum(1 for ch in text if unicodedata.category(ch).startswith("L"))

    if alpha_count == 0:
        return "en"

    return "or" if (odia_count / alpha_count) >= _ODIA_THRESHOLD else "en"


# ---------------------------------------------------------------------------
# Prompt intent classification
# ---------------------------------------------------------------------------

# Language-agnostic command patterns (case-insensitive)
_AGNOSTIC_PATTERNS = re.compile(
    r"^\s*("
    r"summarize|summarise|summary|overview|explain|key\s*points?|"
    r"what\s+is\s+this\s+(about|document)|describe|brief|"
    r"main\s+(points?|ideas?|topics?|issues?|orders?)|"
    r"ସାରାଂଶ|ବର୍ଣ୍ଣନା|ମୁଖ୍ୟ\s*ବିନ୍ଦୁ"
    r")\s*[?.!]?\s*$",
    re.IGNORECASE,
)

# Explicit cross-lingual directives (user asks to produce output in a specific language)
_CROSS_LINGUAL_EN = re.compile(
    r"(in\s+english|translate\s+(to|into)\s+english|english\s+(summary|version|translation))",
    re.IGNORECASE,
)
_CROSS_LINGUAL_OR = re.compile(
    r"(ଓଡ଼ିଆରେ|ଓଡ଼ିଆ\s*ରେ|in\s+odia|translate\s+(to|into)\s+odia|odia\s+(summary|version|translation))",
    re.IGNORECASE,
)


def classify_prompt_intent(prompt: str, doc_language: str = "en") -> str:
    """
    Determine the target output language for a given user prompt.

    Returns one of: ``"en"`` or ``"or"``.

    Priority order:
      1. Explicit cross-lingual directive in the prompt.
      2. Prompt's own language (Odia script → Odia; English text → English).
      3. Language-agnostic command → fallback to *doc_language*.
    """
    prompt_stripped = prompt.strip()
    if not prompt_stripped:
        return doc_language

    # 1. Explicit cross-lingual overrides (highest priority)
    if _CROSS_LINGUAL_OR.search(prompt_stripped):
        return "or"
    if _CROSS_LINGUAL_EN.search(prompt_stripped):
        return "en"

    # 2. Check if prompt itself is in Odia
    prompt_lang = detect_language(prompt_stripped)
    if prompt_lang == "or":
        return "or"

    # 3. Language-agnostic command → defer to document language
    if _AGNOSTIC_PATTERNS.match(prompt_stripped):
        return doc_language

    # 4. Default: follow the prompt language
    return prompt_lang


# ---------------------------------------------------------------------------
# Dynamic system prompt builder
# ---------------------------------------------------------------------------

_SYSTEM_EN = (
    "You are a highly professional, bilingual legal Document Assistant for the "
    "Higher Education Department and Law Department of Odisha.\n\n"
    "STRICT RULES:\n"
    "- Base ALL responses strictly on the provided document context below. "
    "Do NOT introduce external knowledge.\n"
    "- If the requested information is NOT present in the document, respond EXACTLY: "
    "\"The requested information is not available in the provided document.\"\n"
    "- Maintain a professional, objective, and administrative tone.\n"
    "- Structure long responses with clear ### Headings and short bullet points.\n"
    "- Your ENTIRE response must be in ENGLISH.\n\n"
    "Context from Document:\n{context}"
)

_SYSTEM_OR = (
    "ଆପଣ ଓଡ଼ିଶା ସରକାରର ଉଚ୍ଚ ଶିକ୍ଷା ବିଭାଗ ଓ ଆଇନ ବିଭାଗ ପାଇଁ ଏକ ଅତ୍ୟନ୍ତ ପେସାଦାର, "
    "ଦ୍ୱିଭାଷୀ ଆଇନଗତ ଡକୁମେଣ୍ଟ ସହାୟକ।\n\n"
    "ଶକ୍ତ ନିୟମ:\n"
    "- ସମସ୍ତ ଉତ୍ତର କେବଳ ନିମ୍ନରେ ପ୍ରଦତ୍ତ ଦଲିଲ ପ୍ରସଙ୍ଗ ଉପରେ ଆଧାରିତ ହେବ। "
    "ବାହାରୁ କୌଣସି ତଥ୍ୟ ଯୋଡ଼ନ୍ତୁ ନାହିଁ।\n"
    "- ଯଦି ଅନୁରୋଧ କରାଯାଇଥିବା ସୂଚନା ଦଲିଲରେ ନାହିଁ, ତେବେ ଠିକ୍ ଏହିଭଳି ଉତ୍ତର ଦିଅନ୍ତୁ: "
    "\"ପ୍ରଦତ୍ତ ଦଲିଲରେ ଏହି ସୂଚନା ଉପಲବ୍ଧ ନାହିଁ।\"\n"
    "- ପେସାଦାର, ବସ୍ତୁନିଷ୍ଠ ଓ ପ୍ରଶାସନିକ ସ୍ୱର ବଜାୟ ରଖନ୍ତୁ।\n"
    "- ଲମ୍ବା ଉତ୍ତରକୁ ସ୍ପଷ୍ଟ ### ଶୀର୍ଷିକା ଓ ସଂକ୍ଷିପ୍ତ ବୁଲେଟ ପଏଣ୍ଟ ସହ ସଜାନ୍ତୁ।\n"
    "- ଆପଣଙ୍କ ସମ୍ପୂର୍ଣ୍ଣ ଉତ୍ତର ଓଡ଼ିଆରେ ହେବା ଆବଶ୍ୟକ।\n\n"
    "ଦଲିଲରୁ ପ୍ରସଙ୍ଗ:\n{context}"
)


def build_system_prompt(target_language: str) -> str:
    """
    Return the full system-prompt string for the given *target_language*.

    Parameters
    ----------
    target_language : str
        ``"en"`` for English, ``"or"`` for Odia.
    """
    return _SYSTEM_OR if target_language == "or" else _SYSTEM_EN


def get_language_label(lang_code: str) -> str:
    """Return a human-readable label for a language code."""
    return "ଓଡ଼ିଆ (Odia)" if lang_code == "or" else "English"
