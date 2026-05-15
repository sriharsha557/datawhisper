# Design Document: Analytics Wireframe Studio

## Overview

The Analytics Wireframe Studio is a web-based prototyping tool that enables rapid validation of analytics requirements through automated dimensional modeling and KPI preview. The system follows a layered architecture with clear separation between data ingestion, analysis, modeling, and visualization components.

The core design philosophy emphasizes human-in-the-loop automation, where the system provides intelligent suggestions while maintaining user control over critical modeling decisions. This approach ensures that business users can understand and validate the modeling choices without being overwhelmed by technical complexity.

## Architecture

The system follows a three-tier architecture with a Python backend, React frontend, and DuckDB for in-memory analytics processing.

```mermaid
graph TB
    subgraph "Frontend Layer"
        UI[React UI]
        VIZ[Visualization Components]
    end
    
    subgraph "Backend Layer"
        API[FastAPI REST API]
        PROF[Data Profiler]
        MODEL[Modeling Engine]
        KPI[KPI Calculator]
    end
    
    subgraph "Data Layer"
        DUCK[DuckDB In-Memory]
        CONN[Connection Manager]
        CACHE[Data Cache]
    end
    
    subgraph "External Sources"
        CSV[CSV Files]
        EXCEL[Excel Files]
        PG[PostgreSQL]
        SF[Snowflake]
    end
    
    UI --> API
    VIZ --> API
    API --> PROF
    API --> MODEL
    API --> KPI
    PROF --> DUCK
    MODEL --> DUCK
    KPI --> DUCK
    CONN --> CSV
    CONN --> EXCEL
    CONN --> PG
    CONN --> SF
    CONN --> DUCK
```

### Technology Stack

**Backend:**
- **FastAPI**: REST API framework for high-performance async operations
- **SQLAlchemy**: Database abstraction layer for multi-source connectivity
- **DuckDB**: In-memory analytical database for fast query processing
- **Pandas**: Data manipulation and profiling operations
- **Pydantic**: Data validation and serialization

**Frontend:**
- **React**: Component-based UI framework
- **TypeScript**: Type-safe JavaScript for robust frontend development
- **Chart.js**: Lightweight visualization library for preview charts
- **Tailwind CSS**: Utility-first CSS framework for responsive design

**Data Processing:**
- **DuckDB**: Primary analytical engine for in-memory processing
- **SQLAlchemy**: Multi-database connectivity abstraction
- **Polars**: High-performance data processing for large datasets

## Components and Interfaces

### Data Source Manager

The Data Source Manager handles connections to various data sources and provides a unified interface for data access.

```python
class DataSourceManager:
    def connect_database(self, connection_string: str, source_type: DatabaseType) -> Connection
    def load_file(self, file_path: str, file_type: FileType) -> DataFrame
    def list_tables(self, connection: Connection) -> List[TableInfo]
    def sample_data(self, source: DataSource, limit: int = 1000) -> DataFrame
```

**Key Features:**
- Secure credential management with encryption at rest
- Read-only database connections to prevent accidental modifications
- Automatic file format detection and parsing
- Connection pooling for database sources
- Data sampling for large datasets to improve performance

### Data Profiler

The Data Profiler analyzes datasets to extract metadata and statistical information needed for dimensional modeling.

```python
class DataProfiler:
    def profile_dataset(self, data: DataFrame) -> DataProfile
    def detect_column_types(self, data: DataFrame) -> Dict[str, ColumnType]
    def calculate_cardinality(self, data: DataFrame) -> Dict[str, CardinalityInfo]
    def identify_date_columns(self, data: DataFrame) -> List[str]
    def analyze_null_patterns(self, data: DataFrame) -> Dict[str, float]
```

