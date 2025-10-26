"""Modular LLM provider interface for the Telegram LangChain Assistant."""

from abc import ABC, abstractmethod
from typing import Dict, Any
try:
    from langchain_core.language_models import BaseChatModel as LLM
except ImportError:
    from langchain.llms.base import LLM
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langsmith import Client
from .config import config


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def get_llm(self) -> LLM:
        """Get the configured LLM instance."""
        pass


class OpenAIProvider(BaseLLMProvider):
    """OpenAI LLM provider implementation."""
    
    def __init__(self, model: str, api_key: str):
        self.model = model
        self.api_key = api_key
    
    def get_llm(self) -> LLM:
        """Get OpenAI ChatOpenAI instance."""
        return ChatOpenAI(
            model=self.model,
            openai_api_key=self.api_key,
            temperature=0.7
        )


class AnthropicProvider(BaseLLMProvider):
    """Anthropic LLM provider implementation."""
    
    def __init__(self, model: str, api_key: str):
        self.model = model
        self.api_key = api_key
    
    def get_llm(self) -> LLM:
        """Get Anthropic ChatAnthropic instance."""
        return ChatAnthropic(
            model=self.model,
            anthropic_api_key=self.api_key,
            temperature=0.7
        )


class LLMProviderFactory:
    """Factory class for creating LLM providers."""
    
    _providers = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider
    }
    
    @classmethod
    def create_provider(cls, provider_config: Dict[str, Any]) -> BaseLLMProvider:
        """Create an LLM provider based on configuration."""
        provider_name = provider_config["provider"]
        
        if provider_name not in cls._providers:
            raise ValueError(f"Unsupported LLM provider: {provider_name}")
        
        provider_class = cls._providers[provider_name]
        
        if provider_name == "openai":
            return provider_class(
                model=provider_config["model"],
                api_key=provider_config["api_key"]
            )
        elif provider_name == "anthropic":
            return provider_class(
                model=provider_config["model"],
                api_key=provider_config["api_key"]
            )
        else:
            raise ValueError(f"Unknown provider: {provider_name}")


def get_llm() -> LLM:
    """Get the configured LLM instance.

    Note: LangChain tracing environment variables are set in config.py
    at module import time, before any LangChain imports.
    """
    provider_config = config.get_llm_config()
    provider = LLMProviderFactory.create_provider(provider_config)
    llm = provider.get_llm()

    return llm
