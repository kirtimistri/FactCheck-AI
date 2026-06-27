from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum as PyEnum

class LanguageEnum(str, PyEnum):
    ENGLISH = "en"
    HINDI = "hi"
    BOTH = "both"

class VerdictEnum(str, PyEnum):
    TRUE = "True"
    FALSE = "False"
    PARTIALLY_TRUE = "Partially True"
    MISLEADING = "Misleading"
    UNPROVEN = "Unproven"
    CONTRADICTORY = "Contradictory"

class ProcessingStatusEnum(str, PyEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class InputTypeEnum(str, PyEnum):
    URL = "url"
    VIDEO = "video"
    TEXT = "text"

# Request schemas
class FactCheckRequest(BaseModel):
    url: HttpUrl
    language: LanguageEnum = LanguageEnum.ENGLISH
    enable_verbose_logging: bool = False

class AnalysisRequest(BaseModel):
    url: Optional[HttpUrl] = None
    text: Optional[str] = None
    language: LanguageEnum = LanguageEnum.ENGLISH
    input_type: InputTypeEnum = InputTypeEnum.URL

# Response schemas
class TranscriptResponse(BaseModel):
    id: int
    language: str
    raw_text: str
    cleaned_text: Optional[str]
    confidence: Optional[float]
    word_count: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True

class VideoInfoResponse(BaseModel):
    id: int
    platform: Optional[str]
    video_id: Optional[str]
    title: Optional[str]
    description: Optional[str]
    duration: Optional[int]
    upload_date: Optional[datetime]
    uploader: Optional[str]
    view_count: Optional[int]
    like_count: Optional[int]
    extracted_at: datetime

    class Config:
        from_attributes = True

class ClaimResponse(BaseModel):
    id: int
    claim_text: str
    claim_language: str
    start_time: Optional[float]
    end_time: Optional[float]
    confidence: Optional[float]
    claim_type: Optional[str]
    verdict: Optional[str]
    explanation: Optional[str]

    class Config:
        from_attributes = True

class EvidenceSourceResponse(BaseModel):
    id: int
    url: str
    title: Optional[str]
    snippet: Optional[str]
    language: str
    source_type: Optional[str]
    credibility_score: Optional[float]
    relevance_score: Optional[float]
    fetched_at: datetime

    class Config:
        from_attributes = True

class AnalysisResponse(BaseModel):
    id: int
    session_id: str
    input_url: str
    input_type: str
    language: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    transcript_length: Optional[int]
    claims_extracted: int
    overall_verdict: Optional[str]
    confidence_score: Optional[float]
    summary: Optional[str]

    # Related data
    transcript: Optional[List[TranscriptResponse]] = None
    video_info: Optional[VideoInfoResponse] = None
    claims: Optional[List[ClaimResponse]] = None

    class Config:
        from_attributes = True

# Health check
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str = "1.0.0"

# Streaming progress
class ProgressUpdate(BaseModel):
    session_id: str
    step: str
    status: str  # started, progressing, completed, failed
    message: Optional[str] = None
    percentage: Optional[int] = None
    timestamp: datetime

# Error response
class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: datetime