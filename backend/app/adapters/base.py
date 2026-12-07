from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class ProviderErrorCategory(StrEnum):
    """Normalized provider error categories."""

    AUTHENTICATION = "authentication"
    INVALID_REQUEST = "invalid_request"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    CONTEXT_LENGTH_EXCEEDED = "context_length_exceeded"
    UNKNOWN = "unknown"


class ProviderError(Exception):
    """Normalized exception raised by all provider adapters."""

    def __init__(
        self,
        *,
        message: str,
        category: ProviderErrorCategory,
        provider: str,
        model: str,
        status_code: int | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.category = category
        self.provider = provider
        self.model = model
        self.status_code = status_code
        self.retryable = retryable


class ChatMessage(BaseModel):
    """Normalized chat message."""

    role: Literal["system", "user", "assistant"]
    content: str


class ProviderRequest(BaseModel):
    """Normalized completion request passed to any provider adapter."""

    model: str
    messages: list[ChatMessage] = Field(min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1)
    timeout_seconds: float = Field(default=30.0, gt=0.0)


class TokenUsage(BaseModel):
    """Normalized token usage reported by a provider or estimated."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    is_estimated: bool = False


class ProviderResponse(BaseModel):
    """Normalized completion response returned by any provider adapter."""

    provider: str
    model: str
    content: str
    finish_reason: str | None = None
    usage: TokenUsage
    provider_request_id: str | None = None
    latency_ms: float = Field(ge=0.0)


class BaseProviderAdapter(ABC):
    """Application-owned interface that every LLM provider adapter must implement."""

    provider_name: str

    @abstractmethod
    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        """Execute an async completion and return a normalized ProviderResponse."""

    async def stream(self, request: ProviderRequest) -> AsyncIterator[str]:
        """Yield response content chunks asynchronously as they arrive."""
        resp = await self.complete(request)
        yield resp.content
