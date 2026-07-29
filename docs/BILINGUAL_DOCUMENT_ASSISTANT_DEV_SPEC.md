# Bilingual Document Assistant (English & Odia) — Technical Development Specification

## 1. Role & Objective Overview
The **Bilingual Document Assistant** is an enterprise-grade AI document parsing and question-answering module designed for legal and administrative workflows in Odisha (Department of Higher Education & Law Department).

The module allows officers and users to upload documents (PDF, DOCX) in **English** or **Odia (`ଓଡ଼ିଆ`)**, ask questions, request summaries, and analyze text while strictly adhering to factual document grounding and dynamic language matching.

---

## 2. Core Functional Requirements & Language Processing Directives

### 2.1 Dynamic Language Matching Matrix
The system dynamically resolves the target response language ($L_{out}$) based on User Input ($Q$), Uploaded Document Primary Language ($L_{doc}$), and Explicit Cross-Lingual Directives:

| Scenario | User Prompt ($Q$) | Document Language ($L_{doc}$) | Target Response Language ($L_{out}$) | Behavior & Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **A. Native Odia Input** | Odia script (`ଓଡ଼ିଆ`) | English or Odia | **Odia (`ଓଡ଼ିଆ`)** | User prompt language overrides document language. Entire response in Odia. |
| **B. Native English Input** | English text | English or Odia | **English** | User prompt language overrides document language. Entire response in English. |
| **C. Implicit/Agnostic Prompt** | "Summarize", "What is this about?", "Key points" | Odia (`ଓଡ଼ିଆ`) | **Odia (`ଓଡ଼ିଆ`)** | Agnostic prompt defaults to primary document language ($L_{doc} = \text{Odia}$). |
| **D. Implicit/Agnostic Prompt** | "Summarize", "Overview", "Explain" | English | **English** | Agnostic prompt defaults to primary document language ($L_{doc} = \text{English}$). |
| **E. Cross-Lingual Request** | "Summarize this in English" | Odia (`ଓଡ଼ିଆ`) | **English** | Explicit language request in prompt takes top precedence. |
| **F. Cross-Lingual Request** | "ଏହାକୁ ଓଡ଼ିଆରେ ଅନୁବାଦ କରନ୍ତୁ" | English | **Odia (`ଓଡ଼ିଆ`)** | Explicit language request in prompt takes top precedence. |

### 2.2 Content & Strict Grounding Rules
- **Strict Vector/Document Grounding:** Responses are synthesized **solely** from retrieved document context ($C_{retrieved}$). No external LLM parametric knowledge or assumptions may be introduced.
- **Unavailable Information Protocol:**
  - If information is missing from the document:
    - **English Output:** `"The requested information is not available in the provided document."`
    - **Odia Output:** `"ପ୍ରଦତ୍ତ ଦଲିଲରେ ଏହି ସୂଚନା ଉପଲବ୍ଧ ନାହିଁ।" (Pradatta dalilare ehi suchana upalabdha nahi.)`
- **Tone & Formatting Standards:**
  - Highly professional, administrative, and objective tone suitable for High Court & Government secretariats.
  - Formatted using GitHub-style Markdown: clear `### Headings`, bold lead-ins, and short, readable bullet points.

---

## 3. Architecture & Technical Pipeline Design

```
                     ┌──────────────────────────────┐
                     │   Uploaded File (PDF/DOCX)   │
                     └──────────────┬───────────────┘
                                    │
                                    ▼
                     ┌──────────────────────────────┐
                     │ Document Parser & Lang Detect │
                     │   (PyMuPDF / docx / Unicode) │
                     └──────────────┬───────────────┘
                                    │
                         Metadata (L_doc, text)
                                    │
                                    ▼
                     ┌──────────────────────────────┐
                     │ ChromaDB Session Indexing    │
                     └──────────────┬───────────────┘
                                    │
                                    ▼
┌───────────────────┐  Question     │
│ User Input Prompt ├───────────────┼────────────────────────┐
└───────────────────┘               │                        │
                                    ▼                        ▼
                     ┌──────────────────────────────┐ ┌──────────────┐
                     │ Question Vector Retriever    │ │ Prompt Lang  │
                     │ (Top-K Chunks: k=4)          │ │ Classifier   │
                     └──────────────┬───────────────┘ └──────┬───────┘
                                    │                        │
                                    └───────────┬────────────┘
                                                │
                                                ▼
                                 ┌─────────────────────────────┐
                                 │ Dynamic System Prompt Engine│
                                 │ (Odia/English Directives)   │
                                 └──────────────┬──────────────┘
                                                │
                                                ▼
                                 ┌─────────────────────────────┐
                                 │ LLM Generation Pipeline     │
                                 │ (GPT-4o / Gemini 3.6 Flash) │
                                 └──────────────┬──────────────┘
                                                │
                                                ▼
                                 ┌─────────────────────────────┐
                                 │  Structured Answer Output   │
                                 └─────────────────────────────┘
```