**Profiling Capabilities:**
- **Type Detection**: Automatic identification of numeric, categorical, date, and text columns
- **Cardinality Analysis**: Classification of columns as high, medium, or low cardinality
- **Null Pattern Analysis**: Identification of missing data patterns and percentages
- **Date Recognition**: Detection of date/timestamp columns with format identification
- **Statistical Summary**: Basic statistics for numeric columns (min, max, mean, std)

### Modeling Engine

The Modeling Engine suggests dimensional models based on data profiling results and user input.

```python
class ModelingEngine:
    def suggest_fact_tables(self, profile: DataProfile) -> List[FactTableSuggestion]
    def suggest_dimensions(self, profile: DataProfile) -> List[DimensionSuggestion]
    def detect_relationships(self, tables: List[DataFrame]) -> List[Relationship]
    def validate_grain(self, fact_table: FactTable, grain: List[str]) -> ValidationResult
    def generate_star_schema(self, model: DimensionalModel) -> StarSchema
```

**Modeling Logic:**
- **Fact Table Detection**: Identifies tables with numeric measures and transaction-like patterns
- **Dimension Identification**: Recognizes lookup tables and categorical attributes
- **Relationship Discovery**: Detects foreign key relationships through value matching
- **Grain Validation**: Ensures fact table grain is properly defined and consistent
- **Schema Generation**: Creates logical star schema with proper relationships

### KPI Calculator

The KPI Calculator manages metric definitions and performs calculations against the dimensional model.

```python
class KPICalculator:
    def suggest_basic_kpis(self, fact_table: FactTable) -> List[KPISuggestion]
    def define_custom_kpi(self, definition: KPIDefinition) -> KPI
    def calculate_kpi(self, kpi: KPI, filters: Dict[str, Any]) -> KPIResult
    def refresh_calculations(self, model: DimensionalModel) -> None
```

**KPI Features:**
- **Automatic Suggestions**: Basic aggregations (COUNT, SUM, AVG) for numeric measures
- **Custom Definitions**: Support for complex calculations with multiple measures
- **Filter Support**: Dynamic filtering by dimensional attributes
- **Performance Optimization**: Cached calculations with incremental refresh

### Visualization Layer

The Visualization Layer provides preview capabilities for reports and dashboards.

```python
class VisualizationEngine:
    def render_table(self, data: DataFrame, config: TableConfig) -> TableVisualization
    def render_chart(self, data: DataFrame, chart_type: ChartType) -> ChartVisualization
    def apply_filters(self, visualization: Visualization, filters: FilterSet) -> Visualization
    def export_preview(self, visualizations: List[Visualization]) -> PreviewReport
```

**Visualization Capabilities:**
- **Chart Types**: Tables, bar charts, line charts, and basic pivot tables
- **Interactive Filtering**: Dynamic filtering by dimensional attributes
- **Responsive Design**: Charts adapt to different screen sizes
- **Export Options**: Preview reports in PDF or image formats

## Data Models

### Core Data Structures

```python
@dataclass
class DataProfile:
    source_info: SourceInfo
    column_profiles: Dict[str, ColumnProfile]
    row_count: int
    data_quality_score: float
    profiling_timestamp: datetime

@dataclass
class ColumnProfile:
    name: str
    data_type: ColumnType
    cardinality: int
    null_percentage: float
    unique_values: List[Any]
    statistics: Optional[ColumnStatistics]

@dataclass
class DimensionalModel:
    fact_tables: List[FactTable]
    dimensions: List[Dimension]
    relationships: List[Relationship]
    grain_definitions: Dict[str, List[str]]

@dataclass
class FactTable:
    name: str
    measures: List[Measure]
    foreign_keys: List[ForeignKey]
    grain: List[str]
    source_table: str

@dataclass
class Dimension:
    name: str
    attributes: List[Attribute]
    primary_key: str
    source_table: str
    dimension_type: DimensionType
```

### Database Schema

The system uses DuckDB for in-memory processing with the following logical schema:

