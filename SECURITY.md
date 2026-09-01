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

## Automated release gates

Every push and pull request scans the complete Git history for committed
secrets. The production container is scanned for fixable high and critical
operating-system and library vulnerabilities. A matching SPDX JSON software
bill of materials and the machine-readable vulnerability report are retained
with the workflow run. A failed security job blocks release approval.

The security workflow also runs weekly so newly published vulnerabilities are
detected even when the application source has not changed. Treat a failed
scheduled scan as a production incident: assess exposure, upgrade or mitigate,
rebuild the image, and retain the report with the incident record.

Scanner exceptions must identify an exact finding and exact affected package
version (by package URL or metadata path), state why the running application is
unaffected, and include an expiration date. The Docker build asserts the loaded
versions for any package-layer metadata exception. Expired exceptions fail the
release gate and require a new review; they must never be silently extended.

## Governance risk acceptance

Time-bounded security and governance exceptions are recorded in
`governance/risk-acceptances.json`. CI rejects invalid or overdue accepted
risks. A review must document whether the risk is closed, remains necessary,
or requires a newly approved review date; dates must not be changed merely to
make the gate pass.
