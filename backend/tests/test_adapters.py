import json

import httpx
import pytest

from app.adapters.anthropic import AnthropicAdapter
from app.adapters.base import (
    ChatMessage,
    ProviderError,
    ProviderErrorCategory,
    ProviderRequest,
)
from app.adapters.gemini import GeminiAdapter
from app.adapters.openai import OpenAIAdapter
from app.adapters.registry import AdapterNotConfiguredError, get_adapter
from app.core.config import Settings


def _sample_request(model: str) -> ProviderRequest:
    return ProviderRequest(
        model=model,
        messages=[
            ChatMessage(role="system", content="Be concise."),
            ChatMessage(role="user", content="Say hello."),
        ],
        temperature=0.2,
        max_tokens=64,
        timeout_seconds=5.0,
    )


@pytest.mark.asyncio
async def test_openai_adapter_normalizes_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer test-openai-key"
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-123",
                "model": "gpt-4o-mini",
                "choices": [
                    {"message": {"role": "assistant", "content": "Hello!"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = OpenAIAdapter(api_key="test-openai-key", client=client)
        res = await adapter.complete(_sample_request("gpt-4o-mini"))

    assert res.provider == "openai"
    assert res.model == "gpt-4o-mini"
    assert res.content == "Hello!"
    assert res.finish_reason == "stop"
    assert res.usage.input_tokens == 10
    assert res.usage.output_tokens == 2
    assert res.usage.total_tokens == 12
    assert res.usage.is_estimated is False
    assert res.provider_request_id == "chatcmpl-123"
    assert res.latency_ms >= 0.0


@pytest.mark.asyncio
async def test_gemini_adapter_normalizes_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-goog-api-key"] == "test-gemini-key"
        body = json.loads(request.content)
        assert body["systemInstruction"]["parts"][0]["text"] == "Be concise."
        return httpx.Response(
            200,
            headers={"x-request-id": "gem-req-1"},
            json={
                "candidates": [
                    {
                        "content": {"parts": [{"text": "Hello from Gemini!"}]},
                        "finishReason": "STOP",
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 8,
                    "candidatesTokenCount": 4,
                    "totalTokenCount": 12,
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GeminiAdapter(api_key="test-gemini-key", client=client)
        res = await adapter.complete(_sample_request("gemini-2.0-flash"))

    assert res.provider == "gemini"
    assert res.model == "gemini-2.0-flash"
    assert res.content == "Hello from Gemini!"
    assert res.finish_reason == "STOP"
    assert res.usage.input_tokens == 8
    assert res.usage.output_tokens == 4
    assert res.usage.total_tokens == 12
    assert res.provider_request_id == "gem-req-1"


@pytest.mark.asyncio
async def test_anthropic_adapter_normalizes_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-api-key"] == "test-anthropic-key"
        body = json.loads(request.content)
        assert body["system"] == "Be concise."
        return httpx.Response(
            200,
            json={
                "id": "msg_123",
                "model": "claude-3-5-haiku-latest",
                "content": [{"type": "text", "text": "Hello from Claude!"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 9, "output_tokens": 5},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = AnthropicAdapter(api_key="test-anthropic-key", client=client)
        res = await adapter.complete(_sample_request("claude-3-5-haiku-latest"))

    assert res.provider == "anthropic"
    assert res.model == "claude-3-5-haiku-latest"
    assert res.content == "Hello from Claude!"
    assert res.finish_reason == "end_turn"
    assert res.usage.input_tokens == 9
    assert res.usage.output_tokens == 5
    assert res.usage.total_tokens == 14
    assert res.provider_request_id == "msg_123"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status_code", "body", "expected_category", "expected_retryable"),
    [
        (401, "invalid key", ProviderErrorCategory.AUTHENTICATION, False),
        (429, "rate limit", ProviderErrorCategory.RATE_LIMITED, True),
        (400, "maximum context length exceeded", ProviderErrorCategory.CONTEXT_LENGTH_EXCEEDED, False),
        (503, "service unavailable", ProviderErrorCategory.PROVIDER_UNAVAILABLE, True),
    ],
)
async def test_adapter_normalizes_http_errors(
    status_code: int,
    body: str,
    expected_category: ProviderErrorCategory,
    expected_retryable: bool,
) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, text=body)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = OpenAIAdapter(api_key="test-key", client=client)
        with pytest.raises(ProviderError) as exc_info:
            await adapter.complete(_sample_request("gpt-4o-mini"))

    assert exc_info.value.category == expected_category
    assert exc_info.value.retryable is expected_retryable
    assert exc_info.value.status_code == status_code


@pytest.mark.asyncio
async def test_adapter_normalizes_timeout() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GeminiAdapter(api_key="test-key", client=client)
        with pytest.raises(ProviderError) as exc_info:
            await adapter.complete(_sample_request("gemini-2.0-flash"))

    assert exc_info.value.category == ProviderErrorCategory.TIMEOUT
    assert exc_info.value.retryable is True


def test_registry_requires_configured_key() -> None:
    settings = Settings(openai_api_key=None)
    with pytest.raises(AdapterNotConfiguredError):
        get_adapter("openai", settings)
