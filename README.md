# TaskFlow API

TaskFlow is a small task-management product: a React client in front of a FastAPI service, PostgreSQL for durable data, and Redis for short-lived task-list caching.

Day-to-day commands, troubleshooting, and a 5-minute interview demo are in [RUNBOOK.md](RUNBOOK.md).

## Architecture

```mermaid
flowchart TD
    Browser[React and Vite] --> API[FastAPI]
    subgraph API
        Routers[Routers]
        Deps[Auth, validation, rate limit]
        Services[Service layer]
        Routers --> Deps --> Services
    end
    Services --> DB[(PostgreSQL users and tasks)]
    Services --> Cache[(Redis task-list cache)]
```

A request enters a router, passes shared dependencies, and then calls a service. Services own the database transaction and the cache. Routers do not contain query or hashing logic.

Redis is an optimization. If it is down, list requests read PostgreSQL and the health check reports `degraded`. The API keeps serving traffic as long as PostgreSQL is up. After a Redis connection failure the API skips Redis for 30 seconds, then tries it again, so it recovers without a restart. The request that first hits the failure still waits for it. With the Redis container stopped in Docker Desktop, that wait was about 8 seconds, spent on the DNS lookup.

## Features

- Register, login, and a current-user endpoint
- Passwords hashed with bcrypt; responses never include the hash
- JWT access tokens on protected routes
- Create, read, update, delete, and complete tasks
- Filter by status, paginate, and sort
- Task lists cached in Redis with a TTL and invalidated on writes
- Central error responses and a `/health` check
- Per-IP rate limits, with a stricter limit on register and login
- In-memory rate-limit fallback when Redis is unavailable

## Tech stack

- React and Vite
- Plain CSS
- Python 3
- FastAPI
- PostgreSQL
- Redis
- SQLAlchemy
- Pydantic
- Pytest
- Docker and Docker Compose
- JWT authentication
- REST

## API

| Method | Path | Auth | Success | Purpose |
| --- | --- | --- | --- | --- |
| `GET` | `/` | No | 200 | Service name and links |
| `GET` | `/health` | No | 200 | Database and Redis status |
| `POST` | `/api/v1/auth/register` | No | 201 | Create an account |
| `POST` | `/api/v1/auth/login` | No | 200 | Return a JWT access token |
| `GET` | `/api/v1/auth/me` | Bearer | 200 | Return the current user |
| `POST` | `/api/v1/tasks` | Bearer | 201 | Create a task |
| `GET` | `/api/v1/tasks` | Bearer | 200 | List the current user's tasks |
| `GET` | `/api/v1/tasks/{task_id}` | Bearer | 200 | Get one task |
| `PATCH` | `/api/v1/tasks/{task_id}` | Bearer | 200 | Update a task |
| `DELETE` | `/api/v1/tasks/{task_id}` | Bearer | 204 | Delete a task |
| `POST` | `/api/v1/tasks/{task_id}/complete` | Bearer | 200 | Mark a task completed |

Interactive docs are at `/docs` after the API starts.

### List query parameters

| Parameter | Default | Notes |
| --- | --- | --- |
| `status` | all | `pending`, `in_progress`, or `completed` |
| `page` | `1` | 1 to 1,000,000 |
| `page_size` | `20` | 1 to 100 |
| `sort_by` | `created_at` | `created_at`, `updated_at`, `title`, `due_date`, `priority` |
| `order` | `desc` | `asc` or `desc` |

Priority sort uses low, medium, then high. It is not alphabetical.

### Common status codes

| Code | When |
| --- | --- |
| 401 | Missing, invalid, or expired token, or bad login |
| 404 | Task does not exist for the current user |
| 409 | Email is already registered |
| 422 | Request body or query failed validation |
| 429 | Rate limit exceeded |
| 503 | Database is down (any route that uses it) |

A task owned by someone else returns 404, so the API does not reveal that the id exists.

## Environment

Copy the example file and change the secret before any shared or production use:

