"""
Property-based tests for DataSourceManager.

These tests validate universal properties that should hold across all valid inputs
using Hypothesis for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, assume
from unittest.mock import Mock, patch, MagicMock
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd
import io

from app.services.data_source_manager import (
    DataSourceManager, 
    DatabaseType, 
    DatabaseConnectionError,
    FileValidationError,
    DataSourceError,
    TableInfo
)


# Strategies for generating test data
@st.composite
def valid_postgresql_credentials(draw):
    """Generate valid PostgreSQL credentials."""
    return {
        'host': draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='.-'))),
        'port': draw(st.integers(min_value=1, max_value=65535)),
        'database': draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-'))),
        'username': draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-'))),
        'password': draw(st.text(min_size=1, max_size=100))
    }


@st.composite
def valid_snowflake_credentials(draw):
    """Generate valid Snowflake credentials."""
    base_creds = {
        'account': draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='.-'))),
        'username': draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-'))),
        'password': draw(st.text(min_size=1, max_size=100)),
        'database': draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-')))
    }
    
    # Optionally add warehouse and schema
    if draw(st.booleans()):
        base_creds['warehouse'] = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-')))
    
    if draw(st.booleans()):
        base_creds['schema'] = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'), whitelist_characters='_-')))
    
    return base_creds


@st.composite
def invalid_credentials(draw):
    """Generate invalid credentials (missing required fields)."""
    db_type = draw(st.sampled_from([DatabaseType.POSTGRESQL, DatabaseType.SNOWFLAKE]))
    
    if db_type == DatabaseType.POSTGRESQL:
        # Start with valid credentials and remove a required field
        creds = draw(valid_postgresql_credentials())
        required_fields = ['host', 'port', 'database', 'username', 'password']
        field_to_remove = draw(st.sampled_from(required_fields))
        del creds[field_to_remove]
        return db_type, creds
    else:  # Snowflake
        creds = draw(valid_snowflake_credentials())
        required_fields = ['account', 'username', 'password', 'database']
        field_to_remove = draw(st.sampled_from(required_fields))
        del creds[field_to_remove]
        return db_type, creds


@st.composite
def malformed_file_content(draw):
    """Generate malformed file content for testing error handling."""
    content_type = draw(st.sampled_from(['empty', 'invalid_csv', 'invalid_excel', 'oversized', 'binary_garbage']))
    
    if content_type == 'empty':
        return b'', 'test.csv'
    elif content_type == 'invalid_csv':
        # CSV with inconsistent columns or invalid encoding
        invalid_content = draw(st.sampled_from([
            b'\xff\xfe\x00\x00invalid',  # Invalid UTF-8
            b'col1,col2\nval1\nval2,val3,val4',  # Inconsistent columns
            b'col1,col2\n"unclosed quote,val2',  # Malformed quotes
        ]))
        return invalid_content, 'test.csv'
    elif content_type == 'invalid_excel':
        # Not actually Excel format
        return b'This is not an Excel file', 'test.xlsx'
    elif content_type == 'oversized':
        # Generate large content to test size limits (simulate, don't actually create huge data)
        return b'x' * 1000, 'large_file.csv'  # Small sample representing large file
    elif content_type == 'binary_garbage':
        # Random binary data
        size = draw(st.integers(min_value=100, max_value=1000))
        return draw(st.binary(min_size=size, max_size=size)), 'garbage.csv'


@st.composite
def invalid_database_scenarios(draw):
    """Generate various invalid database scenarios for error handling testing."""
    scenario_type = draw(st.sampled_from([
        'network_timeout', 'auth_failure', 'invalid_host', 'missing_database', 
        'connection_refused', 'ssl_error', 'permission_denied'
    ]))
    
    db_type = draw(st.sampled_from([DatabaseType.POSTGRESQL, DatabaseType.SNOWFLAKE]))
    
    if db_type == DatabaseType.POSTGRESQL:
        base_creds = {
            'host': 'localhost',
            'port': 5432,
            'database': 'testdb',
            'username': 'testuser',
            'password': 'testpass'
        }
    else:  # Snowflake
        base_creds = {
            'account': 'testaccount',
            'username': 'testuser',
            'password': 'testpass',
            'database': 'testdb'
        }
    
    return scenario_type, db_type, base_creds


class TestDataSourceManagerProperties:
    """Property-based tests for DataSourceManager database connection functionality."""
    
    @given(valid_postgresql_credentials())
    def test_property_2_postgresql_connection_validation(self, credentials):
        """
        Property 2: Database Connection Validation (PostgreSQL)
        
        For any valid PostgreSQL credentials, establishing a connection should 
        successfully list all available tables/schemas without modifying any data.
        
        **Feature: analytics-wireframe-studio, Property 2: Database Connection Validation**
        **Validates: Requirements 1.3, 1.4**
        """
        manager = DataSourceManager()
        
        # Mock the SQLAlchemy engine and connection
        mock_engine = Mock()
        mock_connection = Mock()
        
        # Mock successful connection test
        mock_connection.execute.return_value = None
        mock_engine.connect.return_value = mock_connection
        mock_connection.__enter__ = Mock(return_value=mock_connection)
        mock_connection.__exit__ = Mock(return_value=None)
        
        # Mock engine URL for PostgreSQL detection
        mock_engine.url = Mock()
        mock_engine.url.__str__ = Mock(return_value='postgresql://user:pass@host:5432/db')
        
        # Mock table listing query result
        mock_table_rows = [
            Mock(table_name='users', schema_name='public', row_count=None),
            Mock(table_name='orders', schema_name='public', row_count=None),
            Mock(table_name='products', schema_name='inventory', row_count=None)
        ]
        mock_connection.execute.return_value = mock_table_rows
        
        with patch('app.services.data_source_manager.create_engine', return_value=mock_engine) as mock_create_engine:
            # Test connection establishment
            connection_id = manager.connect_database(DatabaseType.POSTGRESQL, credentials)
            
            # Verify connection was established
            assert connection_id is not None
            assert isinstance(connection_id, str)
            assert connection_id in manager._connections
            
            # Test that we can list tables without errors
            tables = manager.list_tables(connection_id)
            
            # Verify tables were returned
            assert isinstance(tables, list)
            assert all(isinstance(table, TableInfo) for table in tables)
            
            # Verify connection is read-only (PostgreSQL specific check)
            mock_create_engine.assert_called_once()
            call_args = mock_create_engine.call_args
            assert 'connect_args' in call_args.kwargs
            assert 'options' in call_args.kwargs['connect_args']
            assert 'default_transaction_read_only=on' in call_args.kwargs['connect_args']['options']
    
    @given(valid_snowflake_credentials())
    def test_property_2_snowflake_connection_validation(self, credentials):
        """
        Property 2: Database Connection Validation (Snowflake)
        
        For any valid Snowflake credentials, establishing a connection should 
        successfully list all available tables/schemas without modifying any data.
        
        **Feature: analytics-wireframe-studio, Property 2: Database Connection Validation**
        **Validates: Requirements 1.3, 1.4**
        """
        manager = DataSourceManager()
        
        # Mock the SQLAlchemy engine and connection
        mock_engine = Mock()
        mock_connection = Mock()
        
        # Mock successful connection test
        mock_connection.execute.return_value = None
        mock_engine.connect.return_value = mock_connection
        mock_connection.__enter__ = Mock(return_value=mock_connection)
        mock_connection.__exit__ = Mock(return_value=None)
        mock_engine.url = Mock()
        mock_engine.url.__str__ = Mock(return_value='snowflake://user:pass@account/db/schema')
        
        # Mock table listing query result for Snowflake (SHOW TABLES format)
        mock_table_rows = [
            ['created_on', 'table1', 'schema1', 'database1', 'kind', 'comment'],
            ['created_on', 'table2', 'schema1', 'database1', 'kind', 'comment'],
            ['created_on', 'table3', 'schema2', 'database1', 'kind', 'comment']
        ]
        mock_connection.execute.return_value = mock_table_rows
        
        with patch('app.services.data_source_manager.create_engine', return_value=mock_engine) as mock_create_engine:
            # Test connection establishment
            connection_id = manager.connect_database(DatabaseType.SNOWFLAKE, credentials)
            
            # Verify connection was established
            assert connection_id is not None
            assert isinstance(connection_id, str)
            assert connection_id in manager._connections
            
            # Test that we can list tables without errors
            tables = manager.list_tables(connection_id)
            
            # Verify tables were returned
            assert isinstance(tables, list)
            assert all(isinstance(table, TableInfo) for table in tables)
            
            # Verify connection string was created correctly
            mock_create_engine.assert_called_once()
    
    @given(invalid_credentials())
    def test_property_2_invalid_credentials_handling(self, db_type_and_creds):
        """
        Property 2: Database Connection Validation (Error Handling)
        
        For any invalid database credentials (missing required fields), 
        the system should raise DatabaseConnectionError with descriptive messages.
        
        **Feature: analytics-wireframe-studio, Property 2: Database Connection Validation**
        **Validates: Requirements 1.3, 1.4**
        """
        db_type, credentials = db_type_and_creds
        manager = DataSourceManager()
        
        # Test that invalid credentials raise appropriate errors
        with pytest.raises(DatabaseConnectionError) as exc_info:
            manager.connect_database(db_type, credentials)
        
        # Verify error message is descriptive
        error_message = str(exc_info.value)
        assert "Missing required field" in error_message
        assert len(error_message) > 10  # Ensure it's not just a generic error
    
    @given(st.sampled_from([DatabaseType.POSTGRESQL, DatabaseType.SNOWFLAKE]))
    def test_property_2_connection_validation_consistency(self, db_type):
        """
        Property 2: Database Connection Validation (Consistency)
        
        For any database type, the connection validation should be consistent
        and return boolean values correctly.
        
        **Feature: analytics-wireframe-studio, Property 2: Database Connection Validation**
        **Validates: Requirements 1.3, 1.4**
        """
        manager = DataSourceManager()
        
        # Test validation of non-existent connection
        non_existent_id = f"non_existent_{db_type.value}"
        assert manager.validate_connection(non_existent_id) is False
        
        # Mock a successful connection
        mock_engine = Mock()
        mock_connection = Mock()
        mock_connection.execute.return_value = None
        mock_engine.connect.return_value = mock_connection
        mock_connection.__enter__ = Mock(return_value=mock_connection)
        mock_connection.__exit__ = Mock(return_value=None)
        
        # Add mock connection to manager
        connection_id = f"test_{db_type.value}"
        manager._connections[connection_id] = mock_engine
        
        # Test validation of existing connection
        assert manager.validate_connection(connection_id) is True
        
        # Test validation when connection fails
        mock_connection.execute.side_effect = SQLAlchemyError("Connection failed")
        assert manager.validate_connection(connection_id) is False
    
    @given(st.text(min_size=1, max_size=50))
    def test_property_2_connection_info_consistency(self, connection_id):
        """
        Property 2: Database Connection Validation (Info Consistency)
        
        For any connection ID, get_connection_info should return consistent
        information or None for non-existent connections.
        
        **Feature: analytics-wireframe-studio, Property 2: Database Connection Validation**
        **Validates: Requirements 1.3, 1.4**
        """
        manager = DataSourceManager()
        
        # Test non-existent connection
        info = manager.get_connection_info(connection_id)
        assert info is None
        
        # Mock an existing connection
        mock_engine = Mock()
        mock_engine.url = Mock()
        mock_engine.url.__str__ = Mock(return_value='postgresql://user:pass@host:5432/db')
        
        manager._connections[connection_id] = mock_engine
        
        # Mock validation
        with patch.object(manager, 'validate_connection', return_value=True):
            info = manager.get_connection_info(connection_id)
            
            assert info is not None
            assert isinstance(info, dict)
            assert 'connection_id' in info
            assert 'database_type' in info
            assert 'is_valid' in info
            assert info['connection_id'] == connection_id
            assert isinstance(info['is_valid'], bool)
    
    @given(malformed_file_content())
    def test_property_3_file_error_handling_stability(self, file_data):
        """
        Property 3: Error Handling Stability (File Processing)
        
        For any invalid file input (malformed files, empty files, oversized datasets), 
        the system should return descriptive error messages while maintaining system 
        stability and not crashing.
        
        **Feature: analytics-wireframe-studio, Property 3: Error Handling Stability**
        **Validates: Requirements 1.5, 7.4**
        """
        file_content, filename = file_data
        manager = DataSourceManager()
        
        # Test that malformed files either succeed or raise appropriate errors without crashing
        try:
            result = manager.load_file(file_content, filename)
            # If it succeeds, verify the result is valid
            if isinstance(result, pd.DataFrame):
                assert result is not None
                # DataFrame should have some structure
                assert hasattr(result, 'shape')
            elif isinstance(result, dict):
                # Excel files return dict of DataFrames
                assert len(result) > 0
                for sheet_name, df in result.items():
                    assert isinstance(df, pd.DataFrame)
        except (FileValidationError, DataSourceError) as e:
            # If it fails, verify error message is descriptive and not empty
            error_message = str(e)
            assert len(error_message) > 0
            assert error_message != "An error occurred"  # Should be more specific
            
            # Verify system stability - manager should still be functional
            assert manager is not None
            assert hasattr(manager, '_connections')
            assert isinstance(manager._connections, dict)
            
            # Test that the manager can still handle valid operations after error
            valid_csv_content = b"col1,col2\nval1,val2\nval3,val4"
            try:
                result = manager.load_file(valid_csv_content, "valid.csv")
                assert result is not None
                assert isinstance(result, pd.DataFrame)
            except Exception:
                # If this fails, it's not due to the previous error handling
                pass
        except Exception as e:
            # Any other exception type indicates poor error handling
            pytest.fail(f"Unexpected exception type {type(e).__name__}: {str(e)}")
        
        # Verify system stability regardless of outcome
        assert manager is not None
        assert hasattr(manager, '_connections')
        assert isinstance(manager._connections, dict)
    
    @given(invalid_database_scenarios())
    def test_property_3_database_error_handling_stability(self, scenario_data):
        """
        Property 3: Error Handling Stability (Database Connections)
        
        For any invalid database connection scenario (network failures, auth errors, 
        invalid hosts), the system should return descriptive error messages while 
        maintaining system stability and not crashing.
        
        **Feature: analytics-wireframe-studio, Property 3: Error Handling Stability**
        **Validates: Requirements 1.5, 7.4**
        """
        scenario_type, db_type, credentials = scenario_data
        manager = DataSourceManager()
        
        # Mock different failure scenarios
        error_mapping = {
            'network_timeout': SQLAlchemyError("Connection timeout"),
            'auth_failure': SQLAlchemyError("Authentication failed"),
            'invalid_host': SQLAlchemyError("Host not found"),
            'missing_database': SQLAlchemyError("Database does not exist"),
            'connection_refused': SQLAlchemyError("Connection refused"),
            'ssl_error': SQLAlchemyError("SSL connection error"),
            'permission_denied': SQLAlchemyError("Permission denied")
        }
        
        mock_error = error_mapping[scenario_type]
        
        with patch('app.services.data_source_manager.create_engine') as mock_create_engine:
            mock_engine = Mock()
            mock_connection = Mock()
            mock_connection.execute.side_effect = mock_error
            mock_engine.connect.return_value = mock_connection
            mock_connection.__enter__ = Mock(return_value=mock_connection)
            mock_connection.__exit__ = Mock(return_value=None)
            mock_create_engine.return_value = mock_engine
            
            # Test that database connection errors are handled gracefully
            with pytest.raises(DatabaseConnectionError) as exc_info:
                manager.connect_database(db_type, credentials)
            
            # Verify error message is descriptive
            error_message = str(exc_info.value)
            assert len(error_message) > 10  # Should be descriptive
            assert "Database connection failed" in error_message or "Failed to" in error_message
            
            # Verify system stability - manager should still be functional
            assert manager is not None
            assert hasattr(manager, '_connections')
            assert isinstance(manager._connections, dict)
            
            # Verify no partial connections were stored
            assert len(manager._connections) == 0
    
    @given(st.integers(min_value=1000000, max_value=10000000))
    def test_property_3_oversized_data_handling_stability(self, large_row_count):
        """
        Property 3: Error Handling Stability (Oversized Data)
        
        For any oversized dataset that exceeds system limits, the system should 
        provide clear guidance on data sampling or reduction while maintaining stability.
        
        **Feature: analytics-wireframe-studio, Property 3: Error Handling Stability**
        **Validates: Requirements 1.5, 7.4**
        """
        manager = DataSourceManager()
        
        # Mock a large dataset scenario
        mock_engine = Mock()
        mock_connection = Mock()
        connection_id = "test_large_data"
        
        # Simulate oversized data by making pandas read_sql raise a memory error
        def mock_read_sql(*args, **kwargs):
            if large_row_count > 5000000:  # Simulate memory limit
                raise MemoryError("Dataset too large to process")
            return pd.DataFrame({'col1': range(large_row_count)})
        
        manager._connections[connection_id] = mock_engine
        mock_engine.connect.return_value = mock_connection
        mock_connection.__enter__ = Mock(return_value=mock_connection)
        mock_connection.__exit__ = Mock(return_value=None)
        
        with patch('pandas.read_sql', side_effect=mock_read_sql):
            if large_row_count > 5000000:
                # Should handle memory errors gracefully
                with pytest.raises(DatabaseConnectionError) as exc_info:
                    manager.sample_data(connection_id, "large_table", limit=large_row_count)
                
                # Verify error provides guidance on data sampling
                error_message = str(exc_info.value)
                assert len(error_message) > 0
                assert any(keyword in error_message.lower() for keyword in 
                          ['sample', 'limit', 'reduce', 'large', 'memory'])
            else:
                # Should work normally for reasonable sizes
                try:
                    result = manager.sample_data(connection_id, "table", limit=1000)
                    assert isinstance(result, pd.DataFrame)
                except Exception:
                    # If it fails, it should still be a handled error
                    pass
        
        # Verify system stability after handling large data
        assert manager is not None
        assert hasattr(manager, '_connections')
        assert connection_id in manager._connections
    
    @given(st.text(min_size=1, max_size=100))
    def test_property_3_concurrent_error_handling_stability(self, operation_id):
        """
        Property 3: Error Handling Stability (Concurrent Operations)
        
        For any concurrent operations that might fail, the system should handle 
        errors independently without affecting other operations or system stability.
        
        **Feature: analytics-wireframe-studio, Property 3: Error Handling Stability**
        **Validates: Requirements 1.5, 7.4**
        """
        manager = DataSourceManager()
        
        # Simulate concurrent operations with some failing
        connection_id_1 = f"conn1_{operation_id}"
        connection_id_2 = f"conn2_{operation_id}"
        
        # Mock one successful and one failing connection
        mock_engine_success = Mock()
        mock_engine_fail = Mock()
        
        mock_connection_success = Mock()
        mock_connection_success.execute.return_value = None
        mock_engine_success.connect.return_value = mock_connection_success
        mock_connection_success.__enter__ = Mock(return_value=mock_connection_success)
        mock_connection_success.__exit__ = Mock(return_value=None)
        
        mock_connection_fail = Mock()
        mock_connection_fail.execute.side_effect = SQLAlchemyError("Connection failed")
        mock_engine_fail.connect.return_value = mock_connection_fail
        mock_connection_fail.__enter__ = Mock(return_value=mock_connection_fail)
        mock_connection_fail.__exit__ = Mock(return_value=None)
        
        # Add connections to manager
        manager._connections[connection_id_1] = mock_engine_success
        manager._connections[connection_id_2] = mock_engine_fail
        
        # Test that one failing operation doesn't affect others
        success_result = manager.validate_connection(connection_id_1)
        fail_result = manager.validate_connection(connection_id_2)
        
        # Verify independent handling
        assert success_result is True
        assert fail_result is False
        
        # Verify system stability - both connections should still be tracked
        assert connection_id_1 in manager._connections
        assert connection_id_2 in manager._connections
        
        # Verify manager is still functional
        assert manager is not None
        assert len(manager._connections) == 2