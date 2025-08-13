from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import time
import os
import re

from utils.medicine_detector import detect_medicines, extract_medicine_summary, validate_medicine_interactions
from utils.language_processor import process_multilingual_text, clean_text

router = APIRouter(prefix="/nlp", tags=["nlp"]) 

class NLPRequest(BaseModel):
    text: str
    language: Optional[str] = "eng"
    confidence_threshold: Optional[float] = 0.6
    detect_interactions: Optional[bool] = True

@router.post("/extract")
async def nlp_extract(req: NLPRequest) -> Dict[str, Any]:
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")

    started = time.time()

    # Optional: transformers NER if explicitly enabled via env var
    ner_entities: List[Dict[str, Any]] = []
    if os.getenv("USE_TRANSFORMERS_NER", "0") == "1":
        try:
            from transformers import pipeline  # type: ignore
            ner = pipeline("ner", model="dslim/bert-base-NER", aggregation_strategy="simple")
            ner_entities = ner(req.text)
        except Exception:
            ner_entities = []

    # Language-aware cleaning
    processed_text = process_multilingual_text(req.text, req.language or "eng")

    # Rule-based medicine extraction (names, dosage, frequency)
    medicines = detect_medicines(processed_text)

    # Filter by confidence threshold
    filtered_medicines = [m for m in medicines if m.get("confidence", 0) >= (req.confidence_threshold or 0.6)]

    # Summary + interactions
    summary = extract_medicine_summary(processed_text)
    interactions = validate_medicine_interactions(filtered_medicines) if req.detect_interactions else []

    elapsed = time.time() - started

    return {
        "success": True,
        "processing_time": round(elapsed, 3),
        "language": req.language,
        "ner_entities": ner_entities,  # optional signal
        "medicines": filtered_medicines,
        "summary": summary,
        "interactions": interactions,
        "clean_text": processed_text,
    }


class MinimalSchemaRequest(BaseModel):
    text: str
    language: Optional[str] = "eng"

def _extract_minimal_schema(text: str) -> Dict[str, str]:
    """Extract minimal prescription fields from messy OCR text.
    Returns empty strings for anything not confidently found.
    """
    result = {
        "patient_name": "",
        "patient_age": "",
        "patient_address": "",
        "doctor_name": "",
        "doctor_signature": "",
        "medicine_name": "",
        "dosage": "",
        "instructions": "",
        "date": "",
    }

    if not text or not text.strip():
        return result

    # Basic cleanup
    t = clean_text(text)
    # Normalize spaces and split into lines for heuristics
    lines = [ln.strip() for ln in t.split("\n") if ln.strip()]
    joined = " \n ".join(lines)

    # Patient name
    name_patterns = [
        r"\bPatient\s*Name\s*[:\-]?\s*([^\n]+)",
        r"\bName\s*[:\-]?\s*([^\n]+)",
        r"\bPt\.?\s*[:\-]?\s*([^\n]+)",
    ]
    for pat in name_patterns:
        m = re.search(pat, joined, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            # prune obvious noise
            candidate = re.sub(r"\b(Age|Male|Female|M|F)\b.*$", "", candidate, flags=re.IGNORECASE).strip(",;: -")
            result["patient_name"] = candidate
            break

    # Patient age
    age_patterns = [
        r"\bAge\s*[:\-]?\s*(\d{1,3})\b",
        r"\b(\d{1,3})\s*(years?|yrs?|y)\b",
    ]
    for pat in age_patterns:
        m = re.search(pat, joined, flags=re.IGNORECASE)
        if m:
            result["patient_age"] = m.group(1)
            break

    # Patient address
    addr_patterns = [
        r"\bAddress\s*[:\-]?\s*([^\n]+)",
        r"\bAddr\.?\s*[:\-]?\s*([^\n]+)",
    ]
    for pat in addr_patterns:
        m = re.search(pat, joined, flags=re.IGNORECASE)
        if m:
            result["patient_address"] = m.group(1).strip().strip(",;: -")
            break

    # Doctor name
    doc_patterns = [
        r"\bDr\.?\s*([A-Z][A-Za-z .']{1,60})",
        r"\bDoctor\s*[:\-]?\s*([^\n]+)",
    ]
    for pat in doc_patterns:
        m = re.search(pat, joined)
        if m:
            result["doctor_name"] = m.group(1).strip().strip(",;: -")
            break

    # Doctor signature
    sig_patterns = [
        r"\bSignature\s*[:\-]?\s*([^\n]+)",
        r"\bSigned\s*by\s*[:\-]?\s*([^\n]+)",
    ]
    for pat in sig_patterns:
        m = re.search(pat, joined, flags=re.IGNORECASE)
        if m:
            result["doctor_signature"] = m.group(1).strip().strip(",;: -")
            break

    # Date
    date_patterns = [
        r"\b(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})\b",
        r"\b(\d{4}[\-]\d{2}[\-]\d{2})\b",
        r"\b([A-Za-z]{3,9}\s+\d{1,2},?\s+\d{2,4})\b",
    ]
    for pat in date_patterns:
        m = re.search(pat, joined)
        if m:
            result["date"] = m.group(1)
            break

    # Medicine name + dosage (first plausible occurrence)
    med_match = None
    # look across lines for patterns like "Amoxicillin 500 mg" etc.
    med_patterns = [
        r"\b([A-Z][A-Za-z][A-Za-z \-]{1,40})\s+(\d+\s*(?:mg|g|ml|mcg|units?))\b",
        r"\b([A-Z][A-Za-z][A-Za-z \-]{1,40})\b.*?\b(\d+\s*(?:mg|g|ml|mcg|units?))\b",
    ]
    for pat in med_patterns:
        m = re.search(pat, joined, flags=re.IGNORECASE)
        if m:
            med_match = m
            break
    if med_match:
        result["medicine_name"] = med_match.group(1).strip().strip(",;: -")
        result["dosage"] = med_match.group(2).strip()

    # Instructions (dose directions)
    instr_patterns = [
        r"\b(take|use|apply|swallow)\b[^\n]{0,80}\b(times?\s*(daily|weekly|monthly)|bid|tid|qid|od|hs|prn)\b",
        r"\bafter\s+food\b|\bbefore\s+food\b|\bwith\s+food\b|\bwith\s+water\b",
        r"\b\d+\s*(times?)\s*(daily|weekly|monthly)\b",
    ]
    for pat in instr_patterns:
        m = re.search(pat, joined, flags=re.IGNORECASE)
        if m:
            # grab the whole line containing the match
            for ln in lines:
                if re.search(pat, ln, flags=re.IGNORECASE):
                    result["instructions"] = ln.strip()
                    break
            if result["instructions"]:
                break

    return result

@router.post("/structured")
async def nlp_extract_minimal(req: MinimalSchemaRequest) -> Dict[str, str]:
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="Text is required")
    # Intentionally return only the minimal schema keys/values
    return _extract_minimal_schema(req.text)
