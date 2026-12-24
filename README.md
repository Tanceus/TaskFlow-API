# TaskFlow API

People need a private place to track what they have to do, and that list has to stay correct when parts of the system fail. TaskFlow is a small task manager built around that problem. Each user signs in and sees only their own tasks, and the API keeps working when its cache is down.

It has a React client, a FastAPI service, PostgreSQL for durable data, and Redis for caching and rate limits.

- Register, log in, and manage tasks with a status, priority and due date
- Filter by status, sort, and page through the list
- JWT access tokens, bcrypt password hashes, and per-IP rate limits

## Screenshots

The dashboard, with sample tasks:

![Dashboard with task totals and five recent sample tasks](docs/screenshots/dashboard.png)

The sign-in screen:

![Sign-in form with email and password fields](docs/screenshots/login.png)

## Architecture

```mermaid
flowchart TD
    Browser[React and Vite] --> API
    subgraph API[FastAPI]
        Routers[Routers]
        Deps[Auth, validation, rate limit]
        Services[Service layer]
        Routers --> Deps --> Services
    end
    Services --> DB[(PostgreSQL: users and tasks)]
    Services --> Cache[(Redis: task-list cache and rate-limit counters)]
```

A request enters a router, passes shared dependencies, and then calls a service. Services own the database transaction and the cache. Routers do not contain query or hashing logic.

### Endpoints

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

`GET /api/v1/tasks` accepts these query parameters:

| Parameter | Default | Notes |
| --- | --- | --- |
| `status` | all | `pending`, `in_progress`, or `completed` |
| `page` | `1` | 1 to 1,000,000 |
| `page_size` | `20` | 1 to 100 |
| `sort_by` | `created_at` | `created_at`, `updated_at`, `title`, `due_date`, `priority` (low, medium, high) |
| `order` | `desc` | `asc` or `desc` |

| Error | When |
| --- | --- |
| 401 | Missing, invalid, or expired token, or bad login |
| 404 | Task does not exist for the current user |
| 409 | Email is already registered |
| 422 | Request path, query, or body failed validation |
| 429 | Rate limit exceeded |
| 503 | Database is down (any route that uses it) |

## Run

You need Docker, and Node.js 20 or newer for the UI. [RUNBOOK.md](RUNBOOK.md) covers setup, daily commands and troubleshooting in more detail.

### API

From the project directory:

```bash
docker compose up --build
```

This starts the API, PostgreSQL 16 and Redis 7, and creates the tables. Interactive docs are at http://localhost:8000/docs. PostgreSQL and Redis are not published to the host.

If port 8000 is in use, pick another one. In PowerShell:

```powershell
$env:API_PORT="8080"; docker compose up --build
```

In bash:

```bash
API_PORT=8080 docker compose up --build
```

Stop with `Ctrl+C`, then `docker compose down`. Adding `-v` also deletes the database volume.

### UI

With the API running, in a second terminal (use `cp` instead of `copy` on macOS or Linux):

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` and `/health` to `VITE_PROXY_TARGET`, which defaults to `http://127.0.0.1:8000`. If you changed `API_PORT`, set the same port in `frontend/.env`.

`npm run build` writes a static bundle to `frontend/dist`.

### Example requests

These use bash quoting:

```bash
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"password123","full_name":"Ada Lovelace"}'

curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"password123"}'
```

Replace `TOKEN` with the `access_token` from login:

```bash
curl -s -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Write the README","priority":"high"}'

curl -s "http://localhost:8000/api/v1/tasks?status=pending&page_size=10" \
  -H "Authorization: Bearer TOKEN"
```

Passwords must be at least 8 characters, at most 72 bytes in UTF-8, and include a letter and a number.

### Configuration

