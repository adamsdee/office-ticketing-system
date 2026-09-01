# Production launch configuration checklist

Complete this checklist for the exact release environment. The automated
preflight validates configuration shape; operators must also verify the
external services and operational ownership listed below.

## Application configuration

- [ ] `BUYBETTER_ENVIRONMENT=production`.
- [ ] `BUYBETTER_DATABASE_URL` references the private production PostgreSQL
  service and its password comes from the secret store.
- [ ] `BUYBETTER_PUBLIC_BASE_URL` is the final HTTPS origin with no path.
- [ ] `BUYBETTER_ALLOWED_HOSTS` contains that public hostname and no wildcard,
  localhost, or test hostname.
- [ ] Secure cookies are enabled and the metrics token is a unique random value
  of at least 32 characters.
- [ ] SMTP host and sender are configured; username/password are both supplied
  when authentication is required.
- [ ] Trusted proxy entries contain only the exact proxy IP addresses or CIDRs
  operated by the company. Do not trust an internet-wide range.
- [ ] Attachments are either explicitly disabled or stored durably with a
  reachable ClamAV service and matching backup coverage.
- [ ] Run `python -m scripts.validate_production` inside the release container
  with its final environment. Retain the PASS output; it never prints values.

## External services and operations

- [ ] Apply migrations once before application traffic is enabled.
- [ ] Confirm PostgreSQL encryption, private networking, automatic backups,
  point-in-time recovery, retention, capacity alerts, and restore ownership.
- [ ] Confirm TLS certificate issuance/renewal and HTTP-to-HTTPS redirect at the
  reverse proxy. Only the proxy may reach the application port.
- [ ] Send a real test email to an approved internal recipient and complete a
  password-reset flow.
- [ ] If attachments are enabled, upload a clean allowed file, verify download
  authorization, and confirm the scanner rejects the standard EICAR test file.
- [ ] Route JSON application logs to restricted centralized storage with
  retention and alerts for readiness failures and sustained 5xx responses.
- [ ] Restrict metrics access at both bearer-token and network layers; verify
  scraping and alerts for latency, errors, late tickets, and pending mail.
- [ ] Schedule and alert on `python -m scripts.process_sla`,
  `python -m scripts.send_email_outbox`, and
  `python -m scripts.cleanup_security_state`.
- [ ] Confirm application and worker containers restart after failure and run
  as non-root with persistent attachment storage where enabled.
- [ ] Record on-call contacts, escalation path, maintenance window, rollback
  owner, status-communication owner, and the approved rollback image.

## Release evidence

- [ ] Record the immutable commit and container digest.
- [ ] Retain green CI and Security runs, vulnerability report, and SPDX SBOM.
- [ ] Retain migration, preflight, smoke, load, backup, and restore results.
- [ ] Complete `docs/uat-plan.md` and obtain all required launch approvals.
- [ ] Re-run affected gates and obtain fresh approval after any code or
  configuration change.
