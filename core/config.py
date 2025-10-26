"""Configuration management for the Telegram LangChain Assistant."""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file (one level up)
load_dotenv("../.env")

# LangSmith initialization is now handled by core/langsmith_utils.py


class Config:
    """Configuration class for managing environment variables."""
    
    def __init__(self):
        self.telegram_bot_token = self._get_required_env("TELEGRAM_BOT_TOKEN")
        self.llm_provider = self._get_env("LLM_PROVIDER", "openai")
        self.llm_model = self._get_env("LLM_MODEL", "gpt-4o-mini")
        self.openai_api_key = self._get_env("OPENAI_API_KEY")
        self.anthropic_api_key = self._get_env("ANTHROPIC_API_KEY")
        
        # LangSmith configuration
        self.langsmith_tracing_v2 = self._get_env("LANGCHAIN_TRACING_V2", "true")
        self.langsmith_api_key = self._get_env("LANGCHAIN_API_KEY")
        self.langsmith_endpoint = self._get_env("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
        self.langsmith_project = self._get_env("LANGCHAIN_PROJECT", "telegram-assistant")
        self.langsmith_tracing = self.langsmith_tracing_v2.lower() == "true"

        # MCP server configuration (hardcoded)
        self.mcp_enabled = True  # Temporarily disabled until MCP communication issue is fixed
        self.mongodb_mcp_path = r"C:\Users\kevin\dev\MCPs\mongodb-mcp"

        # Validate configuration
        self._validate_config()
    
    @property
    def is_langsmith_configured(self) -> bool:
        """Check if LangSmith is properly configured"""
        return bool(self.langsmith_api_key)
    
    def _get_required_env(self, key: str) -> str:
        """Get a required environment variable."""
        value = os.getenv(key)
        if not value:
            raise ValueError(f"Required environment variable {key} is not set")
        return value
    
    def _get_env(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get an optional environment variable with default value."""
        return os.getenv(key, default)
    
    def _validate_config(self) -> None:
        """Validate the configuration."""
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER is 'openai'")
        
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER is 'anthropic'")
        
        if self.llm_provider not in ["openai", "anthropic"]:
            raise ValueError(f"Unsupported LLM_PROVIDER: {self.llm_provider}")
    
    def get_llm_config(self) -> dict:
        """Get LLM-specific configuration."""
        if self.llm_provider == "openai":
            return {
                "provider": "openai",
                "model": self.llm_model,
                "api_key": self.openai_api_key
            }
        elif self.llm_provider == "anthropic":
            return {
                "provider": "anthropic",
                "model": self.llm_model,
                "api_key": self.anthropic_api_key
            }
        else:
            raise ValueError(f"Unknown LLM provider: {self.llm_provider}")
    
    def get_langsmith_config(self) -> dict:
        """Get LangSmith configuration."""
        return {
            "tracing_v2": self.langsmith_tracing_v2,
            "api_key": self.langsmith_api_key,
            "endpoint": self.langsmith_endpoint,
            "project": self.langsmith_project,
            "tracing": self.langsmith_tracing
        }

    def get_mcp_config(self) -> dict:
        """Get MCP configuration."""
        return {
            "enabled": self.mcp_enabled,
            "mongodb_mcp_path": self.mongodb_mcp_path
        }


# Global config instance
config = Config()
