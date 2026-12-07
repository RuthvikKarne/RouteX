# RouteX --- Step-by-Step Implementation Skill

> Detailed build playbook for implementing RouteX in a safe, testable
> sequence. Each step explains what to build, why it matters, how to
> approach it, and how to verify completion.

## How to use this playbook

Work through the phases in order. Do not skip ahead to the dashboard or
adaptive algorithm. Each phase produces a working artifact that the next
phase depends on.

For every step:

1.  Read the goal and rationale.
2.  Inspect the current repository before editing.
3.  Implement only the scope of that step.
4.  Add tests alongside the feature.
5.  Run the stated verification.
6.  Update documentation and check off the acceptance criteria.
7.  Commit a coherent change.

If a phase fails its acceptance criteria, fix it before continuing.

------------------------------------------------------------------------

# Phase 0 --- Define the first release

## Step 0.1: Define the MVP boundary

### What to build

The first usable RouteX release should support:

-   Two LLM providers.
-   A normalized chat-completion API.
-   A model registry.
-   Deterministic task classification.
-   Rule-based routing with hard eligibility filters.
-   A routing explanation.
-   Token, latency and estimated-cost capture.
-   Bounded fallback.
-   Persisted request and attempt history.
-   A small playground UI.
-   Automated tests.

Do not include adaptive learning in the first MVP.

### Why this step is necessary

Without a defined MVP, the project can expand indefinitely. A small
working system lets you validate the architecture and gather real
performance data before investing in advanced features.

### Deliverable

`docs/product-scope.md` containing goals, non-goals, user journeys and
MVP acceptance criteria.

### Acceptance criteria

-   The MVP can be described in one paragraph.
-   Every MVP feature has a testable acceptance criterion.
-   Adaptive routing is explicitly deferred until telemetry and
    benchmarks exist.

------------------------------------------------------------------------

# Phase 1 --- Repository and local environment

## Step 1.1: Inspect tools and versions

### What to do

Check Python, Node.js, npm, Git and Docker versions. Use a supported
Python version (3.11+) and a current Node.js LTS release.

### Why

Version mismatches cause installation and runtime failures that are
difficult to distinguish from application bugs. Recording versions makes
local setup reproducible.

### Verify

Run:

``` bash
python --version
node --version
npm --version
git --version
docker --version
```

Record versions in `docs/development-setup.md`.

## Step 1.2: Create the repository

### What to do

Create a Git repository with:

``` text
RouteX/
├── backend/
├── frontend/
├── infrastructure/
├── docs/
├── .gitignore
├── README.md
├── AGENTS.md
└── SKILL.md
```

Use `AGENTS.md` as the repository instruction file. Keep `SKILL.md` as
this build playbook. If a tool specifically expects `agent.md` or
`skill.md`, add a case-matched copy or rename according to that tool's
convention. On case-sensitive systems, filename case matters.

### Why

A clean top-level layout separates application code, infrastructure and
documentation. Agent instructions and implementation playbooks reduce
inconsistent coding decisions across sessions.

### Verify

-   `git status` is clean after the initial commit.
-   `.gitignore` excludes `.env`, virtual environments, caches, build
    output and local database files.
-   No API keys or passwords are present in Git history.

## Step 1.3: Create the backend virtual environment

### What to do

From `backend/`:

``` bash
python -m venv .venv
```

Activate it:

Windows PowerShell:

``` powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

``` bash
source .venv/bin/activate
```

Install dependencies in controlled groups. Pin versions after verifying
compatibility. Do not use an unreviewed `pip freeze` as the long-term
dependency-management strategy; use a lock file or a reproducible
requirements/uv workflow.

### Why

An isolated environment prevents packages from other projects from
changing RouteX behavior. Reproducible dependencies make onboarding and
deployment safer.

### Verify

-   `python -c "import fastapi"` succeeds after installing FastAPI.
-   The selected Python interpreter in the IDE points to `.venv`.
-   Dependency installation is documented.

## Step 1.4: Create the Next.js application

### What to do

From the repository root:

``` bash
npx create-next-app@latest frontend
```

Select TypeScript, App Router, Tailwind and a `src/` directory. Use the
package manager already adopted by the repository.

### Why

The dashboard needs typed API contracts and reusable components.
TypeScript catches many integration mistakes before runtime.

### Verify

``` bash
cd frontend
npm run dev
```

The default application loads locally.

------------------------------------------------------------------------

# Phase 2 --- Backend foundation

## Step 2.1: Create the FastAPI application

### What to build

Start with:

``` text
backend/app/
├── __init__.py
├── main.py
├── core/
│   ├── config.py
│   └── logging.py
├── api/
│   └── routes/
│       └── health.py
└── schemas/
```

Create a FastAPI app with:

-   Application title and version.
-   `/api/v1/health` endpoint.
-   Centralized settings.
-   Structured logging.
-   OpenAPI documentation.

### Why

The health endpoint gives Docker, deployment systems and developers a
quick way to distinguish an application failure from a provider/database
failure. Centralized configuration prevents settings from being
scattered through the codebase.

### Implementation notes

Use Pydantic Settings to load environment variables. Validate required
configuration at startup, but allow local development to run without
external LLM keys if provider calls are not being made.

### Verify

``` bash
uvicorn app.main:app --reload
```

Check `/api/v1/health` and `/docs`.

## Step 2.2: Add configuration and secret handling

### What to build

Create `.env.example` with placeholder values, and ignore `.env`.

Suggested settings:

``` env
APP_ENV=development
DATABASE_URL=postgresql+psycopg://routex:change-me@localhost:5432/routex
REDIS_URL=redis://localhost:6379/0

OPENAI_API_KEY=
GEMINI_API_KEY=
ANTHROPIC_API_KEY=

LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=
```

### Why

Configuration must vary between local, test and production environments
without changing source code. Secrets must never be embedded in source
files or browser bundles.

### Verify

-   Application reads configuration through one settings object.
-   Missing optional provider keys do not crash health checks.
-   `.env` is ignored by Git.
-   `.env.example` contains no real secrets.

## Step 2.3: Add PostgreSQL and Redis

### What to build

Create Docker Compose services for PostgreSQL and Redis first. Add named
volumes and health checks. Do not add every application service at once.

### Why

PostgreSQL stores durable history and configuration. Redis is useful for
rate limiting, caching and later background coordination. Health checks
ensure the backend does not assume a dependency is ready merely because
its container has started.

### Verify

-   Both services start.
-   PostgreSQL accepts a connection.
-   Redis responds to `PING`.
-   Data survives a container restart through persistent volumes.

------------------------------------------------------------------------

# Phase 3 --- Database and domain model

## Step 3.1: Configure SQLAlchemy

### What to build

Create:

``` text
backend/app/
├── db/
│   ├── base.py
│   ├── session.py
│   └── models/
├── repositories/
└── domain/
```

Use SQLAlchemy 2.x typed mappings and a session lifecycle managed
through FastAPI dependencies.

### Why

A repository boundary keeps database queries out of business logic.
Domain services can then be tested without binding every test to
SQLAlchemy internals.

### Verify

-   A database session can be created and closed.
-   A basic repository integration test passes.
-   Connections are not leaked.

## Step 3.2: Add Alembic migrations

### What to build

Configure Alembic and create an initial migration. Never rely on
`metadata.create_all()` as the production schema-management process.

### Why

Migrations make schema changes reviewable, repeatable and deployable.
They also allow the team to understand exactly how a database evolved.

### Verify

-   A blank database can be upgraded to the current schema.
-   A migration can be inspected.
-   CI can run migrations against a disposable test database.

## Step 3.3: Create the core tables

### What to build

Create tables in dependency order:

1.  `users`
2.  `providers`
3.  `models`
4.  `routing_policies`
5.  `requests`
6.  `routing_decisions`
7.  `model_attempts`
8.  `token_usage`
9.  `pricing_snapshots`
10. `cost_records`
11. `evaluations`
12. `benchmark_runs`
13. `benchmark_results`
14. `model_performance`
15. `audit_logs`

### Why

These tables represent different business facts. A request is not the
same as an attempt; a routing decision is not the same as a provider
response; a cost estimate is not necessarily the provider's final
invoice.

### Data design guidance

-   Use UUID primary keys.
-   Use UTC timestamps.
-   Add foreign keys and useful indexes.
-   Use `NUMERIC`/Decimal for currency.
-   Store model/provider IDs separately from display names.
-   Snapshot relevant pricing and policy versions.
-   Store provider request IDs where available.
-   Avoid storing sensitive prompt bodies by default.

### Verify

-   Migrations create every required table.
-   Foreign-key relationships work.
-   Monetary values retain decimal precision.
-   Request and attempt history can be queried independently.

------------------------------------------------------------------------

# Phase 4 --- Provider-neutral LLM gateway

## Step 4.1: Define normalized domain schemas

### What to build

Create typed objects for:

-   `ChatMessage`
-   `ChatCompletionRequest`
-   `ProviderRequest`
-   `NormalizedCompletion`
-   `TokenUsage`
-   `ProviderError`
-   `ModelDescriptor`

A normalized completion should include content, provider, model, finish
reason, usage metadata and provider request ID when available.

### Why

Different providers use different request fields, response structures,
error formats and usage metadata. A normalized contract prevents
provider-specific details from spreading through the router, API and UI.

### Verify

-   Schema validation rejects malformed messages.
-   A normalized response can be constructed from a fixture for each
    provider.
-   Unknown provider fields do not break the application.

## Step 4.2: Define the provider adapter interface

### What to build

Create a common asynchronous interface, for example:

``` python
class LLMProvider:
    async def complete(self, request):
        raise NotImplementedError