```sql
-- Metadata tables for tracking models and KPIs
CREATE TABLE data_sources (
    id UUID PRIMARY KEY,
    name VARCHAR,
    source_type VARCHAR,
    connection_info JSON,
    created_at TIMESTAMP
);

CREATE TABLE dimensional_models (
    id UUID PRIMARY KEY,
    name VARCHAR,
    source_id UUID REFERENCES data_sources(id),
    model_definition JSON,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE kpi_definitions (
    id UUID PRIMARY KEY,
    model_id UUID REFERENCES dimensional_models(id),
    name VARCHAR,
    calculation_logic JSON,
    created_at TIMESTAMP
);
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following properties have been identified as testable and non-redundant:

### Property 1: File Parsing Consistency
*For any* valid CSV or Excel file, parsing and loading should result in a dataset where the number of columns matches the source file structure and all data types are preserved or appropriately converted.
**Validates: Requirements 1.1, 1.2**

### Property 2: Database Connection Validation
*For any* valid database credentials (Postgres or Snowflake), establishing a connection should successfully list all available tables/schemas without modifying any data.
**Validates: Requirements 1.3, 1.4**

### Property 3: Error Handling Stability
*For any* invalid input (malformed files, bad credentials, oversized datasets), the system should return descriptive error messages while maintaining system stability and not crashing.
**Validates: Requirements 1.5, 7.4**

### Property 4: Data Profiling Accuracy
*For any* loaded dataset, the data profiler should correctly identify column types, calculate exact null percentages, and classify cardinality levels based on the actual data characteristics.
**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

### Property 5: Sample Data Consistency
*For any* dataset, the sample preview should contain exactly min(100, dataset_size) rows and preserve the original column structure and data types.
**Validates: Requirements 2.5**

### Property 6: Dimensional Model Suggestions
*For any* profiled dataset, the modeling engine should suggest fact tables for tables with numeric measures and transaction patterns, and dimension tables for tables with categorical attributes and lookup characteristics.
**Validates: Requirements 3.1, 3.2, 3.3**

### Property 7: User Override Authority
*For any* automated suggestion, user manual overrides should take precedence over system suggestions and be reflected in the final dimensional model.
**Validates: Requirements 3.4**

### Property 8: Grain Definition Enforcement
*For any* fact table in a dimensional model, the system should require explicit grain definition before allowing the model to be finalized.
**Validates: Requirements 3.5**

### Property 9: Star Schema Structure
*For any* completed dimensional model, the generated star schema should have proper relationships between fact tables and dimensions, with all foreign keys correctly mapped.
**Validates: Requirements 3.6**

### Property 10: KPI Suggestion Completeness
*For any* fact table with numeric measures, the system should suggest basic KPIs (count, sum, average) for all applicable numeric columns.
**Validates: Requirements 4.1**

### Property 11: KPI Binding Integrity
*For any* defined KPI, it should be correctly bound to its source fact table and measures, with the binding preserved through model changes.
**Validates: Requirements 4.2, 4.3**

### Property 12: KPI Definition Completeness
*For any* displayed KPI, the definition should include calculation logic, data sources, and all necessary metadata for user understanding.
**Validates: Requirements 4.4**

### Property 13: Visualization Rendering
*For any* defined KPI with data, the visualization layer should be able to render it in all supported chart formats (table, bar chart, line chart).
**Validates: Requirements 5.1**

### Property 14: Filter Functionality
*For any* dimensional model with defined dimensions, filtering and grouping operations should work correctly across all dimensional attributes.
**Validates: Requirements 5.2**

### Property 15: Visualization Refresh
*For any* change to the underlying dimensional model, visualizations should automatically refresh to reflect the updates.
**Validates: Requirements 5.3**

### Property 16: Credential Security
*For any* database credentials provided to the system, they should be stored using encryption and never exposed in plain text.
**Validates: Requirements 6.1**

### Property 17: Read-Only Database Access
*For any* database connection established by the system, it should have read-only permissions and be unable to modify source data.
**Validates: Requirements 6.2**

### Property 18: Data Persistence Control
*For any* data processing operation, data should not be persisted to permanent storage unless explicitly requested by the user.
**Validates: Requirements 6.3**

### Property 19: Access Control
*For any* unauthorized access attempt, the system should deny access, log the attempt, and maintain security without system compromise.
**Validates: Requirements 6.4**

### Property 20: Session Cleanup
*For any* ended user session, all cached credentials and temporary data should be completely cleared from system memory.
**Validates: Requirements 6.5**

### Property 21: Human-in-the-Loop Control
*For any* automated suggestion or decision point, users should be able to review, modify, or override the system's recommendations.
**Validates: Requirements 8.3**

### Property 22: Actionable Error Messages
*For any* error condition, the system should provide error messages that include specific guidance on how to resolve the issue.
**Validates: Requirements 8.4**

<function_calls>
<invoke name="prework">
<parameter name="featureName">analytics-wireframe-studio

## Error Handling

The system implements comprehensive error handling across all layers to ensure stability and provide meaningful feedback to users.

### Data Source Errors
- **Connection Failures**: Invalid credentials or network issues result in descriptive error messages with suggested remediation steps
- **File Format Errors**: Malformed CSV/Excel files are handled gracefully with specific error details about the parsing failure
- **Permission Errors**: Insufficient database permissions are detected and reported with clear guidance

### Data Processing Errors
- **Memory Limitations**: Large datasets that exceed system capacity trigger automatic sampling suggestions
- **Type Conversion Errors**: Data type mismatches during profiling are logged and handled with fallback strategies
- **Schema Validation Errors**: Invalid dimensional models are rejected with specific validation failure details

### User Interface Errors
- **Input Validation**: All user inputs are validated client-side and server-side with immediate feedback
- **Session Management**: Expired sessions are handled gracefully with automatic cleanup and re-authentication prompts
- **Concurrent Access**: Multiple users accessing the same resources are managed through proper locking mechanisms

### Recovery Strategies
- **Graceful Degradation**: System continues operating with reduced functionality when non-critical components fail
- **Automatic Retry**: Transient network or database errors trigger automatic retry with exponential backoff
- **State Preservation**: User work is preserved across system errors to prevent data loss

## Testing Strategy

The testing strategy employs a dual approach combining unit tests for specific scenarios and property-based tests for comprehensive validation across all inputs.

### Unit Testing Approach
Unit tests focus on specific examples, edge cases, and integration points:

- **Component Integration**: Test interactions between data profiler, modeling engine, and visualization components
- **Edge Cases**: Handle empty datasets, single-column files, and boundary conditions
- **Error Conditions**: Verify proper error handling for invalid inputs and system failures
- **User Workflows**: Test complete user journeys from data upload to visualization

### Property-Based Testing Approach
Property-based tests validate universal properties across randomized inputs:

- **Minimum 100 iterations** per property test to ensure comprehensive coverage
- **Smart generators** that create realistic test data within valid input domains
- **Invariant validation** to ensure system properties hold across all valid inputs
- **Round-trip testing** for serialization/deserialization operations

### Testing Framework Configuration
- **Backend**: pytest with Hypothesis for property-based testing
- **Frontend**: Jest with fast-check for JavaScript property testing
- **Integration**: Playwright for end-to-end user workflow testing
- **Performance**: Custom benchmarks for profiling and KPI calculation performance

### Test Organization
Each property test must reference its corresponding design document property:
- **Tag format**: `Feature: analytics-wireframe-studio, Property {number}: {property_text}`
- **Requirements traceability**: Each test links back to specific requirements
- **Coverage tracking**: Ensure all testable acceptance criteria have corresponding tests

### Continuous Integration
- **Automated test execution** on all code changes
- **Property test failure analysis** with counterexample preservation
- **Performance regression detection** for critical operations
- **Security testing** for credential handling and data access controls