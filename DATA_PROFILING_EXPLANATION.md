# Data Profiling: How It Works & Where Data Is Stored

## Current Behavior Issue

You've identified a real issue: **Data profiling only runs when you manually click "Start Data Profiling" button** - it doesn't automatically trigger when you upload data or change tabs.

---

## How Data Profiling Currently Works

### Frontend Flow (ProfilingInitiator.tsx)

1. **User uploads data** → Data is stored in memory (frontend state)
2. **User navigates to Profiling tab** → Component renders with "Start Data Profiling" button
3. **User clicks button** → `startProfiling()` function is called
4. **Backend analyzes data** → Returns profile information
5. **Results displayed** → Shows column types, null percentages, cardinality, etc.

### Key Code Location
```typescript
// frontend/src/components/DataProfiling/ProfilingInitiator.tsx

const startProfiling = async () => {
  // Only runs when user clicks button
  const profileResponse = await profilingApi.analyzeProfile(sourceId, sourceName);
  setDataProfile(profileResponse);
};

// Auto-start only if explicitly requested
useEffect(() => {
  if (autoStart && !isProfiled && !localError) {
    startProfiling();
  }
}, [autoStart, sourceId]);
```

**Problem**: `autoStart` is set to `false` by default, so profiling never runs automatically.

---

## Where Is Data Stored?

### 1. Frontend Storage (Temporary)
- **Location**: React Context API (`WorkflowContext.tsx`)
- **Duration**: Only while browser session is active
- **Scope**: In-memory JavaScript objects
- **Lost when**: Browser tab closes or page refreshes

```typescript
// WorkflowContext.tsx
dataSource: DataSource | null;      // Uploaded file data
dataProfile: DataProfile | null;    // Profile results
enhancedMetadata: any | null;       // LLM-enhanced metadata
dimensionalModel: DimensionalModel | null;  // Modeling results
```

### 2. Backend Storage (Temporary)
- **Location**: Python dictionaries in memory
- **Duration**: Only while backend server is running
- **Scope**: Global variables in endpoints

```python
# backend/app/api/v1/endpoints/profiling.py
_profiles: Dict[str, Dict[str, Any]] = {}  # Stores profile results
_data_sources: Dict[str, Dict[str, Any]] = {}  # Stores uploaded data

# backend/app/api/v1/endpoints/data_sources.py
_data_sources: Dict[str, Dict[str, Any]] = {}  # In-memory storage
```

### 3. Optional Persistent Storage (Not Currently Used)
- **Database**: Supabase PostgreSQL (configured but not actively used)
- **Session Table**: `sessions` table exists but profiling data not persisted
- **Status**: Disabled by default

---

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (Browser)                       │
│                                                             │
│  1. User uploads CSV/Excel                                 │
│     ↓                                                       │
│  2. File stored in React Context (WorkflowContext)         │
│     ↓                                                       │
│  3. User clicks "Start Data Profiling"                     │
│     ↓                                                       │
│  4. Sends POST /api/v1/profiling/analyze                   │
└─────────────────────────────────────────────────────────────┘
                          ↓ HTTP Request
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND (FastAPI)                        │
│                                                             │
│  1. Receives file data from frontend                       │
│     ↓                                                       │
│  2. Stores in _data_sources dict (in-memory)               │
│     ↓                                                       │
│  3. DataProfiler analyzes:                                 │
│     - Column types                                         │
│     - Null percentages                                     │
│     - Cardinality                                          │
│     - Statistics                                           │
│     ↓                                                       │
│  4. Stores profile in _profiles dict (in-memory)           │
│     ↓                                                       │
│  5. Returns profile JSON to frontend                       │
└─────────────────────────────────────────────────────────────┘
                          ↓ HTTP Response
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (Browser)                       │
│                                                             │
│  1. Receives profile data                                  │
│     ↓                                                       │
│  2. Stores in React Context (dataProfile)                  │
│     ↓                                                       │
│  3. Displays results to user                               │
│     ↓                                                       │
│  4. Data persists until:                                   │
│     - User closes browser tab                              │
│     - User refreshes page                                  │
│     - Backend server restarts                              │
└─────────────────────────────────────────────────────────────┘
```

---

## What Gets Profiled

### Column Analysis
For each column, the profiler calculates:

1. **Data Type Detection**
   - Numeric (int, float)
   - Categorical (low cardinality strings)
   - Date/Timestamp
   - Text (high cardinality strings)
   - Boolean
   - Unknown

2. **Null Analysis**
   - Count of null values
   - Percentage of nulls
   - Null patterns

3. **Cardinality Analysis**
   - Unique value count
   - Cardinality ratio
   - Classification (low/medium/high)
   - Top 10 most frequent values

4. **Statistical Summary** (for numeric columns)
   - Min, Max, Mean, Median
   - Standard Deviation
   - 25th and 75th percentiles

5. **Date Detection** (for date columns)
   - Format detection (ISO, US, EU, Unix timestamp)
   - Pattern matching

6. **Sample Values**
   - First few values
   - Random samples
   - Up to 100 unique samples per column

### Overall Dataset Metrics
- Total row count
- Total column count
- Memory usage (MB)
- Data quality score (0-100)
- Profiling timestamp

---

## Data Quality Score Calculation

The system calculates an overall quality score based on:

```python
# For each column:
column_score = 100.0

