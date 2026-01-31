"""
Core configuration module for Local AI Reel Cutter
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # API Keys
    google_api_key: str = ""
    
    # Whisper Configuration
    whisper_model: str = "base.en"
    
    # Directories
    output_dir: str = "./output"
    upload_dir: str = "./uploads"
    temp_dir: str = "./temp"
    
    # Logging
    log_level: str = "INFO"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Processing
    max_clip_duration: int = 120  # 2 minutes max
    auto_approve_timeout: int = 15  # seconds
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


settings = Settings()


def ensure_directories():
    """Create required directories if they don't exist"""
    for dir_path in [settings.output_dir, settings.upload_dir, settings.temp_dir]:
        os.makedirs(dir_path, exist_ok=True)
