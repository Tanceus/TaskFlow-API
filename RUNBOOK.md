# TaskFlow runbook

How to set up, run, test, and explain this project. Commands below were checked on Windows PowerShell from `d:\5th FAANG\TaskFlow API` unless a line says otherwise.

No cloud accounts or third-party API keys are required.

## 1. Prerequisites

| Software | Used here | Why |
| --- | --- | --- |
| Python | 3.13.0 | Backend and tests. The Docker image uses Python 3.12. |
| Docker Desktop | Docker 29.7.2, Compose v5.3.1 | API, PostgreSQL, and Redis |
| Node.js | v20.12.2 | Frontend |
| npm | 10.5.2 | Frontend packages |

PostgreSQL and Redis are started by Compose. You do not install them separately for the normal path.

## 2. Initial setup

This folder is not a git repository yet. After it is cloned or copied, the project root is the directory that contains `docker-compose.yml`.

```powershell
cd "d:\5th FAANG\TaskFlow API"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd frontend
copy .env.example .env
npm install
cd ..
copy .env.example .env
```

`copy .env.example .env` at the repo root is only needed if you run the API on the host. Docker Compose injects its own environment and does not read that file.

`frontend/.env` must point `VITE_PROXY_TARGET` at the API's published host port. The example uses port 8000. If you start Compose with `API_PORT=8080`, change the frontend file to `http://127.0.0.1:8080`.

There is no manual database setup. The API creates `users` and `tasks` on startup.

Bash equivalents (`source .venv/bin/activate`, `cp`) were not executed on this machine.

## 3. Run locally

Start the API, PostgreSQL, and Redis:

```powershell
$env:API_PORT="8080"
docker compose up --build
```

Leave that terminal open. `API_PORT=8080` is required on this machine because port 8000 is already taken. On a machine where 8000 is free, omit that line. The API inside the container still listens on port 8000.

In a second terminal:

```powershell
cd "d:\5th FAANG\TaskFlow API\frontend"
npm run dev
```

| What | URL |
| --- | --- |
| App | http://localhost:5173 |
| API docs | http://localhost:8080/docs |
| Health | http://localhost:8080/health |

Use port 8000 in those API URLs when you did not set `API_PORT`.

The frontend dev server proxies `/api` and `/health` to `VITE_PROXY_TARGET`.

## 4. Docker

Run these from the project root.

| Command | What it does | Checked |
| --- | --- | --- |
| `docker compose up --build` | Build the API image and start all services in the foreground | This machine fails on host port 8000 because that port is already in use. `$env:API_PORT="8080"; docker compose up --build -d` was verified. |
| `docker compose up -d` | Start existing images in the background | Verified with `API_PORT=8080`. |
| `docker compose down` | Stop and remove containers and the network. Keeps the database volume. | Verified. |
| `docker compose down -v` | Same as `down`, and deletes the Postgres volume | Verified. The next start creates empty tables. |
| `docker compose ps` | Show service status | Verified. |
| `docker compose logs` | Print service logs | Verified with `--tail 20`. |
| `docker compose logs -f` | Follow logs until you press Ctrl+C | Same Compose command as `logs`. Follow mode was not left running. |
| `docker compose restart` | Restart all services | Verified. |
| `docker compose build` | Build the API image | Verified. |
| `docker compose pull` | Pull `postgres:16-alpine` and `redis:7-alpine` | Verified. The API image is built locally, not pulled. |

`docker compose config` was also run. It printed the resolved Compose file, with the API published on `${API_PORT:-8000}`.

## 5. Testing

From the project root, with the virtual environment active:

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m pytest tests/test_health.py
.\.venv\Scripts\python -m pytest tests/test_health.py::test_health_reports_database_and_redis
```

All three were run. The full suite passed. Tests use in-memory SQLite and do not need Docker.

There is no frontend test script and no coverage tool in `requirements.txt` or `frontend/package.json`. Do not run `pytest --cov` or `npm test`; those commands are not set up.

## 6. Development commands

| Goal | Command | Notes |
| --- | --- | --- |
| Backend tests | `.\.venv\Scripts\python -m pytest` | Supported |
| Frontend dev server | `npm run dev` from `frontend/` | Supported |
| Frontend production build | `npm run build` from `frontend/` | Supported |
| Frontend preview of `dist/` | `npm run preview` from `frontend/` | Script exists. Not started during this check. |
| API logs | `docker compose logs api` | Supported |
| Follow API logs | `docker compose logs -f api` | Same family as `logs`. Not left running. |

Formatting, linting, and database migrations are not configured. Tables are created with SQLAlchemy `create_all` when the API starts. There is no Alembic command.

Running Uvicorn on the host (`python -m uvicorn app.main:app --reload`) is installed, but it is not the normal path. Compose does not publish PostgreSQL or Redis to the host, so that process cannot reach the Compose database unless you change `DATABASE_URL` and `REDIS_URL` yourself. That host command was not used for the smoke test.

## 7. API testing

These calls were made against `http://127.0.0.1:8080` after Compose was up. Replace `8080` with `8000` if that is your `API_PORT`.

Health:

```powershell
curl.exe http://127.0.0.1:8080/health
```