```

Add provider adapters:

``` text
services/llm/
├── base.py
├── litellm_adapter.py
├── openai_adapter.py
├── gemini_adapter.py
└── anthropic_adapter.py
```

You may use LiteLLM as a shared adapter for supported providers, while
retaining RouteX-owned interfaces and normalized errors.

### Why

The router should ask for a completion without knowing the provider SDK.
This makes adding, replacing or mocking providers easier.

### Verify

-   The same application request can be sent to two providers.
-   Both responses become the same normalized type.
-   Provider-specific exceptions are converted to RouteX error
    categories.

## Step 4.3: Integrate the first two providers

### What to build

Start with OpenAI and Gemini. Add Anthropic after the first two work.

For each provider:

1.  Read its current official API documentation.
2.  Confirm the exact model identifier and supported parameters.
3.  Configure the API key on the backend.
4.  Implement the adapter.
5.  Capture provider-reported usage.
6.  Capture elapsed time.
7.  Normalize finish reasons and errors.
8.  Add mocked unit tests.
9.  Add an optional live integration test.

### Why

Two real providers are enough to prove provider abstraction and routing.
Supporting many providers early increases debugging effort without
improving the core architecture.

### Verify

-   Mocked tests run without paid API calls.
-   Explicitly enabled live tests work with configured keys.
-   Missing usage is marked unavailable or estimated, not silently set
    to zero.
-   No secret appears in logs or response payloads.

## Step 4.4: Add the first chat endpoint

### What to build

Implement `POST /api/v1/chat/completions` with a temporary explicit
model selection mode.

### Why

Before adding intelligence, verify that the HTTP API, validation,
provider adapter and normalized response work end to end.

### Verify

-   A valid request returns a normalized completion.
-   Invalid input returns a clear 4xx response.
-   Provider failure returns a stable error response.
-   A request ID is returned and logged.

------------------------------------------------------------------------

# Phase 5 --- Model registry and routing engine

## Step 5.1: Build the model registry

### What to build

Each model record should contain:

-   Provider and model identifier.
-   Enabled/disabled status.
-   Supported capabilities.
-   Context-window metadata.
-   Structured-output/tool support where verified.
-   Input and output price per million tokens.
-   Pricing currency and effective date.
-   Expected latency statistics.
-   Reliability statistics.
-   Metadata source and last-verified time.

### Why

The router needs structured facts to decide eligibility and score
candidates. Model names and assumptions are not a reliable capability
registry.

### Verify

-   Models can be listed and updated.
-   Invalid or missing pricing is represented explicitly.
-   A disabled model cannot be selected.
-   Model metadata can be seeded for local development.

## Step 5.2: Implement task classification

### What to build

Start with a deterministic classifier for categories such as:

-   General question.
-   Coding.
-   Reasoning.
-   Mathematics.
-   Summarization.
-   Extraction.
-   Creative writing.

Return both a category and confidence/metadata where supported. Add an
optional LLM classifier later.

### Why

A deterministic baseline is cheap, fast, explainable and reproducible.
It provides a benchmark against which a more sophisticated classifier
can be measured.

### Verify

-   A labelled fixture dataset tests classification.
-   Unknown or ambiguous requests fall back to a safe general category.
-   Classification does not call a paid LLM by default.

## Step 5.3: Implement complexity estimation

### What to build

Estimate complexity using transparent signals:

-   Prompt length or token estimate.
-   Context length.
-   Number of explicit constraints.
-   Task category.
-   Code or structured-output requirements.
-   Multi-step reasoning indicators.

Return a score and the factors contributing to it.

### Why

The router needs a consistent estimate of request requirements. A
transparent heuristic is easier to debug than an opaque number.

### Verify

-   Scores remain within the documented range.
-   The same input gives the same result.
-   Tests cover short/simple, long, coding and constrained prompts.
-   Documentation states that the score is a heuristic, not a
    ground-truth measure of intelligence.

## Step 5.4: Implement hard eligibility filtering

### What to build

Filter candidate models based on:

-   Enabled status and health.
-   Required task/capability.
-   Context-window fit.
-   User/provider restrictions.
-   Hard cost ceiling.
-   Latency policy where a reliable estimate exists.
-   Circuit-breaker state.

Return eligible and excluded candidates with reasons.

### Why

Scoring alone is unsafe. A model that scores well but cannot handle the
context or violates the user's budget must never win.

### Verify

-   A model exceeding the hard budget is excluded.
-   A model lacking a required capability is excluded.
-   A disabled model is excluded.
-   If no model is eligible, return a clear `no_eligible_model` result
    rather than violating a constraint.

## Step 5.5: Implement normalized scoring

### What to build

Calculate separate component scores for:

-   Quality expectation.
-   Cost efficiency.
-   Latency performance.
-   Reliability.

Normalize values and apply versioned weights.

### Why

Cost, milliseconds and quality scores have different units.
Normalization makes a weighted score meaningful and tunable.

### Verify

-   Component scores stay within the documented range.
-   Weights are validated and sum to the intended total.
-   Ties have a deterministic tie-break rule.
-   Unit tests cover boundary conditions.
-   The score is not presented as a calibrated probability.

## Step 5.6: Implement routing decision and explanation

### What to build

Return a structured decision with:

-   Selected model.
-   Policy ID/version.
-   Task category and complexity.
-   Eligible candidates.
-   Excluded candidate reasons.
-   Component scores.
-   Final score.
-   Selection explanation.

Persist the decision before execution or in a transaction that
guarantees it is recorded consistently.

### Why

A production routing system must be inspectable. Interviewers and
operators should be able to understand why a model was selected.

### Verify

-   The same input and policy produce the same decision in deterministic
    mode.
-   The decision is stored and linked to the request.
-   The API does not reveal internal secrets or sensitive provider
    configuration.

## Step 5.7: Add route preview

### What to build

Implement `POST /api/v1/route/preview`, which runs analysis and routing
without calling an LLM.

### Why

A preview endpoint makes the routing engine testable, lowers
experimentation cost and gives the UI a way to explain decisions before
execution.

### Verify

-   Preview performs no provider call.
-   Preview returns selected and excluded candidates.
-   Preview records are distinguishable from executed requests.

------------------------------------------------------------------------

# Phase 6 --- Reliability and fallback

## Step 6.1: Normalize failure categories

### What to build

Classify errors as authentication, invalid request, rate limit, timeout,
provider unavailable, context overflow or unknown.

### Why

Not every error should trigger a retry. For example, retrying an invalid
API key wastes time and can hide configuration problems.

### Verify

-   Adapter fixtures cover each category.
-   Non-retryable errors stop immediately.
-   Public error responses do not include provider secrets or raw stack
    traces.

## Step 6.2: Add bounded retry

### What to build

Use:

-   Configurable attempt limits.
-   Exponential backoff with jitter.
-   Per-attempt timeout.
-   Overall request deadline.
-   Cancellation handling.

### Why

Transient provider failures happen. Bounded retries improve resilience
without creating runaway cost or request storms.

### Verify

-   Retry count never exceeds configuration.
-   The overall deadline is enforced.
-   Tests use fake time or mocked waits rather than sleeping for long
    periods.
-   Authentication and invalid-request failures are not retried.

## Step 6.3: Add fallback model selection

### What to build

When a retryable failure occurs, choose the next eligible candidate,
excluding models already attempted for that request.

### Why

A fallback should preserve the user's hard constraints while providing
another chance to complete the request.

### Verify

-   The fallback is eligible.
-   The original attempt remains persisted.
-   Each attempt has its own provider/model, status and timing.
-   The final response states whether fallback was used.

## Step 6.4: Add circuit breaker

### What to build

Track repeated provider/model failures and temporarily stop sending new
requests to an unhealthy candidate. Implement closed, open and half-open
states.

### Why

Without a circuit breaker, RouteX can repeatedly send requests to a
failing provider, increasing latency and cost.

### Verify

-   Repeated failures open the circuit.
-   After a cooldown, a limited probe is allowed.
-   Successful probes restore availability.
-   Circuit state is visible in internal diagnostics.

------------------------------------------------------------------------

# Phase 7 --- Usage, pricing and budget controls

## Step 7.1: Capture token usage

### What to build

Persist input and output token counts, total tokens, source of usage
(provider-reported or estimated), and provider metadata.

### Why

Token usage drives cost calculations and capacity analysis. Missing
usage must not be confused with zero usage.

### Verify

-   Provider-reported usage is retained.
-   Missing usage is represented as unknown or estimated.
-   Usage is linked to the correct attempt.

## Step 7.2: Create versioned pricing snapshots

### What to build

Store model pricing with:

-   Provider/model.
-   Input price per million tokens.
-   Output price per million tokens.
-   Currency.
-   Effective start/end dates.
-   Source and verification timestamp.

### Why

Provider pricing changes. Historical requests should be recalculated
against the pricing snapshot used at the time, not today's price.

### Verify

-   Cost calculation uses the applicable snapshot.
-   Missing price produces an explicit unknown/unpriced state.
-   Tests cover input-only, output-only and mixed usage.

## Step 7.3: Calculate cost and savings

### What to build

Calculate estimated request cost using Decimal arithmetic:

`input_tokens / 1_000_000 * input_price + output_tokens / 1_000_000 * output_price`

Track baseline cost separately from actual routed cost.

### Why

The project promises cost visibility, not invented savings. A fair
comparison requires a defined baseline and the same workload.

### Verify

-   Unit tests validate cost calculations.
-   Currency is explicit.
-   Estimated and provider-billed costs are distinct.
-   Savings are shown only when the baseline is defined and comparable.

## Step 7.4: Add budget enforcement

### What to build

Support per-request maximum cost and optional user/project budget
limits. Use conservative estimates and define what happens when cost
cannot be estimated.

### Why

Budget-aware routing is a hard constraint, not just a dashboard metric.

### Verify

-   A candidate that exceeds the request budget is excluded.
-   If no eligible candidate remains, RouteX returns a clear error.
-   Concurrent requests cannot trivially bypass account budget limits;
    use transactional or atomic accounting where needed.

------------------------------------------------------------------------

# Phase 8 --- Observability

## Step 8.1: Add correlation IDs and structured logs

### What to build

Create a request ID for each logical request and an attempt ID for each
provider call. Include them in logs and API responses.

### Why

One request may create multiple attempts. Correlation IDs let developers
trace the full lifecycle without confusing retries with separate user
requests.

### Verify

-   Every request and attempt can be correlated.
-   Logs are structured.
-   Secrets and sensitive prompt text are redacted.

## Step 8.2: Integrate Langfuse

### What to build

Instrument:

-   Request start/end.
-   Routing analysis.
-   Selected provider/model.
-   Each provider attempt.
-   Usage and cost metadata.
-   Errors and fallback.
-   Evaluation scores.

Make the integration optional and resilient.

### Why

Tracing helps diagnose slow requests, provider failures and unexpected
routing behavior. It also makes the project demonstrable to
interviewers.

### Verify

-   A local or configured Langfuse instance receives traces.
-   RouteX still works when Langfuse is unavailable.
-   Sensitive values are not sent unintentionally.

## Step 8.3: Build analytics queries

### What to build

Create backend services for:

-   Request volume.
-   Success/failure rate.
-   Average and percentile latency.
-   Cost by provider/model/task.
-   Token usage.
-   Fallback rate.
-   Model utilization.

### Why

The dashboard should present operational evidence, not hardcoded charts.
Aggregations should be computed from persisted data.

### Verify

-   API analytics match direct database queries for a test fixture.
-   Time range and timezone behavior are documented.
-   Empty datasets return valid zero/empty states.

------------------------------------------------------------------------

# Phase 9 --- Evaluation and benchmarking

## Step 9.1: Create a versioned benchmark dataset

### What to build

Create JSONL or another structured dataset with:

-   Stable item ID.
-   Prompt and relevant context.
-   Expected task category.
-   Difficulty label.
-   Expected answer or rubric where appropriate.
-   Required capabilities.
-   Dataset version.

Use original prompts or appropriately licensed data.

### Why

A benchmark makes routing comparisons repeatable. Without a fixed
dataset, policy comparisons can be distorted by different prompts.

### Verify

-   Dataset schema is validated.
-   Each item has a unique ID.
-   Dataset version and provenance are documented.
-   No secrets or private user data are included.

## Step 9.2: Implement baseline policies

### What to build

Implement:

1.  Static baseline: one fixed model.
2.  Rule-based router.
3.  Adaptive router later, after it exists.

Run the same dataset through each strategy with recorded conditions.

### Why

A router needs a baseline. Otherwise, there is no evidence that its
complexity produces value.

### Verify

-   All strategies process the same eligible test items.
-   Failures are counted, not silently dropped.
-   Model, policy and dataset versions are recorded.

## Step 9.3: Add evaluators

### What to build

Use deterministic evaluators for objective tasks, such as exact match,
schema validity, code tests or expected fields. Add DeepEval or a
model-based judge for suitable subjective dimensions such as relevance
and faithfulness.

### Why

No single metric captures response quality. Deterministic checks are
reproducible; model judges can help with semantic quality but are
themselves fallible.

### Verify

-   Each evaluator has a documented rubric.
-   Judge model and version are recorded.
-   Evaluation results can be reproduced.
-   A judge score is never described as ground truth.

## Step 9.4: Generate benchmark reports

### What to build

Report:

-   Number of examples.
-   Completion/failure rate.
-   Quality metrics.
-   Average and percentile latency.
-   Cost per request and total cost.
-   Fallback rate.
-   Results grouped by task category.
-   Limitations and confidence/uncertainty where practical.

### Why

An interview-ready project needs defensible measurements. A chart
without methodology is not evidence.

### Verify

-   Report is generated from stored benchmark results.
-   Results include sample size and test conditions.
-   Any claimed improvement is supported by comparable runs.

------------------------------------------------------------------------

# Phase 10 --- Adaptive routing

## Step 10.1: Establish a reliable reward signal

### What to build

Combine normalized quality, cost and latency into a reward, for example:

`reward = alpha * quality - beta * normalized_cost - gamma * normalized_latency`

Define how quality is obtained and how missing evaluations are handled.

### Why

An adaptive policy cannot learn meaningfully from noisy, missing or
untrusted feedback. Establish a reliable reward signal first.

### Verify

-   Reward is bounded or normalized.
-   Missing quality is not silently treated as perfect.
-   Weights and reward version are recorded.

## Step 10.2: Implement contextual bandit selection

### What to build

Start with Thompson Sampling or UCB. Context may include task category,
complexity, prompt size and budget. Actions are only eligible models.

### Why

A contextual bandit offers a practical way to balance exploration and
exploitation without the complexity of full reinforcement learning.

### Verify

-   Hard eligibility constraints still run before selection.
-   Exploration budget is enforced.
-   Fixed policy remains available.
-   Policy decisions and rewards are persisted.

## Step 10.3: Add offline evaluation and policy promotion

### What to build

Evaluate a candidate policy on historical or benchmark data before
enabling it for live traffic. Use staged rollout and rollback.

### Why

A policy that appears successful on a few live requests may regress
other task categories or exceed budget.

### Verify

-   Candidate policies can be compared offline.
-   Promotion requires passing configured quality/cost/reliability
    thresholds.
-   Previous policy can be restored.
-   Every request records the policy version used.

------------------------------------------------------------------------

# Phase 11 --- Frontend product

## Step 11.1: Establish dashboard shell

### What to build

Create navigation and shared layout for:

-   Overview.
-   Playground.
-   Routing explorer.
-   Requests.
-   Analytics.
-   Evaluations.
-   Benchmarks.
-   Models/providers.
-   Settings.

### Why

A consistent shell makes the product easier to navigate and lets pages
be implemented incrementally.

### Verify

-   All pages load.
-   Navigation works.
-   Layout is responsive.
-   Loading, error and empty states exist.

## Step 11.2: Build the playground

### What to build

Provide:

-   Prompt/message editor.
-   Automatic or manual model mode.
-   Policy selector.
-   Budget/latency constraints.
-   Submit action.
-   Response display.
-   Routing explanation.
-   Usage, cost and latency details.
-   Fallback indicator.

### Why

The playground is the fastest way for an interviewer or developer to
experience the core value of RouteX.

### Verify

-   It calls the real backend.
-   It displays the actual selected model and decision reason.
-   It distinguishes request failure from empty response.
-   It does not expose provider credentials.

## Step 11.3: Build routing explorer

### What to build

Show the routing decision, candidate eligibility, component scores,
selected candidate and attempt timeline.

### Why

This page proves that RouteX is an inspectable routing platform rather
than a black-box proxy.

### Verify

-   Data comes from persisted routing decisions.
-   Excluded candidates show reasons.
-   Retries and fallbacks are shown as separate attempts.

## Step 11.4: Build analytics and evaluation pages

### What to build

Use real analytics APIs for request volume, costs, latency, provider
distribution and evaluation metrics. Include date filters and clear
units.

### Why

Analytics makes operational behavior visible. Evaluation pages show
whether the routing policy is actually delivering useful results.

### Verify

-   Charts reflect backend data.
-   Currency and time units are clear.
-   Empty and partial data are handled.
-   No hardcoded demo values are presented as live metrics.

## Step 11.5: Build provider/model settings

### What to build

Allow authorized administrators to enable/disable providers and models,
update verified metadata and configure routing policy weights.

### Why

The model registry and routing policy need controlled operational
management.

### Verify

-   Changes require authorization.
-   Every change is audited.
-   Secret values are masked and never returned in full.
-   Invalid weights/pricing are rejected.

------------------------------------------------------------------------

# Phase 12 --- Authentication and security

## Step 12.1: Add users and sessions

### What to build

Implement registration/login or a secure authentication provider. Hash
passwords with Argon2 if managing passwords directly. Use short-lived
access tokens and secure refresh/session handling.

### Why

Once requests, costs and provider credentials belong to users, access
isolation becomes essential.

### Verify

-   Passwords are never stored in plaintext.
-   Expired/invalid sessions are rejected.
-   Logout/revocation behavior is tested.

## Step 12.2: Add RouteX API keys

### What to build

Allow users to create, label, revoke and rotate API keys. Display the
raw key only once and store a secure hash.

### Why

Applications need a machine-to-machine way to call RouteX without using
a human dashboard session.

### Verify

-   Raw keys cannot be retrieved later.
-   Revoked keys stop working.
-   Keys are scoped to the correct user/project.
-   Rate limits are enforced per key.

## Step 12.3: Enforce tenant isolation

### What to build

Every request, analytics query, model setting and key operation must
verify ownership/role.

### Why

Authentication without authorization can still expose another user's
prompts, costs or settings.

### Verify

-   Cross-user resource access is rejected.
-   Tests cover list, detail, update and delete paths.
-   Administrative actions require explicit roles.

------------------------------------------------------------------------

# Phase 13 --- Testing and CI

## Step 13.1: Build the test pyramid

### What to test

-   Unit: classification, complexity, eligibility, scoring, pricing and
    reward.
-   Adapter: normalized provider responses and error mapping.
-   Integration: database, repositories and API routes.
-   End-to-end: submit prompt, route, execute mock provider, persist
    result, retrieve history.
-   Security: authentication, authorization, rate limits and secret
    redaction.

### Why

The routing engine is a decision system. Tests must verify both the
selected result and the reason it was selected.

### Verify

-   Default test suite does not require paid API calls.
-   Live provider tests are explicitly marked.
-   CI runs deterministic tests.
-   Failure and boundary cases are covered.

## Step 13.2: Add CI

### What to build

A GitHub Actions workflow that installs dependencies, runs
lint/format/type checks and executes tests. Add migration validation
when practical.

### Why

CI prevents broken changes from silently entering the main branch and
makes the repository easier for interviewers to evaluate.

### Verify

-   Pull requests trigger CI.
-   Failed tests fail the workflow.
-   Secrets are stored in repository/environment secrets, not YAML.

------------------------------------------------------------------------

# Phase 14 --- Docker and deployment

## Step 14.1: Dockerize backend and frontend

### What to build

Use separate Dockerfiles, non-root runtime users where practical, pinned
base images and production commands. Keep development reload settings
out of production images.

### Why

Containers make local and deployment environments more consistent.

### Verify

-   Backend image builds.
-   Frontend image builds.
-   Containers start with documented environment variables.
-   Health checks work.

## Step 14.2: Prepare production services

### What to build

Select hosting for:

-   Next.js frontend.
-   FastAPI backend.
-   Managed PostgreSQL.
-   Managed Redis if required.
-   Langfuse or an alternative tracing deployment.

### Why

Managed services reduce operational overhead for an individual portfolio
project. Keep the first deployment simple and affordable.

### Verify

-   Production database is private.
-   HTTPS is enabled.
-   Secrets are configured securely.
-   Migrations run safely.
-   Logs and health checks are accessible.

## Step 14.3: Add operational safeguards

### What to build

Set request limits, timeouts, provider spending limits, rate limits,
retention settings and backup procedures. Add alerts for provider
failures and unusual cost.

### Why

A public LLM gateway can incur real provider charges. Operational
controls are required before allowing public use.

### Verify

-   A request cannot exceed configured limits without explicit policy.
-   Rate limits work.
-   Backup/restore procedure is documented.
-   Provider spend can be capped independently where provider consoles
    support it.

------------------------------------------------------------------------

# Phase 15 --- Portfolio and release quality

## Step 15.1: Write the README

Include:

1.  What RouteX does.
2.  Problem statement.
3.  Architecture diagram.
4.  Key routing algorithm.
5.  Supported providers/models.
6.  Local setup.
7.  Environment variables.
8.  API examples.
9.  Tests and benchmark methodology.
10. Screenshots.
11. Deployment link.
12. Known limitations and roadmap.

### Why

A hiring manager may spend only a few minutes reviewing a repository.
The README should make the engineering problem, implementation and
evidence easy to understand.

## Step 15.2: Prepare a technical demonstration

Demonstrate one request end to end:

1.  Submit a coding prompt.
2.  Show the classifier output.
3.  Show candidate eligibility.
4.  Show the selected model and score.
5.  Show the provider response.
6.  Show usage, cost and latency.
7.  Trigger a controlled provider failure in a test environment.
8.  Show fallback as a separate attempt.
9.  Open the trace and request history.
10. Compare routing policies on the benchmark.

### Why

A live technical demonstration communicates more than a list of
technologies. It gives interviewers evidence that you understand the
system.

## Step 15.3: Make only evidence-backed claims

Do not write "reduces LLM cost by 60%" unless a reproducible benchmark
supports it. Instead state the measured workload, baseline, policy,
sample size and observed result.

### Why

Engineering credibility depends on reproducibility and honest
limitations.

------------------------------------------------------------------------

# Suggested 6-week schedule

  -----------------------------------------------------------------------
  Week                    Focus                   Exit criterion
  ----------------------- ----------------------- -----------------------
  1                       Repo, FastAPI, DB, two  One API can call either
                          provider adapters       provider

  2                       Registry, classifier,   Preview endpoint
                          complexity,             explains a
                          eligibility, scoring    deterministic decision

  3                       Fallback, usage,        Failed attempt and cost
                          pricing, budgets        are tracked correctly

  4                       Observability and       Baseline comparison
                          benchmark/evaluation    report is generated

  5                       Dashboard and           User can submit and
                          authentication          inspect a real request

  6                       Adaptive policy,        Demonstrable deployed
                          Docker, deployment,     project with verified
                          README                  tests
  -----------------------------------------------------------------------

The schedule is a planning estimate. Spend more time on any phase that
has not met its exit criteria.

# Final release checklist

-   [ ] Two or more real provider adapters work.
-   [ ] Provider responses share a normalized contract.
-   [ ] Model registry contains verified metadata.
-   [ ] Hard constraints are enforced before scoring.
-   [ ] Routing decisions are explainable and persisted.
-   [ ] Retries and fallback are bounded and tested.
-   [ ] Token usage distinguishes reported from estimated.
-   [ ] Pricing is versioned and cost uses decimal arithmetic.
-   [ ] Observability does not leak secrets or sensitive prompts.
-   [ ] Benchmarks compare policies on the same dataset.
-   [ ] Evaluation methodology and limitations are documented.
-   [ ] Adaptive routing is gated by offline evaluation.
-   [ ] Authentication and tenant isolation are tested.
-   [ ] Dashboard uses real backend data.
-   [ ] Docker build and deployment instructions work.
-   [ ] README includes architecture, setup, demo and measured results.
