# Development Setup

## Verified Local Tool Versions

| Tool | Version |
| --- | --- |
| Python | `3.12.10` |
| Git | `2.56.1.windows.1` |
| Node.js | `v26.13.1` |
| Docker | Not installed / not on PATH |

## Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the API server:

```powershell
uvicorn app.main:app --reload
```

- Health check: `http://localhost:8000/api/v1/health`
- Swagger UI: `http://localhost:8000/docs`
