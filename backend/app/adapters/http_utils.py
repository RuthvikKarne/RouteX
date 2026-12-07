import time

import httpx

from app.adapters.base import ProviderError, ProviderErrorCategory

_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def classify_http_error(status_code: int, body_text: str) -> tuple[ProviderErrorCategory, bool]:
    """Map an HTTP status code and response body to a normalized category and retryable flag."""
    lowered = body_text.lower()
    if status_code in (401, 403):
        return ProviderErrorCategory.AUTHENTICATION, False
    if status_code == 429:
        return ProviderErrorCategory.RATE_LIMITED, True
    if status_code == 408:
        return ProviderErrorCategory.TIMEOUT, True
    if status_code == 400 and ("context" in lowered or "token" in lowered or "length" in lowered):
        return ProviderErrorCategory.CONTEXT_LENGTH_EXCEEDED, False
    if status_code in (400, 404, 422):
        return ProviderErrorCategory.INVALID_REQUEST, False
    if status_code >= 500:
        return ProviderErrorCategory.PROVIDER_UNAVAILABLE, True
    return ProviderErrorCategory.UNKNOWN, status_code in _RETRYABLE_STATUS_CODES


async def post_json_with_timing(
    client: httpx.AsyncClient,
    *,
    url: str,
    headers: dict[str, str],
    payload: dict,
    provider: str,
    model: str,
    timeout_seconds: float,
) -> tuple[dict, httpx.Headers, float]:
    """Execute a POST request, measure latency_ms, and normalize HTTP/network errors."""
    start = time.perf_counter()
    try:
        response = await client.post(
            url,
            headers=headers,
            json=payload,
            timeout=timeout_seconds,
        )
    except httpx.TimeoutException as exc:
        raise ProviderError(
            message=f"{provider} request timed out after {timeout_seconds}s",
            category=ProviderErrorCategory.TIMEOUT,
            provider=provider,
            model=model,
            retryable=True,
        ) from exc
    except httpx.HTTPError as exc:
        raise ProviderError(
            message=f"{provider} transport error: {exc}",
            category=ProviderErrorCategory.PROVIDER_UNAVAILABLE,
            provider=provider,
            model=model,
            retryable=True,
        ) from exc

    latency_ms = (time.perf_counter() - start) * 1000.0

    if response.status_code >= 400:
        category, retryable = classify_http_error(response.status_code, response.text)
        raise ProviderError(
            message=f"{provider} returned HTTP {response.status_code}",
            category=category,
            provider=provider,
            model=model,
            status_code=response.status_code,
            retryable=retryable,
        )

    return response.json(), response.headers, latency_ms