```bash
cp .env.example .env
```

| Variable | Purpose |
| --- | --- |
| `ENVIRONMENT` | `development`, `test`, or `production`. Any other value stops the API from starting. |
| `DATABASE_URL` | SQLAlchemy URL for PostgreSQL |
| `REDIS_URL` | Redis connection URL |
| `JWT_SECRET` | HMAC secret for access tokens |
| `JWT_ALGORITHM` | Must be `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `CACHE_TTL_SECONDS` | Task-list cache lifetime |
| `RATE_LIMIT_ENABLED` | Turn rate limiting on or off |
| `RATE_LIMIT_REQUESTS` | API requests allowed per window per IP |
| `RATE_LIMIT_WINDOW_SECONDS` | API rate-limit window |
| `AUTH_RATE_LIMIT_REQUESTS` | Login and register requests per window per IP |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | Auth rate-limit window |
| `CORS_ORIGINS` | Browser origins allowed to call the API directly |
| `API_PORT` | Host port for the API container. Default `8000`. Used by Compose, not by the app process. |

`ENVIRONMENT=production` refuses to start when `JWT_SECRET` is missing, shorter than 32 characters, or one of the placeholder values in `.env.example` and Compose.

Docker Compose does not need a `.env` file. It injects local development values, including a non-production database password and JWT secret. Replace those before exposing the stack.

## Docker

From the project directory:

```bash
docker compose up --build
```

That starts three services:

| Service | Image / build | Published port |
| --- | --- | --- |
| `api` | Local Dockerfile | `8000` |
| `postgres` | `postgres:16-alpine` | internal only |
| `redis` | `redis:7-alpine` | internal only |

PostgreSQL and Redis stay on the Compose network so the stack can start when those ports are already taken on the host. The API reaches them at `postgres:5432` and `redis:6379`.

The API waits until PostgreSQL and Redis health checks pass, then creates the `users` and `tasks` tables on startup. Open `http://localhost:8000/docs`.

If port 8000 is already in use, pick another host port:

```bash
# PowerShell
$env:API_PORT="8080"; docker compose up --build

# bash
API_PORT=8080 docker compose up --build
```

Stop the stack with `Ctrl+C`, then `docker compose down`. Add `-v` to delete the Postgres volume.

## Frontend

The UI lives in `frontend/`. It is a Vite app with React and plain CSS. During development it proxies `/api` and `/health` to the FastAPI process, so the browser calls the real API and stores the JWT in `localStorage`.

Screens:

| Route | Screen |
| --- | --- |
| `/login` | Sign in |
| `/register` | Create an account |
| `/` | Dashboard with totals and recent tasks |
| `/tasks` | Filterable, paged task list |
| `/tasks/new` | Create a task |
| `/tasks/:id/edit` | Edit a task |
| `/tasks/:id/complete` | Confirm completion |
| `/tasks/:id/delete` | Confirm deletion |

Start the API first, then the UI. `frontend/.env.example` proxies to `http://127.0.0.1:8000`. If you set `API_PORT` to something else, put that same host port in `VITE_PROXY_TARGET`.

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

Open http://localhost:5173. If the API is published on another host port, set `VITE_PROXY_TARGET` in `frontend/.env` to match. For example, `API_PORT=8080` needs `VITE_PROXY_TARGET=http://127.0.0.1:8080`.

![Sign in](docs/screenshots/login.png)

![Dashboard](docs/screenshots/dashboard.png)

`npm run build` writes a static bundle to `frontend/dist`. That folder is gitignored.

The dev server does not need CORS. `CORS_ORIGINS` on the API allows `http://localhost:5173` when the browser calls the API origin directly.

## Testing

Install dependencies and run the suite:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The default suite uses an in-memory SQLite database and an in-process Redis stand-in, so it does not need Docker. Models stay on portable SQLAlchemy types so the same schema runs on PostgreSQL in Compose.

The default suite does not need the Compose database. To run it against PostgreSQL, publish port `5432` from the `postgres` service, create a separate database, and point the suite at it:

