from sqlalchemy import Column, Integer, String, Text, DateTime, JSON, Float
from sqlalchemy.sql import func
from app.database import Base

class Video(Base):
    __tablename__ = "videos"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(500), unique=True, index=True)
    title = Column(String(500), nullable=True)
    language = Column(String(10), default="en")
    transcript = Column(Text, nullable=True)
    duration = Column(Integer, nullable=True)
    status = Column(String(50), default="processing")  # processing, completed, failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Claim(Base):
    __tablename__ = "claims"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, index=True)
    claim_text = Column(Text)
    context = Column(Text, nullable=True)
    verdict = Column(String(50))  # VERIFIED, FALSE, MISLEADING, INCONCLUSIVE
    confidence = Column(Float, default=0.0)
    evidence = Column(JSON, default=list)  # List of source dicts
    created_at = Column(DateTime(timezone=True), server_default=func.now())