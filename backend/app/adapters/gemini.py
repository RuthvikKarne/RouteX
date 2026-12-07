import httpx

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.adapters.http_utils import post_json_with_timing


class GeminiAdapter(BaseProviderAdapter):
    """Adapter for Google Gemini generateContent API."""

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._client = client

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        system_parts = [m.content for m in request.messages if m.role == "system"]
        contents = [
            {
                "role": "model" if m.role == "assistant" else "user",
                "parts": [{"text": m.content}],
            }
            for m in request.messages
            if m.role != "system"
        ]

        generation_config: dict = {"temperature": request.temperature}
        if request.max_tokens is not None:
            generation_config["maxOutputTokens"] = request.max_tokens

        payload: dict = {
            "contents": contents,
            "generationConfig": generation_config,
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}

        headers = {
            "x-goog-api-key": self._api_key,
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/models/{request.model}:generateContent"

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

        candidate = (data.get("candidates") or [{}])[0]
        parts = (candidate.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts)

        usage_raw = data.get("usageMetadata") or {}
        input_tokens = int(usage_raw.get("promptTokenCount", 0))
        output_tokens = int(usage_raw.get("candidatesTokenCount", 0))
        total_tokens = int(usage_raw.get("totalTokenCount", input_tokens + output_tokens))

        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content=text,
            finish_reason=candidate.get("finishReason"),
            usage=TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                is_estimated=False,
            ),
            provider_request_id=resp_headers.get("x-request-id"),
            latency_ms=latency_ms,
        )
