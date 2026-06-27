print("=== LOADING HEALTH.PY ===")
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import sqlalchemy
from datetime import datetime
import logging
import traceback

from app import database

print("=== HEALTH MODULE LOADED ===")  # Debug line

router = APIRouter()

@router.get("", response_model=dict)
async def health_check(db: Session = Depends(database.get_db)):
    """
    Health check endpoint to verify API and database connectivity
    """
    try:
        # Test database connection - make absolutely sure we use text()
        stmt = sqlalchemy.text("SELECT 1")
        result = db.execute(stmt)
        result.fetchone()  # Actually consume the result
        db_status = "healthy"
    except Exception as e:
        # Log the full error details
        error_msg = f"Database health check failed: {type(e).__name__}: {str(e)}"
        logging.error(error_msg)
        logging.error(f"Traceback: {traceback.format_exc()}")
        db_status = "unhealthy"

    return {
        "status": "healthy" if db_status == "healthy" else "unhealthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "api": "healthy",
            "database": db_status,
            "database_type": "sqlite",
        },
        "version": "1.0.0",
    }

@router.get("/detailed", response_model=dict)
async def detailed_health_check(db: Session = Depends(database.get_db)):
    """
    Detailed health check with more metrics
    """
    try:
        # Test database connection
        stmt = sqlalchemy.text("SELECT 1")
        result = db.execute(stmt)
        result.fetchone()
        db_status = "healthy"

        # Get some basic stats
        from app import models
        session_count = db.query(models.AnalysisSession).count()

    except Exception as e:
        logging.error(f"Detailed health check failed: {type(e).__name__}: {e}")
        logging.error(f"Traceback: {traceback.format_exc()}")
        db_status = "unhealthy"
        session_count = 0

    return {
        "status": "healthy" if db_status == "healthy" else "unhealthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "api": "healthy",
            "database": db_status
        },
        "metrics": {
            "total_sessions": session_count
        },
        "version": "1.0.0",
    }