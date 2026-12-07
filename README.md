<div align="center">

<a href="https://route-x-sand.vercel.app/">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=700&size=28&duration=3000&pause=1000&color=7957FF&center=true&vCenter=true&width=720&lines=RouteX+%E2%80%94+Adaptive+LLM+Gateway;4-Stage+Deterministic+%26+UCB1+Routing;Bounded+Retries+%E2%80%A2+Cost+%26+Latency+Telemetry" alt="RouteX Animated Banner" />
</a>

[![Live Frontend](https://img.shields.io/badge/Frontend-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://route-x-sand.vercel.app/)
[![Live Backend](https://img.shields.io/badge/Backend-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://routex-backend-anlr.onrender.com/)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-App%20Router-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

RouteX accepts an application request, classifies task category and complexity, filters eligible models against hard constraints, scores candidates, executes through provider-neutral adapters with bounded retries and fallback, and records decisions, usage, latency, and cost.

</div>

---

## Architecture & Request Lifecycle

<div align="center">
  <img src="docs/architecture.svg" alt="RouteX Animated Architecture" width="100%" />
</div>

---

## Core Capabilities

- **Provider-Neutral Gateway:** Unified async adapter contract across **OpenAI**, **Google Gemini**, **Anthropic**, **Groq**, and **NVIDIA NIM** with normalized responses, token usage, latency, and error classification.
- **4-Stage Deterministic Routing Engine:**
  1. **Stage A — Request Analysis:** Classifies task category, complexity, context size, and required capabilities.
  2. **Stage B — Eligibility Filtering:** Enforces hard constraints (budget, context window, latency, health, circuit breaker, allowed providers) before scoring.
  3. **Stage C — Weighted Scoring:** Normalizes quality, cost efficiency, latency, and reliability with versioned policy weights:
     `score = w_quality * quality + w_cost * cost_efficiency + w_latency * latency_score + w_reliability * reliability`
  4. **Stage D — Decision Explanation:** Persists selected model, candidate eligibility reasons, component scores, and policy version.
- **Resilient Execution:** Bounded retries, circuit-breaker awareness, and fallback recorded as distinct `attempt_id`s under a single `request_id`.
- **Cost & Token Accounting:** Distinguishes provider-reported vs. estimated usage and uses `Decimal`/numeric pricing snapshots.
- **Evaluations & Benchmarks:** Reproducible policy comparisons (static baseline vs. rule-based vs. adaptive UCB1 routing) on fixed datasets.
- **Interactive Dashboard:** Live telemetry overview, Playground, Routing Explorer, Cost/Latency analytics, in-app **Settings** for server-side API key configuration, and a `driver.js` onboarding tour.

---

## Security & Safety Invariants

- **Eligibility Before Scoring:** Models that violate hard cost, context, latency, or capability constraints are excluded before scoring.
- **Server-Side Secrets:** Provider API keys are never returned to the client or written to logs; keys entered in **Settings** are stored server-side via `POST /api/v1/providers/keys`.
- **Bounded Retries:** Non-retryable errors (authentication, invalid request) fail fast without retry loops.
- **No Fabricated Cost:** Missing or stale pricing is surfaced explicitly.

---

<details>
<summary><b>API Endpoints (<code>/api/v1</code>)</b> — Click to expand</summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/chat/completions` | Route and execute a chat completion request |
| `POST` | `/api/v1/route/preview` | Preview routing decision and candidate scores without executing |
| `GET` | `/api/v1/models` | List registered models, capabilities, and pricing |
| `GET` | `/api/v1/providers` | List configured providers and health status |
| `POST` | `/api/v1/providers/keys` | Save provider API keys server-side at runtime |
| `GET` | `/api/v1/requests` | List recent requests and execution metadata |
| `GET` | `/api/v1/requests/{request_id}` | Inspect full request, attempts, and routing decision |
| `GET` | `/api/v1/analytics/overview` | Aggregated request, cost, latency, and success metrics |
| `GET` | `/api/v1/analytics/costs` | Cost breakdown by model and provider |
| `GET` | `/api/v1/analytics/latency` | Latency distribution and trends |
| `POST` | `/api/v1/evaluations/run` | Run deterministic or model-based quality evaluations |
| `POST` | `/api/v1/benchmarks/run` | Compare routing policies on a fixed dataset |

</details>

<details>
<summary><b>Project Structure</b> — Click to expand</summary>

```text
├── backend/                # FastAPI app, routing engine, adapters, persistence, pytest suite
├── frontend/               # Next.js App Router dashboard (TypeScript, Tailwind, Recharts, TanStack Query)
├── infrastructure/         # Docker Compose and deployment configuration
├── docs/                   # Architecture, setup, product scope, and implementation status
├── .env.example            # Environment variable template
├── AGENTS.md               # Repository engineering contract
└── SKILL.md                # Step-by-step implementation playbook
```

</details>

<details>
<summary><b>Local Development Setup</b> — Click to expand</summary>

### 1. Environment Variables
Copy `.env.example` to `.env` and add any provider keys you want to use (or configure them later in the **Settings** tab of the web UI):

```bash
cp .env.example .env
```

### 2. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` (or the live deployment at `https://route-x-sand.vercel.app/`).

</details>

---

## Demonstrations (`backend/scripts/run_demos.py`)

Run the reproducible demonstration suite (no paid API keys required):

```bash
cd backend
PYTHONPATH=. python scripts/run_demos.py
```

1. **Static vs. Rule-Based vs. Adaptive (UCB1) Routing:**
   - `static`: `avg_expected_latency=1050.0 ms`, `total_est_cost=$0.003800`
   - `rule-based`: `avg_expected_latency=250.0 ms`, `total_est_cost=$0.002360`
   - `adaptive-ucb1`: `avg_expected_latency=1062.5 ms`, `total_est_cost=$0.003750`
2. **Provider Failure & Automatic Fallback:** Simulates a rate-limited primary (`openai`) and automatically falls back to `gemini` as a second distinct attempt (`Fallback used: True`, `2` attempts).
3. **Concurrent Request Stability:** Executes `25/25` concurrent async requests in `16.3 ms` wall time with `0` errors.

---

## Documentation

- [AGENTS.md](AGENTS.md) — Repository engineering contract & safety invariants
- [SKILL.md](SKILL.md) — Implementation playbook
- [docs/implementation-status.md](docs/implementation-status.md) — Current progress and checklist
- [docs/development-setup.md](docs/development-setup.md) — Local environment setup
- [docs/product-scope.md](docs/product-scope.md) — MVP boundary and acceptance criteria
