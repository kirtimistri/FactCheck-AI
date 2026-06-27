from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
import logging

from . import models, database
from .api.v1 import factcheck, health, analysis

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Bilingual Fact-Checker API",
    description="API for fact-checking content in English and Hindi",
    version="1.0.0",
)

security = HTTPBearer()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1/health", tags=["health"])
app.include_router(factcheck.router, prefix="/api/v1/fact-check", tags=["factcheck"])
app.include_router(analysis.router, prefix="/api/v1/analyze", tags=["analysis"])


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error("Global exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/")
async def root():
    return {
        "message": "Bilingual Fact-Checker API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
        "database": "sqlite",
    }


@app.on_event("startup")
async def startup_event():
    logger.info("Starting up Bilingual Fact-Checker API...")
    if not database.check_db_connection():
        logger.error("SQLite database is not reachable.")
        raise RuntimeError("SQLite connection failed.")
    database.init_db()
    logger.info("Connected to SQLite and tables are ready")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down Bilingual Fact-Checker API...")
    database.engine.dispose()
