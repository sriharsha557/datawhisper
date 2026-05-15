# Quick Fix: Default Credentials Not Working

## What Was Wrong
The database wasn't being initialized on startup, so the default admin user was never created.

## What Was Fixed
Added automatic database initialization to the FastAPI startup event in `backend/app/main.py`.

## How to Apply the Fix

### Option 1: Fresh Start (Recommended)
```bash
# 1. Stop the backend server (Ctrl+C)

# 2. Delete old database (if using SQLite)
rm backend/datawhisper.db

# 3. Restart backend
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 4. Watch for these logs:
# "Initializing database..."
# "Database tables created successfully"
# "Default user created successfully"
# "Username: admin"
# "Password: admin123"

# 5. Try login with admin/admin123
```

### Option 2: Using Existing Database
If you want to keep your existing data:
```bash
# 1. Stop backend
# 2. Restart backend (it will create user if it doesn't exist)
# 3. Try login
```

## Test the Fix

### Via Frontend
1. Go to http://localhost:3000
2. Username: `admin`
3. Password: `admin123`
4. Click "Sign in"

### Via Command Line
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

Should return:
```json
{
  "access_token": "...",
  "token_type": "bearer",
  "user_id": "...",
  "username": "admin",
  "expires_in": 1800
}
```

## If It Still Doesn't Work

1. **Check backend logs** for errors during startup
2. **Verify database connection** - is the DATABASE_URL correct?
3. **Check if user exists** in database:
   ```bash
   # For SQLite
   sqlite3 backend/datawhisper.db "SELECT * FROM users;"
   
   # For PostgreSQL
   psql $DATABASE_URL -c "SELECT * FROM users;"
   ```
4. **See full troubleshooting guide** in `LOGIN_TROUBLESHOOTING_GUIDE.md`

## Files Changed
- `backend/app/main.py` - Added startup event

## What Happens Now
- On every backend startup, the system will:
  1. Create database tables (if they don't exist)
  2. Create default admin user (if it doesn't exist)
  3. Log all actions for debugging
