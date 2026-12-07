# Production operations

## Deployment contract

Run the service behind an HTTPS reverse proxy or managed load balancer. Use PostgreSQL, persistent database storage, a private database network, and a runtime that restarts failed containers. Never deploy `server.py` or SQLite for a multi-instance production service.

Required production settings include `BUYBETTER_ENVIRONMENT=production`, a PostgreSQL `BUYBETTER_DATABASE_URL`, JSON-formatted `BUYBETTER_ALLOWED_HOSTS`, the public HTTPS base URL, secure cookies, a random metrics token, and the SMTP settings documented in `.env.example`. Keep secrets in the deployment platform's secret store and never commit `.env`.

Before starting a release container, run `python -m scripts.validate_production`
with its final environment and complete `docs/launch-checklist.md`.

## Release procedure

1. Confirm the commit's CI and Security workflows are green, including the secret scan, vulnerability threshold, PostgreSQL integration test, acceptance test, and container build.
2. Download and retain the commit-specific SPDX SBOM and vulnerability report with the release record.
3. Follow `docs/releasing.md` to publish a versioned image, verify provenance,
   and record its immutable digest plus the previous rollback digest.
4. Back up the database and confirm the backup completed.
5. Run `alembic upgrade head` as a one-off release task.
6. On the first deployment only, create the initial administrator as shown below.
7. Start the image with `python -m backend`.
8. Confirm `/api/health/live` and `/api/health/ready` return HTTP 200.
9. Perform login, ticket creation, assignment, and resolution smoke tests.
10. Complete and sign the user acceptance plan in `docs/uat-plan.md` for an
    initial launch or a release with material workflow changes.
11. Watch error rate, latency, late tickets, and pending email count.

The initial administrator command works only while the users table is empty and records an audit event. Supply its password through a temporary secret-store environment variable, then remove that variable:

```powershell
$env:BUYBETTER_INITIAL_ADMIN_PASSWORD='<from secret store>'
python -m scripts.create_initial_admin --username first-admin --email admin@example.com --first-name First --last-name Admin
Remove-Item Env:BUYBETTER_INITIAL_ADMIN_PASSWORD
```

Run the read-only authenticated smoke gate using a dedicated least-privilege test account:

```powershell
$env:BUYBETTER_SMOKE_USERNAME='deployment-smoke'
$env:BUYBETTER_SMOKE_PASSWORD='<from secret store>'
.venv\Scripts\python.exe -m scripts.smoke_test https://support.example.com
```

Do not store the smoke-test password in the repository or shell profile.

Before approving a production release, run the read-only load gate against a
production-like environment with representative ticket volume. The defaults
send 300 requests at concurrency 20 and require p95 latency at or below 750 ms
with no more than a 1% error rate:

```powershell
$env:BUYBETTER_LOAD_USERNAME='deployment-load-test'
$env:BUYBETTER_LOAD_PASSWORD='<from secret store>'
.venv\Scripts\python.exe -m scripts.load_test https://support.example.com
Remove-Item Env:BUYBETTER_LOAD_USERNAME
Remove-Item Env:BUYBETTER_LOAD_PASSWORD
```

Use a dedicated least-privilege account and never run the gate against an
environment where its traffic could disrupt users. Record the result with the
release evidence. Adjust thresholds only from measured business requirements
and an agreed capacity target, not merely to make a failing run pass.

The Compose file is a production-like reference. Put a TLS proxy in front of it before internet exposure; its application port binds to localhost.

## Monitoring and scheduled jobs

Liveness checks process availability. Readiness checks database connectivity. `/api/metrics` uses Prometheus text format and returns 404 unless the exact `Authorization: Bearer <BUYBETTER_METRICS_TOKEN>` header is supplied. Restrict it at the network layer too.

Production application logs are newline-delimited JSON containing event name, request ID, method, path, status, and duration. Request bodies, query strings, cookies, authorization headers, and password-reset tokens are deliberately excluded. Send stdout/stderr to the hosting platform's restricted log service, configure retention, and alert on `request_failed` events and sustained 5xx responses.

Run `python -m scripts.process_sla` and `python -m scripts.send_email_outbox` from scheduled workers. SLA execution uses an exclusive, time-bounded database lease, and each email is atomically claimed, so overlapping invocations do not duplicate work. Abandoned email claims become eligible again after ten minutes. Run `python -m scripts.cleanup_security_state` daily to remove expired transient authentication records; it deliberately preserves audit and ticket history. Alert on repeated job failures, readiness failure, an increasing pending outbox, and database capacity.

When operating behind a reverse proxy, set `BUYBETTER_TRUSTED_PROXY_IPS` to a JSON list containing only that proxy's IP addresses or CIDRs. The application ignores `X-Forwarded-For` from every other source. Never trust an internet-wide CIDR.

## Ticket attachments

Attachments are stored outside the public web root under random server-generated names and can be downloaded only through an authorized ticket request. Allowed formats are PDF, PNG, JPEG, UTF-8 text, DOCX, and XLSX; extensions and content signatures must agree. The default limit is 10 MiB.

Production attachment uploads fail configuration validation unless `BUYBETTER_CLAMAV_HOST` points to a reachable ClamAV daemon. The supplied `compose.yml` starts the official private ClamAV service, enables attachments, and keeps uploaded files in the `attachment_data` volume; port 3310 is not published to the internet. Scanner failure rejects the upload rather than accepting an unscanned file. Back up the attachment volume together with PostgreSQL and restore both to the same recovery point.

## Backup and recovery

Use encrypted automatic PostgreSQL backups with point-in-time recovery. Keep copies in a separate account or region, define retention with the business, and test a restore at least quarterly. A recovery test is complete only after the restored app passes login and ticket-history checks.

For a single-node SQLite development installation only:

```powershell
.venv\Scripts\python.exe -m scripts.backup_database --output-dir backups
.venv\Scripts\python.exe -m scripts.verify_backup backups\buybetter-TIMESTAMP.sqlite3
```

Never restore over a running database. Stop the app, retain the current database, restore into a new target, verify it, then switch the connection setting. PostgreSQL restores should target a new database first.

## Rollback

Prefer rolling back the application image while leaving a forward-compatible schema in place. Alembic downgrades can delete data and require an explicit reviewed recovery plan. For an incompatible migration, restore the pre-release backup into a new database and point the prior image to it.
