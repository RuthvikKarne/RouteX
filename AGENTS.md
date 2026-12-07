# RouteX --- Agent Instructions

> Repository-level operating contract for AI coding agents working on
> RouteX.

## 1. Mission

Build **RouteX**, a production-oriented adaptive LLM gateway and LLMOps
platform. RouteX accepts an application request, determines which
eligible model should handle it, executes the request through a provider
adapter, records the decision and execution telemetry, and makes the
result measurable.

The project is not a chatbot wrapper and not a dashboard-only demo. Its
engineering value comes from:

-   A provider-neutral LLM gateway.
-   A transparent, testable routing engine.
-   Hard constraint enforcement for budget, context window, capabilities
    and availability.
-   Resilient execution with bounded retries and fallback.
-   Accurate token and cost accounting.
-   Observability and reproducible evaluations.
-   A benchmark that compares routing policies using real measured
    outcomes.
-   A usable API and dashboard backed by real persisted data.

Do not claim that RouteX reduces cost, improves quality, or lowers
latency until benchmark evidence demonstrates it.

## 2. Product goals

### Primary user journey

1.  A user submits a chat completion request.
2.  RouteX validates the request and the user's limits.
3.  The router classifies the task and estimates its requirements.
4.  The model registry supplies eligible, currently available models.
5.  The routing policy scores eligible models.
6.  RouteX records the decision and its explanation.
7.  The provider adapter executes the request.
8.  If a retryable failure occurs, RouteX may use a bounded retry or
    fallback.
9.  RouteX normalizes the provider response.
10. RouteX persists usage, cost, latency, attempts and status.
11. The API returns the completion and useful routing metadata.
12. The dashboard and evaluation system read the same persisted records.

### Non-goals for the initial release

-   Training a foundation model.
-   Building a general-purpose autonomous agent platform.
-   Supporting every LLM provider at launch.
-   Claiming production-grade multi-region high availability.
-   Using reinforcement learning before a reliable benchmark and
    feedback dataset exist.
-   Building a complex microservice architecture before a modular
    monolith is justified.

## 3. Source-of-truth rules

Before changing code:

1.  Read this file.
2.  Read `SKILL.md` for the implementation workflow.
3.  Inspect the existing repository and current branch.
4.  Read the relevant modules, tests, migrations and configuration.
5.  Treat existing working behavior as intentional unless evidence shows
    otherwise.
6.  Do not overwrite user changes or unrelated work.
7.  Do not invent API contracts, model IDs, prices, environment
    variables or provider capabilities.
8.  If a required decision is unknown, identify the assumption and
    choose the smallest reversible default. Ask the user only when the
    decision blocks safe progress.

When repository code conflicts with this document, inspect the code and
tests first. Update documentation when an intentional design decision
changes.

## 4. Preferred architecture

Use a **modular monolith** initially. Keep boundaries explicit so
components can be separated later if real scaling needs justify it.

### Backend

-   Python 3.11 or newer.
-   FastAPI for HTTP APIs.
-   Pydantic for request/response validation and settings.
-   SQLAlchemy 2.x for persistence.
-   Alembic for schema migrations.
-   PostgreSQL for durable application data.
-   Redis for cache, rate-limit state and later asynchronous
    coordination.
-   LiteLLM or provider SDKs behind RouteX-owned adapter interfaces.
-   Pytest for automated tests.
-   Langfuse for optional traces and observability.
-   DeepEval and custom deterministic evaluators for quality testing.

### Frontend

-   Next.js App Router.
-   TypeScript.
-   Tailwind CSS.
-   Recharts for charts.
-   TanStack Query for server state.
-   A small, consistent component system.

### Infrastructure

-   Docker and Docker Compose for local dependencies.
-   Environment-based configuration.
-   GitHub Actions for CI when the core test suite is stable.
-   Deploy frontend and backend separately if operationally useful.

### Architectural rule

Third-party SDKs must not leak throughout the application.
Provider-specific code belongs behind adapters. The routing engine must
not call provider SDKs directly.

## 5. Core domain concepts

