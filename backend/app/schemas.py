from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class FactCheckRequest(BaseModel):
    url: str
    language: str = "en"  # 'en' or 'hi'

class EvidenceSource(BaseModel):
    title: str
    url: str
    snippet: str

class ClaimResponse(BaseModel):
    id: int
    claim_text: str
    context: Optional[str]
    verdict: str
    confidence: float
    evidence: List[Dict[str, Any]]
    created_at: datetime

class FactCheckResponse(BaseModel):
    video_id: int
    url: str
    title: Optional[str]
    language: str
    status: str
    transcript: Optional[str] = None
    claims: List[ClaimResponse] = []
    error_message: Optional[str] = None

class VideoStatusResponse(BaseModel):
    video_id: int
    status: str
    progress: int  # 0-100
    message: str
    claims_count: int = 0