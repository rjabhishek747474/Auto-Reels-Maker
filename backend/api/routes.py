"""
API routes for the Reel Cutter backend
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from typing import Optional
import os
import aiofiles
from pydantic import BaseModel

from core.config import settings, ensure_directories
from core.session import session_manager, SessionStatus, SessionData
from services.pipeline import process_video, is_youtube_url
from services.transcription import get_gpu_status
from services.youtube_downloader import get_available_resolutions


router = APIRouter()


# ========================================
# Request/Response Models
# ========================================

class ProcessRequest(BaseModel):
    """Request to start video processing"""
    url: Optional[str] = None
    auto_approve: bool = False


class ApprovalRequest(BaseModel):
    """Request to approve/regenerate/skip a highlight"""
    action: str  # "approve", "regenerate", "skip"


class SessionResponse(BaseModel):
    """Session status response"""
    id: str
    status: str
    progress: float
    message: str
    video_title: str = ""
    output_path: Optional[str] = None
    logs: list[str] = []


# ========================================
# Health & Status Endpoints
# ========================================

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "reel-cutter-api"}


@router.get("/gpu-status")
async def gpu_status():
    """Get GPU availability status"""
    return get_gpu_status()


# ========================================
# Session Management
# ========================================

@router.get("/sessions")
async def list_sessions():
    """List all processing sessions"""
    sessions = session_manager.list_sessions()
    return [
        SessionResponse(
            id=s.id,
            status=s.status.value,
            progress=s.progress,
            message=s.message,
            video_title=s.video_title,
            output_path=s.output_path,
            logs=s.logs[-10:]  # Last 10 logs
        )
        for s in sessions
    ]


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get session status by ID"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SessionResponse(
        id=session.id,
        status=session.status.value,
        progress=session.progress,
        message=session.message,
        video_title=session.video_title,
        output_path=session.output_path,
        logs=session.logs
    )


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session"""
    if session_manager.delete_session(session_id):
        return {"message": "Session deleted"}
    raise HTTPException(status_code=404, detail="Session not found")


# ========================================
# Video Processing
# ========================================

@router.post("/process/url")
async def process_url(
    request: ProcessRequest,
    background_tasks: BackgroundTasks
):
    """Start processing a YouTube URL"""
    if not request.url:
        raise HTTPException(status_code=400, detail="URL is required")
    
    if not is_youtube_url(request.url):
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")
    
    # Create session
    session = session_manager.create_session()
    
    # Start processing in background
    background_tasks.add_task(
        process_video,
        session.id,
        request.url,
        auto_approve=request.auto_approve
    )
    
    return {
        "session_id": session.id,
        "message": "Processing started",
        "status_url": f"/api/sessions/{session.id}"
    }


@router.post("/process/upload")
async def process_upload(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    auto_approve: bool = Form(False)
):
    """Upload and process a local video file"""
    ensure_directories()
    
    # Validate file type
    allowed_extensions = {".mp4", ".mkv", ".mov", ".avi", ".webm"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
        )
    
    # Create session
    session = session_manager.create_session()
    
    # Save uploaded file
    upload_path = os.path.join(settings.upload_dir, f"{session.id}_{file.filename}")
    
    async with aiofiles.open(upload_path, "wb") as f:
        content = await file.read()
        await f.write(content)
    
    # Start processing in background
    background_tasks.add_task(
        process_video,
        session.id,
        upload_path,
        auto_approve=auto_approve
    )
    
    return {
        "session_id": session.id,
        "message": "Upload complete, processing started",
        "status_url": f"/api/sessions/{session.id}"
    }


# ========================================
# Approval Actions
# ========================================

@router.post("/sessions/{session_id}/approve")
async def approve_highlight(session_id: str, request: ApprovalRequest):
    """Approve, regenerate, or skip a highlight"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != SessionStatus.AWAITING_APPROVAL:
        raise HTTPException(
            status_code=400,
            detail=f"Session is not awaiting approval (status: {session.status.value})"
        )
    
    valid_actions = {"approve", "regenerate", "skip"}
    if request.action not in valid_actions:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid action. Must be one of: {', '.join(valid_actions)}"
        )
    
    # Store approval action for pipeline to pick up
    session_manager.update_session(
        session_id,
        message=f"User action: {request.action}"
    )
    
    return {"message": f"Action '{request.action}' recorded"}


# ========================================
# Output & Download
# ========================================

@router.get("/sessions/{session_id}/download")
async def download_output(session_id: str):
    """Download the processed video"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.status != SessionStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail="Processing not complete"
        )
    
    if not session.output_path or not os.path.exists(session.output_path):
        raise HTTPException(status_code=404, detail="Output file not found")
    
    filename = os.path.basename(session.output_path)
    media_type = "application/zip" if filename.endswith(".zip") else "video/mp4"
    
    return FileResponse(
        session.output_path,
        media_type=media_type,
        filename=filename
    )


# ========================================
# YouTube Utilities
# ========================================

@router.get("/youtube/resolutions")
async def get_resolutions(url: str):
    """Get available resolutions for a YouTube URL"""
    if not is_youtube_url(url):
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")
    
    try:
        resolutions = get_available_resolutions(url)
        return {"resolutions": resolutions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