Compose sets its own local development values and does not read these from a `.env` file. When you run the API outside Docker, it reads them from the environment or from `.env`. Start from [.env.example](.env.example).

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENVIRONMENT` | `development` | `development`, `test`, or `production`. Any other value stops the API from starting. |
| `DATABASE_URL` | local PostgreSQL | SQLAlchemy URL |
| `REDIS_URL` | local Redis | Redis URL |
| `JWT_SECRET` | placeholder | HMAC secret for access tokens |
| `JWT_ALGORITHM` | `HS256` | No other value is accepted |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime |
| `CACHE_TTL_SECONDS` | `60` | Task-list cache lifetime |
| `RATE_LIMIT_ENABLED` | `true` | Turn rate limiting on or off |
| `RATE_LIMIT_REQUESTS` | `100` | API requests per window per IP |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | API window |
| `AUTH_RATE_LIMIT_REQUESTS` | `10` | Login and register requests per window per IP, combined |
| `AUTH_RATE_LIMIT_WINDOW_SECONDS` | `60` | Login and register window |
| `CORS_ORIGINS` | `localhost:5173` and `127.0.0.1:5173` | Browser origins allowed to call the API directly |

With `ENVIRONMENT=production`, the API refuses to start if `JWT_SECRET` is missing, shorter than 32 characters, or a known placeholder. It does not check the database password, so replace the `taskflow` default yourself.

## Tests

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

On macOS or Linux, activate with `source .venv/bin/activate`.

The suite uses in-memory SQLite and an in-process Redis stand-in, so it does not need Docker. To run it against PostgreSQL, start a throwaway database. The tests drop and recreate every table, so never point them at a database you want to keep.

```powershell
docker run -d --rm --name taskflow-test-db -e POSTGRES_USER=taskflow -e POSTGRES_PASSWORD=taskflow -e POSTGRES_DB=taskflow_test -p 127.0.0.1:55432:5432 postgres:16-alpine
$env:TASKFLOW_TEST_DATABASE_URL="postgresql+psycopg2://taskflow:taskflow@127.0.0.1:55432/taskflow_test"
pytest
docker stop taskflow-test-db
```

On macOS or Linux, use `export TASKFLOW_TEST_DATABASE_URL=...` instead of the `$env:` line.

Last checked on 24 December 2026: 133 tests passed on SQLite. On PostgreSQL 16, 131 passed; the two checks in `tests/test_docs.py` were left out because they do not use a database.

GitHub Actions runs the SQLite suite, the frontend build, and the Docker Compose build on every push and pull request. It does not run the PostgreSQL suite.

## Trade-offs

- **Redis is optional while the API runs.** Cache and rate-limit calls catch Redis errors and continue, and `/health` reports `degraded` with a 200. After a connection failure the API skips Redis for 30 seconds, then lets one call try again, so it recovers without a restart. The cost is that the request that finds the failure still waits for it.
- **Only task lists are cached.** The key includes the user, filter, page and sort, and each write deletes that user's keys. This keeps invalidation simple, but one edit clears every cached page for that user. Reading a single task always queries the database.
- **Rate limits fall back to memory.** If Redis fails, each process counts on its own. Login brute force is still slowed, but the count restarts and is not shared.
- **Access tokens are stateless JWTs.** No session store is needed, but a token cannot be revoked before it expires.
- **Failed logins look the same.** An unknown email and a wrong password return the same message and both run one bcrypt check, so an unknown email costs as much CPU as a real one.
- **Another user's task returns 404, not 403.** The API does not reveal that the id exists.
- **Tables are created at startup.** `create_all` keeps setup to one command, but it does not alter existing tables.
- **Tests use SQLite by default.** They are quick to run, but PostgreSQL behavior needs the separate run above.

Outage behavior measured on the Compose stack:

| Situation | Result |
| --- | --- |
| Redis stopped | The first task list took 8.3s. The next two took under 0.1s. |
| Redis started again | `/health` returned to `ok` without an API restart. |
| PostgreSQL stopped | Task list and login returned 503 after 8 to 9 seconds. |

These are single runs on one Windows machine, not benchmarks. For Redis, the wait was Docker Desktop's DNS lookup for the stopped container.

## Limitations

- There is no deployment configuration, linter, coverage report, or frontend test suite. For the frontend, CI only checks that it builds.
- There are no refresh tokens and no server-side logout. Logging out only removes the token from the browser, and a leaked token works until it expires.
- The UI keeps the token in `localStorage`, where any script running on the page can read it.
- Registration returns 409 for an email that already has an account, so it reveals which emails are registered.
- There is no email verification, password reset, or account deletion.
- There are no roles, shared tasks, or teams. Every task belongs to one user.
- Rate limits use the address of the direct connection. Behind a proxy, including the Vite dev server, all users share one limit.
- A cached list can be stale until its TTL if Redis fails during a write, or if a read refills the cache between the commit and the invalidation.
- Schema changes are not versioned. There is no migration tool.

## License

[MIT](LICENSE)
