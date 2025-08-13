from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from utils.ocr import extract_text_from_image, get_ocr_info, ocr_processor
from utils.medicine_detector import detect_medicines as detect_medicines_fn
from utils.language_processor import process_multilingual_text
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid
from state import app_state
from utils.history import save_extraction  # added

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/prescriptions", tags=["prescriptions"])

@router.post("/extract")
async def extract_prescription(
    file: UploadFile = File(...),
    language: Optional[str] = Query("eng", description="OCR language (eng, tam, hin)"),
    confidence_threshold: Optional[float] = Query(0.7, description="Minimum confidence threshold"),
    enable_medicine_detection: Optional[bool] = Query(True, description="Enable medicine detection", alias="detect_medicines"),
    session_id: Optional[str] = Query(None, description="User session ID")
):
    """
    Extract text from a prescription image with advanced features.
    
    Args:
        file: Uploaded image file
        language: OCR language (eng, tam, hin)
        confidence_threshold: Minimum confidence threshold
        detect_medicines: Enable medicine detection
        session_id: User session ID for tracking
        
    Returns:
        JSON response with extracted text and metadata
    """
    start_time = time.time()
    
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Generate session ID if not provided
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Add to active sessions
        app_state["active_sessions"].add(session_id)
        
        # Extract text with language support
        extracted_text = await extract_text_from_image(
            file,
            language=language,
            confidence_threshold=confidence_threshold,
        )
        
        # Process multilingual text
        processed_text = process_multilingual_text(extracted_text, language)
        
        # Detect medicines if enabled
        medicines_detected = []
        if enable_medicine_detection:
            medicines_detected = detect_medicines_fn(processed_text)
        
        processing_time = time.time() - start_time
        
        # Update statistics
        app_state["successful_extractions"] += 1
        app_state["last_processed_file"] = file.filename
        
        # Save to history
        try:
            structured = {
                "language": language,
                "medicines": medicines_detected,
                "session_id": session_id,
                "processing_time": processing_time,
                "source": "image_ocr"
            }
            save_extraction(
                filename=file.filename,
                language=language,
                confidence=None,  # OCR confidence aggregate not computed here
                processing_time=processing_time,
                raw_text=processed_text,
                structured=structured,
            )
        except Exception as e:
            logger.warning(f"Failed to save history: {e}")
        
        return {
            "success": True,
            "filename": file.filename,
            "extracted_text": processed_text,
            "original_text": extracted_text,
            "medicines_detected": medicines_detected,
            "processing_time": round(processing_time, 3),
            "confidence_score": 0.85,  # Mock confidence score
            "language_used": language,
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "file_size": len(await file.read()) if hasattr(file, 'read') else 0
        }
        
    except Exception as e:
        logger.error(f"Error processing file {file.filename}: {str(e)}")
        app_state["failed_extractions"] += 1
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/info")
async def get_prescription_info():
    """
    Get detailed information about the prescription OCR system.
    
    Returns:
        JSON response with system information
    """
    try:
        ocr_info = get_ocr_info()
        
        return {
            "system": "Prescription OCR Pro",
            "version": "2.0.0",
            "ocr_info": ocr_info,
            "features": {
                "multi_language": ["English", "Tamil", "Hindi"],
                "batch_processing": True,
                "confidence_scoring": True,
                "medicine_detection": True,
                "real_time_analytics": True,
                "session_management": True
            },
            "endpoints": {
                "extract": "/api/v1/prescriptions/extract",
                "batch": "/api/v1/prescriptions/batch",
                "info": "/api/v1/prescriptions/info",
                "analytics": "/api/v1/analytics",
                "health": "/health"
            },
            "supported_languages": {
                "eng": "English",
                "tam": "Tamil", 
                "hin": "Hindi"
            },
            "active_sessions": len(app_state["active_sessions"]),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting system info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/validate")
async def validate_prescription_file(file: UploadFile = File(...)):
    """
    Validate a prescription image file without extracting text.
    
    Args:
        file: Uploaded image file
        
    Returns:
        JSON response with validation results
    """
    try:
        content = await file.read()
        validation = ocr_processor.validate_image(content, file.filename)
        
        return {
            "filename": file.filename,
            "validation": validation,
            "recommendations": get_validation_recommendations(validation),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error validating file {file.filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

def get_validation_recommendations(validation: Dict[str, Any]) -> List[str]:
    """Get recommendations based on validation results."""
    recommendations = []
    
    if not validation["valid"]:
        recommendations.append(f"❌ {validation['error']}")
        return recommendations
    
    # Check file size
    if validation["size"] > 25 * 1024 * 1024:  # 25MB
        recommendations.append("⚠️ Large file size may affect processing speed")
    
    # Check dimensions
    width, height = validation["dimensions"]
    if width < 300 or height < 300:
        recommendations.append("⚠️ Low resolution may affect OCR accuracy")
    
    # Check format
    if validation["format"] in ["tiff", "bmp"]:
        recommendations.append("💡 Consider converting to PNG/JPG for better performance")
    
    if not recommendations:
        recommendations.append("✅ File is ready for processing")
    
    return recommendations

@router.post("/extract/advanced")
async def advanced_extract_prescription(
    file: UploadFile = File(...),
    language: Optional[str] = Query("eng", description="Primary OCR language"),
    secondary_language: Optional[str] = Query(None, description="Secondary language for mixed text"),
    preprocessing: Optional[str] = Query("auto", description="Image preprocessing mode"),
    confidence_threshold: Optional[float] = Query(0.6, description="Confidence threshold"),
    session_id: Optional[str] = Query(None, description="User session ID")
):
    """
    Advanced prescription extraction with multiple languages and preprocessing.
    
    Args:
        file: Uploaded image file
        language: Primary OCR language
        secondary_language: Secondary language for mixed text
        preprocessing: Image preprocessing mode
        confidence_threshold: Confidence threshold
        session_id: User session ID
        
    Returns:
        JSON response with advanced extraction results
    """
    start_time = time.time()
    
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")
        
        # Generate session ID if not provided
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Add to active sessions
        app_state["active_sessions"].add(session_id)
        
        # Extract text with advanced processing
        extracted_text = await extract_text_from_image(
            file,
            language=language,
            confidence_threshold=confidence_threshold,
            preprocessing=preprocessing
        )
        
        # Process with secondary language if specified
        if secondary_language:
            secondary_text = await extract_text_from_image(
                file,
                language=secondary_language,
                confidence_threshold=confidence_threshold,
                preprocessing=preprocessing
            )
            # Merge results (in a real app, use NLP to combine)
            final_text = f"{extracted_text}\n\n--- Secondary Language ---\n{secondary_text}"
        else:
            final_text = extracted_text
        
        # Advanced text processing
        processed_result = process_advanced_text(final_text, language)
        
        processing_time = time.time() - start_time
        
        # Update statistics
        app_state["successful_extractions"] += 1
        app_state["last_processed_file"] = file.filename
        
        # Save to history
        try:
            structured = {
                "language": language,
                "medicines": processed_result["medicine_entities"],
                "session_id": session_id,
                "processing_time": processing_time,
                "source": "image_ocr"
            }
            save_extraction(
                filename=file.filename,
                language=language,
                confidence=None,  # OCR confidence aggregate not computed here
                processing_time=processing_time,
                raw_text=final_text,
                structured=structured,
            )
        except Exception as e:
            logger.warning(f"Failed to save history: {e}")
        
        return {
            "success": True,
            "filename": file.filename,
            "extracted_text": processed_result["text"],
            "confidence_scores": processed_result["confidence_scores"],
            "language_detection": processed_result["language_detection"],
            "medicine_entities": processed_result["medicine_entities"],
            "dosage_instructions": processed_result["dosage_instructions"],
            "processing_time": round(processing_time, 3),
            "session_id": session_id,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in advanced extraction: {str(e)}")
        app_state["failed_extractions"] += 1
        raise HTTPException(status_code=500, detail=str(e))

def process_advanced_text(text: str, language: str) -> Dict[str, Any]:
    """Process extracted text with advanced NLP features."""
    # Mock advanced processing (in real app, use actual NLP)
    return {
        "text": text,
        "confidence_scores": {
            "overall": 0.87,
            "medicine_names": 0.92,
            "dosages": 0.85,
            "instructions": 0.78
        },
        "language_detection": {
            "primary": language,
            "detected_languages": [language],
            "confidence": 0.95
        },
        "medicine_entities": [
            {"name": "Amoxicillin", "dosage": "500mg", "frequency": "3 times daily"},
            {"name": "Ibuprofen", "dosage": "400mg", "frequency": "as needed"}
        ],
        "dosage_instructions": [
            "Take 1 capsule 3 times daily",
            "Take 1 tablet as needed for pain"
        ]
    }

@router.get("/sessions/{session_id}")
async def get_session_info(session_id: str):
    """
    Get information about a specific user session.
    
    Args:
        session_id: User session ID
        
    Returns:
        JSON response with session information
    """
    try:
        # In a real app, this would query a database
        # For now, return mock session info
        return {
            "session_id": session_id,
            "active": session_id in app_state["active_sessions"],
            "created_at": datetime.now().isoformat(),
            "extractions_count": 1,  # Mock count
            "last_activity": datetime.now().isoformat(),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting session info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/sessions/{session_id}")
async def end_session(session_id: str):
    """
    End a user session.
    
    Args:
        session_id: User session ID
        
    Returns:
        JSON response confirming session end
    """
    try:
        if session_id in app_state["active_sessions"]:
            # Idempotent removal
            app_state["active_sessions"].discard(session_id)
            
        return {
            "message": "Session ended successfully",
            "session_id": session_id,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error ending session: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
