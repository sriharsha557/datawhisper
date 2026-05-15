# Login Troubleshooting Guide

## Issue
Default credentials (admin/admin123) are not working for login.

## Root Cause
The database tables and default user were not being created automatically on application startup. The `init_database()` function was defined but never called.

## Solution Applied

### 1. Updated Backend Startup (main.py)
Added database initialization to the FastAPI startup event:

```python
@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    try:
        logger.info("Initializing database...")
        init_database()
        logger.info("Database initialization completed")
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
```

This ensures that:
- Database tables are created on first startup
- Default admin user is created with credentials: admin/admin123
- Subsequent startups skip user creation if it already exists

## Steps to Fix

### Step 1: Restart the Backend Server
1. Stop the running backend server (Ctrl+C)
2. Delete the old database file (if using SQLite):
   ```bash
   rm backend/datawhisper.db
   ```
3. Restart the backend:
   ```bash
   cd backend
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Step 2: Verify Database Initialization
Check the backend logs for these messages:
```
Initializing database...
Creating database tables...
Database tables created successfully
Creating default user...
Default user created successfully
Username: admin
Password: admin123
```

### Step 3: Test Login
1. Open the frontend (http://localhost:3000)
2. The login form should be pre-filled with:
   - Username: admin
   - Password: admin123
3. Click "Sign in"

## Troubleshooting Steps

### If login still fails:

#### Check 1: Verify Database Connection
```bash
# For PostgreSQL (Supabase)
psql postgresql://postgres.vjorpurovnmiqgdghzfc:H%40rsha87devansh@aws-1-ap-southeast-1.pooler.supabase.com:6543/postgres

# Check if users table exists
\dt users

# Check if admin user exists
SELECT * FROM users WHERE username = 'admin';
```

#### Check 2: Verify Backend Logs
Look for any errors during startup:
- Database connection errors
- Table creation errors
- User creation errors

#### Check 3: Test Login Endpoint Directly
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

Expected response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer",
  "user_id": "uuid-here",
  "username": "admin",
  "expires_in": 1800
}
```

#### Check 4: Verify Frontend Configuration
Ensure frontend is pointing to correct backend:
- File: `frontend/src/services/sessionService.ts`
- Check: `baseURL = '/api/v1'`
- This should resolve to `http://localhost:8000/api/v1`

### If using Supabase PostgreSQL:

#### Issue: Connection Pooler vs Direct Connection
- **Pooler (port 6543)**: For regular operations (recommended)
- **Direct (port 5432)**: For DDL operations (table creation)

If tables aren't being created:
1. Use direct connection for initial setup:
   ```
   postgresql://postgres.vjorpurovnmiqgdghzfc:H%40rsha87devansh@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres
   ```
2. Update `.env` temporarily
3. Restart backend
4. Switch back to pooler connection

#### Issue: Password Encoding in Connection String
The `@` symbol in password is URL-encoded as `%40`. Verify in `.env`:
```
DATABASE_URL=postgresql://postgres.vjorpurovnmiqgdghzfc:H%40rsha87devansh@aws-1-ap-southeast-1.pooler.supabase.com:6543/postgres
```

## Manual Database Setup (If Automatic Fails)

If automatic initialization fails, manually create the user:

```python
# Run this in Python shell with backend environment
from app.core.database import SessionLocal
from app.models.persistence import User
from app.services.auth_service import AuthService

db = SessionLocal()
auth_service = AuthService(db)

# Check if user exists
existing = db.query(User).filter(User.username == "admin").first()
if not existing:
    password_hash = auth_service.get_password_hash("admin123")
    user = User(username="admin", password_hash=password_hash)
    db.add(user)
    db.commit()
    print("User created successfully")
else:
    print("User already exists")

db.close()
```

## Verification Checklist

- [ ] Backend server restarted
- [ ] Database initialization logs appear in console
- [ ] Default user created message appears
- [ ] Login endpoint responds with access token
- [ ] Frontend receives token and stores it
- [ ] User is redirected to home page after login
- [ ] Session is created and persisted

## Next Steps

Once login is working:
1. Change the default password in production
2. Implement user registration endpoint
3. Add password reset functionality
4. Consider implementing OAuth/SSO for production

## Files Modified

- `backend/app/main.py` - Added startup event for database initialization

## Files Involved

- `backend/app/core/init_db.py` - Database initialization logic
- `backend/app/services/auth_service.py` - Authentication service
- `backend/app/models/persistence.py` - User model
- `backend/app/api/v1/endpoints/auth.py` - Login endpoint
- `frontend/src/services/sessionService.ts` - Frontend login service
