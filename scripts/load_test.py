"""Read-only concurrent release load gate for a deployed service desk."""

import argparse
import asyncio
import math
import os
import statistics
import sys
import time
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class Result:
  path: str
  duration_ms: float
  status_code: int | None
  error: str | None = None


def percentile(values: list[float], quantile: float) -> float:
  if not values:
    return 0.0
  ordered = sorted(values)
  index = max(0, math.ceil(quantile * len(ordered)) - 1)
  return ordered[index]


def require_secret(name: str) -> str:
  value = os.environ.get(name)
  if not value:
    raise SystemExit(f"Set {name} in the process environment")
  return value


async def request(client: httpx.AsyncClient, path: str) -> Result:
  started = time.perf_counter()
  try:
    response = await client.get(path)
    duration_ms = (time.perf_counter() - started) * 1000
    if response.status_code != 200:
      return Result(path, duration_ms, response.status_code, f"HTTP {response.status_code}")
    return Result(path, duration_ms, response.status_code)
  except httpx.HTTPError as exc:
    return Result(path, (time.perf_counter() - started) * 1000, None, type(exc).__name__)


async def run(args: argparse.Namespace) -> int:
  base_url = args.base_url.rstrip("/")
  if not args.allow_http and not base_url.startswith("https://"):
    raise SystemExit("Production load tests require an HTTPS URL")

  limits = httpx.Limits(
    max_connections=args.concurrency,
    max_keepalive_connections=args.concurrency,
  )
  timeout = httpx.Timeout(args.timeout)
  async with httpx.AsyncClient(
    base_url=base_url,
    follow_redirects=False,
    limits=limits,
    timeout=timeout,
  ) as client:
    login = await client.post(
      "/api/auth/login",
      json={
        "username": require_secret("BUYBETTER_LOAD_USERNAME"),
        "password": require_secret("BUYBETTER_LOAD_PASSWORD"),
      },
    )
    login.raise_for_status()

    paths = ("/api/health/ready", "/api/auth/me", "/api/tickets")
    semaphore = asyncio.Semaphore(args.concurrency)

    async def bounded_request(number: int) -> Result:
      async with semaphore:
        return await request(client, paths[number % len(paths)])

    started = time.perf_counter()
    results = await asyncio.gather(*(bounded_request(number) for number in range(args.requests)))
    elapsed = time.perf_counter() - started

    csrf_token = login.json().get("csrf_token")
    if csrf_token:
      await client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})

  failures = [result for result in results if result.error]
  durations = [result.duration_ms for result in results]
  p50 = percentile(durations, 0.50)
  p95 = percentile(durations, 0.95)
  p99 = percentile(durations, 0.99)
  error_rate = len(failures) / len(results)
  throughput = len(results) / elapsed
  print(
    f"requests={len(results)} concurrency={args.concurrency} "
    f"throughput={throughput:.1f}/s mean={statistics.fmean(durations):.1f}ms "
    f"p50={p50:.1f}ms p95={p95:.1f}ms p99={p99:.1f}ms "
    f"errors={len(failures)} ({error_rate:.2%})"
  )
  for failure in failures[:10]:
    print(f"failure path={failure.path} error={failure.error}", file=sys.stderr)

  breached = []
  if p95 > args.max_p95_ms:
    breached.append(f"p95 {p95:.1f}ms exceeds {args.max_p95_ms:.1f}ms")
  if error_rate > args.max_error_rate:
    breached.append(f"error rate {error_rate:.2%} exceeds {args.max_error_rate:.2%}")
  if breached:
    print("Load gate failed: " + "; ".join(breached), file=sys.stderr)
    return 1
  print("Load gate passed")
  return 0


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("base_url", help="HTTPS deployment URL")
  parser.add_argument("--requests", type=int, default=300)
  parser.add_argument("--concurrency", type=int, default=20)
  parser.add_argument("--timeout", type=float, default=15)
  parser.add_argument("--max-p95-ms", type=float, default=750)
  parser.add_argument("--max-error-rate", type=float, default=0.01)
  parser.add_argument("--allow-http", action="store_true", help="Allow HTTP for a local rehearsal only")
  args = parser.parse_args()
  if args.requests < 1 or args.concurrency < 1:
    parser.error("requests and concurrency must be positive")
  if args.max_p95_ms <= 0 or not 0 <= args.max_error_rate <= 1:
    parser.error("thresholds must be positive and error rate must be between 0 and 1")
  return args


def main() -> None:
  raise SystemExit(asyncio.run(run(parse_args())))


if __name__ == "__main__":
  main()
