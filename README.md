# DataWhisper

**A lightweight analytics prototyping and dimensional modeling platform powered by AI**

DataWhisper enables business analysts, data architects, and analytics engineers to quickly validate reporting requirements by connecting to data sources, profiling datasets, generating dimensional models using LLM-powered suggestions, defining KPIs, and previewing visualizations—all before committing to full-scale engineering.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Getting Started](#getting-started)
- [Project Structure](#project-structure)
- [Workflow](#workflow)
- [API Documentation](#api-documentation)
- [Security](#security)
- [Configuration](#configuration)
- [Testing](#testing)
- [Deployment](#deployment)
- [Contributing](#contributing)

---

## Overview

DataWhisper (formerly "Analytics Wireframe Studio") is a full-stack web application designed to accelerate the analytics development lifecycle. It bridges the gap between business requirements and technical implementation by providing an intelligent, interactive environment for data exploration and modeling.

### What Problem Does It Solve?

Traditional analytics development often requires:
- Weeks of back-and-forth between business and data teams
- Building full pipelines before validating requirements
- Costly rework when requirements change
- Manual documentation of data models and KPIs

DataWhisper addresses these challenges by enabling rapid prototyping and validation of analytics requirements with AI assistance.

---

## Key Features

### 1. Multi-Source Data Connection
- **File Upload**: CSV and Excel file support with validation
- **Database Connectivity**: PostgreSQL and Snowflake integration
- **Cloud Integration**: Optional Supabase persistence

### 2. Intelligent Data Profiling
- Automatic column type detection (numeric, categorical, date, text, boolean)
- Statistical analysis (mean, median, std dev, percentiles)
- Data quality scoring with null percentage and cardinality analysis
- Sample data preview with filtering capabilities

### 3. AI-Powered Metadata Enhancement
- LLM-generated column descriptions and business context
- Semantic type classification
- Data quality insights and recommendations
- User-editable metadata with confidence scores

### 4. Dimensional Modeling
- **Star Schema Generation**: Automatic fact and dimension table identification
- **Grain Validation**: Ensures proper granularity for fact tables
- **Relationship Detection**: Identifies foreign key relationships
- **LLM Suggestions**: GROQ-powered recommendations using Llama 3.1 8B
- **User Overrides**: Manual adjustments with system learning
- **Visual Schema**: Interactive star schema diagrams

### 5. KPI Definition & Management
- Context-aware KPI suggestions based on data model
- Custom KPI creation with SQL generation
- KPI calculation engine with preview capabilities
- Common business metrics (Revenue, Growth Rate, Conversion, etc.)

### 6. Visualization Recommendations
- Chart type suggestions based on data characteristics
- Interactive preview with Chart.js integration
- Filter application and data transformation
- Support for bar, line, pie, scatter, and area charts

### 7. Enterprise Security
- Fernet-based credential encryption
- Role-based access control (READ_ONLY, READ_WRITE)
- Session management with automatic cleanup
- Rate limiting (1000 requests/minute)
- Data persistence permission tracking
- Supabase Row Level Security (RLS) for multi-tenant isolation

---

## Architecture

DataWhisper follows a **layered microservices architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│              Frontend (React + TypeScript)              │
│  Components → Context API → Pages → Routing            │
└────────────────────┬────────────────────────────────────┘
                     │ REST API (Axios)
┌────────────────────▼────────────────────────────────────┐
│                FastAPI Backend                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │ API Layer (v1 Endpoints)                        │   │
│  │ /data-sources, /profiling, /metadata,           │   │
│  │ /modeling, /kpis, /visualizations               │   │
│  └────────────────┬─────────────────────────────────┘   │
│  ┌───────────────▼──────────────────────────────────┐   │
│  │ Service Layer (Business Logic)                  │   │
│  │ DataSourceManager │ DataProfiler │ GROQ LLM     │   │
│  │ ModelingEngine │ KPIEngine │ VisualizationEngine│   │
│  └────────────────┬─────────────────────────────────┘   │
│  ┌───────────────▼──────────────────────────────────┐   │
│  │ Data Access Layer                               │   │
│  │ SQLAlchemy ORM │ DuckDB │ Pandas/Polars         │   │
│  └────────────────┬─────────────────────────────────┘   │
│  ┌───────────────▼──────────────────────────────────┐   │
│  │ Middleware Layer                                │   │
│  │ Security │ Session Cleanup │ Persistence │ CORS │   │
│  └──────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────┘
         │                           │
         ▼ GROQ API                  ▼ Optional
    ┌─────────────┐        ┌──────────────────┐
    │ Llama 3.1   │        │ Supabase/RLS DB  │
    │   8B Model  │        │  (PostgreSQL)    │
    └─────────────┘        └──────────────────┘
```

### Design Patterns

**Backend:**
- Service Layer Architecture for business logic isolation
- Dependency Injection via FastAPI
- Async/Await for I/O operations
- LLM Fallback for graceful degradation
- Singleton Pattern for shared security manager

**Frontend:**
- React Context API for global state management
- Component Composition for modularity
- Custom Hooks for logic reuse
- TypeScript Interfaces for type safety
- Error Boundaries for component-level error handling

---

## Technology Stack

### Backend Technologies
| Category | Technology | Version |
|----------|-----------|---------|
| **Framework** | FastAPI | 0.104.1 |
| **Server** | Uvicorn | 0.24.0 |
| **Database** | DuckDB (in-memory analytics) | 0.9.2 |
| **ORM** | SQLAlchemy | 2.0.23 |
| **DB Support** | PostgreSQL (psycopg2), Snowflake | - |
| **LLM Integration** | GROQ API (Llama 3.1 8B) | 0.4.1 |
| **Data Processing** | Pandas, Polars | 2.1.4, 0.20.2 |
| **Security** | cryptography, python-jose, passlib | ≥41.0.0 |
| **Testing** | pytest, hypothesis | 7.4.3, 6.92.1 |

### Frontend Technologies
| Category | Technology | Version |
|----------|-----------|---------|
| **Framework** | React | 18.2.0 |
| **Language** | TypeScript | 4.9.5 |
| **Styling** | Tailwind CSS | 3.4.0 |
| **Routing** | React Router DOM | 6.20.1 |
| **Forms** | React Hook Form | 7.48.2 |
| **Charts** | Chart.js, react-chartjs-2 | 4.4.1, 5.2.0 |
| **HTTP Client** | Axios | 1.6.2 |
| **Testing** | Jest, Testing Library, MSW | - |

### Infrastructure
- **Containerization**: Docker & Docker Compose
- **Cloud**: Supabase (PostgreSQL, Auth, RLS)
- **CI/CD**: Ready for GitHub Actions, GitLab CI

---

## Getting Started

### Prerequisites
- **Node.js**: ≥16.x
- **Python**: ≥3.11
- **Docker**: ≥20.x (optional, recommended)
- **GROQ API Key**: Sign up at [console.groq.com](https://console.groq.com)

### Quick Start with Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/DataWhisper.git
   cd DataWhisper
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your GROQ_API_KEY
   ```

3. **Start services**
   ```bash
   docker-compose up --build
   ```

4. **Access the application**
   - Frontend: [http://localhost:3000](http://localhost:3000)
   - Backend API: [http://localhost:8000](http://localhost:8000)
   - API Docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Local Development Setup

#### Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
export GROQ_API_KEY="your_api_key_here"
export DATABASE_URL="duckdb:///data/analytics.db"

# Run the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

---

## Project Structure

```
DataWhisper/
├── backend/                          # FastAPI Backend
│   ├── app/
│   │   ├── api/v1/                   # API Routes
│   │   │   ├── endpoints/            # Route handlers
│   │   │   │   ├── auth.py           # Authentication
│   │   │   │   ├── data_sources.py   # File upload & DB connection
│   │   │   │   ├── profiling.py      # Data profiling
│   │   │   │   ├── metadata.py       # Metadata enhancement
│   │   │   │   ├── modeling.py       # Dimensional modeling
│   │   │   │   ├── kpis.py           # KPI management
│   │   │   │   ├── visualizations.py # Chart recommendations
│   │   │   │   ├── security.py       # Security endpoints
│   │   │   │   └── sessions.py       # Session management
│   │   │   └── api.py                # Route aggregator
│   │   ├── core/                     # Core Configuration
│   │   │   ├── config.py             # Settings & environment
│   │   │   ├── database.py           # SQLAlchemy setup
│   │   │   ├── security.py           # Encryption & access control
│   │   │   ├── middleware.py         # Session, persistence, rate limiting
│   │   │   └── init_db.py            # Database initialization
│   │   ├── services/                 # Business Logic Layer
│   │   │   ├── data_source_manager.py        # File & DB handling
│   │   │   ├── data_profiler.py              # Statistical analysis
│   │   │   ├── modeling_engine.py            # Star schema generation
│   │   │   ├── kpi_engine.py                 # KPI suggestions & calculation
│   │   │   ├── groq_service.py               # LLM integration
│   │   │   ├── metadata_enhancer.py          # AI metadata generation
│   │   │   ├── visualization_engine.py       # Chart recommendations
│   │   │   ├── auth_service.py               # Authentication logic
│   │   │   └── session_service.py            # Session management
│   │   ├── models/                   # SQLAlchemy ORM Models
│   │   ├── schemas/                  # Pydantic Validation Schemas
│   │   ├── utils/                    # Helper Functions
│   │   └── main.py                   # FastAPI App Entry Point
│   ├── tests/                        # Comprehensive Test Suite
│   │   ├── test_data_profiler.py     # Unit & property-based tests
│   │   ├── test_modeling_engine.py   # Integration tests
│   │   └── test_kpi_engine.py        # Performance tests
│   ├── requirements.txt              # Python Dependencies
│   ├── Dockerfile                    # Container Image
│   └── pytest.ini                    # Test Configuration
│
├── frontend/                         # React + TypeScript Frontend
│   ├── src/
│   │   ├── components/               # React Components
│   │   │   ├── DataSource/           # File upload & DB connection UI
│   │   │   ├── DataProfiling/        # Data profile display & preview
│   │   │   ├── MetadataEnhancement/  # Metadata enrichment UI
│   │   │   ├── DimensionalModeling/  # Fact/dimension designer
│   │   │   ├── KPI/                  # KPI form & suggestions
│   │   │   ├── Visualization/        # Chart rendering
│   │   │   ├── Workflow/             # Workflow orchestration
│   │   │   ├── Help/                 # Contextual help system
│   │   │   └── Common/               # Shared components
│   │   ├── pages/                    # Route Pages
│   │   │   ├── HomePage.tsx          # Landing page
│   │   │   └── WorkflowPage.tsx      # Main workflow container
│   │   ├── contexts/                 # React Context API
│   │   │   ├── WorkflowContext.tsx   # Workflow state management
│   │   │   ├── AuthContext.tsx       # Authentication state
│   │   │   └── SessionContext.tsx    # Session management
│   │   ├── services/                 # API Integration
│   │   │   ├── api.ts                # Axios API client
│   │   │   └── sessionService.ts     # Session handling
│   │   ├── types/                    # TypeScript Interfaces
│   │   └── App.tsx                   # Root Component
│   ├── public/                       # Static Assets
│   ├── package.json                  # Dependencies
│   ├── tsconfig.json                 # TypeScript Config
│   ├── tailwind.config.js            # Styling Config
│   └── Dockerfile                    # Container Image
│
├── docker-compose.yml                # Multi-container Orchestration
├── supabase_schema.sql               # Database Schema (Optional)
├── supabase_setup.md                 # Database Setup Guide
├── .env                              # Environment Variables
└── README.md                         # This File
```

---

## Workflow

DataWhisper guides users through a **6-step workflow** for analytics prototyping:

### Step 1: Data Connection
**Objective**: Connect to data sources
- Upload CSV/Excel files with validation
- Connect to PostgreSQL/Snowflake databases
- Automatic data type inference

**Components**: `FileUpload`, `DatabaseConnection`

### Step 2: Data Profiling
**Objective**: Understand data characteristics
- Column type detection (numeric, categorical, date, text, boolean)
- Statistical analysis (mean, median, std dev, percentiles)
- Null percentage and cardinality calculation
- Data quality scoring
- Sample data preview with filters

**Service**: `DataProfiler`

### Step 3: Metadata Enhancement
**Objective**: Enrich data with AI-generated context
- LLM-generated column descriptions
- Semantic type classification (identifier, measure, attribute, etc.)
- Business context assignment
- Data quality insights
- User-editable metadata with confidence scores

**Service**: `MetadataEnhancer`, `GroqService`

### Step 4: Dimensional Modeling
**Objective**: Design star schemas with AI assistance
- LLM-powered fact table detection
- Dimension table identification
- Foreign key relationship detection
- Grain validation
- Star schema visualization
- User overrides and refinements

**Service**: `ModelingEngine`, `GroqService`

### Step 5: KPI Definition
**Objective**: Define and validate business metrics
- Context-aware KPI suggestions
- Custom KPI creation form
- SQL generation from KPI definitions
- KPI calculation preview
- Common business metrics (Revenue, Growth Rate, Conversion, etc.)

**Service**: `KPIEngine`

### Step 6: Visualization
**Objective**: Preview data with recommended charts
- Chart type recommendations based on data characteristics
- Interactive chart rendering (bar, line, pie, scatter, area)
- Filter application
- Data transformation

**Service**: `VisualizationEngine`

---

## API Documentation

### Base URL
- **Development**: `http://localhost:8000/api/v1`
- **Production**: `https://your-domain.com/api/v1`

### Authentication Endpoints
```
POST   /auth/register          # Register new user
POST   /auth/login             # Login user
POST   /auth/logout            # Logout user
GET    /auth/me                # Get current user
```

### Data Source Endpoints
```
POST   /data-sources/upload    # Upload CSV/Excel file
POST   /data-sources/connect   # Connect to database
GET    /data-sources/{id}      # Get data source details
DELETE /data-sources/{id}      # Delete data source
```

### Profiling Endpoints
```
POST   /profiling/profile      # Generate data profile
GET    /profiling/{id}         # Get profile by ID
POST   /profiling/{id}/sample  # Get sample data with filters
```

### Metadata Endpoints
```
POST   /metadata/enhance       # Generate AI metadata
GET    /metadata/{id}          # Get enhanced metadata
PUT    /metadata/{id}          # Update metadata
```

### Modeling Endpoints
```
POST   /modeling/suggest                  # Get star schema suggestions
POST   /modeling/generate-schema          # Generate star schema
POST   /modeling/validate-grain           # Validate fact table grain
POST   /modeling/suggest-refinements      # Get schema improvements
POST   /modeling/explain-decisions        # Get LLM explanations
POST   /modeling/apply-override           # Apply user adjustments
```

### KPI Endpoints
```
POST   /kpis/suggest           # Get KPI suggestions
POST   /kpis                   # Create custom KPI
GET    /kpis/{id}              # Get KPI details
PUT    /kpis/{id}              # Update KPI
DELETE /kpis/{id}              # Delete KPI
GET    /kpis/{id}/sql          # Get generated SQL
POST   /kpis/{id}/calculate    # Calculate KPI value
```

### Visualization Endpoints
```
POST   /visualizations/suggest # Get chart type suggestions
POST   /visualizations/render  # Render chart
POST   /visualizations/filter  # Apply filters to data
```

### Session & Security Endpoints
```
GET    /sessions               # Get active sessions
DELETE /sessions/{id}          # Delete session
GET    /security/permissions   # Get user permissions
POST   /security/grant-access  # Grant access to resource
```

### Interactive API Documentation
Visit [http://localhost:8000/docs](http://localhost:8000/docs) for Swagger UI with interactive API testing.

---

## Security

DataWhisper implements multiple layers of security:

### 1. Credential Encryption
- **Algorithm**: Fernet (symmetric encryption)
- **Use Case**: Database credentials stored encrypted in backend
- **Key Management**: SECRET_KEY environment variable (rotate regularly)

### 2. Access Control
- **Levels**: READ_ONLY, READ_WRITE
- **Enforcement**: Middleware checks on every request
- **Granularity**: Resource-level permissions

### 3. Session Management
- **Storage**: In-memory Python dict (scale with Redis/DB)
- **Timeout**: 8 hours (configurable via SESSION_TIMEOUT_HOURS)
- **Cleanup**: Automatic via SessionCleanupMiddleware
- **Session ID**: Unique per user

### 4. Rate Limiting
- **Limit**: 1000 requests/minute per session
- **Enforcement**: SecurityMiddleware
- **Response**: HTTP 429 Too Many Requests

### 5. Data Persistence Permission
- **Tracking**: DataPersistenceMiddleware monitors storage operations
- **Consent**: Explicit user approval required
- **Audit**: Persistence events logged

### 6. Multi-Tenant Isolation (Supabase)
- **Row Level Security (RLS)**: Policies enforce data isolation
- **User Context**: auth.uid() identifies tenant
- **Schema**: See supabase_schema.sql

### 7. Middleware Stack (Execution Order)
1. `DataPersistenceMiddleware` - Tracks data storage
2. `SessionCleanupMiddleware` - Purges expired sessions
3. `SecurityMiddleware` - Rate limiting & access control
4. `CORSMiddleware` - Cross-origin requests

### Security Best Practices
- Never commit `.env` files
- Rotate `SECRET_KEY` regularly
- Use HTTPS in production
- Enable Supabase RLS policies
- Monitor rate limiting logs
- Review session timeout settings

---

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# ========================================
# Backend Configuration
# ========================================

# Database
DATABASE_URL=duckdb:///data/analytics.db
DUCKDB_PATH=/data/analytics.db

# Supabase (Optional - for persistence)
SUPABASE_DB_URL=postgresql://user:pass@host:5432/dbname
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key

# LLM Integration (GROQ)
GROQ_API_KEY=gsk_your_api_key_here
GROQ_MODEL=llama-3.1-8b-instant
GROQ_MAX_TOKENS=4096
GROQ_TEMPERATURE=0.1
GROQ_TIMEOUT=60
GROQ_MAX_RETRIES=3

# Security
SECRET_KEY=your-secret-key-change-in-production-min-32-chars
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Session Management
SESSION_TIMEOUT_HOURS=8

# File Upload
MAX_FILE_SIZE=100MB
UPLOAD_DIR=uploads
ALLOWED_EXTENSIONS=csv,xlsx,xls

# Performance
MAX_ROWS_FOR_PROFILING=1000000
SAMPLE_SIZE=100

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8000

# ========================================
# Frontend Configuration
# ========================================

# API Endpoint
REACT_APP_API_URL=http://localhost:8000/api/v1

# Supabase (Optional)
REACT_APP_SUPABASE_URL=https://your-project.supabase.co
REACT_APP_SUPABASE_ANON_KEY=your_anon_key

# Feature Flags
REACT_APP_ENABLE_SUPABASE=false
REACT_APP_ENABLE_LLM=true
```

---

## Testing

DataWhisper includes comprehensive test coverage for both backend and frontend.

### Backend Testing

#### Run All Tests
```bash
cd backend
pytest
```

#### Run Specific Test Suite
```bash
pytest tests/test_data_profiler.py      # Data profiling tests
pytest tests/test_modeling_engine.py    # Modeling engine tests
pytest tests/test_kpi_engine.py         # KPI engine tests
```

#### Run with Coverage
```bash
pytest --cov=app --cov-report=html
# Open htmlcov/index.html in browser
```

#### Test Types
- **Unit Tests**: Service-level logic testing
- **Integration Tests**: End-to-end workflow testing
- **Property-Based Tests**: Hypothesis for generative testing
- **Performance Tests**: Load and stress testing

### Frontend Testing

#### Run All Tests
```bash
cd frontend
npm test -- --run
```

#### Run with Coverage
```bash
npm test -- --coverage
```

#### Test Types
- **Component Tests**: React Testing Library
- **Integration Tests**: Mock Service Worker (MSW)
- **Property Testing**: fast-check for generative testing

---

## Deployment

### Docker Deployment (Recommended)

1. **Build images**
   ```bash
   docker-compose build
   ```

2. **Start services**
   ```bash
   docker-compose up -d
   ```

3. **View logs**
   ```bash
   docker-compose logs -f
   ```

4. **Stop services**
   ```bash
   docker-compose down
   ```

### Production Deployment

#### Backend (FastAPI)
```bash
# Install dependencies
pip install -r requirements.txt

# Run with production ASGI server
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

#### Frontend (React)
```bash
# Build production bundle
npm run build

# Serve with nginx or serve
npx serve -s build -l 3000
```

---

## Contributing

We welcome contributions to DataWhisper! Here's how you can help:

### Development Workflow

1. **Fork the repository**
   ```bash
   git clone https://github.com/yourusername/DataWhisper.git
   cd DataWhisper
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make changes and test**
   ```bash
   # Backend tests
   cd backend && pytest

   # Frontend tests
   cd frontend && npm test -- --run
   ```

4. **Commit with clear messages**
   ```bash
   git commit -m "feat: add new KPI calculation method"
   ```

5. **Push and create pull request**
   ```bash
   git push origin feature/your-feature-name
   ```

### Code Standards

**Backend (Python)**:
- Follow PEP 8 style guide
- Use type hints for function signatures
- Write docstrings for all public functions
- Maintain test coverage above 80%

**Frontend (TypeScript)**:
- Follow Airbnb React style guide
- Use TypeScript strict mode
- Write PropTypes or TypeScript interfaces
- Maintain test coverage above 70%

### Areas for Contribution
- Additional database connectors (MySQL, MongoDB, BigQuery)
- More chart types (heatmaps, treemaps, funnel charts)
- Advanced KPI templates (industry-specific metrics)
- Enhanced LLM prompts for better suggestions
- Performance optimizations for large datasets
- Internationalization (i18n) support
- Export functionality (PDF reports, SQL scripts)
- Collaborative features (sharing, comments)

---

## License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## Acknowledgments

- **GROQ**: For providing fast LLM inference
- **FastAPI**: For the excellent Python web framework
- **React**: For the powerful UI framework
- **Chart.js**: For beautiful data visualizations
- **Supabase**: For backend-as-a-service infrastructure

---

**Built with care by the DataWhisper Team**
