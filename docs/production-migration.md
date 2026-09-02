# Production migration

The production backend is being developed in `backend/` alongside the legacy
server. It writes to `data/buybetter_production.db` by default and does not alter
`data/buybetter_service_desk.db`.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python scripts\migrate_legacy_state.py
.\.venv\Scripts\python -m backend
```

The legacy migration refuses to run if the normalized database already contains
users. All imported passwords are converted to Argon2 hashes and every imported
account is marked for a mandatory password change.

## Implemented controls

- Server-side opaque sessions stored as hashes
- HTTP-only, SameSite session cookies
- Double-submit CSRF protection tied to the server session
- Argon2 password hashing and password-strength validation
- Login throttling by username and IP address
- Role-scoped queries and backend authorization
- Optimistic version checks for ticket updates
- Validated ticket status transitions
- Relational records for users, sessions, tickets, comments, history, assets,
  knowledge, lookups, settings, notifications, and audit events
- Immutable audit-event API
- Request limits, trusted-host validation, and security headers

## Cutover gates

The production backend must not replace the legacy entry point until:

1. The browser UI uses `/api/auth/*` and record-level endpoints exclusively.
2. User, asset, lookup, article, and notification mutations have dedicated APIs.
3. The migration reconciliation report shows matching source and target counts.
4. End-to-end tests pass for all four roles.
5. PostgreSQL, HTTPS, backups, monitoring, email delivery, and scheduled SLA jobs
   are configured in staging.

## Scheduled jobs

Run these commands from the same release and environment as the web service:

```powershell
python scripts/process_sla.py
python scripts/send_email_outbox.py
```

`process_sla.py` is idempotent and should run every minute. It creates one late
notification per ticket/recipient and closes resolved tickets only after the
24-hour requester window. `send_email_outbox.py` may run every minute and uses
exponential retry delays. SMTP credentials must be supplied through
`BUYBETTER_SMTP_*` deployment secrets.

## Bulk imports

People and asset imports use a preview/commit protocol. The preview validates
every row, rejects duplicate identifiers inside the file, resolves existing
records, and returns their expected versions. Commit repeats validation inside
one database transaction. If any record changed after preview, no row is
written. New user rows require a temporary password of at least 6 characters with at least one number
and are forced to replace it at first sign-in.
