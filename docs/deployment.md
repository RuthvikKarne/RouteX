# RouteX Deployment Guide

## Local Full-Stack via Docker Compose

1. Copy `.env.example` to `.env` and set provider keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`).
2. Start all services:

```bash
docker compose -f infrastructure/docker-compose.yml up --build
```

3. Run database migrations inside the backend container:

```bash
docker compose -f infrastructure/docker-compose.yml exec backend alembic upgrade head
```

## Production Targets

- **Frontend:** Deploy `frontend/` to Vercel with `NEXT_PUBLIC_API_URL` pointing to the backend HTTPS URL.
- **Backend:** Deploy `backend/Dockerfile` to AWS ECS/EC2 behind HTTPS.
- **Data:** Managed PostgreSQL 16 + Managed Redis 7.
