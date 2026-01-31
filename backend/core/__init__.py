"""Core module initialization"""
from .config import settings, ensure_directories
from .session import SessionManager, SessionData, SessionStatus, HighlightSegment, session_manager

__all__ = [
    "settings",
    "ensure_directories",
    "SessionManager",
    "SessionData", 
    "SessionStatus",
    "HighlightSegment",
    "session_manager"
]
