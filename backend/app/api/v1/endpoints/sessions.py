"""
Session management endpoints for persistent analytics state.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.services.session_service import SessionService
from app.api.v1.endpoints.auth import get_current_user_from_token

router = APIRouter()


class CreateSessionRequest(BaseModel):
    """Request model for creating a new session."""
    name: str
    description: Optional[str] = None


class SessionResponse(BaseModel):
    """Response model for session information."""
    session_id: str
    name: str
    description: Optional[str]
    created_at: str
    updated_at: Optional[str] = None
    last_accessed: Optional[str] = None


class SessionWithStateResponse(BaseModel):
    """Response model for session with full state."""
    session: SessionResponse
    state: Dict[str, Any]


class UpdateStateRequest(BaseModel):
    """Request model for updating state layer."""
    layer: str
    state_data: Dict[str, Any]


class UpdateSessionRequest(BaseModel):
    """Request model for updating session metadata."""
    name: Optional[str] = None
    description: Optional[str] = None


@router.post("/", response_model=SessionResponse)
async def create_session(
    request: CreateSessionRequest,
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> SessionResponse:
    """
    Create a new analytics session.
    """
    session_service = SessionService(db)
    
    try:
        session_data = await session_service.create_session(
            user_id=user_id,
            name=request.name,
            description=request.description
        )
        
        return SessionResponse(
            session_id=session_data["session_id"],
            name=session_data["name"],
            description=session_data["description"],
            created_at=session_data["created_at"]
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create session: {str(e)}"
        )


@router.get("/", response_model=List[SessionResponse])
async def list_sessions(
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> List[SessionResponse]:
    """
    Get all sessions for the current user.
    """
    session_service = SessionService(db)
    
    try:
        sessions = await session_service.get_user_sessions(user_id)
        
        return [
            SessionResponse(
                session_id=session["id"],
                name=session["name"],
                description=session["description"],
                created_at=session["created_at"],
                updated_at=session["updated_at"],
                last_accessed=session["last_accessed"]
            )
            for session in sessions
        ]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list sessions: {str(e)}"
        )


@router.get("/{session_id}", response_model=SessionWithStateResponse)
async def get_session(
    session_id: str,
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> SessionWithStateResponse:
    """
    Get a session with its full state.
    """
    session_service = SessionService(db)
    
    try:
        session_data = await session_service.get_session_with_state(session_id, user_id)
        
        if not session_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        return SessionWithStateResponse(
            session=SessionResponse(
                session_id=session_data["session"]["id"],
                name=session_data["session"]["name"],
                description=session_data["session"]["description"],
                created_at=session_data["session"]["created_at"],
                updated_at=session_data["session"]["updated_at"],
                last_accessed=session_data["session"]["last_accessed"]
            ),
            state=session_data["state"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get session: {str(e)}"
        )


@router.put("/{session_id}/state", response_model=Dict[str, Any])
async def update_session_state(
    session_id: str,
    request: UpdateStateRequest,
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update a specific state layer for a session.
    """
    session_service = SessionService(db)
    
    # Validate layer name
    valid_layers = ["source", "profiling", "semantic", "modeling", "kpi"]
    if request.layer not in valid_layers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid layer. Must be one of: {', '.join(valid_layers)}"
        )
    
    try:
        success = await session_service.update_state_layer(
            session_id=session_id,
            user_id=user_id,
            layer=request.layer,
            state_data=request.state_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        return {
            "success": True,
            "message": f"Updated {request.layer} state successfully",
            "layer": request.layer,
            "session_id": session_id
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update session state: {str(e)}"
        )


@router.put("/{session_id}", response_model=Dict[str, Any])
async def update_session(
    session_id: str,
    request: UpdateSessionRequest,
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update session metadata (name, description).
    """
    session_service = SessionService(db)
    
    try:
        success = await session_service.update_session_metadata(
            session_id=session_id,
            user_id=user_id,
            name=request.name,
            description=request.description
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        return {
            "success": True,
            "message": "Session updated successfully",
            "session_id": session_id
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update session: {str(e)}"
        )


@router.delete("/{session_id}", response_model=Dict[str, Any])
async def delete_session(
    session_id: str,
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Delete a session and its state.
    """
    session_service = SessionService(db)
    
    try:
        success = await session_service.delete_session(session_id, user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        return {
            "success": True,
            "message": "Session deleted successfully",
            "session_id": session_id
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete session: {str(e)}"
        )


@router.get("/{session_id}/state/{layer}", response_model=Dict[str, Any])
async def get_session_state_layer(
    session_id: str,
    layer: str,
    user_id: str = Depends(get_current_user_from_token),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get a specific state layer for a session.
    """
    session_service = SessionService(db)
    
    # Validate layer name
    valid_layers = ["source", "profiling", "semantic", "modeling", "kpi"]
    if layer not in valid_layers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid layer. Must be one of: {', '.join(valid_layers)}"
        )
    
    try:
        session_data = await session_service.get_session_with_state(session_id, user_id)
        
        if not session_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
        
        layer_key = f"{layer}_state"
        layer_data = session_data["state"].get(layer_key, {})
        
        return {
            "session_id": session_id,
            "layer": layer,
            "data": layer_data,
            "version": session_data["state"]["version"],
            "updated_at": session_data["state"]["updated_at"]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get session state layer: {str(e)}"
        )