Use consistent names across code, API, database and documentation.

-   **Provider:** External service or local runtime, such as OpenAI,
    Google, Anthropic or an Ollama server.
-   **Model:** A specific provider model identifier with known
    capabilities and pricing metadata.
-   **Model capability:** Supported task types, context limits,
    modalities and structured-output support.
-   **Routing policy:** A named, versioned set of eligibility rules and
    scoring weights.
-   **Routing decision:** The selected model, eligible candidates,
    scores and explanation for one request.
-   **Request:** The logical user request handled by RouteX.
-   **Attempt:** One execution against one provider/model. A request may
    have multiple attempts.
-   **Usage:** Input/output token counts and provider-reported usage
    metadata.
-   **Cost record:** A calculated estimate using a versioned pricing
    snapshot.
-   **Evaluation:** A measured quality result for an output.
-   **Benchmark run:** A reproducible comparison of one or more policies
    on a fixed dataset.

Keep `request_id` distinct from `attempt_id`. One request can have
multiple attempts.

## 6. Routing correctness and safety invariants

These rules are mandatory:

1.  **Eligibility before scoring.** Filter models that cannot satisfy
    hard constraints before comparing scores.
2.  Never select a model that exceeds a hard maximum cost, context,
    latency policy or required capability.
3.  Never assume that a model's name proves a capability. Use registry
    metadata.
4.  Missing or stale pricing must be visible. Do not report fabricated
    exact cost.
5.  Distinguish estimated cost from provider-billed cost.
6.  Use provider-reported token usage when available. Mark estimates as
    estimates.
7.  A fallback is a new attempt, not an overwrite of the original
    attempt.
8.  Do not retry authentication errors, malformed requests or other
    non-retryable failures.
9.  Bound retries and fallback attempts. Prevent retry loops.
10. Use timeouts and cancellation where supported.
11. Keep provider API keys server-side. Never return secrets to the
    client or write them to logs.
12. Do not store raw prompts or completions unless necessary and
    configured. Support redaction and retention.
13. Never train an adaptive policy from untrusted feedback without
    validation.
14. Keep a deterministic routing mode for debugging and reproducible
    benchmarking.
15. Persist the policy version and model-registry/pricing snapshot used
    for each decision.

## 7. Routing policy design

Implement routing in distinct stages:

### Stage A --- Request analysis

Extract or calculate:

-   Task category.
-   Complexity estimate.
-   Prompt and context size.
-   Required output format.
-   Required model capabilities.
-   User budget and latency limits.
-   Privacy or provider restrictions, if configured.

A lightweight deterministic classifier should be the initial baseline.
An LLM-based classifier may be an optional enhancement, not a mandatory
dependency for every request.

### Stage B --- Eligibility filtering

Reject a model candidate when it:

-   Is disabled or unhealthy.
-   Does not support the required task/capability.
-   Cannot accept the context size.
-   Exceeds a hard cost limit based on a conservative estimate.
-   Violates a user/provider restriction.
-   Is unavailable due to circuit-breaker state.

Return a useful reason for every excluded candidate where appropriate.

### Stage C --- Scoring

Normalize quality, cost efficiency, latency and reliability to
comparable ranges. Make weights configurable and versioned.

A starting formula is:

`score = w_quality * quality + w_cost * cost_efficiency + w_latency * latency_score + w_reliability * reliability`

The weights must have documented defaults and validation. Do not confuse
a score with a probability of success.

### Stage D --- Decision explanation

Persist:

-   Selected model/provider.
-   Policy ID and version.
-   Task category and complexity.
-   Candidate eligibility results.
-   Candidate component scores.
-   Final score.
-   Selection reason.
-   Pricing snapshot reference.
-   Decision timestamp.

Avoid exposing sensitive internal data in public API responses.

## 8. Provider adapter contract

Each adapter should implement a common application-owned interface. The
exact interface can evolve, but it must support:

