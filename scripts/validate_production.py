"""Validate deployment configuration without displaying secret values."""

import sys

from pydantic import ValidationError

from backend.config import Settings


def main() -> None:
  try:
    settings = Settings()
  except ValidationError as exc:
    print("Production configuration validation failed:", file=sys.stderr)
    for error in exc.errors(include_url=False, include_input=False):
      print(f"- {error['msg']}", file=sys.stderr)
    raise SystemExit(1) from None

  if not settings.is_production:
    print("Production configuration validation failed:", file=sys.stderr)
    print("- BUYBETTER_ENVIRONMENT must be production", file=sys.stderr)
    raise SystemExit(1)

  checks = [
    "production mode",
    "PostgreSQL database URL",
    "HTTPS public origin",
    "secure cookies",
    "explicit allowed hosts",
    "protected metrics endpoint",
    "SMTP delivery settings",
    "trusted proxy syntax",
  ]
  if settings.attachments_enabled:
    checks.append("attachment malware scanner")
  else:
    checks.append("attachments explicitly disabled")
  for check in checks:
    print(f"PASS: {check}")
  print("Production configuration is valid; no secret values were displayed.")


if __name__ == "__main__":
  main()
