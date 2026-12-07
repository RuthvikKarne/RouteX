from app.adapters.anthropic import AnthropicAdapter
from app.adapters.base import BaseProviderAdapter
from app.adapters.gemini import GeminiAdapter
from app.adapters.openai import OpenAIAdapter
from app.core.config import Settings, get_effective_provider_key


class AdapterNotConfiguredError(Exception):
    """Raised when a requested provider is unknown or missing credentials."""


def get_adapter(provider: str, settings: Settings) -> BaseProviderAdapter:
    """Instantiate a provider adapter from application settings."""
    normalized = provider.lower().strip()
    if normalized == "openai":
        key = get_effective_provider_key("openai", settings)
        if not key:
            raise AdapterNotConfiguredError("OPENAI_API_KEY is not configured")
        return OpenAIAdapter(api_key=key)
    if normalized == "gemini":
        key = get_effective_provider_key("gemini", settings)
        if not key:
            raise AdapterNotConfiguredError("GEMINI_API_KEY is not configured")
        return GeminiAdapter(api_key=key)
    if normalized == "anthropic":
        key = get_effective_provider_key("anthropic", settings)
        if not key:
            raise AdapterNotConfiguredError("ANTHROPIC_API_KEY is not configured")
        return AnthropicAdapter(api_key=key)
    if normalized == "nvidia":
        key = get_effective_provider_key("nvidia", settings)
        if not key:
            raise AdapterNotConfiguredError("NVIDIA_API_KEY is not configured")
        adapter = OpenAIAdapter(
            api_key=key,
            base_url="https://integrate.api.nvidia.com/v1",
        )
        adapter.provider_name = "nvidia"
        return adapter
    if normalized == "groq":
        key = get_effective_provider_key("groq", settings)
        if not key:
            raise AdapterNotConfiguredError("GROQ_API_KEY is not configured")
        adapter = OpenAIAdapter(
            api_key=key,
            base_url="https://api.groq.com/openai/v1",
        )
        adapter.provider_name = "groq"
        return adapter
    raise AdapterNotConfiguredError(f"Unsupported provider: {provider}")
