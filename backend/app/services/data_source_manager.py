"""
Data Source Manager for handling file uploads and database connections.

This module provides the DataSourceManager class that handles:
- CSV and Excel file parsing
- File format detection and validation
- Database connection management
- Error handling for data source operations
"""

import io
import logging
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
from enum import Enum
import pandas as pd
from sqlalchemy import create_engine, text, Engine
from sqlalchemy.exc import SQLAlchemyError
from cryptography.fernet import Fernet
import json
import base64
from pydantic import BaseModel, Field

from ..core.security import (
    CredentialManager, DatabaseAccessController, SessionManager,
    DataPersistenceController, AccessLevel, CredentialType,
    SecurityError, CredentialError, AccessControlError
)

# Configure logging
logger = logging.getLogger(__name__)


class FileType(str, Enum):
    """Supported file types for data source uploads."""
    CSV = "csv"
    EXCEL = "excel"
    UNKNOWN = "unknown"


class DatabaseType(str, Enum):
    """Supported database types for connections."""
    POSTGRESQL = "postgresql"
    SNOWFLAKE = "snowflake"


class DataSourceError(Exception):
    """Custom exception for data source operations."""
    pass


class FileValidationError(DataSourceError):
    """Exception raised when file validation fails."""
    pass


class DatabaseConnectionError(DataSourceError):
    """Exception raised when database connection fails."""
    pass


class SourceInfo(BaseModel):
    """Information about a data source."""
    name: str
    source_type: str
    file_path: Optional[str] = None
    connection_string: Optional[str] = None
    created_at: str
    row_count: int = 0
    column_count: int = 0


class TableInfo(BaseModel):
    """Information about a database table."""
    name: str
    schema: Optional[str] = None
    row_count: Optional[int] = None
    column_count: Optional[int] = None


