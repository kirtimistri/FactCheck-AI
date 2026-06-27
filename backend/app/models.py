from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .database import Base
from enum import Enum as PyEnum

class LanguageEnum(PyEnum):
    ENGLISH = "en"
    HINDI = "hi"
    BOTH = "both"

class VerdictEnum(PyEnum):
    TRUE = "True"
    FALSE = "False"
    PARTIALLY_TRUE = "Partially True"
    MISLEADING = "Misleading"
    UNPROVEN = "Unproven"
    CONTRADICTORY = "Contradictory"

class ProcessingStatusEnum(PyEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class AnalysisSession(Base):
    __tablename__ = "analysis_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(255), unique=True, index=True, nullable=False)
    input_url = Column(Text, nullable=False)
    input_type = Column(String(50), default="url")  # url, video, text
    language = Column(String(10), default="en")  # en, hi, both
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Processing metrics
    duration_seconds = Column(Integer, nullable=True)
    transcript_length = Column(Integer, nullable=True)
    claims_extracted = Column(Integer, default=0)

    # Results
    overall_verdict = Column(String(50), nullable=True)
    confidence_score = Column(Float, nullable=True)
    summary = Column(Text, nullable=True)
    conclusion = Column(Text, nullable=True)
    video_title = Column(Text, nullable=True)
    processing_steps = Column(JSON, nullable=True)
    full_result = Column(JSON, nullable=True)

    # Relationships
    transcript = relationship("Transcript", back_populates="session", uselist=False)
    claims = relationship("Claim", back_populates="session", cascade="all, delete-orphan")
    video_info = relationship("VideoInfo", back_populates="session", uselist=False)

class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id"), nullable=False)
    language = Column(String(10), nullable=False)  # en, hi
    raw_text = Column(Text, nullable=False)
    cleaned_text = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    word_count = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    session = relationship("AnalysisSession", back_populates="transcript")

class VideoInfo(Base):
    __tablename__ = "video_info"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id"), nullable=False)
    platform = Column(String(50), nullable=True)  # youtube, vimeo, etc.
    video_id = Column(String(255), nullable=True)
    title = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    duration = Column(Integer, nullable=True)  # in seconds
    upload_date = Column(DateTime(timezone=True), nullable=True)
    uploader = Column(String(255), nullable=True)
    view_count = Column(Integer, nullable=True)
    like_count = Column(Integer, nullable=True)
    extracted_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    session = relationship("AnalysisSession", back_populates="video_info")

class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id"), nullable=False)
    claim_text = Column(Text, nullable=False)
    claim_language = Column(String(10), nullable=False)  # en, hi
    start_time = Column(Float, nullable=True)  # timestamp in video/audio
    end_time = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    claim_type = Column(String(50), nullable=True)  # factual, statistical, etc.

    # Verification results
    verdict = Column(String(50), nullable=True)
    explanation = Column(Text, nullable=True)   # Brief explanation/summary

    # Relationships
    session = relationship("AnalysisSession", back_populates="claims")
    evidence_sources = relationship("EvidenceSource", back_populates="claim", cascade="all, delete-orphan")
    explanations = relationship("Explanation", back_populates="claim", cascade="all, delete-orphan")

class EvidenceSource(Base):
    __tablename__ = "evidence_sources"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False)
    url = Column(Text, nullable=False)
    title = Column(Text, nullable=True)
    snippet = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    language = Column(String(10), nullable=False)  # en, hi
    source_type = Column(String(50), nullable=True)  # news, factcheck, social_media, etc.
    source_name = Column(String(255), nullable=True)  # Google News, Wikipedia, etc.
    article_conclusion = Column(Text, nullable=True)
    credibility_score = Column(Float, nullable=True)  # 0-1 scale
    relevance_score = Column(Float, nullable=True)  # 0-1 scale
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    claim = relationship("Claim", back_populates="evidence_sources")

class Explanation(Base):
    __tablename__ = "explanations"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False)
    explanation_text = Column(Text, nullable=False)
    language = Column(String(10), nullable=False)  # en, hi
    explanation_type = Column(String(50), nullable=True)  # factual_refutation, contextual, etc.
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    claim = relationship("Claim", back_populates="explanations")

class SearchQueryLog(Base):
    __tablename__ = "search_query_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id"), nullable=False)
    query = Column(Text, nullable=False)
    language = Column(String(10), nullable=False)
    search_engine = Column(String(50), nullable=True)  # brave, google, etc.
    results_count = Column(Integer, nullable=True)
    executed_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    session = relationship("AnalysisSession")

class ProcessingLog(Base):
    __tablename__ = "processing_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("analysis_sessions.id"), nullable=False)
    step_name = Column(String(100), nullable=False)  # video_download, transcription, claim_extraction, etc.
    status = Column(String(20), nullable=False)  # started, completed, failed
    message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    session = relationship("AnalysisSession")