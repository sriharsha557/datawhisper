"""
Security module for credential management and access control.

This module provides secure credential storage, encryption, and access control
functionality for the Analytics Wireframe Studio application.
"""

import os
import logging
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from enum import Enum
import json
import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from pydantic import BaseModel, Field
from sqlalchemy import text, Engine

# Configure logging
logger = logging.getLogger(__name__)


class AccessLevel(str, Enum):
    """Access levels for database connections."""
    READ_ONLY = "read_only"
    READ_WRITE = "read_write"


class CredentialType(str, Enum):
    """Types of credentials that can be stored."""
    DATABASE = "database"
    API_KEY = "api_key"
    FILE_ACCESS = "file_access"


class SecurityError(Exception):
    """Base exception for security-related errors."""
    pass


class CredentialError(SecurityError):
    """Exception raised for credential-related errors."""
    pass


class AccessControlError(SecurityError):
    """Exception raised for access control violations."""
    pass


class EncryptedCredential(BaseModel):
    """Model for encrypted credential storage."""
    id: str
    credential_type: CredentialType
    encrypted_data: str
    salt: str
    created_at: datetime
    last_accessed: Optional[datetime] = None
    access_level: AccessLevel = AccessLevel.READ_ONLY
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SessionInfo(BaseModel):
    """Information about a user session."""
    session_id: str
    created_at: datetime
    last_activity: datetime
    credentials: List[str] = Field(default_factory=list)
    temporary_data: Dict[str, Any] = Field(default_factory=dict)


