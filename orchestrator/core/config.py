"""
ZMESH Configuration

Environment-based configuration for orchestrator.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # App
    APP_NAME: str = "ZMESH Orchestrator"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database
    DATABASE_URL: str = "postgresql://localhost/zmesh"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security
    SECRET_KEY: str = "zmesh-dev-secret-key-change-in-production"
    API_KEY_EXPIRE_DAYS: int = 365
    
    # Provider settings
    HEARTBEAT_INTERVAL_SEC: int = 30
    PROVIDER_TIMEOUT_SEC: int = 90  # Mark offline after this
    
    # ZPU pricing (per GB per hour in INR)
    ZPU_RATE_INR: float = 5.0  # ₹5 per GB/hour
    PLATFORM_FEE_PERCENT: float = 30.0  # 30% platform fee
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
