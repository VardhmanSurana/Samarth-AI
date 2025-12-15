"""
Configuration management for the API
"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Environment
    environment: str = "development"
    debug: bool = False
    
    # API Configuration
    api_title: str = "Agent Workflow API"
    api_version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    
    # Security
    api_key: str = os.getenv("API_KEY", "your-secret-api-key-change-this")
    allowed_origins: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60
    
    # Session Storage
    session_backend: str = "redis"  # "redis" or "memory"
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    session_ttl: int = 3600  # 1 hour
    
    # Query Timeouts
    query_timeout: int = 300  # 5 minutes
    max_message_length: int = 1000
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/api.log"
    
    # NVIDIA API
    nvidia_api_key: str = os.getenv("NVIDIA_API_KEY", "")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