---

## 4. Component Implementation Plan

### 4.1 Backend Language Processing Utilities (`backend/app/core/language_utils.py`)
- **Odia Unicode Detection:**
  Inspect Unicode ranges (`[\u0B00-\u0B7F]`). If Odia character density > 5%, classify text/doc as `or` (Odia).
- **Prompt Intent Classifier:**
  Classify prompt as:
  1. `EXPLICIT_ODIA`: Contains Odia script or explicit request for Odia.
  2. `EXPLICIT_ENGLISH`: English prompt with explicit/implicit English framing.
  3. `CROSS_LINGUAL`: Explicit request to translate or produce output in specified target language.
  4. `AGNOSTIC`: Generic prompt ("Summarize", "Key facts", " What is the main order?").

### 4.2 Backend Router & RAG Prompt Enhancements (`backend/app/modules/document_assist/router.py`)
- Refactor `/upload` to return detected document language:
  ```json
  {
    "status": "success",
    "session_id": "session_a1b2c3d4",
    "filename": "writ_petition_odisha.pdf",
    "doc_language": "or",
    "chunks": 12
  }
  ```
- Refactor system prompt in `/ask` to dynamically inject strict instructions:
  - System Prompt template enforcing exact language response guidelines.
  - Exact quote verification snippet extraction.

### 4.3 Frontend Interface Enhancements (`frontend/src/components/tabs/DocumentAssist.jsx`)
- Display document language badge (`ENGLISH` / `ଓଡ଼ିଆ (ODIA)`).
- Quick action bilingual chip buttons:
  - 📝 **Summary (ସାରାଂଶ)**
  - 🔑 **Key Points (ମୁଖ୍ୟ ବିନ୍ଦୁ)**
  - ⚖️ **Legal Rulings (ଆଇନଗତ ଆଦେଶ)**
- Markdown renderer support for clean rendering of Odia unicode headers & lists.

---

## 5. Verification & Compliance Test Cases

| Test ID | Test Scenario | Inputs | Expected Result | Pass Criteria |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Odia query on English PDF | Q: "ଏହି ଆଦେଶର ମୁଖ୍ୟ ବିଷୟ କ’ଣ?"<br>Doc: English High Court Order | Response in Odia (`ଓଡ଼ିଆ`), strictly based on English PDF content | Zero English output in main text; facts match PDF |
| **TC-02** | English query on Odia PDF | Q: "What is the petitioner demanding?"<br>Doc: Odia Writ Petition | Response in English, accurately summarizing Odia petition claims | Accurate translation & synthesis in English |
| **TC-03** | Agnostic request on Odia PDF | Q: "Summarize"<br>Doc: Odia Gazette Notification | Response in Odia (`ଓଡ଼ିଆ`) | Defaults to Odia because $L_{doc} = \text{Odia}$ |
| **TC-04** | Agnostic request on English PDF | Q: "What is this document about?"<br>Doc: English Statute | Response in English | Defaults to English because $L_{doc} = \text{English}$ |
| **TC-05** | Out-of-bounds Query | Q: "What is the penalty under section 45?" (not in doc) | Standard unavailable message in matching language | English: "The requested information is not available..." / Odia: "ପ୍ରଦତ୍ତ ଦଲିଲରେ ଏହି ସୂଚନା ଉପଲବ୍ଧ ନାହିଁ।" |
