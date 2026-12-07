# RouteX Architecture

RouteX is structured as a **modular monolith** in `backend/app/` with a decoupled Next.js App Router dashboard in `frontend/`.

## Request Lifecycle

1. **API Gateway (`app/api/routes/gateway.py`)**: Validates `/api/v1` requests with Pydantic schemas.
2. **Routing Engine (`app/routing/`)**:
   - Stage A: Deterministic task classification (`classify_task`) and complexity estimation (`estimate_complexity`).
   - Stage B: Hard-constraint eligibility filtering (`evaluate_eligibility`).
   - Stage C: Normalized scoring (`score_candidates`) or contextual UCB1 (`AdaptiveRouter`).
   - Stage D: Explainable `RoutingDecision`.
3. **Resilient Executor (`app/reliability/`)**: Bounded retries with exponential backoff, per-model `CircuitBreaker`, and automatic fallback across ranked candidates.
4. **Provider Adapters (`app/adapters/`)**: Provider-neutral `BaseProviderAdapter` implementations for OpenAI, Gemini, and Anthropic.
5. **Cost & Observability (`app/cost/`, `app/observability/`)**: `Decimal`-based cost calculation, monthly budget enforcement, secret redaction, and non-blocking trace emission.
