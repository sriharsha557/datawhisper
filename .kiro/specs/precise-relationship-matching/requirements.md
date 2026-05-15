# Requirements Document

## Introduction

The dimensional modeling system currently uses loose pattern matching for detecting relationships between fact tables and dimensions, which can result in incorrect relationships such as matching "customer_region" to "customer_id". The system needs precise column matching logic that only creates relationships when column names actually correspond to the same business entity.

## Glossary

- **System**: The dimensional modeling engine
- **Relationship**: A connection between a fact table and a dimension table via foreign key
- **Foreign_Key**: A column in a fact table that references a primary key in a dimension table
- **Primary_Key**: A unique identifier column in a dimension table
- **Pattern_Matching**: The algorithm used to identify potential foreign key relationships
- **Entity_Aware_Modeling**: Modeling approach that groups columns by business entity using enhanced metadata

## Requirements

### Requirement 1: Precise Column Name Matching

**User Story:** As a data modeler, I want relationships to be based on exact column name matches, so that I don't get incorrect relationships like "customer_region" → "customer_id".

#### Acceptance Criteria

1. WHEN detecting relationships, THE System SHALL only match columns where the foreign key pattern appears at the END of the column name or IS the exact column name
2. WHEN a pattern like "customer" is being matched, THE System SHALL match "customer_id" but NOT "customer_region"
3. WHEN a pattern is found within a column name, THE System SHALL verify it is preceded by an underscore or is at the start of the string
4. WHEN multiple patterns could match, THE System SHALL prioritize more specific patterns (e.g., "customer_id" over "customer")
5. WHEN a column name contains the pattern as a substring but not as a proper suffix, THE System SHALL NOT create a relationship

### Requirement 2: Relationship Deduplication

**User Story:** As a data architect, I want each relationship to appear only once in the schema, so that I don't have duplicate foreign key definitions.

#### Acceptance Criteria

1. WHEN detecting relationships, THE System SHALL track already-detected relationships using a unique key (from_table, from_column, to_table, to_column)
2. WHEN a relationship is found that matches an existing relationship, THE System SHALL skip adding the duplicate
3. WHEN multiple patterns could create the same relationship, THE System SHALL stop checking patterns once a match is found for a fact-dimension pair
4. WHEN the relationship detection completes, THE System SHALL log the number of duplicate relationships that were prevented
5. WHEN relationships are returned to the API, THE System SHALL apply a final deduplication check as a safety measure

### Requirement 3: Enhanced Metadata Integration

**User Story:** As a business analyst, I want the system to use enhanced metadata for relationship detection, so that relationships are based on business context rather than just naming patterns.

#### Acceptance Criteria

1. WHEN enhanced metadata is available, THE System SHALL use the "relationships" field from column metadata to identify explicit relationships
2. WHEN enhanced metadata indicates a column is a foreign key, THE System SHALL prioritize that information over pattern matching
3. WHEN business context indicates two columns represent the same entity, THE System SHALL create a relationship between them
4. WHEN enhanced metadata is not available, THE System SHALL fall back to pattern-based matching with precise rules
5. WHEN both enhanced metadata and pattern matching suggest relationships, THE System SHALL merge them without duplication

### Requirement 4: Foreign Key Pattern Hierarchy

**User Story:** As a data engineer, I want the system to check foreign key patterns in order of specificity, so that the most accurate relationships are detected first.

#### Acceptance Criteria

1. WHEN checking patterns, THE System SHALL check in this order: "{entity}_id", "{entity}id", "{entity}_key", "{entity}key", "{entity}"
2. WHEN a more specific pattern matches, THE System SHALL NOT check less specific patterns for the same fact-dimension pair
3. WHEN "{entity}_id" pattern matches, THE System SHALL assign a confidence score of 0.9
4. WHEN less specific patterns match, THE System SHALL assign a confidence score of 0.7
5. WHEN no patterns match, THE System SHALL NOT create a relationship for that fact-dimension pair

### Requirement 5: Relationship Confidence Scoring

**User Story:** As a data modeler, I want to see confidence scores for detected relationships, so that I can prioritize reviewing uncertain relationships.

#### Acceptance Criteria

1. WHEN a relationship is detected via exact pattern match ("{entity}_id"), THE System SHALL assign a confidence score of 0.9
2. WHEN a relationship is detected via less specific pattern, THE System SHALL assign a confidence score of 0.7
3. WHEN a relationship is detected via enhanced metadata, THE System SHALL assign a confidence score of 0.95
4. WHEN displaying relationships, THE System SHALL show the confidence score and reasoning for each relationship
5. WHEN confidence is below 0.6, THE System SHALL flag the relationship for user review

### Requirement 6: Entity-Aware Relationship Detection

**User Story:** As a business user, I want relationships to be detected based on business entities, so that the dimensional model reflects real business relationships.

#### Acceptance Criteria

1. WHEN enhanced metadata groups columns by business entity (customer, product, transaction), THE System SHALL detect relationships between entity groups
2. WHEN a fact table contains customer-related measures, THE System SHALL create relationships to customer dimensions
3. WHEN a fact table contains product-related measures, THE System SHALL create relationships to product dimensions
4. WHEN multiple entities are present in a single dataset, THE System SHALL create separate fact and dimension tables for each entity
5. WHEN entity grouping is complete, THE System SHALL detect relationships between the generated fact and dimension tables

### Requirement 7: Relationship Validation

**User Story:** As a data quality analyst, I want the system to validate detected relationships, so that only valid relationships are included in the schema.

#### Acceptance Criteria

1. WHEN a relationship is detected, THE System SHALL verify that both the foreign key and primary key columns exist
2. WHEN a relationship references a dimension, THE System SHALL verify that the dimension has a valid primary key
3. WHEN a relationship is created, THE System SHALL verify that the relationship type (one-to-many, many-to-one) is appropriate
4. WHEN validation fails, THE System SHALL log the validation error and exclude the relationship from the schema
5. WHEN all relationships are validated, THE System SHALL report the number of valid and invalid relationships

### Requirement 8: User Override Support

**User Story:** As a data architect, I want to manually override detected relationships, so that I can correct any incorrect automated suggestions.

#### Acceptance Criteria

1. WHEN viewing detected relationships, THE System SHALL allow users to accept, reject, or modify each relationship
2. WHEN a user rejects a relationship, THE System SHALL remove it from the schema and track the rejection
3. WHEN a user modifies a relationship, THE System SHALL update the foreign key and primary key columns accordingly
4. WHEN a user adds a manual relationship, THE System SHALL validate it and add it to the schema with a confidence score of 1.0
5. WHEN user overrides are applied, THE System SHALL recalculate the overall schema confidence score

## Non-Functional Requirements

### Performance

1. Relationship detection SHALL complete within 2 seconds for datasets with up to 50 columns
2. Deduplication logic SHALL not add more than 10% overhead to relationship detection time
3. Enhanced metadata integration SHALL not increase relationship detection time by more than 20%

### Maintainability

1. Pattern matching logic SHALL be configurable via a patterns configuration file
2. Confidence scoring thresholds SHALL be adjustable without code changes
3. Relationship detection logic SHALL be unit tested with at least 90% code coverage

### Usability

1. Relationship reasoning SHALL be clear and explain why the relationship was detected
2. Confidence scores SHALL be displayed with visual indicators (high/medium/low)
3. Invalid relationships SHALL be clearly marked with explanations of why they failed validation