-   Provider/model identity.
-   Async completion.
-   Normalized content and finish reason.
-   Input/output usage when available.
-   Provider request ID when available.
-   Latency measurement.
-   Structured error classification.
-   Timeout/cancellation behavior.
-   Optional streaming as a later capability.

Use typed Pydantic models or dataclasses for normalized results. Avoid
untyped dictionaries across core boundaries.

Provider errors should be normalized into categories such as:

-   Authentication.
-   Invalid request.
-   Rate limited.
-   Timeout.
-   Provider unavailable.
-   Context length exceeded.
-   Unknown/transient.

## 9. Persistence requirements

Use migrations for every schema change. Do not rely on automatic table
creation in production.

Minimum entities:

-   users
-   api_keys
-   providers
-   models
-   routing_policies
-   requests
-   routing_decisions
-   model_attempts
-   token_usage
-   pricing_snapshots
-   cost_records
-   evaluations
-   benchmark_runs
-   benchmark_results
-   model_performance
-   audit_logs

Add foreign keys, indexes, timestamps, uniqueness constraints and
tenant/user ownership where applicable. Use decimal/numeric types for
monetary values; avoid binary floating-point as the source of truth for
money.

Store prompt/response data only under explicit retention and privacy
settings. Consider storing hashes, redacted text or metadata instead.

## 10. API design conventions

Use a versioned prefix: `/api/v1`.

Expected core endpoints:

-   `POST /chat/completions`
-   `POST /route/preview`
-   `GET /models`
-   `GET /providers`
-   `GET /requests`
-   `GET /requests/{request_id}`
-   `GET /analytics/overview`
-   `GET /analytics/costs`
-   `GET /analytics/latency`
-   `GET /routing/policies`
-   `POST /evaluations/run`
-   `GET /evaluations`
-   `POST /benchmarks/run`
-   `GET /benchmarks/{benchmark_run_id}`

Keep API schemas separate from ORM models. Validate input and return
stable error shapes. Document status codes and examples in OpenAPI.

## 11. Observability

For each request and attempt, capture useful operational metadata:

-   Correlation/request ID.
-   Attempt ID and sequence.
-   Provider and model.
-   Routing policy/version.
-   Routing reason.
-   Start/end time and latency.
-   Token usage and whether usage is provider-reported or estimated.
-   Cost estimate and pricing snapshot version.
-   Retry/fallback events.
-   Normalized error category.
-   Final request status.

Do not log secrets. Redact sensitive content. Make tracing optional so
the application still works when an observability service is
unavailable.

## 12. Evaluation and benchmark standards

A benchmark must be reproducible.

Record:

-   Dataset name and version.
-   Dataset item IDs.
-   Prompt/template version.
-   Model/provider identifiers.
-   Routing policy and version.
-   Evaluator name/version.
-   Evaluation parameters.
-   Raw metric values.
-   Token usage, cost and latency.
-   Run timestamp and environment metadata.

Compare at least:

1.  Static baseline (one fixed model).
2.  Rule-based routing.
3.  Adaptive routing, only after it is implemented.

Use the same test items and comparable execution conditions. Report
sample size, failures and uncertainty where practical. Do not compare a
cached run against an uncached run without stating the difference.

Quality evaluation should combine deterministic checks where possible
with model-based judges where appropriate. Model-based judges are
imperfect; record judge model and rubric. Do not treat an LLM judge
score as objective truth.

## 13. Adaptive routing guardrails

Begin with a contextual bandit only after baseline routing, telemetry
and evaluation are reliable.

-   Context may include task category, complexity, context length and
    user constraints.
-   Actions are eligible models only.
-   Reward may combine normalized quality, cost and latency.
-   Enforce a minimum quality threshold.
-   Set an exploration budget.
-   Keep a fixed-policy mode.
-   Persist policy version and learning events.
-   Use offline evaluation before promoting a policy.
-   Support rollback to a previous policy.

Do not introduce an adaptive algorithm merely to use the term "AI". A
well-tested deterministic router is more valuable than an unvalidated
learning system.

## 14. Security requirements

