from pathlib import Path

import pytest

from app.adapters.base import BaseProviderAdapter, ProviderRequest, ProviderResponse
from app.core.auth import ApiKeyStore
from app.schemas.api import ChatCompletionRequest, ChatMessage
from app.services.gateway import GatewayService


class _OkAdapter(BaseProviderAdapter):
    provider_name = "openai"

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        return ProviderResponse(
            provider="openai",
            model=request.model,
            content="persisted ok",
            finish_reason="stop",
            usage={"input_tokens": 10, "output_tokens": 5},
            latency_ms=12.0,
        )


@pytest.mark.asyncio
async def test_state_survives_restart(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    state_file = tmp_path / "routex_state.json"
    monkeypatch.setenv("ROUTEX_STATE_FILE", str(state_file))

    # 1. Create API key & send a request
    store1 = ApiKeyStore()
    rec, raw_key = store1.create_key(tenant_id="default", name="Interviewer Key")

    gw1 = GatewayService(adapter_factory=lambda _p: _OkAdapter())
    resp = await gw1.complete_chat(
        ChatCompletionRequest(
            messages=[ChatMessage(role="user", content="Hello")],
        )
    )

    # 2. Simulate backend restart by instantiating fresh stores
    store2 = ApiKeyStore()
    assert store2.verify_key(raw_key) is not None
    assert len(store2.list_keys(tenant_id="default")) == 1
    assert store2.list_keys(tenant_id="default")[0].id == rec.id

    gw2 = GatewayService(adapter_factory=lambda _p: _OkAdapter())
    overview = gw2.analytics_overview()
    assert overview.total_requests == 1
    assert gw2.get_request(resp.request_id) is not None
