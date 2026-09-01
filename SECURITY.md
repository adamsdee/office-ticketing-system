# Security policy

## Reporting a vulnerability

Do not open a public issue containing credentials, employee information, or
technical exploit details. Report security concerns privately to the BuyBetter
system owner and include the affected environment, reproduction steps, and
potential impact.

## Supported code

Only the latest commit on `main` is supported during the production conversion.
The legacy standard-library backend remains available for migration validation
but must not be exposed to an untrusted network.

## Secret handling

- Never commit `.env`, databases, backups, SMTP credentials, session tokens, or
  password-reset tokens.
- Production cookies must set `BUYBETTER_SECURE_COOKIES=true` and the service
  must be served exclusively over HTTPS.
- Imported prototype accounts are marked for a mandatory password change.
- Audit events are append-only application records. Corrections must be new
  events rather than edits to existing events.
