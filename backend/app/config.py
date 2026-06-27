

from typing import Optional

class BaseSettings:
    pass
class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./factchecker.db"  # Default to SQLite for testing
    
    # API Keys (Optional - can use free alternatives)
    OPENAI_API_KEY: Optional[str] = None
    GOOGLE_SEARCH_API_KEY: Optional[str] = None
    GOOGLE_SEARCH_ENGINE_ID: Optional[str] = None
    
    # Model settings
    WHISPER_MODEL: str = "base"  # Can be: tiny, base, small, medium, large
    USE_GPU: bool = False
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()