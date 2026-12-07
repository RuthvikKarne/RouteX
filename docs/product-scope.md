# RouteX — Product Scope (MVP)

## MVP Summary

The first usable RouteX release is a modular-monolith LLM gateway that accepts chat completion requests, classifies task category and complexity deterministically, filters eligible models against hard constraints (capabilities, context window, budget, availability), scores candidates using configurable weights, executes completions through provider-neutral adapters with bounded fallback, and persists request, attempt, token, latency, and estimated-cost records.

## In Scope (MVP)

- Two or more LLM providers behind a common adapter interface
- Normalized chat-completion API (`/api/v1/chat/completions`)
- Model registry with capabilities, context limits, and pricing metadata
- Deterministic task classification and complexity estimation
- Rule-based routing with hard eligibility filters and decision explanations
- Bounded retries and automatic fallback
- Token, latency, and decimal-based estimated-cost capture
- Persisted request and attempt history in PostgreSQL
- Playground UI and core analytics backed by real persisted data
- Automated unit and integration tests (mocked external providers by default)

## Explicitly Deferred (Post-MVP)

- Adaptive routing (contextual bandit / Thompson Sampling / UCB) — deferred until reliable telemetry and benchmark datasets exist
- Multi-region high availability and microservice decomposition
- Reinforcement learning from unvalidated feedback
