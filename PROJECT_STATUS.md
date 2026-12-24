# TaskFlow status

Last checked on 24 December 2026, on Windows with Docker Desktop.

## Verification

- `pytest` on SQLite: 133 passed.
- The same suite on PostgreSQL 16, without the two docs checks in `tests/test_docs.py`: 131 passed.
- `npm run build` in `frontend/`: succeeded. `npm audit`: 0 vulnerabilities.
- The Docker image builds from the pinned `requirements.txt`, and the Compose stack starts healthy.
- In a browser, against the Compose stack: register, create, edit, complete and delete a task, then log out.

## Outage checks on the Compose stack

| Situation | Result |
| --- | --- |
| Redis stopped | The first task list took 8.3s. The next two took under 0.1s. |
| Redis started again | `/health` returned to `ok` without an API restart. |
| PostgreSQL stopped | Task list and login returned 503 after about 8s. |

These are single runs on one machine, not benchmarks. The 8 seconds is Docker Desktop's DNS lookup for a stopped container.

## Limitations

- No deployment configuration or CI.
- No formatter, linter, frontend tests, coverage, or Alembic migrations.
- No refresh tokens or token revocation. A leaked access token works until it expires.
- PostgreSQL and Redis are not published to the host.
- A cached task list can be stale until its TTL if Redis fails during a write.
- Registration reveals whether an email already has an account.