```powershell
docker compose exec postgres psql -U taskflow -d taskflow -c "CREATE DATABASE taskflow_test;"
$env:TASKFLOW_TEST_DATABASE_URL="postgresql+psycopg2://taskflow:taskflow@localhost:5432/taskflow_test"
pytest
```

On macOS or Linux, use `export TASKFLOW_TEST_DATABASE_URL=...` instead of the `$env:` line. The tests still replace Redis with the in-process stand-in so cache failures can be simulated. Pointing the tests at the `taskflow` database used by the running API will wipe that data, because each test rebuilds tables.

## Example requests

Register:

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"ada@example.com\",\"password\":\"password123\",\"full_name\":\"Ada Lovelace\"}"
```

Login:

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"ada@example.com\",\"password\":\"password123\"}"
```

Create a task. Replace `TOKEN` with `access_token` from login:

```bash
curl -s -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Write the README\",\"priority\":\"high\"}"
```

List open tasks, newest first, 10 per page:

```bash
curl -s "http://localhost:8000/api/v1/tasks?status=pending&page=1&page_size=10&sort_by=created_at&order=desc" \
  -H "Authorization: Bearer TOKEN"
```

Complete task 1:

```bash
curl -s -X POST http://localhost:8000/api/v1/tasks/1/complete \
  -H "Authorization: Bearer TOKEN"
```

Current user:

```bash
curl -s http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer TOKEN"
```

Passwords must be at least 8 characters, at most 72 bytes in UTF-8, and include a letter and a number. The cap is bcrypt's input limit. Accented letters and emoji use more than one byte each.

## Design decisions

- One process and one database. Routers, services, and models are separate modules, not separate deployable services.
- Access tokens are stateless JWTs signed with HS256. There is no refresh token or server-side session store.
- Login failures use the same message for an unknown email and a wrong password, and both run one bcrypt check so the response time does not reveal which it was. Registration still returns 409 for an email that is already registered.
- Another user's task id looks the same as a missing task.
- Only task-list responses are cached. The cache key includes the user, filter, page, and sort. Writes delete that user's list keys. A single task read always hits PostgreSQL.
- Cache reads, writes, and invalidation catch Redis errors and continue. A failed invalidation can leave a stale list until the TTL expires. The update response itself still returns the new row.
- Rate limits use Redis counters. If Redis errors, the process keeps an in-memory window so login brute force is still slowed down on that instance.
- `/health` is excluded from the rate limit so probes are not blocked. It returns 200 when PostgreSQL is up, even if Redis is down.
- Tables are created with `create_all` at startup. There is no migration tool in this project.
- Test password hashes use a lower bcrypt cost. Development and production use cost 12.
- The Compose JWT secret and database password are local defaults. Production startup rejects those placeholder secrets.

## Limitations

- No refresh tokens, logout, or token revocation. A leaked access token works until it expires.
- No email verification, password reset, or account deletion endpoint.
- No roles, shared tasks, or teams. Every task belongs to one user.
- Rate limits are per client IP, not per user. The in-memory fallback is not shared across processes.
- Cache invalidation is not atomic with the database commit. A reader can repopulate a stale list in that gap, and a Redis failure during invalidation keeps the old list until the TTL.
- Tests default to SQLite. PostgreSQL-specific behavior is checked by running the suite with `TASKFLOW_TEST_DATABASE_URL`.
- Schema changes are not versioned. `create_all` does not alter existing tables.

## Deployment

Deployment is not currently configured. There is no cloud target, CI pipeline, or production Compose override in this repository. Run it locally with Docker Compose and the Vite dev server. See [RUNBOOK.md](RUNBOOK.md).

## Future improvements

- Alembic migrations
- Refresh tokens with rotation and revocation
- Per-user rate limits and a shared fallback
- Task assignment, projects, and due-date reminders
- Request logging and metrics without storing secrets
- A CI job that runs the suite against PostgreSQL and Redis
