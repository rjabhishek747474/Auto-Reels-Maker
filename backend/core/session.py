"""
Session management for concurrent execution support
"""
import uuid
from datetime import datetime
from typing import Dict, Optional
from enum import Enum
from pydantic import BaseModel


class SessionStatus(str, Enum):
    """Processing status for a session"""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    EXTRACTING_AUDIO = "extracting_audio"
    TRANSCRIBING = "transcribing"
    SELECTING_HIGHLIGHTS = "selecting_highlights"
    AWAITING_APPROVAL = "awaiting_approval"
    CROPPING = "cropping"
    ADDING_SUBTITLES = "adding_subtitles"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class HighlightSegment(BaseModel):
    """A highlighted segment from the video"""
    start: float
    end: float
    score: float = 0.0
    reason: str = ""
    content: str = ""


class SessionData(BaseModel):
    """Data for a processing session"""
    id: str
    status: SessionStatus = SessionStatus.PENDING
    progress: float = 0.0
    current_stage: str = ""
    message: str = ""
    
    # Input
    input_type: str = ""  # "url" or "file"
    input_path: Optional[str] = None
    video_title: str = ""
    
    # Processing artifacts
    video_path: Optional[str] = None
    audio_path: Optional[str] = None
    transcript_path: Optional[str] = None
    
    # Highlight selection
    highlights: list[HighlightSegment] = []
    selected_highlight: Optional[HighlightSegment] = None
    
    # Output
    output_path: Optional[str] = None
    
    # Timestamps
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
    
    # Logs
    logs: list[str] = []


class SessionManager:
    """Manages processing sessions"""
    
    def __init__(self):
        self._sessions: Dict[str, SessionData] = {}
    
    def create_session(self) -> SessionData:
        """Create a new session with unique ID"""
        session_id = str(uuid.uuid4())[:8]
        session = SessionData(id=session_id)
        self._sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[SessionData]:
        """Get session by ID"""
        return self._sessions.get(session_id)
    
    def update_session(
        self,
        session_id: str,
        status: Optional[SessionStatus] = None,
        progress: Optional[float] = None,
        message: Optional[str] = None,
        **kwargs
    ) -> Optional[SessionData]:
        """Update session data"""
        session = self._sessions.get(session_id)
        if not session:
            return None
        
        if status:
            session.status = status
        if progress is not None:
            session.progress = progress
        if message:
            session.message = message
            session.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")
        
        for key, value in kwargs.items():
            if hasattr(session, key):
                setattr(session, key, value)
        
        session.updated_at = datetime.now()
        return session
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session"""
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False
    
    def list_sessions(self) -> list[SessionData]:
        """List all sessions"""
        return list(self._sessions.values())


# Global session manager instance
session_manager = SessionManager()
