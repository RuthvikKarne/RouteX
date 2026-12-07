from fastapi.testclient import TestClient

from app.adapters.base import (
    BaseProviderAdapter,
    ProviderRequest,
    ProviderResponse,
    TokenUsage,
)
from app.api.routes.gateway import get_gateway_service
from app.main import app
from app.services.gateway import GatewayService


class _FakeAPIAdapter(BaseProviderAdapter):
    def __init__(self, provider_name: str) -> None:
        self.provider_name = provider_name

    async def complete(self, request: ProviderRequest) -> ProviderResponse:
        prompt = request.messages[-1].content.lower()
        if "python" in prompt:
            content = "def add(a, b): return a + b"
        elif "12 * 12" in prompt:
            content = "144"
        elif "json" in prompt:
            content = '{"name": "Alice", "role": "Engineer"}'
        else:
            content = "RouteX routes LLM requests."
        return ProviderResponse(
            provider=self.provider_name,
            model=request.model,
            content=content,
            finish_reason="stop",
            usage=TokenUsage(input_tokens=15, output_tokens=8, total_tokens=23),
            latency_ms=25.0,
        )


def _client_with_fake_gateway() -> TestClient:
    service = GatewayService(adapter_factory=lambda p: _FakeAPIAdapter(p))
    app.dependency_overrides[get_gateway_service] = lambda: service
    return TestClient(app)


def test_route_preview_and_chat_completions_flow() -> None:
    client = _client_with_fake_gateway()
    try:
        preview = client.post(
            "/api/v1/route/preview",
            json={"prompt": "Write a Python function to sort a list"},
        )
        assert preview.status_code == 200
        assert preview.json()["task_category"] == "coding"

        chat = client.post(
            "/api/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Write a Python function"}]},
        )
        assert chat.status_code == 200
        body = chat.json()
        req_id = body["request_id"]
        assert body["content"].startswith("def ")
        assert body["routing_decision"]["task_category"] == "coding"

        reqs = client.get("/api/v1/requests")
        assert reqs.status_code == 200
        assert len(reqs.json()) == 1

        req_detail = client.get(f"/api/v1/requests/{req_id}")
        assert req_detail.status_code == 200
        assert req_detail.json()["request_id"] == req_id

        overview = client.get("/api/v1/analytics/overview")
        assert overview.status_code == 200
        assert overview.json()["total_requests"] == 1
    finally:
        app.dependency_overrides.clear()


def test_models_providers_policies_evals_and_benchmarks() -> None:
    client = _client_with_fake_gateway()
    try:
        assert client.get("/api/v1/models").status_code == 200
        assert len(client.get("/api/v1/providers").json()) == 5
        assert len(client.get("/api/v1/routing/policies").json()) == 2
        assert client.get("/api/v1/analytics/costs").status_code == 200
        assert client.get("/api/v1/analytics/latency").status_code == 200

        ev = client.post(
            "/api/v1/evaluations/run",
            json={"item_id": "math-1", "response_content": "144"},
        )
        assert ev.status_code == 200
        assert ev.json()["passed"] is True
        assert len(client.get("/api/v1/evaluations").json()) == 1

        bm = client.post("/api/v1/benchmarks/run", json={})
        assert bm.status_code == 200
        run_id = bm.json()["benchmark_run_id"]
        assert client.get(f"/api/v1/benchmarks/{run_id}").status_code == 200

        stream = client.post(
            "/api/v1/chat/completions/stream",
            json={"messages": [{"role": "user", "content": "Hello"}]},
        )
        assert stream.status_code == 200
        assert "data:" in stream.text
        assert '"type": "done"' in stream.text
    finally:
        app.dependency_overrides.clear()
