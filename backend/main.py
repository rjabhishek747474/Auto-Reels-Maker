"""
Local AI Reel Cutter - FastAPI Backend
Main application entry point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from core.config import settings, ensure_directories
from api.routes import router as api_router
from api.websocket import router as ws_router
from services.transcription import get_gpu_status


# Create FastAPI app
app = FastAPI(
    title="Local AI Reel Cutter",
    description="AI-powered video repurposing engine for creating vertical reels",
    version="1.0.0"
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(api_router, prefix="/api", tags=["API"])
app.include_router(ws_router, tags=["WebSocket"])


@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    print("=" * 60)
    print("Local AI Reel Cutter - Starting Up")
    print("=" * 60)
    
    # Ensure directories exist
    ensure_directories()
    print(f"✓ Directories initialized")
    print(f"  - Output: {settings.output_dir}")
    print(f"  - Uploads: {settings.upload_dir}")
    print(f"  - Temp: {settings.temp_dir}")
    
    # Check GPU status
    gpu = get_gpu_status()
    if gpu["cuda_available"]:
        print(f"✓ GPU Available: {gpu['device_name']}")
        print(f"  - Memory: {gpu['memory_total_gb']} GB")
    else:
        print("⚠ GPU not available - using CPU (slower transcription)")
    
    # Check API key
    if settings.google_api_key:
        print("✓ Google API key configured")
    else:
        print("⚠ Google API key not set - highlight selection will fail")
    
    print("=" * 60)
    print(f"Server ready at http://{settings.host}:{settings.port}")
    print("=" * 60)


@app.get("/")
async def root():
    """Root endpoint - service info"""
    gpu = get_gpu_status()
    return {
        "service": "Local AI Reel Cutter",
        "version": "1.0.0",
        "status": "running",
        "gpu_available": gpu["cuda_available"],
        "gpu_device": gpu.get("device_name"),
        "api_docs": "/docs",
        "endpoints": {
            "health": "/api/health",
            "gpu_status": "/api/gpu-status",
            "process_url": "POST /api/process/url",
            "process_upload": "POST /api/process/upload",
            "sessions": "/api/sessions",
            "websocket": "/ws/{session_id}"
        }
    }


# Mount output directory for downloads (optional direct access)
if os.path.exists(settings.output_dir):
    app.mount("/outputs", StaticFiles(directory=settings.output_dir), name="outputs")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
