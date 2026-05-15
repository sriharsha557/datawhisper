# Metadata Enhancement: How It Works & Multi-Sheet Support

## Quick Answer

**Does metadata enhancement happen to ALL columns in ALL tabs?**

✅ **YES** - When you click "Enhance Metadata", it processes **ALL columns from the currently active sheet/tab** that was profiled.

❌ **NO** - It does **NOT automatically process columns from other sheets/tabs** unless you explicitly profile and enhance each one separately.

---

## How Metadata Enhancement Works

### Frontend Flow (MetadataEnhancementInitiator.tsx)

1. **User clicks "Start Enhancement"** → Component initiates enhancement
2. **Optional: User provides context hints** → Business context for better AI analysis
3. **Backend analyzes the profile** → Generates metadata for all columns
4. **Results returned** → Displays enhanced metadata for all columns
5. **User can edit** → Modify any column's metadata before proceeding

### Key Code
```typescript
// frontend/src/components/MetadataEnhancement/MetadataEnhancementInitiator.tsx

const startEnhancement = useCallback(async () => {
  // Enhances metadata for the current profile
  const enhancedMetadata = await metadataApi.enhanceMetadata(
    sourceId,      // Current data source
    profileId,     // Current profile (from current sheet)
    hints          // Optional context
  );
  
  setEnhancedMetadata(enhancedMetadata);
}, [sourceId, profileId, contextHints]);
```

---

## Multi-Sheet/Tab Behavior

### Scenario 1: Single Sheet Upload
```
Upload CSV file
  ↓
Profile created for all columns
  ↓
Enhance metadata → ALL columns enhanced
  ↓
Proceed to modeling
```

### Scenario 2: Excel File with Multiple Sheets
```
Upload Excel file with 3 sheets (Sales, Customers, Products)
  ↓
Sheet 1 (Sales) is active by default
  ↓
Profile created for Sales sheet columns
  ↓
Enhance metadata → ONLY Sales columns enhanced
  ↓
Switch to Customers sheet
  ↓
Profile created for Customers sheet columns
  ↓
Enhance metadata → ONLY Customers columns enhanced
  ↓
Switch to Products sheet
  ↓
Profile created for Products sheet columns
  ↓
Enhance metadata → ONLY Products columns enhanced
```

### Current Limitation
- **Each sheet must be profiled and enhanced separately**
- **No batch processing across all sheets**
- **No automatic enhancement when switching sheets**

---

## What Gets Enhanced Per Column

For **EACH column** in the active sheet, the system generates:

### 1. Display Name
```
Original: customer_id
Enhanced: Customer ID
```

### 2. Description
```
"Customer ID serves as a unique identifier with numeric values."
```

### 3. Semantic Type Classification
- **identifier** - Unique identifiers (IDs, keys)
- **measure** - Numeric values for aggregation (amounts, counts)
- **dimension** - Categorical attributes for grouping
- **date_time** - Temporal data
- **category** - Categorical values
- **text_content** - Text/string data
- **flag** - Boolean/binary values
- **foreign_key** - References to other tables
- **unknown** - Unable to classify

### 4. Business Context
- **customer** - Customer-related data
- **product** - Product-related data
- **transaction** - Transaction/order data
- **financial** - Financial/monetary data
- **operational** - Operational metrics
- **temporal** - Time-related data
- **geographic** - Location data
- **system** - System/technical data
- **unknown** - Unable to classify

### 5. Business Rules
```
Examples:
- "Should be unique across all records"
- "Should not contain null values"
- "May be used in aggregations and calculations"
```

### 6. Relationships
```
Examples:
- "Likely foreign key to customers table"
- "Related to order_date"
```

### 7. Data Quality Insights
```
- Quality Score: 0-100
- Issues: ["High null percentage (25%)", "All values identical"]
- Recommendations: ["Investigate null values", "Consider data cleaning"]
- Completeness: 75%
- Consistency: 85%
```

### 8. Examples
```
First 5 sample values from the column
```

---

## Enhancement Methods