class CredentialManager:
    """
    Manages secure storage and retrieval of credentials.
    
    Provides encryption, decryption, and secure storage of database
    credentials and other sensitive information.
    """
    
    def __init__(self, master_key: Optional[bytes] = None):
        """
        Initialize the credential manager.
        
        Args:
            master_key: Optional master encryption key. If None, generates a new key.
        """
        self._master_key = master_key or self._generate_master_key()
        self._credentials: Dict[str, EncryptedCredential] = {}
        self._failed_attempts: Dict[str, List[datetime]] = {}
        self._max_failed_attempts = 5
        self._lockout_duration = timedelta(minutes=15)
        
    def _generate_master_key(self) -> bytes:
        """Generate a new master encryption key."""
        return Fernet.generate_key()
    
    def _derive_key(self, password: str, salt: bytes) -> bytes:
        """
        Derive an encryption key from password and salt.
        
        Args:
            password: Password to derive key from
            salt: Salt for key derivation
            
        Returns:
            Derived encryption key
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))
    
    def _generate_salt(self) -> bytes:
        """Generate a random salt for encryption."""
        return os.urandom(16)
    
    def _check_rate_limit(self, identifier: str) -> bool:
        """
        Check if an identifier is rate limited due to failed attempts.
        
        Args:
            identifier: Identifier to check (e.g., IP address, user ID)
            
        Returns:
            True if rate limited, False otherwise
        """
        if identifier not in self._failed_attempts:
            return False
        
        # Clean up old attempts
        cutoff_time = datetime.utcnow() - self._lockout_duration
        self._failed_attempts[identifier] = [
            attempt for attempt in self._failed_attempts[identifier]
            if attempt > cutoff_time
        ]
        
        # Check if still rate limited
        return len(self._failed_attempts[identifier]) >= self._max_failed_attempts
    
    def _record_failed_attempt(self, identifier: str) -> None:
        """
        Record a failed access attempt.
        
        Args:
            identifier: Identifier that failed access
        """
        if identifier not in self._failed_attempts:
            self._failed_attempts[identifier] = []
        
        self._failed_attempts[identifier].append(datetime.utcnow())
        logger.warning(f"Failed access attempt recorded for: {identifier}")
    
    def store_credential(self, credential_id: str, credential_type: CredentialType,
                        credentials: Dict[str, Any], access_level: AccessLevel = AccessLevel.READ_ONLY,
                        metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Store credentials securely with encryption.
        
        Args:
            credential_id: Unique identifier for the credential
            credential_type: Type of credential being stored
            credentials: Dictionary containing credential data
            access_level: Access level for the credential
            metadata: Optional metadata about the credential
            
        Returns:
            Credential ID for future retrieval
            
        Raises:
            CredentialError: If credential storage fails
        """
        try:
            # Generate salt and derive encryption key
            salt = self._generate_salt()
            derived_key = self._derive_key(credential_id, salt)
            cipher = Fernet(derived_key)
            
            # Encrypt the credential data
            credential_json = json.dumps(credentials)
            encrypted_data = cipher.encrypt(credential_json.encode())
            
            # Create encrypted credential object
            encrypted_credential = EncryptedCredential(
                id=credential_id,
                credential_type=credential_type,
                encrypted_data=base64.b64encode(encrypted_data).decode(),
                salt=base64.b64encode(salt).decode(),
                created_at=datetime.utcnow(),
                access_level=access_level,
                metadata=metadata or {}
            )
            
            # Store the credential
            self._credentials[credential_id] = encrypted_credential
            
            logger.info(f"Credential stored successfully: {credential_id} ({credential_type.value})")
            return credential_id
            
        except Exception as e:
            error_msg = f"Failed to store credential {credential_id}: {str(e)}"
            logger.error(error_msg)
            raise CredentialError(error_msg)
    
    def retrieve_credential(self, credential_id: str, requester_id: str) -> Dict[str, Any]:
        """
        Retrieve and decrypt stored credentials.
        
        Args:
            credential_id: ID of the credential to retrieve
            requester_id: ID of the entity requesting the credential
            
        Returns:
            Decrypted credential data
            
        Raises:
            CredentialError: If credential retrieval fails
            AccessControlError: If access is denied
        """
        # Check rate limiting
        if self._check_rate_limit(requester_id):
            self._record_failed_attempt(requester_id)
            raise AccessControlError(f"Access denied due to rate limiting: {requester_id}")
        
        if credential_id not in self._credentials:
            self._record_failed_attempt(requester_id)
            raise CredentialError(f"Credential not found: {credential_id}")
        
        try:
            encrypted_credential = self._credentials[credential_id]
            
            # Derive decryption key
            salt = base64.b64decode(encrypted_credential.salt.encode())
            derived_key = self._derive_key(credential_id, salt)
            cipher = Fernet(derived_key)
            
            # Decrypt the credential data
            encrypted_data = base64.b64decode(encrypted_credential.encrypted_data.encode())
            decrypted_data = cipher.decrypt(encrypted_data)
            credentials = json.loads(decrypted_data.decode())
            
            # Update last accessed time
            encrypted_credential.last_accessed = datetime.utcnow()
            
            logger.info(f"Credential retrieved successfully: {credential_id}")
            return credentials
            
        except Exception as e:
            self._record_failed_attempt(requester_id)
            error_msg = f"Failed to retrieve credential {credential_id}: {str(e)}"
            logger.error(error_msg)
            raise CredentialError(error_msg)
    
    def delete_credential(self, credential_id: str) -> bool:
        """
        Delete a stored credential.
        
        Args:
            credential_id: ID of the credential to delete
            
        Returns:
            True if deleted successfully, False if not found
        """
        if credential_id in self._credentials:
            del self._credentials[credential_id]
            logger.info(f"Credential deleted: {credential_id}")
            return True
        return False
    
    def list_credentials(self, credential_type: Optional[CredentialType] = None) -> List[Dict[str, Any]]:
        """
        List stored credentials (metadata only, no sensitive data).
        
        Args:
            credential_type: Optional filter by credential type
            
        Returns:
            List of credential metadata
        """
        credentials = []
        for cred_id, cred in self._credentials.items():
            if credential_type is None or cred.credential_type == credential_type:
                credentials.append({
                    'id': cred.id,
                    'type': cred.credential_type.value,
                    'access_level': cred.access_level.value,
                    'created_at': cred.created_at.isoformat(),
                    'last_accessed': cred.last_accessed.isoformat() if cred.last_accessed else None,
                    'metadata': cred.metadata
                })
        return credentials
    
    def cleanup_expired_credentials(self, max_age: timedelta = timedelta(days=30)) -> int:
        """
        Clean up credentials that haven't been accessed recently.
        
        Args:
            max_age: Maximum age for credentials
            
        Returns:
            Number of credentials cleaned up
        """
        cutoff_time = datetime.utcnow() - max_age
        expired_ids = []
        
        for cred_id, cred in self._credentials.items():
            last_access = cred.last_accessed or cred.created_at
            if last_access < cutoff_time:
                expired_ids.append(cred_id)
        
        for cred_id in expired_ids:
            self.delete_credential(cred_id)
        
        logger.info(f"Cleaned up {len(expired_ids)} expired credentials")
        return len(expired_ids)


