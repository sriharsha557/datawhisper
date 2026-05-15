#!/usr/bin/env python3
"""
Database setup script for MetricFrame Analytics Wireframe Studio.
This script initializes the database with tables and creates a default user.
"""

import sys
import os
import logging
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.init_db import init_database

def main():
    """Main setup function."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("Starting database setup...")
        init_database()
        logger.info("Database setup completed successfully!")
        
        print("\n" + "="*60)
        print("DATABASE SETUP COMPLETE")
        print("="*60)
        print("Default user credentials:")
        print("  Username: admin")
        print("  Password: admin123")
        print("\nIMPORTANT: Change the default password in production!")
        print("="*60)
        
    except Exception as e:
        logger.error(f"Database setup failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()