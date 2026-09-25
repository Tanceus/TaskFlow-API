# TaskFlow status

Verified on 24 September 2026 from `d:\5th FAANG\TaskFlow API` on Windows PowerShell.

## What changed in this pass

No new product features. The API and UI behavior are the same.

- `frontend/.env.example` now targets port 8000, which is the Compose default. The local gitignored `frontend/.env` still points at 8080 because that is the port in use here.
- README links to `RUNBOOK.md`, lists `CORS_ORIGINS` and `API_PORT`, and states that deployment is not configured.
- `RUNBOOK.md` is the operator guide. Commands in it were run, except bash equivalents, `docker compose logs -f` left running, `npm run preview`, and a host-run Uvicorn process.

## How to start it

```powershell
$env:API_PORT="8080"
docker compose up --build -d
cd frontend
npm run dev
```

App: http://localhost:5173 when that port is actually Vite. API docs: http://localhost:8080/docs.

Omit `API_PORT` only when host port 8000 is free. `docker compose up --build` without it was not re-run in this pass; an earlier attempt failed because port 8000 was already taken.

## Verification

- `pytest`: 99 passed in 9.66s. `pytest tests/test_health.py::test_health_reports_database_and_redis` passed.
- `npm run build` in `frontend/`: succeeded.
- `docker compose build` and `docker compose pull`: succeeded. Postgres 16 and Redis 7 images were pulled. The API image was built locally.
- `docker compose config`, `ps`, `logs --tail 20`, `restart`, `down`, `up -d`, and `down -v` all succeeded. After `down -v`, `API_PORT=8080 docker compose up -d` started a new empty volume.
- Final container status: `api`, `postgres`, and `redis` are healthy. API is published on `8080:8000`.
- `GET /health` returned `status=ok`, database up, Redis up.
- Register, login, `/me`, create task, list, update, complete, and delete all succeeded against `http://127.0.0.1:8080`.
- The same login and task list succeeded through the Vite proxy at `http://[::1]:5173`. `127.0.0.1:5173` is a different program on this machine, so `localhost` can be ambiguous.
- `docker compose exec redis redis-cli ping` returned `PONG`.
- Secrets: Compose and `.env.example` contain only the documented local database password and placeholder JWT secret. No third-party API keys. Production startup still rejects those placeholders.
- `git status` could not run. This directory is not a git repository.

## Limitations

- No deployment configuration.
- No formatter, linter, frontend tests, coverage, or Alembic migrations.
- No refresh tokens or token revocation.
- PostgreSQL and Redis are not published to the host.
- A leaked access token works until it expires.
- Cache invalidation can be stale until the TTL if Redis fails during a write.
