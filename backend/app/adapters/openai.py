import httpx

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.adapters.http_utils import post_json_with_timing


class OpenAIAdapter(BaseProviderAdapter):
    """Adapter for OpenAI Chat Completions API."""

    provider_name = "openai"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._client = client

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        payload: dict = {
            "model": request.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "temperature": request.temperature,
        }
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/chat/completions"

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

        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message") or {}
        usage_raw = data.get("usage") or {}
        input_tokens = int(usage_raw.get("prompt_tokens", 0))
        output_tokens = int(usage_raw.get("completion_tokens", 0))
        total_tokens = int(usage_raw.get("total_tokens", input_tokens + output_tokens))

        return ProviderResponse(
            provider=self.provider_name,
            model=data.get("model", request.model),
            content=message.get("content", "") or "",
            finish_reason=choice.get("finish_reason"),
            usage=TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                is_estimated=False,
            ),
            provider_request_id=data.get("id") or resp_headers.get("x-request-id"),
            latency_ms=latency_ms,
        )