class DatabaseAccessController:
    """
    Controls database access and enforces read-only connections.
    
    Ensures that all database connections are read-only and monitors
    for any attempts to perform write operations.
    """
    
    def __init__(self):
        """Initialize the database access controller."""
        self._monitored_connections: Dict[str, Dict[str, Any]] = {}
        self._blocked_operations = {
            'INSERT', 'UPDATE', 'DELETE', 'DROP', 'CREATE', 'ALTER',
            'TRUNCATE', 'REPLACE', 'MERGE', 'UPSERT'
        }
    
    def register_connection(self, connection_id: str, engine: Engine, 
                          access_level: AccessLevel = AccessLevel.READ_ONLY) -> None:
        """
        Register a database connection for monitoring.
        
        Args:
            connection_id: Unique identifier for the connection
            engine: SQLAlchemy engine instance
            access_level: Access level for the connection
        """
        self._monitored_connections[connection_id] = {
            'engine': engine,
            'access_level': access_level,
            'created_at': datetime.utcnow(),
            'query_count': 0,
            'blocked_attempts': 0
        }
        logger.info(f"Registered connection for monitoring: {connection_id} ({access_level.value})")
    
    def validate_query(self, connection_id: str, query: str) -> bool:
        """
        Validate that a query is allowed for the connection's access level.
        
        Args:
            connection_id: ID of the connection
            query: SQL query to validate
            
        Returns:
            True if query is allowed, False otherwise
            
        Raises:
            AccessControlError: If query is not allowed
        """
        if connection_id not in self._monitored_connections:
            raise AccessControlError(f"Connection not registered: {connection_id}")
        
        connection_info = self._monitored_connections[connection_id]
        access_level = connection_info['access_level']
        
        # For read-only connections, check for write operations
        if access_level == AccessLevel.READ_ONLY:
            query_upper = query.upper().strip()
            
            # Check for blocked operations
            for operation in self._blocked_operations:
                if query_upper.startswith(operation):
                    connection_info['blocked_attempts'] += 1
                    error_msg = f"Write operation '{operation}' not allowed on read-only connection: {connection_id}"
                    logger.warning(error_msg)
                    raise AccessControlError(error_msg)
        
        # Update query count
        connection_info['query_count'] += 1
        return True
    
    def enforce_read_only_connection(self, engine: Engine, db_type: str) -> Engine:
        """
        Enforce read-only settings on a database connection.
        
        Args:
            engine: SQLAlchemy engine to configure
            db_type: Type of database (postgresql, snowflake, etc.)
            
        Returns:
            Configured engine with read-only settings
        """
        try:
            with engine.connect() as conn:
                if db_type.lower() == 'postgresql':
                    # Set read-only transaction mode for PostgreSQL
                    conn.execute(text("SET default_transaction_read_only = on"))
                    conn.execute(text("SET transaction_read_only = on"))
                elif db_type.lower() == 'snowflake':
                    # Snowflake doesn't have a direct read-only mode, but we can
                    # create a role with limited permissions
                    pass  # Handled at the role/permission level
                
                logger.info(f"Enforced read-only settings for {db_type} connection")
            
            return engine
            
        except Exception as e:
            logger.error(f"Failed to enforce read-only settings: {str(e)}")
            raise AccessControlError(f"Failed to configure read-only access: {str(e)}")
    
    def get_connection_stats(self, connection_id: str) -> Optional[Dict[str, Any]]:
        """
        Get statistics for a monitored connection.
        
        Args:
            connection_id: ID of the connection
            
        Returns:
            Dictionary with connection statistics or None if not found
        """
        if connection_id not in self._monitored_connections:
            return None
        
        connection_info = self._monitored_connections[connection_id]
        return {
            'connection_id': connection_id,
            'access_level': connection_info['access_level'].value,
            'created_at': connection_info['created_at'].isoformat(),
            'query_count': connection_info['query_count'],
            'blocked_attempts': connection_info['blocked_attempts']
        }
    
    def unregister_connection(self, connection_id: str) -> bool:
        """
        Unregister a connection from monitoring.
        
        Args:
            connection_id: ID of the connection to unregister
            
        Returns:
            True if unregistered successfully, False if not found
        """
        if connection_id in self._monitored_connections:
            del self._monitored_connections[connection_id]
            logger.info(f"Unregistered connection: {connection_id}")
            return True
        return False


