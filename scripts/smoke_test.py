"""Read-only release smoke test for a deployed BuyBetter service desk."""

import argparse
import os
import sys

import httpx


def require_secret(name: str) -> str:
  value = os.environ.get(name)
  if not value:
    raise SystemExit(f"Set {name} in the process environment")
  return value


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("base_url", help="HTTPS deployment URL, for example https://support.example.com")
  parser.add_argument("--allow-http", action="store_true", help="Allow HTTP for a local rehearsal only")
  args = parser.parse_args()
  base_url = args.base_url.rstrip("/")
  if not args.allow_http and not base_url.startswith("https://"):
    raise SystemExit("Production smoke tests require an HTTPS URL")

  username = require_secret("BUYBETTER_SMOKE_USERNAME")
  password = require_secret("BUYBETTER_SMOKE_PASSWORD")
  with httpx.Client(base_url=base_url, timeout=15, follow_redirects=False) as client:
    live = client.get("/api/health/live")
    live.raise_for_status()
    ready = client.get("/api/health/ready")
    ready.raise_for_status()
    login = client.post("/api/auth/login", json={"username": username, "password": password})
    login.raise_for_status()
    payload = login.json()
    csrf_token = payload.get("csrf_token")
    if not csrf_token:
      raise RuntimeError("Login response did not contain a CSRF token")
    me = client.get("/api/auth/me")
    me.raise_for_status()
    tickets = client.get("/api/tickets")
    tickets.raise_for_status()
    if not isinstance(tickets.json(), list):
      raise RuntimeError("Ticket endpoint did not return a list")
    logout = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})
    logout.raise_for_status()
  print(f"Smoke test passed for {base_url} as {me.json().get('username', username)}")


if __name__ == "__main__":
  try:
    main()
  except httpx.HTTPError as exc:
    print(f"Smoke test failed: {exc}", file=sys.stderr)
    raise SystemExit(1) from exc
