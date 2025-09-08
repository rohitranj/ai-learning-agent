"""
Database configuration and session management.
Handles SQLAlchemy setup, connection pooling, and session lifecycle.
"""
from typing import AsyncGenerator
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
import structlog

from app.config import settings

# Initialize logger
logger = structlog.get_logger()

# Database engine configuration
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG,
    connect_args={
        "check_same_thread": False
    } if "sqlite" in settings.DATABASE_URL else {}
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base model class
Base = declarative_base()

# Metadata for migrations
metadata = MetaData()


def get_db() -> AsyncGenerator[Session, None]:
    """
    Dependency to get database session.
    Ensures proper session lifecycle management.
    
    Yields:
        Session: Database session
    """
    db = SessionLocal()
    try:
        logger.info("Database session created")
        yield db
        logger.info("Database session committed")
    except Exception as e:
        logger.error("Database session error", error=str(e))
        db.rollback()
        raise
    finally:
        db.close()
        logger.info("Database session closed")


def create_tables():
    """
    Create all database tables.
    Used for initial database setup.
    """
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error("Failed to create database tables", error=str(e))
        raise


def drop_tables():
    """
    Drop all database tables.
    Used for testing and development.
    """
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("Database tables dropped successfully")
    except Exception as e:
        logger.error("Failed to drop database tables", error=str(e))
        raise


# Database health check
def check_database_connection() -> bool:
    """
    Check if database connection is healthy.
    
    Returns:
        bool: True if database is accessible, False otherwise
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection healthy")
        return True
    except Exception as e:
        logger.error("Database connection failed", error=str(e))
        return False