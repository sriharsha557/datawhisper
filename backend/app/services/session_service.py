"""
Session management service for persistent analytics state.
"""

from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session as DBSession
from sqlalchemy import desc
from app.models.persistence import User, Session, SessionState
from datetime import datetime
import uuid
import logging

logger = logging.getLogger(__name__)


class SessionService:
    """Service for managing analytics sessions and state persistence."""
    
    def __init__(self, db: DBSession):
        self.db = db
    
    async def create_session(self, user_id: str, name: str, description: str = None) -> Dict[str, Any]:
        """Create a new session with empty state."""
        try:
            session = Session(
                user_id=uuid.UUID(user_id),
                name=name,
                description=description
            )
            self.db.add(session)
            self.db.flush()  # Get the session ID
            
            # Create empty state
            state = SessionState(session_id=session.id)
            self.db.add(state)
            self.db.commit()
            
            logger.info(f"Created new session: {session.id} for user: {user_id}")
            
            return {
                "session_id": str(session.id),
                "name": session.name,
                "description": session.description,
                "created_at": session.created_at.isoformat()
            }
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create session: {str(e)}")
            raise
    
    async def get_user_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all sessions for a user."""
        try:
            sessions = self.db.query(Session).filter(
                Session.user_id == uuid.UUID(user_id)
            ).order_by(desc(Session.updated_at)).all()
            
            return [
                {
                    "id": str(session.id),
                    "name": session.name,
                    "description": session.description,
                    "created_at": session.created_at.isoformat(),
                    "updated_at": session.updated_at.isoformat(),
                    "last_accessed": session.last_accessed.isoformat()
                }
                for session in sessions
            ]
        except Exception as e:
            logger.error(f"Failed to get user sessions: {str(e)}")
            raise
    
    async def get_session_with_state(self, session_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get session with full state."""
        try:
            session = self.db.query(Session).filter(
                Session.id == uuid.UUID(session_id),
                Session.user_id == uuid.UUID(user_id)
            ).first()
            
            if not session:
                return None
            
            # Update last accessed
            session.last_accessed = datetime.utcnow()
            self.db.commit()
            
            # Get or create state
            state = session.state
            if not state:
                state = SessionState(session_id=session.id)
                self.db.add(state)
                self.db.commit()
            
            logger.info(f"Retrieved session: {session_id} for user: {user_id}")
            
            return {
                "session": {
                    "id": str(session.id),
                    "name": session.name,
                    "description": session.description,
                    "created_at": session.created_at.isoformat(),
                    "updated_at": session.updated_at.isoformat(),
                    "last_accessed": session.last_accessed.isoformat()
                },
                "state": {
                    "source_state": state.source_state or {},
                    "profiling_state": state.profiling_state or {},
                    "semantic_state": state.semantic_state or {},
                    "modeling_state": state.modeling_state or {},
                    "kpi_state": state.kpi_state or {},
                    "version": state.version,
                    "updated_at": state.updated_at.isoformat()
                }
            }
        except Exception as e:
            logger.error(f"Failed to get session with state: {str(e)}")
            raise
    
    async def update_state_layer(self, session_id: str, user_id: str, 
                               layer: str, state_data: Dict[str, Any]) -> bool:
        """Update a specific state layer."""
        try:
            session = self.db.query(Session).filter(
                Session.id == uuid.UUID(session_id),
                Session.user_id == uuid.UUID(user_id)
            ).first()
            
            if not session:
                return False
            
            # Get or create state
            state = session.state
            if not state:
                state = SessionState(session_id=session.id)
                self.db.add(state)
                self.db.flush()
            
            # Update the specific layer
            if layer == "source":
                state.source_state = state_data
            elif layer == "profiling":
                state.profiling_state = state_data
            elif layer == "semantic":
                state.semantic_state = state_data
            elif layer == "modeling":
                state.modeling_state = state_data
            elif layer == "kpi":
                state.kpi_state = state_data
            else:
                logger.warning(f"Invalid state layer: {layer}")
                return False
            
            # Update timestamps and version
            state.updated_at = datetime.utcnow()
            state.version += 1
            session.updated_at = datetime.utcnow()
            session.last_accessed = datetime.utcnow()
            
            self.db.commit()
            
            logger.info(f"Updated {layer} state for session: {session_id}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update state layer: {str(e)}")
            raise
    
    async def delete_session(self, session_id: str, user_id: str) -> bool:
        """Delete a session and its state."""
        try:
            session = self.db.query(Session).filter(
                Session.id == uuid.UUID(session_id),
                Session.user_id == uuid.UUID(user_id)
            ).first()
            
            if not session:
                return False
            
            self.db.delete(session)  # Cascade will delete state
            self.db.commit()
            
            logger.info(f"Deleted session: {session_id}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete session: {str(e)}")
            raise
    
    async def update_session_metadata(self, session_id: str, user_id: str, 
                                    name: str = None, description: str = None) -> bool:
        """Update session metadata (name, description)."""
        try:
            session = self.db.query(Session).filter(
                Session.id == uuid.UUID(session_id),
                Session.user_id == uuid.UUID(user_id)
            ).first()
            
            if not session:
                return False
            
            if name is not None:
                session.name = name
            if description is not None:
                session.description = description
            
            session.updated_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Updated session metadata: {session_id}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update session metadata: {str(e)}")
            raise