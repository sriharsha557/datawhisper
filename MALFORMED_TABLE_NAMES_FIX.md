# Fix for Malformed Table Names in Entity-Aware Modeling

## Issue

The dimensional modeling system was generating malformed table names like:
- `Metricframe_Operational_Modelfact`
- `Metricframe_Operational_Model_Dimensiondimension`

These names appeared when the entity-aware modeling feature was used with datasets that had source table names containing underscores or long names.

## Root Cause

The issue was in the `_create_fact_table_from_entity()` and `_create_dimension_from_entity()` methods in `backend/app/services/modeling_engine.py`.

### Problem 1: Source Table Names Used as Entity Names

When columns didn't have proper `business_context` in the enhanced metadata, the system would sometimes use the source table name (e.g., "Metricframe_Operational_Model") as the entity name instead of a proper business entity name (e.g., "Customer", "Product", "Sales").

### Problem 2: Malformed Table Name Suffixes

The methods were creating table names with spaces:
- `f"{entity_name} Fact Table"` → "Metricframe_Operational_Model Fact Table"
- `f"{entity_name} Dimension"` → "Metricframe_Operational_Model Dimension"

When these names were processed later (spaces removed), they became malformed:
- "Metricframe_Operational_ModelFactTable" → "Metricframe_Operational_Modelfact"
- "Metricframe_Operational_ModelDimension" → "Metricframe_Operational_Model_Dimensiondimension"

## Solution

### 1. Filter Out Source Table Names

Added validation to skip entity names that look like source table names:

```python
# Skip if entity name looks like a source table name (contains underscores or is too long)
if '_' in entity_name or len(entity_name) > 20:
    logger.warning(f"Skipping fact table creation for entity '{entity_name}' - appears to be a source table name")
    return None
```

This prevents the system from creating fact/dimension tables when the entity name is actually a source table name.

### 2. Use Clean Table Name Format

Changed the table naming convention to use underscores instead of spaces:

**Before:**
```python
table_name = f"{entity_name} Fact Table"
dimension_name = f"{entity_name} Dimension"
```

**After:**
```python
table_name = f"{entity_name}_Fact"
dimension_name = f"{entity_name}_Dim"
```

This creates clean, consistent table names like:
- `Customer_Fact`
- `Product_Dim`
- `Sales_Fact`

## Files Modified

1. `backend/app/services/modeling_engine.py`
   - Updated `_create_fact_table_from_entity()` method
   - Updated `_create_dimension_from_entity()` method

## Testing

Created comprehensive test to verify the fix:

**File:** `backend/test_table_name_fix.py`

The test:
1. Creates a DataProfile with a problematic source name ("Metricframe_Operational_Model")
2. Generates modeling suggestions using entity-aware modeling
3. Verifies that no malformed table names are generated
4. Checks that source table names don't appear in entity names
5. Validates proper suffix formatting

**Test Results:**
```
✓ Generated 1 fact tables and 0 dimensions
✓ No malformed table names detected
✓ All existing tests still pass
```

## Impact

- **Positive:** Clean, professional table names that follow naming conventions
- **Positive:** Better filtering of inappropriate entity names
- **Positive:** More maintainable and predictable table naming
- **No Breaking Changes:** Existing functionality preserved, all tests pass

## Example Output

### Before Fix:
- `Metricframe_Operational_Modelfact`
- `Metricframe_Operational_Model_Dimensiondimension`

### After Fix:
- `Metrics_Fact` (when entity is properly identified as "Metrics")
- `Customer_Dim` (when entity is properly identified as "Customer")
- No suggestions (when entity name is actually a source table name)

## Related Requirements

This fix addresses:
- Requirement 6: Entity-Aware Relationship Detection
- Requirement 7: Relationship Validation
- General code quality and naming conventions

## Date

January 18, 2026
