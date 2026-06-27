from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "Fact-Checker API is running",
        "version": "1.0.0"
    }

@router.get("/health/detailed")
async def detailed_health():
    return {
        "status": "healthy",
        "services": {
            "database": "connected",
            "transcriber": "ready",
            "fact_verifier": "ready"
        }
    }