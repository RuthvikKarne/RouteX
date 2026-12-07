# RouteX

**RouteX** is a production-oriented adaptive LLM gateway and LLMOps platform. It accepts application requests, classifies tasks and complexity, filters eligible models against hard constraints, scores candidates, executes requests through provider-neutral adapters with bounded retries and fallback, and records decisions, usage, latency, and cost.

## Project Structure

- `backend/` — FastAPI application, routing engine, provider adapters, persistence, and tests
- `frontend/` — Next.js App Router dashboard (TypeScript, Tailwind CSS, Recharts, TanStack Query)
- `infrastructure/` — Docker Compose and deployment configuration
- `docs/` — Architecture, setup, product scope, and implementation status

## Documentation

- [AGENTS.md](AGENTS.md) — Repository engineering contract
- [SKILL.md](SKILL.md) — Step-by-step implementation playbook
- [docs/implementation-status.md](docs/implementation-status.md) — Current progress and checklist
- [docs/development-setup.md](docs/development-setup.md) — Local environment setup
- [docs/product-scope.md](docs/product-scope.md) — MVP boundary and acceptance criteria