class DataSourceManager:
    """
    Manages data source connections and file processing operations.
    
    Handles CSV/Excel file uploads, database connections, and provides
    a unified interface for data access across different source types.
    Enhanced with security features for credential management and access control.
    """
    
    def __init__(self, encryption_key: Optional[bytes] = None, session_id: Optional[str] = None):
        """
        Initialize the DataSourceManager with security components.
        
        Args:
            encryption_key: Optional encryption key for credential storage.
                          If None, a new key will be generated.
            session_id: Optional session ID for tracking operations.
        """
        # Initialize security components
        self._credential_manager = CredentialManager(encryption_key)
        self._access_controller = DatabaseAccessController()
        self._session_manager = SessionManager()
        self._persistence_controller = DataPersistenceController()
        
        # Legacy encryption support (for backward compatibility)
        self._encryption_key = encryption_key or Fernet.generate_key()
        self._cipher = Fernet(self._encryption_key)
        
        # Connection management
        self._connections: Dict[str, Engine] = {}
        
        # Session management
        self._session_id = session_id or self._session_manager.create_session()
        
        logger.info(f"DataSourceManager initialized with session: {self._session_id}")
        
    def detect_file_type(self, file_content: bytes, filename: str) -> FileType:
        """
        Detect the file type based on content and filename.
        
        Args:
            file_content: Raw file content as bytes
            filename: Original filename
            
        Returns:
            FileType enum indicating the detected file type
        """
        # Check file extension first
        file_path = Path(filename.lower())
        extension = file_path.suffix
        
        if extension == '.csv':
            return FileType.CSV
        elif extension in ['.xlsx', '.xls', '.xlsm']:
            return FileType.EXCEL
        
        # Try to detect based on content
        try:
            # Try to decode as text for CSV detection
            content_str = file_content.decode('utf-8')
            # Simple heuristic: if it has comma separators, likely CSV
            if ',' in content_str and '\n' in content_str:
                return FileType.CSV
        except UnicodeDecodeError:
            # Binary content, might be Excel
            if file_content.startswith(b'PK'):  # ZIP signature (Excel files are ZIP archives)
                return FileType.EXCEL
        
        return FileType.UNKNOWN
    
    def validate_file_content(self, file_content: bytes, file_type: FileType) -> None:
        """
        Validate file content based on detected type.
        
        Args:
            file_content: Raw file content as bytes
            file_type: Detected file type
            
        Raises:
            FileValidationError: If file content is invalid
        """
        if len(file_content) == 0:
            raise FileValidationError("File is empty")
        
        if file_type == FileType.CSV:
            try:
                # Try to decode as UTF-8
                content_str = file_content.decode('utf-8')
                if not content_str.strip():
                    raise FileValidationError("CSV file contains no data")
            except UnicodeDecodeError:
                try:
                    # Try alternative encodings
                    file_content.decode('latin-1')
                except UnicodeDecodeError:
                    raise FileValidationError("CSV file has invalid encoding")
        
        elif file_type == FileType.EXCEL:
            # Basic validation for Excel files (ZIP signature)
            if not file_content.startswith(b'PK'):
                raise FileValidationError("Invalid Excel file format")
        
        elif file_type == FileType.UNKNOWN:
            raise FileValidationError("Unsupported file format")
    
    def load_csv_file(self, file_content: bytes, filename: str) -> pd.DataFrame:
        """
        Load CSV file content into a pandas DataFrame.
        
        Args:
            file_content: Raw CSV file content as bytes
            filename: Original filename for error reporting
            
        Returns:
            pandas DataFrame containing the CSV data
            
        Raises:
            FileValidationError: If CSV parsing fails
        """
        try:
            # Try UTF-8 encoding first
            content_str = file_content.decode('utf-8')
            df = pd.read_csv(io.StringIO(content_str))
        except UnicodeDecodeError:
            try:
                # Try latin-1 encoding as fallback
                content_str = file_content.decode('latin-1')
                df = pd.read_csv(io.StringIO(content_str))
            except Exception as e:
                raise FileValidationError(f"Failed to parse CSV file {filename}: {str(e)}")
        except Exception as e:
            raise FileValidationError(f"Failed to parse CSV file {filename}: {str(e)}")
        
        if df.empty:
            raise FileValidationError(f"CSV file {filename} contains no data")
        
        return df
    
    def load_excel_file(self, file_content: bytes, filename: str) -> Dict[str, pd.DataFrame]:
        """
        Load Excel file content into pandas DataFrames.
        
        Args:
            file_content: Raw Excel file content as bytes
            filename: Original filename for error reporting
            
        Returns:
            Dictionary mapping sheet names to pandas DataFrames
            
        Raises:
            FileValidationError: If Excel parsing fails
        """
        try:
            # Use BytesIO to read Excel from memory
            excel_file = pd.ExcelFile(io.BytesIO(file_content))
            
            if not excel_file.sheet_names:
                raise FileValidationError(f"Excel file {filename} contains no sheets")
            
            sheets = {}
            for sheet_name in excel_file.sheet_names:
                try:
                    df = pd.read_excel(excel_file, sheet_name=sheet_name)
                    if not df.empty:
                        sheets[sheet_name] = df
                except Exception as e:
                    logger.warning(f"Failed to read sheet '{sheet_name}' from {filename}: {str(e)}")
                    continue
            
            if not sheets:
                raise FileValidationError(f"Excel file {filename} contains no readable data")
            
            return sheets
            
        except Exception as e:
            if isinstance(e, FileValidationError):
                raise
            raise FileValidationError(f"Failed to parse Excel file {filename}: {str(e)}")
    
    def load_file(self, file_content: bytes, filename: str) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
        """
        Load file content based on detected type.
        
        Args:
            file_content: Raw file content as bytes
            filename: Original filename
            
        Returns:
            For CSV: pandas DataFrame
            For Excel: Dictionary mapping sheet names to DataFrames
            
        Raises:
            FileValidationError: If file processing fails
        """
        try:
            # Detect file type
            file_type = self.detect_file_type(file_content, filename)
            
            # Validate file content
            self.validate_file_content(file_content, file_type)
            
            # Load based on type
            if file_type == FileType.CSV:
                return self.load_csv_file(file_content, filename)
            elif file_type == FileType.EXCEL:
                return self.load_excel_file(file_content, filename)
            else:
                raise FileValidationError(f"Unsupported file type for {filename}")
                
        except Exception as e:
            if isinstance(e, (FileValidationError, DataSourceError)):
                raise
            logger.error(f"Unexpected error loading file {filename}: {str(e)}")
            raise DataSourceError(f"Failed to load file {filename}: {str(e)}")
    
    def encrypt_credentials(self, credentials: Dict[str, Any]) -> str:
        """
        Encrypt database credentials for secure storage.
        
        Args:
            credentials: Dictionary containing database credentials
            
        Returns:
            Encrypted credentials as base64 string
            
        Note: This method is deprecated. Use store_secure_credentials instead.
        """
        logger.warning("encrypt_credentials is deprecated. Use store_secure_credentials instead.")
        credentials_json = json.dumps(credentials)
        encrypted_data = self._cipher.encrypt(credentials_json.encode())
        return base64.b64encode(encrypted_data).decode()
    
    def decrypt_credentials(self, encrypted_credentials: str) -> Dict[str, Any]:
        """
        Decrypt database credentials.
        
        Args:
            encrypted_credentials: Base64 encoded encrypted credentials
            
        Returns:
            Dictionary containing decrypted credentials
            
        Note: This method is deprecated. Use retrieve_secure_credentials instead.
        """
        logger.warning("decrypt_credentials is deprecated. Use retrieve_secure_credentials instead.")
        try:
            encrypted_data = base64.b64decode(encrypted_credentials.encode())
            decrypted_data = self._cipher.decrypt(encrypted_data)
            return json.loads(decrypted_data.decode())
        except Exception as e:
            raise DataSourceError(f"Failed to decrypt credentials: {str(e)}")
    
    def store_secure_credentials(self, credential_id: str, db_type: DatabaseType,
                               credentials: Dict[str, Any]) -> str:
        """
        Store database credentials securely using the credential manager.
        
        Args:
            credential_id: Unique identifier for the credential
            db_type: Type of database
            credentials: Dictionary containing database credentials
            
        Returns:
            Credential ID for future retrieval
            
        Raises:
            CredentialError: If credential storage fails
        """
        try:
            # Store credentials with read-only access level
            stored_id = self._credential_manager.store_credential(
                credential_id=credential_id,
                credential_type=CredentialType.DATABASE,
                credentials=credentials,
                access_level=AccessLevel.READ_ONLY,
                metadata={'database_type': db_type.value}
            )
            
            # Associate with current session
            self._session_manager.add_credential_to_session(self._session_id, stored_id)
            
            return stored_id
            
        except Exception as e:
            error_msg = f"Failed to store credentials securely: {str(e)}"
            logger.error(error_msg)
            raise CredentialError(error_msg)
    
    def retrieve_secure_credentials(self, credential_id: str) -> Dict[str, Any]:
        """
        Retrieve database credentials securely using the credential manager.
        
        Args:
            credential_id: ID of the credential to retrieve
            
        Returns:
            Dictionary containing decrypted credentials
            
        Raises:
            CredentialError: If credential retrieval fails
        """
        try:
            return self._credential_manager.retrieve_credential(
                credential_id=credential_id,
                requester_id=self._session_id
            )
        except Exception as e:
            error_msg = f"Failed to retrieve credentials securely: {str(e)}"
            logger.error(error_msg)
            raise CredentialError(error_msg)
    
    def create_connection_string(self, db_type: DatabaseType, credentials: Dict[str, Any]) -> str:
        """
        Create database connection string from credentials.
        
        Args:
            db_type: Type of database (PostgreSQL or Snowflake)
            credentials: Database connection credentials
            
        Returns:
            SQLAlchemy connection string
            
        Raises:
            DatabaseConnectionError: If required credentials are missing
        """
        try:
            if db_type == DatabaseType.POSTGRESQL:
                required_fields = ['host', 'port', 'database', 'username', 'password']
                for field in required_fields:
                    if field not in credentials:
                        raise DatabaseConnectionError(f"Missing required field: {field}")
                
                return (f"postgresql://{credentials['username']}:{credentials['password']}"
                       f"@{credentials['host']}:{credentials['port']}/{credentials['database']}")
            
            elif db_type == DatabaseType.SNOWFLAKE:
                required_fields = ['account', 'username', 'password', 'database']
                for field in required_fields:
                    if field not in credentials:
                        raise DatabaseConnectionError(f"Missing required field: {field}")
                
                warehouse = credentials.get('warehouse', '')
                schema = credentials.get('schema', 'public')
                
                conn_str = (f"snowflake://{credentials['username']}:{credentials['password']}"
                           f"@{credentials['account']}/{credentials['database']}/{schema}")
                
                if warehouse:
                    conn_str += f"?warehouse={warehouse}"
                
                return conn_str
            
            else:
                raise DatabaseConnectionError(f"Unsupported database type: {db_type}")
                
        except Exception as e:
            if isinstance(e, DatabaseConnectionError):
                raise
            raise DatabaseConnectionError(f"Failed to create connection string: {str(e)}")
    
    def connect_database(self, db_type: DatabaseType, credentials: Dict[str, Any], 
                        connection_id: Optional[str] = None, 
                        store_credentials: bool = True) -> str:
        """
        Establish a secure read-only database connection.
        
        Args:
            db_type: Type of database to connect to
            credentials: Database connection credentials
            connection_id: Optional identifier for the connection
            store_credentials: Whether to store credentials securely
            
        Returns:
            Connection identifier for future use
            
        Raises:
            DatabaseConnectionError: If connection fails
            AccessControlError: If security validation fails
        """
        try:
            # Store credentials securely if requested
            if store_credentials:
                cred_id = f"db_cred_{connection_id or len(self._connections)}"
                self.store_secure_credentials(cred_id, db_type, credentials)
            
            # Create connection string
            connection_string = self.create_connection_string(db_type, credentials)
            
            # Create SQLAlchemy engine with read-only configuration
            engine_kwargs = {
                'pool_pre_ping': True,
                'pool_recycle': 3600,  # Recycle connections after 1 hour
                'echo': False
            }
            
            # Add read-only configuration for PostgreSQL
            if db_type == DatabaseType.POSTGRESQL:
                engine_kwargs['connect_args'] = {
                    'options': '-c default_transaction_read_only=on'
                }
            
            engine = create_engine(connection_string, **engine_kwargs)
            
            # Enforce read-only access
            engine = self._access_controller.enforce_read_only_connection(
                engine, db_type.value
            )
            
            # Test the connection
            with engine.connect() as conn:
                if db_type == DatabaseType.POSTGRESQL:
                    conn.execute(text("SELECT 1"))
                elif db_type == DatabaseType.SNOWFLAKE:
                    conn.execute(text("SELECT CURRENT_VERSION()"))
            
            # Generate connection ID if not provided
            if connection_id is None:
                connection_id = f"{db_type.value}_{len(self._connections)}"
            
            # Store the connection
            self._connections[connection_id] = engine
            
            # Register with access controller for monitoring
            self._access_controller.register_connection(
                connection_id, engine, AccessLevel.READ_ONLY
            )
            
            # Log the data operation
            self._persistence_controller.log_data_operation(
                operation_type='connect',
                data_description=f'{db_type.value} database connection',
                operator_id=self._session_id,
                details={'connection_id': connection_id}
            )
            
            logger.info(f"Successfully established secure {db_type.value} connection: {connection_id}")
            return connection_id
            
        except (CredentialError, AccessControlError) as e:
            # Re-raise security errors
            raise
        except SQLAlchemyError as e:
            error_msg = f"Database connection failed: {str(e)}"
            logger.error(error_msg)
            raise DatabaseConnectionError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error connecting to database: {str(e)}"
            logger.error(error_msg)
            raise DatabaseConnectionError(error_msg)
    
    def validate_connection(self, connection_id: str) -> bool:
        """
        Validate that a database connection is still active.
        
        Args:
            connection_id: Identifier of the connection to validate
            
        Returns:
            True if connection is valid, False otherwise
        """
        if connection_id not in self._connections:
            return False
        
        try:
            engine = self._connections[connection_id]
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.warning(f"Connection {connection_id} validation failed: {str(e)}")
            return False
    
    def list_tables(self, connection_id: str) -> List[TableInfo]:
        """
        List all tables available in the connected database.
        
        Args:
            connection_id: Identifier of the database connection
            
        Returns:
            List of TableInfo objects describing available tables
            
        Raises:
            DatabaseConnectionError: If connection is invalid or query fails
        """
        if connection_id not in self._connections:
            raise DatabaseConnectionError(f"Connection {connection_id} not found")
        
        try:
            engine = self._connections[connection_id]
            tables = []
            
            with engine.connect() as conn:
                # Get database type from connection string
                db_url = str(engine.url)
                
                if 'postgresql' in db_url:
                    # PostgreSQL query to list tables
                    query = text("""
                        SELECT 
                            schemaname as schema_name,
                            tablename as table_name,
                            NULL as row_count
                        FROM pg_tables 
                        WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
                        ORDER BY schemaname, tablename
                    """)
                    
                elif 'snowflake' in db_url:
                    # Snowflake query to list tables
                    query = text("""
                        SHOW TABLES
                    """)
                
                else:
                    raise DatabaseConnectionError("Unsupported database type for table listing")
                
                result = conn.execute(query)
                
                if 'postgresql' in db_url:
                    for row in result:
                        tables.append(TableInfo(
                            name=row.table_name,
                            schema=row.schema_name,
                            row_count=row.row_count
                        ))
                elif 'snowflake' in db_url:
                    # Snowflake SHOW TABLES returns different column names
                    for row in result:
                        tables.append(TableInfo(
                            name=row[1],  # table name is in second column
                            schema=row[2] if len(row) > 2 else None,  # schema in third column
                            row_count=None
                        ))
            
            return tables
            
        except SQLAlchemyError as e:
            error_msg = f"Failed to list tables for connection {connection_id}: {str(e)}"
            logger.error(error_msg)
            raise DatabaseConnectionError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error listing tables: {str(e)}"
            logger.error(error_msg)
            raise DatabaseConnectionError(error_msg)
    
    def sample_data(self, connection_id: str, table_name: str, 
                   schema: Optional[str] = None, limit: int = 1000) -> pd.DataFrame:
        """
        Sample data from a database table with security validation.
        
        Args:
            connection_id: Identifier of the database connection
            table_name: Name of the table to sample
            schema: Optional schema name
            limit: Maximum number of rows to sample
            
        Returns:
            pandas DataFrame containing sampled data
            
        Raises:
            DatabaseConnectionError: If connection is invalid or query fails
            AccessControlError: If query validation fails
        """
        if connection_id not in self._connections:
            raise DatabaseConnectionError(f"Connection {connection_id} not found")
        
        try:
            engine = self._connections[connection_id]
            
            # Build table reference
            if schema:
                table_ref = f'"{schema}"."{table_name}"'
            else:
                table_ref = f'"{table_name}"'
            
            # Create sample query
            query_text = f"SELECT * FROM {table_ref} LIMIT {limit}"
            
            # Validate query with access controller
            self._access_controller.validate_query(connection_id, query_text)
            
            query = text(query_text)
            
            with engine.connect() as conn:
                df = pd.read_sql(query, conn)
            
            # Log the data operation
            self._persistence_controller.log_data_operation(
                operation_type='read',
                data_description=f'Sample from {table_ref} ({len(df)} rows)',
                operator_id=self._session_id,
                details={
                    'connection_id': connection_id,
                    'table_name': table_name,
                    'schema': schema,
                    'rows_returned': len(df)
                }
            )
            
            return df
            
        except AccessControlError as e:
            # Re-raise access control errors
            raise
        except SQLAlchemyError as e:
            error_msg = f"Failed to sample data from {table_name}: {str(e)}"
            logger.error(error_msg)
            raise DatabaseConnectionError(error_msg)
        except Exception as e:
            error_msg = f"Unexpected error sampling data: {str(e)}"
            logger.error(error_msg)
            raise DatabaseConnectionError(error_msg)
    
    def close_connection(self, connection_id: str) -> None:
        """
        Close and remove a database connection with security cleanup.
        
        Args:
            connection_id: Identifier of the connection to close
        """
        if connection_id in self._connections:
            try:
                # Unregister from access controller
                self._access_controller.unregister_connection(connection_id)
                
                # Close the connection
                self._connections[connection_id].dispose()
                del self._connections[connection_id]
                
                # Log the operation
                self._persistence_controller.log_data_operation(
                    operation_type='disconnect',
                    data_description=f'Database connection {connection_id}',
                    operator_id=self._session_id,
                    details={'connection_id': connection_id}
                )
                
                logger.info(f"Closed connection: {connection_id}")
            except Exception as e:
                logger.error(f"Error closing connection {connection_id}: {str(e)}")
    
    def close_all_connections(self) -> None:
        """Close all active database connections with security cleanup."""
        for connection_id in list(self._connections.keys()):
            self.close_connection(connection_id)
    
    def cleanup_session(self) -> None:
        """
        Clean up the current session and all associated resources.
        
        This method should be called when the session ends to ensure
        proper cleanup of credentials and temporary data.
        """
        try:
            # Close all connections
            self.close_all_connections()
            
            # Clean up the session
            self._session_manager.cleanup_session(self._session_id, self._credential_manager)
            
            logger.info(f"Session cleanup completed: {self._session_id}")
            
        except Exception as e:
            logger.error(f"Error during session cleanup: {str(e)}")
    
    def request_data_persistence(self, data_description: str, data_size: Optional[int] = None) -> str:
        """
        Request permission to persist data.
        
        Args:
            data_description: Description of the data to be persisted
            data_size: Optional size of the data in bytes
            
        Returns:
            Request ID for tracking the permission
        """
        request_id = f"persist_{self._session_id}_{len(self._persistence_controller._persistence_requests)}"
        
        return self._persistence_controller.request_persistence_permission(
            request_id=request_id,
            data_description=data_description,
            requester_id=self._session_id,
            data_size=data_size
        )
    
    def is_persistence_allowed(self, request_id: str) -> bool:
        """
        Check if data persistence is allowed for a request.
        
        Args:
            request_id: ID of the persistence request
            
        Returns:
            True if persistence is allowed, False otherwise
        """
        return self._persistence_controller.is_persistence_allowed(request_id)
    
    def get_connection_info(self, connection_id: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a database connection including security stats.
        
        Args:
            connection_id: Identifier of the connection
            
        Returns:
            Dictionary with connection information or None if not found
        """
        if connection_id not in self._connections:
            return None
        
        engine = self._connections[connection_id]
        base_info = {
            'connection_id': connection_id,
            'database_type': str(engine.url).split('://')[0],
            'is_valid': self.validate_connection(connection_id)
        }
        
        # Add security statistics
        security_stats = self._access_controller.get_connection_stats(connection_id)
        if security_stats:
            base_info.update(security_stats)
        
        return base_info
    
    def get_session_info(self) -> Dict[str, Any]:
        """
        Get information about the current session.
        
        Returns:
            Dictionary with session information
        """
        session_info = self._session_manager.get_session_info(self._session_id)
        if session_info:
            session_info['active_connections'] = len(self._connections)
            session_info['connection_ids'] = list(self._connections.keys())
        
        return session_info or {}
    
    def get_security_audit_log(self, start_time: Optional[str] = None,
                              end_time: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get security audit log for the current session.
        
        Args:
            start_time: Optional start time filter (ISO format)
            end_time: Optional end time filter (ISO format)
            
        Returns:
            List of audit log entries
        """
        from datetime import datetime
        
        start_dt = datetime.fromisoformat(start_time) if start_time else None
        end_dt = datetime.fromisoformat(end_time) if end_time else None
        
        return self._persistence_controller.get_audit_log(start_dt, end_dt)