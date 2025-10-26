"""LangSmith utility functions for Emily Bot."""

import os
import logging
from typing import Optional

from .config import config

logger = logging.getLogger(__name__)


def initialize_langsmith() -> None:
    """
    Initialize LangSmith by setting environment variables.
    Must be called before any LangChain/LangGraph operations.
    """
    if not config.is_langsmith_configured:
        logger.warning("LangSmith API key not configured. Tracing will be disabled.")
        return

    # Set LangSmith environment variables
    os.environ["LANGCHAIN_TRACING_V2"] = config.langsmith_tracing_v2
    os.environ["LANGCHAIN_ENDPOINT"] = config.langsmith_endpoint
    os.environ["LANGCHAIN_API_KEY"] = config.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = config.langsmith_project

    logger.info(f"LangSmith initialized successfully for project: {config.langsmith_project}")


def is_langsmith_enabled() -> bool:
    """Check if LangSmith tracing is enabled"""
    return (
        config.is_langsmith_configured and
        config.langsmith_tracing_v2.lower() == "true"
    )


def create_langsmith_tags(user_id: Optional[str] = None, **kwargs) -> list:
    """
    Create standardized tags for LangSmith traces.
    
    Args:
        user_id: Telegram user ID
        **kwargs: Additional key-value pairs for tags
    
    Returns:
        List of tags for LangSmith trace
    """
    tags = ["emily-bot"]
    
    if user_id:
        tags.append(f"user_id:{user_id}")
    
    for key, value in kwargs.items():
        if value:
            tags.append(f"{key}:{value}")
    
    return tags


def get_langsmith_project_name() -> str:
    """Get the current LangSmith project name"""
    return config.langsmith_project
