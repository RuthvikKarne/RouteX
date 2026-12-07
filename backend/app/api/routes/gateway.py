import json

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import BaseModel

from app.core.auth import get_api_key_store
from app.core.config import set_provider_key

from app.cost.budget import BudgetExceededError
from app.evaluation.evaluators import EvaluationResult
from app.reliability.executor import AllAttemptsFailedError
from app.routing.engine import NoEligibleModelError
from app.routing.models import RoutingDecision
from app.schemas.api import (
    AnalyticsOverviewResponse,
    BenchmarkRunRequest,
    BenchmarkRunResponse,
    ChatCompletionRequest,
    ChatCompletionResponse,
    EvaluationRunRequest,
    ModelsListResponse,
    ProviderSummary,
    RequestRecordResponse,
    RoutePreviewRequest,
)
from app.services.gateway import GatewayService

router = APIRouter(tags=["gateway"])

_default_service = GatewayService()


def get_gateway_service() -> GatewayService:
    """Dependency provider for GatewayService (overridable in tests)."""
    return _default_service


@router.post("/route/preview", response_model=RoutingDecision)
async def preview_route(
    body: RoutePreviewRequest,
    service: GatewayService = Depends(get_gateway_service),
) -> RoutingDecision:
    try:
        return service.preview_route(body.prompt, constraints=body.constraints)
    except NoEligibleModelError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def chat_completions(
    body: ChatCompletionRequest,
    service: GatewayService = Depends(get_gateway_service),
) -> ChatCompletionResponse:
    try:
        return await service.complete_chat(body)
    except NoEligibleModelError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except BudgetExceededError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except AllAttemptsFailedError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/chat/completions/stream")
async def chat_completions_stream(
    body: ChatCompletionRequest,
    service: GatewayService = Depends(get_gateway_service),
) -> StreamingResponse:
    """Stream completion tokens and final routing metadata as Server-Sent Events (SSE)."""
    try:
        result = await service.complete_chat(body)
    except NoEligibleModelError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except BudgetExceededError as exc:
        raise HTTPException(status_code=402, detail=str(exc)) from exc
    except AllAttemptsFailedError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    async def event_stream():
        for word in result.content.split(" "):
            chunk = json.dumps({"type": "token", "content": f"{word} "})
            yield f"data: {chunk}\n\n"
        done_payload = json.dumps(
            {
                "type": "done",
                "request_id": result.request_id,
                "provider": result.provider,
                "model": result.model,
                "estimated_cost_usd": str(result.estimated_cost_usd),
                "latency_ms": result.latency_ms,
            }
        )
        yield f"data: {done_payload}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/models", response_model=ModelsListResponse)
async def list_models(
    service: GatewayService = Depends(get_gateway_service),
) -> ModelsListResponse:
    return ModelsListResponse(models=service.list_models())


@router.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics(
    service: GatewayService = Depends(get_gateway_service),
) -> str:
    overview = service.analytics_overview()
    return "\n".join(
        [
            f"routex_requests_total {overview.total_requests}",
            f"routex_total_cost_usd {float(overview.total_cost_usd):.6f}",
            f"routex_avg_latency_ms {overview.avg_latency_ms}",
            f"routex_success_rate {overview.success_rate}",
        ]
    ) + "\n"


@router.get("/providers", response_model=list[ProviderSummary])
async def list_providers(
    service: GatewayService = Depends(get_gateway_service),
) -> list[ProviderSummary]:
    return service.list_providers()


class ProviderKeyUpdateRequest(BaseModel):
    provider: str
    api_key: str


@router.post("/providers/keys")
async def update_provider_key(payload: ProviderKeyUpdateRequest) -> dict[str, object]:
    allowed = {"openai", "gemini", "anthropic", "groq", "nvidia"}
    normalized = payload.provider.lower().strip()
    if normalized not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported provider: {payload.provider}")
    set_provider_key(normalized, payload.api_key)
    return {"provider": normalized, "configured": bool(payload.api_key.strip())}


class CreateApiKeyRequest(BaseModel):
    name: str