Register:

```powershell
curl.exe -s -X POST http://127.0.0.1:8080/api/v1/auth/register -H "Content-Type: application/json" -d "{\"email\":\"ada@example.com\",\"password\":\"password123\",\"full_name\":\"Ada Lovelace\"}"
```

Login:

```powershell
curl.exe -s -X POST http://127.0.0.1:8080/api/v1/auth/login -H "Content-Type: application/json" -d "{\"email\":\"ada@example.com\",\"password\":\"password123\"}"
```

Copy `access_token` into `TOKEN`, then:

```powershell
curl.exe -s http://127.0.0.1:8080/api/v1/auth/me -H "Authorization: Bearer TOKEN"
curl.exe -s -X POST http://127.0.0.1:8080/api/v1/tasks -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" -d "{\"title\":\"Interview demo\"}"
curl.exe -s http://127.0.0.1:8080/api/v1/tasks -H "Authorization: Bearer TOKEN"
```

Interactive docs: http://127.0.0.1:8080/docs

## 8. Debugging

**Port already in use**

```powershell
netstat -ano | findstr ":8000"
docker ps
```

Another program, or an older container, is bound to 8000. Start TaskFlow on 8080:

```powershell
$env:API_PORT="8080"
docker compose up --build -d
```

Point `frontend/.env` at `http://127.0.0.1:8080` and restart `npm run dev`.

**Docker is not running**

```powershell
docker info
```

If this fails, start Docker Desktop and wait until `docker info` succeeds.

**Database unavailable**

```powershell
docker compose ps
docker compose logs postgres
docker compose logs api
```

`postgres` should be healthy before `api` starts. If the API logs say the database is not available, run `docker compose restart api` after Postgres is healthy.

**Redis unavailable**

```powershell
docker compose logs redis
docker compose exec redis redis-cli ping
```

A healthy Redis replies `PONG`. If Redis is down, `/health` stays HTTP 200 with `"redis": "down"` and `"status": "degraded"`. Task lists then read PostgreSQL directly.

**Something else is already using port 5173**

```powershell
netstat -ano | findstr ":5173"
curl.exe -s http://127.0.0.1:5173/health
```

On this machine, `127.0.0.1:5173` belonged to a different app. Vite still started on `[::1]:5173`. `http://localhost:5173` can hit either one. If the page is not TaskFlow, stop the other process or start Vite on another port with `npm run dev -- --port 5174`, and add that origin to `CORS_ORIGINS` only if the browser calls the API host directly.

**Frontend cannot reach the API**

```powershell
curl.exe http://127.0.0.1:8080/health
Get-Content frontend\.env
```

`VITE_PROXY_TARGET` must be the same host and port as the published API. Restart `npm run dev` after changing `.env`.

**Environment variable missing**

Compose does not need a root `.env`. A host-run API reads `.env` via Pydantic settings. Compare your file with `.env.example`. `ENVIRONMENT=production` refuses the placeholder `JWT_SECRET`.

**Dependency install problems**

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
cd frontend
npm install
```

Use the project virtual environment. Do not install backend packages into a different Python.

## 9. Shutdown and cleanup

Stop the Vite terminal with Ctrl+C.

```powershell
docker compose down
```

That removes containers and the network. The Postgres volume remains, so users and tasks are still there next time.

```powershell
docker compose down -v
```

That also deletes the database volume. Use it when you want an empty database.

## 10. Deployment

Deployment is not currently configured.

## 11. Project structure

| Path | What it is |
| --- | --- |
| `app/main.py` | FastAPI app, error handlers, CORS, startup |
| `app/routers/` | HTTP routes for health, auth, and tasks |
| `app/services/` | Register, login, task rules, Redis cache, rate limit |
| `app/models/` | `users` and `tasks` tables |
| `app/schemas/` | Request and response validation |
| `app/dependencies/` | Database session, current user, rate limit |
| `tests/` | Pytest suite. SQLite in memory, fake Redis |
| `frontend/src/` | React screens and the API client |
| `Dockerfile` | API image only. The UI is not in this image |
| `docker-compose.yml` | API, PostgreSQL 16, Redis 7 |
| `.env.example` | Host API settings. No real secrets |
| `frontend/.env.example` | Proxy target for Vite |
| `docs/screenshots/` | Login and dashboard pictures used by the README |
| `RUNBOOK.md` | This file |

## 12. 5-Minute Interview Demo

1. From the project root, start the stack: `$env:API_PORT="8080"; docker compose up --build -d` (drop `API_PORT` if port 8000 is free).
2. From `frontend/`, run `npm run dev` and open http://localhost:5173.
3. Register, create a task, edit it, mark it complete, and delete it. Show the dashboard counts.
4. Open http://localhost:8080/docs and show `/health` and the task routes.
5. Open the architecture diagram in `README.md`: browser, FastAPI, service layer, PostgreSQL, Redis.
6. In another terminal run `.\.venv\Scripts\python -m pytest` and point at `tests/`.
7. Explain one decision: task lists are cached in Redis with a TTL and cleared when a task changes. If Redis is down, the API still reads PostgreSQL and `/health` reports Redis as down instead of taking the whole service offline.
