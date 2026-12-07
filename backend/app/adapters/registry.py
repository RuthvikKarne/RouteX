from app.adapters.anthropic import AnthropicAdapter
from app.adapters.base import BaseProviderAdapter
from app.adapters.gemini import GeminiAdapter
from app.adapters.openai import OpenAIAdapter
from app.core.config import Settings


class AdapterNotConfiguredError(Exception):
    """Raised when a requested provider is unknown or missing credentials."""


def get_adapter(provider: str, settings: Settings) -> BaseProviderAdapter:
    """Instantiate a provider adapter from application settings."""
    normalized = provider.lower().strip()
    if normalized == "openai":
        if not settings.openai_api_key:
            raise AdapterNotConfiguredError("OPENAI_API_KEY is not configured")
        return OpenAIAdapter(api_key=settings.openai_api_key)
    if normalized == "gemini":
        if not settings.gemini_api_key:
            raise AdapterNotConfiguredError("GEMINI_API_KEY is not configured")
        return GeminiAdapter(api_key=settings.gemini_api_key)
    if normalized == "anthropic":
        if not settings.anthropic_api_key:
            raise AdapterNotConfiguredError("ANTHROPIC_API_KEY is not configured")
        return AnthropicAdapter(api_key=settings.anthropic_api_key)
    if normalized == "nvidia":
        if not settings.nvidia_api_key:
            raise AdapterNotConfiguredError("NVIDIA_API_KEY is not configured")
        adapter = OpenAIAdapter(
            api_key=settings.nvidia_api_key,
            base_url="https://integrate.api.nvidia.com/v1",
        )
        adapter.provider_name = "nvidia"
        return adapter
    if normalized == "groq":
        if not settings.groq_api_key:
            raise AdapterNotConfiguredError("GROQ_API_KEY is not configured")
        adapter = OpenAIAdapter(
            api_key=settings.groq_api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        adapter.provider_name = "groq"
        return adapter
    raise AdapterNotConfiguredError(f"Unsupported provider: {provider}")
