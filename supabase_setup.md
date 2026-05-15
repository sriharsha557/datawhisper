# Supabase Setup Guide for Analytics Wireframe Studio

This guide walks you through setting up the Supabase database schema for the Analytics Wireframe Studio application.

## Prerequisites

1. **Supabase Account**: Create an account at [supabase.com](https://supabase.com)
2. **Supabase Project**: Create a new project in your Supabase dashboard
3. **Database Access**: Ensure you have access to the SQL Editor in your Supabase project

## Schema Overview

The database schema supports the following core functionality:

### Core Entities
- **Projects**: User workspaces containing data sources and models
- **Data Sources**: CSV, Excel, PostgreSQL, and Snowflake connections
- **Data Profiles**: Statistical analysis results for datasets
- **Dimensional Models**: Star schema models with facts and dimensions
- **KPI Definitions**: Key Performance Indicators with calculations
- **Visualizations**: Charts and dashboard components

### Security Features
- **Row Level Security (RLS)**: All tables have RLS policies
- **User Isolation**: Users can only access their own projects and data
- **Encrypted Credentials**: Database connection info is encrypted
- **Audit Trail**: Complete activity logging

## Installation Steps

### Step 1: Execute the Main Schema

1. Open your Supabase project dashboard
2. Navigate to the SQL Editor
3. Copy the contents of `supabase_schema.sql`
4. Execute the script

This will create:
- All tables with proper relationships
- Enums for type safety
- Indexes for performance
- RLS policies for security
- Triggers for data integrity
- Views for common queries

### Step 2: Verify Installation

Run this query to verify all tables were created:

```sql
SELECT table_name, table_type 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN (
    'projects', 'data_sources', 'data_profiles', 'column_profiles',
    'dimensional_models', 'fact_tables', 'dimension_tables', 
    'table_relationships', 'kpi_definitions', 'kpi_calculations',
    'visualizations', 'dashboards', 'dashboard_visualizations',
    'activity_log', 'performance_metrics'
)
ORDER BY table_name;
```

You should see 15 tables listed.

### Step 3: Configure Authentication

The schema automatically integrates with Supabase Auth. Ensure your application:

1. **Enables RLS**: All tables have RLS enabled by default
2. **Uses JWT**: Supabase automatically handles JWT tokens
3. **References auth.users**: Foreign keys reference `auth.users(id)`

### Step 4: Set Up Environment Variables

Update your backend configuration with Supabase credentials:

```env
# Supabase Configuration
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# Database URL for direct connections (optional)
DATABASE_URL=postgresql://postgres:[password]@db.[project-ref].supabase.co:5432/postgres
```

## Schema Details

### Data Types and Enums

The schema uses PostgreSQL enums for type safety:

```sql
-- Data source types
CREATE TYPE data_source_type AS ENUM ('csv', 'excel', 'postgres', 'snowflake');

-- Column analysis types
CREATE TYPE column_data_type AS ENUM ('numeric', 'categorical', 'date', 'text', 'boolean', 'unknown');
CREATE TYPE cardinality_level AS ENUM ('low', 'medium', 'high');

-- Dimensional modeling types
CREATE TYPE table_type AS ENUM ('fact', 'dimension', 'bridge');
CREATE TYPE dimension_type AS ENUM ('customer', 'product', 'geography', 'time', 'employee', 'organization', 'generic');
CREATE TYPE relationship_type AS ENUM ('one_to_many', 'many_to_one', 'one_to_one');

-- Visualization types
CREATE TYPE chart_type AS ENUM ('table', 'bar', 'line', 'pie', 'scatter', 'heatmap');
```

### Key Relationships

```
projects (1) → (many) data_sources
data_sources (1) → (many) data_profiles
data_profiles (1) → (many) column_profiles
data_sources (1) → (many) dimensional_models
dimensional_models (1) → (many) fact_tables
dimensional_models (1) → (many) dimension_tables
dimensional_models (1) → (many) table_relationships
dimensional_models (1) → (many) kpi_definitions
kpi_definitions (1) → (many) kpi_calculations
projects (1) → (many) visualizations
projects (1) → (many) dashboards
```

### JSONB Fields

Several tables use JSONB for flexible data storage:

- **column_profiles.top_values**: `[{"value": "A", "count": 100}, ...]`
- **fact_tables.measures**: `[{"name": "revenue", "data_type": "numeric", "aggregation_type": "sum"}, ...]`
- **dimension_tables.attributes**: `[{"name": "customer_name", "data_type": "string", "is_key": false}, ...]`
- **kpi_definitions.default_filters**: `{"region": "US", "date_range": "last_30_days"}`
- **visualizations.chart_config**: `{"x_axis": "date", "y_axis": "revenue", "chart_type": "line"}`

## Performance Considerations

### Indexes

The schema includes comprehensive indexes:

```sql
-- Primary performance indexes
CREATE INDEX idx_data_sources_project_id ON data_sources(project_id);
CREATE INDEX idx_data_profiles_current ON data_profiles(data_source_id, is_current) WHERE is_current = true;
CREATE INDEX idx_kpi_calculations_hash ON kpi_calculations(kpi_definition_id, calculation_hash);

-- JSONB indexes for complex queries
CREATE INDEX idx_column_profiles_top_values ON column_profiles USING GIN (top_values);
CREATE INDEX idx_fact_tables_measures ON fact_tables USING GIN (measures);
```

### Caching Strategy

- **KPI Calculations**: Results are cached with expiration timestamps
- **Data Profiles**: Only current profiles are actively used
- **Dimensional Models**: Only current models per data source

### Cleanup Functions

Automated cleanup for expired data:

```sql
-- Clean up expired KPI calculations
SELECT cleanup_expired_kpi_calculations();
```

## Security Model

### Row Level Security (RLS)

All tables implement RLS policies ensuring users can only access their own data:

```sql
-- Example policy
CREATE POLICY "Users can view their own projects" ON projects
    FOR SELECT USING (auth.uid() = owner_id);
```

### Data Encryption

- **Connection Credentials**: Encrypted using `pgcrypto`
- **Sensitive Data**: Stored in encrypted JSONB fields
- **Audit Trail**: All activities are logged

## Common Queries

### Get Current Data Profile for a Source

```sql
SELECT dp.*, ds.name as source_name
FROM current_data_profiles dp
JOIN data_sources ds ON dp.data_source_id = ds.id
WHERE ds.project_id = $1 AND ds.id = $2;
```

### Get Active KPIs for a Project

```sql
SELECT * FROM active_kpis 
WHERE project_id = $1 
ORDER BY name;
```

### Get Dimensional Model with Tables

```sql
SELECT 
    dm.*,
    json_agg(DISTINCT ft.*) as fact_tables,
    json_agg(DISTINCT dt.*) as dimension_tables
FROM current_dimensional_models dm
LEFT JOIN fact_tables ft ON dm.id = ft.dimensional_model_id
LEFT JOIN dimension_tables dt ON dm.id = dt.dimensional_model_id
WHERE dm.project_id = $1
GROUP BY dm.id;
```

## Maintenance

### Regular Maintenance Tasks

1. **Clean Expired Calculations**: Run weekly
   ```sql
   SELECT cleanup_expired_kpi_calculations();
   ```

2. **Archive Old Profiles**: Keep only recent profiles
   ```sql
   DELETE FROM data_profiles 
   WHERE is_current = false 
   AND created_at < NOW() - INTERVAL '30 days';
   ```

3. **Monitor Performance**: Check slow queries
   ```sql
   SELECT query, mean_time, calls 
   FROM pg_stat_statements 
   ORDER BY mean_time DESC 
   LIMIT 10;
   ```

### Backup Strategy

- **Supabase Automatic Backups**: Enabled by default
- **Point-in-Time Recovery**: Available for Pro plans
- **Manual Exports**: Use `pg_dump` for additional backups

## Troubleshooting

### Common Issues

1. **RLS Policy Errors**: Ensure `auth.uid()` is available
2. **JSONB Query Performance**: Add GIN indexes for complex queries
3. **Foreign Key Violations**: Check cascade delete settings
4. **Connection Limits**: Monitor active connections

### Debug Queries

```sql
-- Check RLS policies
SELECT schemaname, tablename, policyname, permissive, roles, cmd, qual 
FROM pg_policies 
WHERE schemaname = 'public';

-- Monitor table sizes
SELECT 
    schemaname,
    tablename,
    attname,
    n_distinct,
    correlation
FROM pg_stats 
WHERE schemaname = 'public'
ORDER BY tablename, attname;
```

## Migration and Updates

### Schema Versioning

Track schema changes with:

```sql
CREATE TABLE schema_migrations (
    version VARCHAR(50) PRIMARY KEY,
    applied_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    description TEXT
);

INSERT INTO schema_migrations (version, description) 
VALUES ('1.0.0', 'Initial schema creation');
```

### Future Migrations

For schema updates:

1. Create migration scripts in `migrations/` folder
2. Test on staging environment
3. Apply during maintenance windows
4. Update version tracking

This schema provides a robust foundation for the Analytics Wireframe Studio with proper security, performance, and maintainability considerations.