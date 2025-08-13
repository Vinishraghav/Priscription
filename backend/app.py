import os
import time
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

# Import state
from state import app_state

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('prescription_ocr.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Prescription OCR API...")
    
    # Check Tesseract availability
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        logger.info("Tesseract OCR is available")
    except Exception as e:
        logger.error(f"Tesseract OCR not available: {str(e)}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Prescription OCR API...")
    
    # Save analytics data
    try:
        analytics_data = {
            "shutdown_timestamp": datetime.now().isoformat(),
            "total_requests": app_state["total_requests"],
            "successful_extractions": app_state["successful_extractions"],
            "failed_extractions": app_state["failed_extractions"],
            "uptime": time.time() - app_state["start_time"]
        }
        
        with open("analytics.json", "w") as f:
            json.dump(analytics_data, f, indent=2)
        
        logger.info("Analytics data saved")
    except Exception as e:
        logger.error(f"Error saving analytics: {str(e)}")

# Create FastAPI app
app = FastAPI(
    title="Prescription OCR Pro API",
    description="Advanced Optical Character Recognition for Medical Prescriptions",
    version="2.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import routes
from routes.prescription_routes import router as prescription_router
from routes.analytics_routes import router as analytics_router
from routes.batch_routes import router as batch_router
from routes.history_routes import router as history_router
from routes.nlp_routes import router as nlp_router

# Include routers
app.include_router(prescription_router, prefix="/api/v1")
app.include_router(analytics_router, prefix="/api/v1")
app.include_router(batch_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(nlp_router, prefix="/api/v1")

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    uptime = time.time() - app_state["start_time"]
    
    return {
        "message": "Prescription OCR Pro API v2.0",
        "version": "2.0.0",
        "status": "running",
        "uptime": str(timedelta(seconds=int(uptime))),
        "total_requests": app_state["total_requests"],
        "successful_extractions": app_state["successful_extractions"],
        "timestamp": datetime.now().isoformat()
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        import pytesseract
        tesseract_status = "available"
        tesseract_version = str(pytesseract.get_tesseract_version())
    except Exception as e:
        tesseract_status = "unavailable"
        tesseract_version = str(e)
    
    uptime = time.time() - app_state["start_time"]
    
    return {
        "status": "healthy",
        "tesseract": {
            "status": tesseract_status,
            "version": tesseract_version
        },
        "uptime": str(timedelta(seconds=int(uptime))),
        "total_requests": app_state["total_requests"],
        "active_sessions": len(app_state["active_sessions"]),
        "timestamp": datetime.now().isoformat()
    }

# Middleware to track request processing time
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Add processing time header and update statistics."""
    start_time = time.time()
    
    # Update total requests
    app_state["total_requests"] += 1
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    
    # Add processing time header
    response.headers["X-Process-Time"] = str(process_time)
    
    # Update processing history
    history_entry = {
        "timestamp": datetime.now().isoformat(),
        "endpoint": request.url.path,
        "method": request.method,
        "status_code": response.status_code,
        "process_time": process_time,
        "user_agent": request.headers.get("user-agent", ""),
        "ip": request.client.host if request.client else "unknown"
    }
    
    app_state["processing_history"].append(history_entry)
    
    # Keep only last 1000 entries
    if len(app_state["processing_history"]) > 1000:
        app_state["processing_history"] = app_state["processing_history"][-1000:]
    
    return response

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        access_log=True
    )
