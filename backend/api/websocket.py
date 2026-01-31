"""
WebSocket endpoint for real-time progress updates
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set
import asyncio
import json

from core.session import session_manager, SessionStatus


router = APIRouter()

# Active WebSocket connections per session
connections: Dict[str, Set[WebSocket]] = {}


async def broadcast_to_session(session_id: str, message: dict):
    """Broadcast a message to all connections watching a session"""
    if session_id in connections:
        dead_connections = set()
        for websocket in connections[session_id]:
            try:
                await websocket.send_json(message)
            except Exception:
                dead_connections.add(websocket)
        
        # Remove dead connections
        connections[session_id] -= dead_connections


@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time session updates.
    
    Clients connect to /ws/{session_id} to receive updates for that session.
    """
    await websocket.accept()
    
    # Register connection
    if session_id not in connections:
        connections[session_id] = set()
    connections[session_id].add(websocket)
    
    try:
        # Send initial session state
        session = session_manager.get_session(session_id)
        if session:
            await websocket.send_json({
                "type": "status",
                "session_id": session_id,
                "status": session.status.value,
                "progress": session.progress,
                "message": session.message,
                "video_title": session.video_title
            })
        
        # Keep connection alive and send updates
        last_status = None
        last_progress = None
        last_message = None
        
        while True:
            # Poll for session updates
            session = session_manager.get_session(session_id)
            
            if not session:
                await websocket.send_json({
                    "type": "error",
                    "message": "Session not found"
                })
                break
            
            # Send update if anything changed
            if (session.status != last_status or 
                session.progress != last_progress or
                session.message != last_message):
                
                await websocket.send_json({
                    "type": "status",
                    "session_id": session_id,
                    "status": session.status.value,
                    "progress": session.progress,
                    "message": session.message,
                    "video_title": session.video_title,
                    "output_path": session.output_path
                })
                
                last_status = session.status
                last_progress = session.progress
                last_message = session.message
            
            # Send highlight info if awaiting approval
            if session.status == SessionStatus.AWAITING_APPROVAL and session.selected_highlight:
                await websocket.send_json({
                    "type": "approval_needed",
                    "session_id": session_id,
                    "highlight": {
                        "start": session.selected_highlight.start,
                        "end": session.selected_highlight.end,
                        "score": session.selected_highlight.score,
                        "reason": session.selected_highlight.reason,
                        "content": session.selected_highlight.content
                    }
                })
            
            # Check if processing is complete
            if session.status in [SessionStatus.COMPLETED, SessionStatus.FAILED, SessionStatus.CANCELLED]:
                await websocket.send_json({
                    "type": "complete",
                    "session_id": session_id,
                    "status": session.status.value,
                    "output_path": session.output_path
                })
                break
            
            # Wait before next poll
            await asyncio.sleep(0.5)
            
    except WebSocketDisconnect:
        pass
    finally:
        # Unregister connection
        if session_id in connections:
            connections[session_id].discard(websocket)
            if not connections[session_id]:
                del connections[session_id]
