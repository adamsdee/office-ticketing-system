# BuyBetter Service Desk

BuyBetter Service Desk is an internal helpdesk application with role-scoped ticketing, asset and user management, knowledge articles, SLA tracking, notifications, audit history, and bulk imports.

The secure FastAPI backend lives in `backend/`. The legacy `server.py` is retained only for migration reference and must not be deployed.

## Local development

Python 3.13 or newer is recommended:

```powershell
cd "C:\Users\Buybetter Admin\Projects\office-ticketing-system"
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.venv\Scripts\alembic.exe upgrade head
.venv\Scripts\python.exe -m backend
```

Open `http://127.0.0.1:8000`. Development uses `data/buybetter_production.db` by default. Settings use the `BUYBETTER_` prefix and load from the environment or a local `.env` file.

Run the regression suite with:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Security and accounts

Passwords use Argon2 hashes. Authentication uses server-side sessions, HttpOnly cookies, CSRF validation, login throttling, role-scoped APIs, audit records, and forced password replacement for imported users. Credentials and `.env` files are intentionally excluded from the repository.

## Production deployment

Production uses PostgreSQL and must run `alembic upgrade head` before starting the service. The repository includes a non-root `Dockerfile`, PostgreSQL and private ClamAV services in `compose.yml`, durable attachment storage, health probes, protected Prometheus metrics, CI, and backup verification helpers.

Follow [`docs/operations.md`](docs/operations.md) for deployment and recovery, [`docs/releasing.md`](docs/releasing.md) for immutable versioned releases, [`docs/launch-checklist.md`](docs/launch-checklist.md) for environment preflight, and [`docs/uat-plan.md`](docs/uat-plan.md) for business acceptance and launch sign-off. HTTPS, secrets storage, off-host backups, alerting, and restore drills are responsibilities of the selected hosting platform.
