from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
import os
import shutil
import uuid
from typing import Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.core.config import get_settings
from app.core.parsers import extract_text
from app.core.llm_client import get_llm

settings = get_settings()
router = APIRouter()

class GenerationResponse(BaseModel):
    status: str
    message: str
    affidavit_text: Optional[str] = None
    session_id: Optional[str] = None

@router.post("/generate", response_model=GenerationResponse)
async def generate_counter_affidavit(
    single_judge_order: UploadFile = File(...),
    writ_petition: UploadFile = File(...)
):
    """
    Endpoint to upload mandatory Annexures
    to generate a Counter Affidavit using the Structured Extraction Pipeline.
    """
    
    # 1. Validate file types
    allowed_extensions = ('.pdf', '.docx', '.doc', '.txt')
    for file in [single_judge_order, writ_petition]:
        if not file.filename.lower().endswith(allowed_extensions):
            raise HTTPException(status_code=400, detail=f"Unsupported file type for {file.filename}. Allowed: PDF, DOCX, TXT")

    # 2. Setup Session Directory
    session_id = f"ca_{str(uuid.uuid4().hex)[:8]}"
    session_dir = os.path.join(settings.upload_dir, session_id)
    os.makedirs(session_dir, exist_ok=True)
    
    # 3. Save Files
    files_to_save = {
        "sjo": single_judge_order,
        "wp": writ_petition,
    }
        
    saved_paths = {}
    for key, file_obj in files_to_save.items():
        file_path = os.path.join(session_dir, f"{key}_{file_obj.filename}")
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file_obj.file, buffer)
        saved_paths[key] = file_path

    # 4. Extract Text
    try:
        sjo_text = extract_text(saved_paths["sjo"])
        wp_text = extract_text(saved_paths["wp"])
        
        demo_text = ""
        if os.path.exists(settings.ca_templates_dir):
            examples = [f for f in os.listdir(settings.ca_templates_dir) if f.endswith(('.pdf', '.docx', '.doc', '.txt'))]
            if examples:
                demo_path = os.path.join(settings.ca_templates_dir, examples[0])
                demo_text = extract_text(demo_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse documents: {str(e)}")

    # 5. Pipeline Execution
    llm = get_llm(temperature=0.0)
    
    # --- Extraction Prompts ---
    sjo_extraction_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert legal assistant. Extract the key rulings, directions given to the department, and important dates from the following Single Judge Order. Keep it concise and factual."),
        ("human", "{text}")
    ])
    
    wp_extraction_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert legal assistant. Extract the main claims made by the petitioner, and the background facts from the following Writ Petition / Departmental Order. Keep it concise and factual."),
        ("human", "{text}")
    ])
    
    # --- Synthesis Prompt ---
    synthesis_system_prompt = (
        "You are an expert government advocate tasked with drafting a Counter Affidavit. "
        "Use the provided facts extracted from the Single Judge Order and the Writ Petition. "
        "Draft the Counter Affidavit clearly and professionally, refuting claims where necessary based on standard government procedures. "
    )
    if demo_text:
        synthesis_system_prompt += "\n\nCRITICAL: You MUST follow the exact format and structure of the provided Demo Template document below.\n\n### DEMO TEMPLATE:\n{demo_template}\n"
    
    synthesis_prompt = ChatPromptTemplate.from_messages([
        ("system", synthesis_system_prompt),
        ("human", "### FACTS FROM SINGLE JUDGE ORDER:\n{sjo_facts}\n\n### FACTS FROM WRIT PETITION:\n{wp_facts}\n\nPlease draft the Counter Affidavit now.")
    ])
    
    # --- Execute Chains Sequentially ---
    try:
        # Step 1: Extract SJO Facts
        sjo_chain = sjo_extraction_prompt | llm | StrOutputParser()
        sjo_facts = sjo_chain.invoke({"text": sjo_text})
        
        # Step 2: Extract WP Facts
        wp_chain = wp_extraction_prompt | llm | StrOutputParser()
        wp_facts = wp_chain.invoke({"text": wp_text})
        
        # Step 3: Synthesize Final Affidavit
        synthesis_chain = synthesis_prompt | llm | StrOutputParser()
        synthesis_inputs = {
            "sjo_facts": sjo_facts,
            "wp_facts": wp_facts
        }
        if demo_text:
             synthesis_inputs["demo_template"] = demo_text
             
        final_affidavit = synthesis_chain.invoke(synthesis_inputs)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM Processing failed: {str(e)}")


    return GenerationResponse(
        status="success",
        message="Counter Affidavit generated successfully.",
        affidavit_text=final_affidavit,
        session_id=session_id
    )
