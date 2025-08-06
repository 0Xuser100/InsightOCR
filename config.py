"""
Configuration module for InsightOCR application.
Centralized configuration management for easy maintenance and deployment.
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Settings:
    """Application settings and configuration."""
    
    # API Keys
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # Model Configuration
    MODELS = {
        "ocr": {
            "primary": "Qwen/Qwen2.5-VL-72B-Instruct:nebius",
            "fallback": "Qwen/Qwen2.5-VL-7B-Instruct:hyperbolic",
            "temperature": 0.1,
            "max_tokens": 4000
        },
        "analysis": {
            "primary": "gpt-4o-mini",
            "fallback": "gpt-3.5-turbo",
            "temperature": 0.3,
            "max_tokens": 2000
        }
    }
    
    # API Endpoints
    HF_API_BASE_URL: str = "https://router.huggingface.co/v1"
    
    # File Processing
    ALLOWED_IMAGE_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif'}
    MAX_IMAGE_SIZE = (3000, 3000)  # pixels
    MAX_FILE_SIZE_MB = 10
    IMAGE_QUALITY = 95  # JPEG quality
    
    # Output Configuration
    OUTPUT_DIR = Path("outputs")
    LOGS_DIR = Path("logs")
    TEMP_DIR = Path("temp")
    
    # Create directories
    for dir_path in [OUTPUT_DIR, LOGS_DIR, TEMP_DIR]:
        dir_path.mkdir(exist_ok=True)
    
    # Processing Configuration
    DEFAULT_LANGUAGE = "auto"  # auto-detect
    DEFAULT_ANALYSIS_LANGUAGE = "arabic"
    SUPPORTED_LANGUAGES = [
        "arabic", "english", "french", "spanish", "german",
        "italian", "portuguese", "russian", "chinese", "japanese",
        "korean", "hindi", "turkish", "dutch", "polish"
    ]
    
    # Rate Limiting
    MAX_REQUESTS_PER_MINUTE = 30
    MAX_CONCURRENT_REQUESTS = 5
    
    # Gradio Interface
    GRADIO_CONFIG = {
        "share": True,
        "server_name": "127.0.0.1",
        "server_port": 7860,
        "show_error": True,
        "enable_queue": True,
        "max_threads": 10
    }
    
    # Logging Configuration
    LOGGING_CONFIG = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            },
            "detailed": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": "INFO",
                "formatter": "standard",
                "stream": "ext://sys.stdout"
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "DEBUG",
                "formatter": "detailed",
                "filename": str(LOGS_DIR / "insightocr.log"),
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5
            }
        },
        "root": {
            "level": "INFO",
            "handlers": ["console", "file"]
        }
    }
    
    # Error Messages
    ERROR_MESSAGES = {
        "no_api_keys": "API keys not found. Please set HF_TOKEN and OPENAI_API_KEY in .env file",
        "invalid_image": "Invalid image format. Supported formats: {formats}",
        "image_too_large": "Image too large. Maximum size: {max_size}MB",
        "no_text_found": "No text detected in the image",
        "processing_failed": "Processing failed: {error}",
        "api_error": "API request failed: {error}"
    }
    
    # Feature Flags
    FEATURES = {
        "save_outputs": True,
        "enable_caching": True,
        "show_processing_time": True,
        "enable_history": True,
        "max_history_items": 100,
        "enable_examples": True,
        "enable_batch_processing": False
    }
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration settings."""
        errors = []
        
        if not cls.HF_TOKEN:
            errors.append("HF_TOKEN not set")
        
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY not set")
        
        if errors:
            error_msg = cls.ERROR_MESSAGES["no_api_keys"]
            raise EnvironmentError(f"{error_msg}. Errors: {', '.join(errors)}")
        
        return True
    
    @classmethod
    def get_model_config(cls, model_type: str) -> Dict[str, Any]:
        """Get configuration for specific model type."""
        return cls.MODELS.get(model_type, {})
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Export configuration as dictionary (excluding sensitive data)."""
        return {
            "models": cls.MODELS,
            "allowed_formats": list(cls.ALLOWED_IMAGE_FORMATS),
            "max_image_size": cls.MAX_IMAGE_SIZE,
            "supported_languages": cls.SUPPORTED_LANGUAGES,
            "features": cls.FEATURES,
            "gradio_config": {k: v for k, v in cls.GRADIO_CONFIG.items() if k != "server_name"}
        }

# Convenience function for getting settings
def get_settings() -> Settings:
    """Get validated settings instance."""
    Settings.validate()
    return Settings

# Export settings instance
settings = get_settings()