-   Keep secrets in environment variables or a secrets manager.
-   Commit `.env.example`, never `.env`.
-   Hash user API keys; show raw keys only once at creation.
-   Encrypt provider credentials at rest if users can supply them.
-   Use Argon2 or another approved password hashing method.
-   Validate JWT issuer, audience, expiry and signing configuration.
-   Apply per-user and per-key rate limits.
-   Enforce tenant ownership on every data query.
-   Avoid SQL string concatenation; use ORM/parameterized queries.
-   Validate URLs and prevent server-side request forgery if users can
    configure endpoints.
-   Restrict CORS to known frontend origins in production.
-   Use HTTPS in production.
-   Redact prompt content and secrets from logs.
-   Add audit events for security-sensitive changes.

## 15. Testing expectations

Every feature should include tests at the appropriate level.

-   Unit tests for classifiers, eligibility, scoring and cost
    calculations.
-   Adapter tests with mocked provider responses.
-   Integration tests for database repositories and API routes.
-   Failure tests for timeouts, rate limits and fallback.
-   Contract tests for normalized provider outputs.
-   Security tests for authentication, authorization and tenant
    isolation.
-   Benchmark tests using a small deterministic fixture.

Tests must not call paid external LLM APIs by default. Mark
live-provider tests separately and require explicit environment
configuration.

## 16. Coding standards

-   Prefer small modules with one clear responsibility.
-   Use type hints for public functions and core domain objects.
-   Use async I/O for network/database paths where supported.
-   Do not make blocking network calls inside async request handlers.
-   Keep business logic out of FastAPI route functions.
-   Keep ORM models, API schemas and domain logic separate.
-   Use structured logging.
-   Use UTC timestamps in storage.
-   Use Decimal/Numeric for money.
-   Avoid premature abstraction and unnecessary microservices.
-   Add comments to explain non-obvious decisions, not obvious syntax.
-   Update docs and `.env.example` when configuration changes.

## 17. Required workflow for every task

1.  Restate the requested outcome internally and identify acceptance
    criteria.
2.  Inspect the relevant code and tests.
3.  Identify dependencies and risks.
4.  Propose a small implementation plan.
5.  Implement the smallest coherent change.
6.  Add or update tests.
7.  Run formatting, linting, type checks and relevant tests that exist.
8.  Inspect the diff for unrelated changes, secrets and regressions.
9.  Update docs/config examples.
10. Summarize files changed, commands run, results and remaining work.

Never say tests passed unless they were actually run and passed. If a
command cannot be run, state why.

## 18. Definition of done

A task is done only when:

-   Acceptance criteria are met.
-   Relevant tests pass.
-   Failure cases are handled.
-   API/schema/documentation changes are synchronized.
-   No secrets or generated artifacts were committed.
-   The diff contains no unrelated edits.
-   Known limitations are stated.

A release milestone is complete only when its end-to-end user journey
works using real backend data.

## 19. Suggested milestones

### M0 --- Repository foundation

Project skeleton, settings, health endpoint, lint/test setup, Docker
dependencies.

### M1 --- Provider gateway

Normalized provider interface, two providers, token/latency capture,
mocked tests.

### M2 --- Deterministic routing

Model registry, task classification, complexity estimation, eligibility,
scoring, decision explanation.

### M3 --- Reliability and accounting

Bounded retries, fallback, timeout, circuit breaker, pricing snapshots,
usage and cost persistence.

### M4 --- Observability and evaluations

Tracing, benchmark dataset, evaluators, baseline comparisons.

### M5 --- Product UI and security

Playground, routing explorer, analytics, authentication, API key
management.

### M6 --- Adaptive routing and release

Contextual bandit, offline validation, policy promotion/rollback,
deployment and operational documentation.

## 20. Agent response format

At the end of each implementation task, report:

-   **Outcome:** what now works.
-   **Design decisions:** important choices and why.
-   **Files changed:** concise list.
-   **Verification:** exact commands and actual results.
-   **Limitations:** known gaps or unverified behavior.
-   **Next step:** one recommended next task.

Do not claim deployment, external provider success, benchmark
improvement or security compliance without evidence.
