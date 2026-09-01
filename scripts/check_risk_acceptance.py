"""Fail CI when a recorded risk acceptance is invalid or overdue."""

import json
from datetime import date
from pathlib import Path


RISK_FILE = Path(__file__).resolve().parent.parent / "governance" / "risk-acceptances.json"
VALID_STATUSES = {"accepted", "closed"}


def validate_risks(records: object, today: date) -> list[str]:
  if not isinstance(records, list):
    return ["risk register must contain a JSON list"]
  problems: list[str] = []
  seen: set[str] = set()
  required = {"id", "title", "status", "owner", "accepted_on", "review_by", "scope", "rationale", "compensating_controls", "closure_condition"}
  for index, record in enumerate(records, start=1):
    if not isinstance(record, dict):
      problems.append(f"record {index} must be an object")
      continue
    risk_id = str(record.get("id", f"record {index}"))
    missing = sorted(required - record.keys())
    if missing:
      problems.append(f"{risk_id}: missing {', '.join(missing)}")
      continue
    if risk_id in seen:
      problems.append(f"{risk_id}: duplicate identifier")
    seen.add(risk_id)
    if record["status"] not in VALID_STATUSES:
      problems.append(f"{risk_id}: status must be accepted or closed")
    try:
      accepted_on = date.fromisoformat(record["accepted_on"])
      review_by = date.fromisoformat(record["review_by"])
    except (TypeError, ValueError):
      problems.append(f"{risk_id}: dates must use YYYY-MM-DD")
      continue
    if review_by < accepted_on:
      problems.append(f"{risk_id}: review date precedes acceptance date")
    if record["status"] == "accepted" and review_by < today:
      problems.append(f"{risk_id}: acceptance expired on {review_by.isoformat()}")
    if not record["owner"] or not record["compensating_controls"]:
      problems.append(f"{risk_id}: owner and compensating controls are required")
  return problems


def main() -> None:
  records = json.loads(RISK_FILE.read_text(encoding="utf-8"))
  problems = validate_risks(records, date.today())
  if problems:
    raise SystemExit("Risk acceptance check failed:\n- " + "\n- ".join(problems))
  print(f"Risk acceptance check passed for {len(records)} record(s)")


if __name__ == "__main__":
  main()