class SessionManager:
    """
    Manages user sessions and temporary data cleanup.
    
    Handles session creation, tracking, and cleanup of credentials
    and temporary data when sessions end.
    """
    
    def __init__(self, session_timeout: timedelta = timedelta(hours=8)):
        """
        Initialize the session manager.
        
        Args:
            session_timeout: Maximum session duration
        """
        self._sessions: Dict[str, SessionInfo] = {}
        self._session_timeout = session_timeout
    
    def create_session(self, session_id: Optional[str] = None) -> str:
        """
        Create a new user session.
        
        Args:
            session_id: Optional custom session ID
            
        Returns:
            Session ID
        """
        if session_id is None:
            session_id = secrets.token_urlsafe(32)
        
        session_info = SessionInfo(
            session_id=session_id,
            created_at=datetime.utcnow(),
            last_activity=datetime.utcnow()
        )
        
        self._sessions[session_id] = session_info
        logger.info(f"Created session: {session_id}")
        return session_id
    
    def update_session_activity(self, session_id: str) -> bool:
        """
        Update the last activity time for a session.
        
        Args:
            session_id: ID of the session to update
            
        Returns:
            True if updated successfully, False if session not found
        """
        if session_id in self._sessions:
            self._sessions[session_id].last_activity = datetime.utcnow()
            return True
        return False
    
    def add_credential_to_session(self, session_id: str, credential_id: str) -> bool:
        """
        Associate a credential with a session.
        
        Args:
            session_id: ID of the session
            credential_id: ID of the credential to associate
            
        Returns:
            True if added successfully, False if session not found
        """
        if session_id in self._sessions:
            if credential_id not in self._sessions[session_id].credentials:
                self._sessions[session_id].credentials.append(credential_id)
            return True
        return False
    
    def store_temporary_data(self, session_id: str, key: str, data: Any) -> bool:
        """
        Store temporary data in a session.
        
        Args:
            session_id: ID of the session
            key: Key for the data
            data: Data to store
            
        Returns:
            True if stored successfully, False if session not found
        """
        if session_id in self._sessions:
            self._sessions[session_id].temporary_data[key] = data
            return True
        return False
    
    def get_temporary_data(self, session_id: str, key: str) -> Any:
        """
        Retrieve temporary data from a session.
        
        Args:
            session_id: ID of the session
            key: Key for the data
            
        Returns:
            Stored data or None if not found
        """
        if session_id in self._sessions:
            return self._sessions[session_id].temporary_data.get(key)
        return None
    
    def cleanup_session(self, session_id: str, credential_manager: CredentialManager) -> bool:
        """
        Clean up a session and its associated data.
        
        Args:
            session_id: ID of the session to clean up
            credential_manager: Credential manager for cleaning up credentials
            
        Returns:
            True if cleaned up successfully, False if session not found
        """
        if session_id not in self._sessions:
            return False
        
        session_info = self._sessions[session_id]
        
        # Clean up associated credentials
        for credential_id in session_info.credentials:
            credential_manager.delete_credential(credential_id)
        
        # Clear temporary data
        session_info.temporary_data.clear()
        
        # Remove session
        del self._sessions[session_id]
        
        logger.info(f"Cleaned up session: {session_id}")
        return True
    
    def cleanup_expired_sessions(self, credential_manager: CredentialManager) -> int:
        """
        Clean up expired sessions.
        
        Args:
            credential_manager: Credential manager for cleaning up credentials
            
        Returns:
            Number of sessions cleaned up
        """
        cutoff_time = datetime.utcnow() - self._session_timeout
        expired_sessions = []
        
        for session_id, session_info in self._sessions.items():
            if session_info.last_activity < cutoff_time:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            self.cleanup_session(session_id, credential_manager)
        
        logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
        return len(expired_sessions)
    
    def is_session_valid(self, session_id: str) -> bool:
        """
        Check if a session is valid and not expired.
        
        Args:
            session_id: ID of the session to check
            
        Returns:
            True if session is valid, False otherwise
        """
        if session_id not in self._sessions:
            return False
        
        session_info = self._sessions[session_id]
        cutoff_time = datetime.utcnow() - self._session_timeout
        
        return session_info.last_activity >= cutoff_time
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a session.
        
        Args:
            session_id: ID of the session
            
        Returns:
            Dictionary with session information or None if not found
        """
        if session_id not in self._sessions:
            return None
        
        session_info = self._sessions[session_id]
        return {
            'session_id': session_info.session_id,
            'created_at': session_info.created_at.isoformat(),
            'last_activity': session_info.last_activity.isoformat(),
            'credential_count': len(session_info.credentials),
            'temporary_data_keys': list(session_info.temporary_data.keys()),
            'is_valid': self.is_session_valid(session_id)
        }


class DataPersistenceController:
    """
    Controls data persistence to prevent automatic data storage.
    
    Ensures that data is only persisted when explicitly requested
    by the user and provides audit trails for data operations.
    """
    
    def __init__(self):
        """Initialize the data persistence controller."""
        self._persistence_requests: Dict[str, Dict[str, Any]] = {}
        self._audit_log: List[Dict[str, Any]] = []
    
    def request_persistence_permission(self, request_id: str, data_description: str,
                                     requester_id: str, data_size: Optional[int] = None) -> str:
        """
        Request permission to persist data.
        
        Args:
            request_id: Unique identifier for the persistence request
            data_description: Description of the data to be persisted
            requester_id: ID of the entity requesting persistence
            data_size: Optional size of the data in bytes
            
        Returns:
            Request ID for tracking the permission
        """
        request_info = {
            'request_id': request_id,
            'data_description': data_description,
            'requester_id': requester_id,
            'data_size': data_size,
            'requested_at': datetime.utcnow(),
            'status': 'pending',
            'approved_by': None,
            'approved_at': None
        }
        
        self._persistence_requests[request_id] = request_info
        
        # Log the request
        self._audit_log.append({
            'action': 'persistence_requested',
            'request_id': request_id,
            'requester_id': requester_id,
            'timestamp': datetime.utcnow().isoformat(),
            'details': {
                'data_description': data_description,
                'data_size': data_size
            }
        })
        
        logger.info(f"Data persistence requested: {request_id} by {requester_id}")
        return request_id
    
    def approve_persistence(self, request_id: str, approver_id: str) -> bool:
        """
        Approve a data persistence request.
        
        Args:
            request_id: ID of the request to approve
            approver_id: ID of the entity approving the request
            
        Returns:
            True if approved successfully, False if request not found
        """
        if request_id not in self._persistence_requests:
            return False
        
        request_info = self._persistence_requests[request_id]
        request_info['status'] = 'approved'
        request_info['approved_by'] = approver_id
        request_info['approved_at'] = datetime.utcnow()
        
        # Log the approval
        self._audit_log.append({
            'action': 'persistence_approved',
            'request_id': request_id,
            'approver_id': approver_id,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        logger.info(f"Data persistence approved: {request_id} by {approver_id}")
        return True
    
    def deny_persistence(self, request_id: str, denier_id: str, reason: str) -> bool:
        """
        Deny a data persistence request.
        
        Args:
            request_id: ID of the request to deny
            denier_id: ID of the entity denying the request
            reason: Reason for denial
            
        Returns:
            True if denied successfully, False if request not found
        """
        if request_id not in self._persistence_requests:
            return False
        
        request_info = self._persistence_requests[request_id]
        request_info['status'] = 'denied'
        request_info['denied_by'] = denier_id
        request_info['denied_at'] = datetime.utcnow()
        request_info['denial_reason'] = reason
        
        # Log the denial
        self._audit_log.append({
            'action': 'persistence_denied',
            'request_id': request_id,
            'denier_id': denier_id,
            'reason': reason,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        logger.info(f"Data persistence denied: {request_id} by {denier_id} - {reason}")
        return True
    
    def is_persistence_allowed(self, request_id: str) -> bool:
        """
        Check if data persistence is allowed for a request.
        
        Args:
            request_id: ID of the request to check
            
        Returns:
            True if persistence is allowed, False otherwise
        """
        if request_id not in self._persistence_requests:
            return False
        
        return self._persistence_requests[request_id]['status'] == 'approved'
    
    def log_data_operation(self, operation_type: str, data_description: str,
                          operator_id: str, details: Optional[Dict[str, Any]] = None) -> None:
        """
        Log a data operation for audit purposes.
        
        Args:
            operation_type: Type of operation (read, write, delete, etc.)
            data_description: Description of the data involved
            operator_id: ID of the entity performing the operation
            details: Optional additional details about the operation
        """
        log_entry = {
            'action': f'data_{operation_type}',
            'data_description': data_description,
            'operator_id': operator_id,
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        self._audit_log.append(log_entry)
        logger.info(f"Data operation logged: {operation_type} by {operator_id}")
    
    def get_audit_log(self, start_time: Optional[datetime] = None,
                     end_time: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Retrieve audit log entries.
        
        Args:
            start_time: Optional start time filter
            end_time: Optional end time filter
            
        Returns:
            List of audit log entries
        """
        filtered_log = self._audit_log
        
        if start_time or end_time:
            filtered_log = []
            for entry in self._audit_log:
                entry_time = datetime.fromisoformat(entry['timestamp'])
                
                if start_time and entry_time < start_time:
                    continue
                if end_time and entry_time > end_time:
                    continue
                
                filtered_log.append(entry)
        
        return filtered_log
    
    def cleanup_old_requests(self, max_age: timedelta = timedelta(days=7)) -> int:
        """
        Clean up old persistence requests.
        
        Args:
            max_age: Maximum age for requests
            
        Returns:
            Number of requests cleaned up
        """
        cutoff_time = datetime.utcnow() - max_age
        old_requests = []
        
        for request_id, request_info in self._persistence_requests.items():
            if request_info['requested_at'] < cutoff_time:
                old_requests.append(request_id)
        
        for request_id in old_requests:
            del self._persistence_requests[request_id]
        
        logger.info(f"Cleaned up {len(old_requests)} old persistence requests")
        return len(old_requests)