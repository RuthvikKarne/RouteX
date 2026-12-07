import httpx

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.adapters.http_utils import post_json_with_timing


class AnthropicAdapter(BaseProviderAdapter):
    """Adapter for Anthropic Messages API."""

    provider_name = "anthropic"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.anthropic.com/v1",
        anthropic_version: str = "2023-06-01",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._anthropic_version = anthropic_version
        self._client = client

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        system_parts = [m.content for m in request.messages if m.role == "system"]
        messages = [
            {"role": m.role, "content": m.content}
            for m in request.messages
            if m.role != "system"
        ]

        payload: dict = {
            "model": request.model,
            "messages": messages,
            "max_tokens": request.max_tokens or 1024,
            "temperature": request.temperature,
        }
        if system_parts:
            payload["system"] = "\n".join(system_parts)

        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": self._anthropic_version,
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/messages"

        if self._client is not None:
            data, resp_headers, latency_ms = await post_json_with_timing(
                self._client,
                url=url,
                headers=headers,
                payload=payload,
                provider=self.provider_name,
                model=request.model,
                timeout_seconds=request.timeout_seconds,
            )
        else:
            async with httpx.AsyncClient() as client:
                data, resp_headers, latency_ms = await post_json_with_timing(
                    client,
                    url=url,
                    headers=headers,
                    payload=payload,
                    provider=self.provider_name,
                    model=request.model,
                    timeout_seconds=request.timeout_seconds,
                )

        content_blocks = data.get("content") or []
        text = "".join(
            block.get("text", "")
            for block in content_blocks
            if block.get("type") == "text"
        )

        usage_raw = data.get("usage") or {}
        input_tokens = int(usage_raw.get("input_tokens", 0))
        output_tokens = int(usage_raw.get("output_tokens", 0))

        return ProviderResponse(
            provider=self.provider_name,
            model=data.get("model", request.model),
            content=text,
            finish_reason=data.get("stop_reason"),
            usage=TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
                is_estimated=False,
            ),
            provider_request_id=data.get("id") or resp_headers.get("request-id"),
            latency_ms=latency_ms,
        )