@router.get("/api-keys")
async def list_api_keys(
    x_tenant_id: str = Header(default="default"),
) -> list[dict[str, object]]:
    store = get_api_key_store()
    return [
        {
            "id": k.id,
            "name": k.name,
            "masked": k.masked,
            "created": k.created_at.date().isoformat(),
            "status": "Revoked" if k.revoked else "Active",
        }
        for k in store.list_keys(tenant_id=x_tenant_id)
    ]


@router.post("/api-keys")
async def create_api_key(
    payload: CreateApiKeyRequest,
    x_tenant_id: str = Header(default="default"),
) -> dict[str, object]:
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Key name is required")
    store = get_api_key_store()
    rec, raw_key = store.create_key(tenant_id=x_tenant_id, name=payload.name)
    return {
        "id": rec.id,
        "name": rec.name,
        "masked": rec.masked,
        "created": rec.created_at.date().isoformat(),
        "status": "Active",
        "raw_key": raw_key,
    }


@router.post("/api-keys/{key_id}/revoke")
async def revoke_api_key(
    key_id: str,
    x_tenant_id: str = Header(default="default"),
) -> dict[str, object]:
    store = get_api_key_store()
    rec = store.revoke_key(key_id=key_id, tenant_id=x_tenant_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="API key not found")
    return {"id": rec.id, "status": "Revoked"}


@router.get("/requests", response_model=list[RequestRecordResponse])
async def list_requests(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    service: GatewayService = Depends(get_gateway_service),
) -> list[RequestRecordResponse]:
    return service.list_requests(limit=limit, offset=offset)


@router.get("/requests/{request_id}", response_model=RequestRecordResponse)
async def get_request(
    request_id: str,
    service: GatewayService = Depends(get_gateway_service),
) -> RequestRecordResponse:
    rec = service.get_request(request_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="Request not found")
    return rec


@router.get("/analytics/overview", response_model=AnalyticsOverviewResponse)
async def analytics_overview(
    service: GatewayService = Depends(get_gateway_service),
) -> AnalyticsOverviewResponse:
    return service.analytics_overview()


@router.get("/analytics/costs")
async def analytics_costs(
    service: GatewayService = Depends(get_gateway_service),
) -> dict:
    overview = service.analytics_overview()
    return {"total_cost_usd": overview.total_cost_usd, "total_requests": overview.total_requests}


@router.get("/analytics/latency")
async def analytics_latency(
    service: GatewayService = Depends(get_gateway_service),
) -> dict:
    overview = service.analytics_overview()
    return {"avg_latency_ms": overview.avg_latency_ms, "total_requests": overview.total_requests}


@router.get("/routing/policies")
async def list_routing_policies() -> list[dict[str, str]]:
    return [
        {"policy_id": "deterministic-default", "version": "1.0.0", "mode": "deterministic"},
        {"policy_id": "adaptive-ucb1", "version": "adaptive-v1", "mode": "adaptive"},
    ]


@router.post("/evaluations/run", response_model=EvaluationResult)
async def run_evaluation(
    body: EvaluationRunRequest,
    service: GatewayService = Depends(get_gateway_service),
) -> EvaluationResult:
    res = service.run_evaluation(body.item_id, body.response_content)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Benchmark item '{body.item_id}' not found")
    return res


@router.get("/evaluations", response_model=list[EvaluationResult])
async def list_evaluations(
    service: GatewayService = Depends(get_gateway_service),
) -> list[EvaluationResult]:
    return service.list_evaluations()


@router.post("/benchmarks/run", response_model=BenchmarkRunResponse)
async def run_benchmark(
    body: BenchmarkRunRequest,
    service: GatewayService = Depends(get_gateway_service),
) -> BenchmarkRunResponse:
    return await service.run_benchmark(
        baseline_provider=body.baseline_provider,
        baseline_model=body.baseline_model,
    )


@router.get("/benchmarks/{benchmark_run_id}", response_model=BenchmarkRunResponse)
async def get_benchmark(
    benchmark_run_id: str,
    service: GatewayService = Depends(get_gateway_service),
) -> BenchmarkRunResponse:
    res = service.get_benchmark(benchmark_run_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Benchmark run not found")
    return res
