"""
Database initialization script for creating tables and default user.
"""

import asyncio
from sqlalchemy.orm import Session
from app.core.database import engine, create_tables, get_db
from app.models.persistence import User
from app.services.auth_service import AuthService
import logging

logger = logging.getLogger(__name__)


def init_database():
    """Initialize database with tables and default user."""
    try:
        # Create all tables
        logger.info("Creating database tables...")
        create_tables()
        logger.info("Database tables created successfully")
        
        # Create default user
        logger.info("Creating default user...")
        db = next(get_db())
        
        try:
            # Check if user already exists
            existing_user = db.query(User).filter(User.username == "admin").first()
            if existing_user:
                logger.info("Default user already exists")
                return
            
            # Create auth service and hash password
            auth_service = AuthService(db)
            password_hash = auth_service.get_password_hash("admin123")
            
            # Create default user
            default_user = User(
                username="admin",
                password_hash=password_hash
            )
            
            db.add(default_user)
            db.commit()
            
            logger.info("Default user created successfully")
            logger.info("Username: admin")
            logger.info("Password: admin123")
            logger.info("Please change the default password in production!")
            
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create default user: {str(e)}")
            raise
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_database()