### Method 1: LLM-Based Enhancement (Preferred)
**When**: GROQ API is available and responsive
**Confidence**: 85%
**Speed**: 45-60 seconds per sheet
**Quality**: High - Uses AI to understand context

```python
# Uses LLM to analyze:
- Column names and patterns
- Sample values
- Data types and cardinality
- Relationships to other columns
- Business context hints
```

### Method 2: Rule-Based Enhancement (Fallback)
**When**: LLM times out or is unavailable
**Confidence**: 65%
**Speed**: < 5 seconds per sheet
**Quality**: Medium - Uses pattern matching

```python
# Uses rules to classify:
- Name patterns (e.g., "id" → identifier)
- Data types (numeric → measure)
- Cardinality (low → category)
- Null patterns
```

---

## Data Flow for Multi-Sheet Excel

```
┌─────────────────────────────────────────────────────────┐
│              Upload Excel File (3 sheets)               │
└────────────────────┬────────────────────────────────────┘
                     ↓
        ┌────────────────────────────┐
        │  Sheet 1: Sales (Active)   │
        │  Columns: order_id, amount │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Profile Sheet 1           │
        │  - Analyze all columns     │
        │  - Calculate statistics    │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Enhance Metadata          │
        │  - LLM analyzes columns    │
        │  - Generates descriptions  │
        │  - Classifies types        │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Results for Sheet 1       │
        │  - order_id: identifier    │
        │  - amount: measure         │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Switch to Sheet 2         │
        │  Customers (Not profiled)  │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Profile Sheet 2           │
        │  - Analyze all columns     │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Enhance Metadata          │
        │  - LLM analyzes columns    │
        └────────────────┬───────────┘
                         ↓
        ┌────────────────────────────┐
        │  Results for Sheet 2       │
        │  - customer_id: identifier │
        │  - name: text_content      │
        └────────────────────────────┘
```

---

## Context Hints Feature

Users can provide business context to improve enhancement quality:

```
Example Context Hints:
"This is e-commerce sales data from our online store. 
customer_id links to our user database. 
amount is in USD. 
order_date is when the order was placed."
```

**Impact**:
- ✅ Improves semantic type classification
- ✅ Better business context detection
- ✅ More accurate relationship identification
- ✅ Higher confidence scores

---

## Enhancement Results Storage

### Frontend Storage
- **Location**: React Context (WorkflowContext)
- **Duration**: Current session only
- **Scope**: `enhancedMetadata` state

### Backend Storage
- **Location**: Python dictionary `_enhanced_profiles`
- **Duration**: While backend is running
- **Scope**: In-memory, lost on restart

### Database Storage (Optional)
- **Location**: Supabase PostgreSQL (not currently used)
- **Status**: Infrastructure ready but not implemented

---

## API Endpoints for Metadata Enhancement

### Start Enhancement
```bash
POST /api/v1/metadata/enhance
Content-Type: application/json

{
  "source_id": "source_123",
  "profile_id": "profile_source_123",
  "context_hints": {
    "user_context": "E-commerce sales data"
  },
  "force_regenerate": false
}

Response:
{
  "id": "enhanced_profile_source_123",
  "source_id": "source_123",
  "profile_id": "profile_source_123",
  "source_name": "Sales Data",
  "column_metadata": [
    {
      "name": "order_id",
      "display_name": "Order ID",
      "description": "Unique identifier for each order",
      "semantic_type": "identifier",
      "business_context": "transaction",
      "data_type": "numeric",
      "is_nullable": false,
      "is_unique": true,
      "business_rules": ["Should be unique across all records"],
      "relationships": ["Links to order_items table"],
      "examples": ["1001", "1002", "1003"],
      "quality_score": 95.0,
      "quality_issues": [],
      "quality_recommendations": [],
      "completeness": 100.0,
      "confidence_score": 0.85,
      "generated_by": "llm",
      "generation_timestamp": "2024-01-18T10:30:00"
    }
  ],
  "dataset_description": "E-commerce sales dataset with order and customer information",
  "business_domain": "E-commerce",
  "suggested_use_cases": ["Sales analysis", "Customer behavior analysis"],
  "data_lineage_hints": ["Data from production database"],
  "enhancement_timestamp": "2024-01-18T10:30:00",
  "llm_available": true,
  "overall_confidence": 0.82,
  "status": "completed"
}
```

