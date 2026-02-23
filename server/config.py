"""
Server Configuration
====================
Configuration management for the MCP server using Pydantic settings.
"""

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables and .env file.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Server Configuration
    mcp_server_host: str = Field(default="127.0.0.1", description="Server host")
    mcp_server_port: int = Field(default=8000, description="Server port")
    
    # Gemini API Configuration
    gemini_api_key: str = Field(default="", description="Google Gemini API key")
    gemini_model: str = Field(default="gemini-2.0-flash", description="Gemini model name")
    gemini_temperature: float = Field(default=0.7, ge=0.0, le=1.0)
    gemini_max_tokens: int = Field(default=2048, ge=1, le=8192)
    
    # Logging Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                "<level>{level: <8}</level> | "
                "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                "<level>{message}</level>",
        description="Log format string"
    )
    
    # Security Configuration
    max_file_size_mb: int = Field(default=50, ge=1, le=500)
    allowed_extensions: str = Field(default=".xlsx,.xls")
    safe_eval_strict_mode: bool = Field(default=True)
    
    @property
    def allowed_extensions_list(self) -> list[str]:
        """Get allowed extensions as a list."""
        return [ext.strip() for ext in self.allowed_extensions.split(",")]


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    
    Returns:
        Settings instance
    """
    return Settings()


# Export settings instance
settings = get_settings()
