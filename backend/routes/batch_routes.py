from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import List, Dict, Any
import time
import asyncio
import logging
from datetime import datetime
from utils.ocr import extract_text_from_image, ocr_processor
from state import app_state

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/prescriptions", tags=["batch"])

@router.post("/batch")
async def batch_extract_prescriptions(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = None
):
    """
    Extract text from multiple prescription images in batch.
    
    Args:
        files: List of uploaded image files (max 10 files)
        background_tasks: FastAPI background tasks
        
    Returns:
        JSON response with batch processing results
    """
    start_time = time.time()
    
    try:
        # Validate batch size
        if len(files) > 10:
            raise HTTPException(
                status_code=400, 
                detail="Batch size too large. Maximum 10 files allowed."
            )
        
        if len(files) == 0:
            raise HTTPException(
                status_code=400, 
                detail="No files provided for batch processing."
            )
        
        logger.info(f"Starting batch processing for {len(files)} files")
        
        # Process files concurrently
        tasks = []
        for file in files:
            task = process_single_file(file)
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        successful_extractions = []
        failed_extractions = []
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                failed_extractions.append({
                    "filename": files[i].filename,
                    "error": str(result),
                    "index": i
                })
            else:
                successful_extractions.append(result)
                app_state["successful_extractions"] += 1
        
        # Update statistics
        app_state["failed_extractions"] += len(failed_extractions)
        app_state["last_processed_file"] = f"Batch of {len(files)} files"
        
        processing_time = time.time() - start_time
        
        return {
            "success": True,
            "batch_summary": {
                "total_files": len(files),
                "successful": len(successful_extractions),
                "failed": len(failed_extractions),
                "success_rate": round((len(successful_extractions) / len(files)) * 100, 2),
                "processing_time": round(processing_time, 3),
                "average_time_per_file": round(processing_time / len(files), 3)
            },
            "successful_extractions": successful_extractions,
            "failed_extractions": failed_extractions,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Batch processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_single_file(file: UploadFile) -> Dict[str, Any]:
    """
    Process a single file for batch processing.
    
    Args:
        file: UploadFile object
        
    Returns:
        Dictionary with extraction results
    """
    try:
        # Validate file
        if not file.filename:
            raise Exception("No filename provided")
        
        # Extract text
        extracted_text = await extract_text_from_image(file)
        
        return {
            "filename": file.filename,
            "extracted_text": extracted_text,
            "status": "success",
            "file_size": len(await file.read()) if hasattr(file, 'read') else 0
        }
        
    except Exception as e:
        logger.error(f"Error processing file {file.filename}: {str(e)}")
        raise e

@router.post("/batch/validate")
async def validate_batch_files(files: List[UploadFile] = File(...)):
    """
    Validate multiple files without extracting text.
    
    Args:
        files: List of uploaded image files
        
    Returns:
        JSON response with validation results
    """
    try:
        if len(files) > 10:
            raise HTTPException(
                status_code=400, 
                detail="Batch size too large. Maximum 10 files allowed."
            )
        
        validation_results = []
        
        for file in files:
            try:
                content = await file.read()
                validation = ocr_processor.validate_image(content, file.filename)
                validation_results.append({
                    "filename": file.filename,
                    "validation": validation,
                    "status": "validated"
                })
            except Exception as e:
                validation_results.append({
                    "filename": file.filename,
                    "validation": {"valid": False, "error": str(e)},
                    "status": "error"
                })
        
        return {
            "total_files": len(files),
            "validation_results": validation_results,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Batch validation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/batch/status")
async def get_batch_status():
    """
    Get batch processing status and statistics.
    
    Returns:
        JSON response with batch processing statistics
    """
    try:
        # Calculate batch processing statistics from history
        batch_requests = [
            entry for entry in app_state["processing_history"]
            if "/batch" in entry["endpoint"]
        ]
        
        total_batch_requests = len(batch_requests)
        total_files_processed = sum(
            entry.get("files_processed", 0) for entry in batch_requests
        )
        
        avg_batch_size = total_files_processed / max(total_batch_requests, 1)
        
        return {
            "batch_statistics": {
                "total_batch_requests": total_batch_requests,
                "total_files_processed_in_batches": total_files_processed,
                "average_batch_size": round(avg_batch_size, 2),
                "last_batch_request": batch_requests[-1]["timestamp"] if batch_requests else None
            },
            "system_limits": {
                "max_batch_size": 10,
                "max_file_size": "50MB",
                "supported_formats": ["png", "jpg", "jpeg", "tiff", "bmp"]
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting batch status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/batch/async")
async def start_async_batch_processing(
    files: List[UploadFile] = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    Start asynchronous batch processing (for large batches).
    
    Args:
        files: List of uploaded image files
        background_tasks: FastAPI background tasks
        
    Returns:
        JSON response with job ID for tracking
    """
    try:
        if len(files) > 50:
            raise HTTPException(
                status_code=400, 
                detail="Async batch size too large. Maximum 50 files allowed."
            )
        
        # Generate job ID
        job_id = f"batch_{int(time.time())}_{len(files)}"
        
        # Add background task
        background_tasks.add_task(process_async_batch, job_id, files)
        
        return {
            "job_id": job_id,
            "status": "started",
            "total_files": len(files),
            "estimated_time": f"{len(files) * 2} seconds",
            "tracking_url": f"/api/v1/prescriptions/batch/status/{job_id}",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Async batch processing error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_async_batch(job_id: str, files: List[UploadFile]):
    """
    Background task for processing large batches asynchronously.
    
    Args:
        job_id: Unique job identifier
        files: List of files to process
    """
    try:
        logger.info(f"Starting async batch processing for job {job_id}")
        
        # Process files in chunks to avoid memory issues
        chunk_size = 5
        results = []
        
        for i in range(0, len(files), chunk_size):
            chunk = files[i:i + chunk_size]
            
            # Process chunk
            chunk_tasks = [process_single_file(file) for file in chunk]
            chunk_results = await asyncio.gather(*chunk_tasks, return_exceptions=True)
            
            results.extend(chunk_results)
            
            # Small delay between chunks
            await asyncio.sleep(0.1)
        
        # Save results (in a real app, save to database)
        logger.info(f"Completed async batch processing for job {job_id}")
        
    except Exception as e:
        logger.error(f"Error in async batch processing {job_id}: {str(e)}")

@router.get("/batch/status/{job_id}")
async def get_async_batch_status(job_id: str):
    """
    Get status of asynchronous batch processing job.
    
    Args:
        job_id: Job identifier
        
    Returns:
        JSON response with job status
    """
    try:
        # In a real application, this would query a database
        # For now, return mock status
        return {
            "job_id": job_id,
            "status": "completed",  # Mock status
            "progress": 100,
            "message": "Batch processing completed successfully",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting batch job status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