# Penalize high null percentages (50% penalty for 100% nulls)
column_score -= null_percentage * 0.5

# Penalize unknown data types (-20 points)
if data_type == UNKNOWN:
    column_score -= 20.0

# Bonus for well-defined types (+5 points)
if data_type in [NUMERIC, DATE]:
    column_score += 5.0

# Average across all columns
overall_score = average(all_column_scores)
```

---

## Current Limitations

### 1. No Automatic Profiling
- ❌ Doesn't run when data is uploaded
- ❌ Doesn't run when tab changes
- ✅ Only runs when user clicks button

### 2. No Data Persistence
- ❌ Data lost on browser refresh
- ❌ Data lost on backend restart
- ❌ No database storage
- ✅ Only in-memory storage

### 3. No Session Recovery
- ❌ Can't resume previous sessions
- ❌ Can't share profiles with other users
- ❌ No audit trail

### 4. Single User Only
- ❌ No multi-user support
- ❌ No access control per profile
- ❌ No sharing capabilities

---

## Recommended Improvements

### 1. Auto-Trigger Profiling
```typescript
// Modify ProfilingInitiator to auto-start
const ProfilingInitiator: React.FC<ProfilingInitiatorProps> = ({ 
  sourceId, 
  sourceName, 
  autoStart = true  // Change to true
}) => {
  // ... rest of component
};
```

### 2. Persist Data to Database
```python
# Store profiles in Supabase
class ProfilePersistence:
    def save_profile(self, profile: DataProfile, user_id: str):
        # Save to database
        db.profiles.insert({
            'user_id': user_id,
            'profile_data': profile.dict(),
            'created_at': datetime.now()
        })
```

### 3. Add Session Recovery
```typescript
// Load previous profiles on app startup
useEffect(() => {
  const savedProfiles = sessionService.loadProfiles();
  if (savedProfiles) {
    setDataProfile(savedProfiles);
  }
}, []);
```

### 4. Implement Caching
```python
# Cache profiles to avoid re-profiling same data
_profile_cache: Dict[str, DataProfile] = {}

def get_or_profile(source_id: str, data: DataFrame):
    cache_key = hash(data)
    if cache_key in _profile_cache:
        return _profile_cache[cache_key]
    
    profile = profile_dataset(data)
    _profile_cache[cache_key] = profile
    return profile
```

---

## API Endpoints for Profiling

### Start Profiling
```bash
POST /api/v1/profiling/analyze
Content-Type: application/json

{
  "source_id": "source_123",
  "name": "My Data Profile"
}

Response:
{
  "id": "profile_source_123",
  "source_id": "source_123",
  "source_name": "My Data",
  "row_count": 10000,
  "column_count": 15,
  "columns": [
    {
      "name": "customer_id",
      "data_type": "numeric",
      "null_percentage": 0.0,
      "cardinality": 9500,
      "cardinality_level": "high",
      "statistics": {
        "min": 1,
        "max": 10000,
        "mean": 5000.5
      }
    }
  ],
  "data_quality_score": 85.5,
  "profiling_timestamp": "2024-01-18T10:30:00"
}
```

### Get Data Preview
```bash
GET /api/v1/profiling/{source_id}/preview?limit=100

Response:
{
  "id": "preview_source_123",
  "source_id": "source_123",
  "row_count": 100,
  "column_count": 15,
  "columns": ["customer_id", "name", "email", ...],
  "rows": [
    {"customer_id": 1, "name": "John", "email": "john@example.com"},
    ...
  ],
  "total_rows_in_source": 10000,
  "preview_timestamp": "2024-01-18T10:30:00"
}
```

### Get Stored Profile
```bash
GET /api/v1/profiling/{source_id}

Response: (same as analyze response)
```

---

## Summary

| Aspect | Current State | Storage Location | Persistence |
|--------|---------------|------------------|-------------|
| **Uploaded Data** | In-memory | Frontend Context + Backend dict | Lost on refresh |
| **Profile Results** | In-memory | Backend dict | Lost on restart |
| **Metadata** | In-memory | Frontend Context | Lost on refresh |
| **Models** | In-memory | Frontend Context | Lost on refresh |
| **Sessions** | Database ready | Supabase (optional) | Not used |

**Key Takeaway**: Everything is currently stored in memory and lost when the session ends. To make data persistent, you need to enable database storage in the session management layer.