### Get Enhanced Metadata
```bash
GET /api/v1/metadata/{profile_id}

Response: (same as above)
```

### Update Column Metadata
```bash
PUT /api/v1/metadata/{profile_id}/column/{column_name}
Content-Type: application/json

{
  "display_name": "Order Identifier",
  "description": "Unique order number",
  "semantic_type": "identifier",
  "business_context": "transaction",
  "business_rules": ["Must be unique", "Cannot be null"]
}

Response: (updated column metadata)
```

### Get Metadata Insights
```bash
GET /api/v1/metadata/{profile_id}/insights

Response:
{
  "summary": {
    "total_columns": 15,
    "average_quality_score": 82.5,
    "average_confidence_score": 0.78,
    "llm_available": true,
    "overall_confidence": 0.82
  },
  "semantic_type_distribution": {
    "identifier": 3,
    "measure": 5,
    "dimension": 4,
    "date_time": 2,
    "category": 1
  },
  "business_context_distribution": {
    "transaction": 8,
    "customer": 4,
    "financial": 2,
    "temporal": 1
  },
  "generation_method_distribution": {
    "llm": 14,
    "rule_based": 1
  },
  "dataset_insights": {
    "description": "E-commerce sales dataset...",
    "business_domain": "E-commerce",
    "suggested_use_cases": ["Sales analysis", "Customer behavior"],
    "data_lineage_hints": ["Production database"]
  }
}
```

---

## Recommended Improvements for Multi-Sheet Support

### 1. Batch Enhancement
```python
# Enhance all sheets at once
async def enhance_all_sheets(excel_file_id: str):
    sheets = get_all_sheets(excel_file_id)
    for sheet in sheets:
        profile = profile_sheet(sheet)
        enhanced = await enhance_profile(profile)
        store_enhanced(sheet.name, enhanced)
```

### 2. Auto-Enhancement on Sheet Switch
```typescript
// Automatically enhance when user switches sheets
useEffect(() => {
  if (activeSheet && !isEnhanced[activeSheet]) {
    startEnhancement();
  }
}, [activeSheet]);
```

### 3. Cross-Sheet Relationship Detection
```python
# Detect relationships across sheets
def detect_cross_sheet_relationships(all_sheets):
    for sheet1 in all_sheets:
        for sheet2 in all_sheets:
            if sheet1 != sheet2:
                find_foreign_keys(sheet1, sheet2)
```

### 4. Persistent Storage
```python
# Store enhanced metadata in database
def save_enhanced_metadata(enhanced_profile, user_id):
    db.enhanced_profiles.insert({
        'user_id': user_id,
        'sheet_name': enhanced_profile.source_name,
        'metadata': enhanced_profile.dict(),
        'created_at': datetime.now()
    })
```

---

## Summary Table

| Aspect | Current Behavior | Multi-Sheet Support |
|--------|------------------|-------------------|
| **Columns Enhanced** | All columns in active sheet | Only active sheet |
| **Automatic Processing** | Manual click required | No auto-enhancement |
| **Cross-Sheet Relationships** | Not detected | Not supported |
| **Batch Processing** | Not available | Not available |
| **Storage** | In-memory only | In-memory only |
| **Persistence** | Lost on restart | Lost on restart |
| **User Editing** | Supported | Supported |
| **Confidence Scores** | Per column | Per column |

---

## Key Takeaways

1. **Metadata enhancement processes ALL columns in the currently active sheet**
2. **Each sheet must be profiled and enhanced separately**
3. **No automatic enhancement when switching sheets**
4. **All data is stored in-memory and lost on session end**
5. **LLM provides better results but falls back to rules if unavailable**
6. **Users can edit and refine metadata before proceeding**
7. **Context hints improve enhancement quality**
