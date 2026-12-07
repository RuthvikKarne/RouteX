<div align="center">

<a href="https://route-x-sand.vercel.app/">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=700&size=28&duration=3000&pause=1000&color=7957FF&center=true&vCenter=true&width=720&lines=RouteX+%E2%80%94+Adaptive+LLM+Gateway;4-Stage+Deterministic+%26+UCB1+Routing;Bounded+Retries+%E2%80%A2+Cost+%26+Latency+Telemetry" alt="RouteX Animated Banner" />
</a>

[![Live Frontend](https://img.shields.io/badge/Frontend-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://route-x-sand.vercel.app/)
[![Live Backend](https://img.shields.io/badge/Backend-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://routex-backend-anlr.onrender.com/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-App%20Router-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

RouteX is an adaptive LLM gateway and LLMOps platform. It classifies incoming prompts, enforces hard constraints before scoring, routes across providers via deterministic or contextual UCB1 policies, executes with bounded retries and automatic fallback, and records token usage, latency, and cost.

</div>

---

## Architecture & Request Lifecycle

<div align="center">
  <img src="docs/architecture.svg" alt="RouteX Animated Architecture" width="100%" />
</div>

---

## Core Capabilities

- **Provider-Neutral Gateway:** Unified async adapter contract across **OpenAI**, **Google Gemini**, **Anthropic**, **Groq**, and **NVIDIA NIM** with normalized responses, token usage, latency, and error classification.
- **4-Stage Routing Engine:**
  1. **Stage A — Request Analysis:** Classifies task category, complexity, context size, and required capabilities.
  2. **Stage B — Eligibility Filtering:** Enforces hard constraints (budget, context window, latency, health, circuit breaker, allowed providers) before scoring.
  3. **Stage C — Weighted & Adaptive Scoring:** Normalizes quality, cost efficiency, latency, and reliability (`score = w_quality * quality + w_cost * cost_efficiency + w_latency * latency_score + w_reliability * reliability`), or uses contextual **UCB1** (`adaptive-ucb1`) with live outcome reward feedback.
  4. **Stage D — Decision Explanation:** Persists selected model, candidate eligibility reasons, component scores, and policy version.
- **Resilient Execution:** Bounded retries, circuit-breaker awareness, and fallback recorded as distinct `attempt_id`s under a single `request_id`.
- **Cost & Token Accounting:** Distinguishes provider-reported vs. estimated usage using `Decimal` pricing snapshots.
- **Evaluations & Benchmarks:** Versioned datasets (`DATASET_V1_100` and `DATASET_V2_300`) and reproducible policy comparisons (static baseline vs. deterministic vs. adaptive UCB1).
- **Interactive Dashboard:** Live telemetry overview, Playground, Routing Explorer, Cost/Latency analytics, in-app **Settings** for server-side API key configuration, and a `driver.js` onboarding tour.

---

## Security & Safety Invariants

- **Eligibility Before Scoring:** Models violating hard cost, context, latency, or capability constraints are excluded before scoring.
- **Server-Side Secrets & Bearer Auth:** Provider API keys are never returned to the client or written to logs; `POST /api/v1/providers/keys` and `/api/v1/api-keys` require Bearer API-key authentication (`require_authenticated_tenant`), enforcing tenant isolation.
- **Bounded Retries:** Non-retryable errors (authentication, invalid request) fail fast without retry loops.
- **No Fabricated Cost:** Missing or stale pricing is surfaced explicitly.

---

<details>
<summary><b>API Endpoints (<code>/api/v1</code>)</b> — Click to expand</summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/chat/completions` | Route and execute a chat completion request |
| `POST` | `/api/v1/chat/completions/stream` | Stream completion chunks directly from the provider adapter as SSE |
| `POST` | `/api/v1/route/preview` | Preview routing decision and candidate scores without executing |
| `GET` | `/api/v1/models` | List registered models, capabilities, and pricing |
| `GET` | `/api/v1/providers` | List configured providers and health status |
| `POST` | `/api/v1/providers/keys` | Save provider API keys server-side at runtime |
| `GET` | `/api/v1/requests` | List recent requests and execution metadata |
| `GET` | `/api/v1/requests/{request_id}` | Inspect full request, attempts, and routing decision |
| `GET` | `/api/v1/analytics/overview` | Aggregated request, cost, latency, and success metrics |
| `GET` | `/api/v1/analytics/costs` | Cost breakdown by model and provider |
| `GET` | `/api/v1/analytics/latency` | Latency distribution and trends |
| `GET` | `/api/v1/metrics` | Prometheus-compatible plain-text operational metrics |
| `POST` | `/api/v1/evaluations/run` | Run deterministic or model-based quality evaluations |
| `POST` | `/api/v1/benchmarks/run` | Compare routing policies on a fixed dataset |

</details>

<details>
<summary><b>Project Structure</b> — Click to expand</summary>

```text
├── backend/                # FastAPI app, routing engine, adapters, persistence, pytest suite
├── frontend/               # Next.js App Router dashboard (TypeScript, Tailwind, Recharts, TanStack Query)
├── performance/            # Locust load test (locustfile.py) and headless runner (run_load_test.ps1)
├── infrastructure/         # Docker Compose and deployment configuration
├── docs/                   # Architecture SVG, setup, product scope, and benchmarking docs
├── .env.example            # Environment variable template
├── AGENTS.md               # Repository engineering contract
└── SKILL.md                # Step-by-step implementation playbook
```

</details>

<details>
<summary><b>Local Development & Deployment</b> — Click to expand</summary>

### Backend (FastAPI)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

### Live Deployment
- **Frontend (Vercel):** `https://route-x-sand.vercel.app/` (`NEXT_PUBLIC_API_URL=https://routex-backend-anlr.onrender.com`)
- **Backend (Render):** `https://routex-backend-anlr.onrender.com/` (Root Directory: `backend`, Docker)

</details>

---

## Demonstrations & Benchmarks

### 1. Reproducible Demo (`backend/scripts/run_demos.py`)
```bash
cd backend
PYTHONPATH=. python scripts/run_demos.py
```
- **Policy Comparison:** `static` (`1050.0 ms`, `$0.003800`), `rule-based` (`250.0 ms`, `$0.002360`), `adaptive-ucb1` (`1062.5 ms`, `$0.003750`)
- **Provider Failure & Fallback:** Rate-limited primary (`openai`) automatically falls back to `gemini` (`Fallback used: True`, `2` attempts)
- **Concurrency:** `25/25` concurrent async requests completed in `31.4 ms` with `0` errors

### 2. Benchmark & Validation Experiments (`backend/scripts/run_experiments.py`)
```bash
cd backend
PYTHONPATH=. python scripts/run_experiments.py
```
- **Experiment A (100 prompts, simulated adapters):** `static:openai/gpt-4o` (`32.50ms`), `rule-based` (`12.50ms`, `$0.005320`), `adaptive-ucb1:adaptive-v1` (`42.59ms`, `$0.006652`) — `53.0%` pass rate, `0.765` quality
- **Experiment B (Reliability):** Auth failure fails fast + falls back (`attempts=2`, `fallback_used=True`); total outage raises controlled `AllAttemptsFailedError`
- **Experiment D (Hard Constraints):** `allowed_providers={"openai"}` -> `openai/gpt-4o-mini`; `max_latency_ms=500` -> `nvidia/nvidia/nemotron-3.5-bolt-e4b` (`350.0ms`)

### 3. Performance Simulation (`backend/scripts/run_performance_benchmark.py`)
```bash
cd backend
PYTHONPATH=. python scripts/run_performance_benchmark.py
```
Simulated 100-sample run (`5%` failure rate): `static:groq/llama-3.1-8b-instant` (`pass=0.95`, `250.0ms`), `deterministic-rule-based` (`pass=0.97`, `327.32ms`, `$0.00250944`), `adaptive-ucb1:adaptive-v1` (`pass=0.93`, `1012.8ms`, `$0.00475520`).

### 4. Multi-Trial UCB1 Study (`backend/scripts/run_ucb1_study.py`)
```bash
cd backend
PYTHONPATH=. python scripts/run_ucb1_study.py
```
5 trials x 100 prompts (`DATASET_V1_100`): `deterministic` (`P50=18.14±0.63 ms`, `P95=24.15±1.02 ms`), `adaptive-ucb1` (`P50=34.78±0.55 ms`, `P95=41.08±1.04 ms`).

### 5. Load Testing (`performance/locustfile.py`)
```powershell
pip install locust
.\performance\run_load_test.ps1 -TargetHost "http://localhost:8000"
```

### 6. Verification
- **Backend:** `pytest -q` (`60 passed`)
- **Frontend:** `npm run build` (`18/18` static pages built, TypeScript clean)

---

## Documentation

- [AGENTS.md](AGENTS.md) — Repository engineering contract & safety invariants
- [SKILL.md](SKILL.md) — Implementation playbook
- [docs/implementation-status.md](docs/implementation-status.md) — Current progress and checklist
- [docs/development-setup.md](docs/development-setup.md) — Local environment setup
- [docs/product-scope.md](docs/product-scope.md) — MVP boundary and acceptance criteria
- [docs/performance-benchmarking.md](docs/performance-benchmarking.md) — Performance benchmarking & simulation guide
