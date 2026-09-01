"""Create and integrity-check an online backup of a SQLite deployment."""

import argparse
import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

from backend.config import get_settings


def sqlite_path(database_url: str) -> Path:
  parsed = urlparse(database_url)
  if parsed.scheme != "sqlite":
    raise ValueError("This helper supports SQLite only; use pg_dump or managed PostgreSQL backups in production")
  raw_path = unquote(parsed.path)
  if parsed.netloc:
    raw_path = f"//{parsed.netloc}{raw_path}"
  if raw_path.startswith("/") and len(raw_path) > 2 and raw_path[2] == ":":
    raw_path = raw_path[1:]
  return Path(raw_path).resolve()


def sha256(path: Path) -> str:
  digest = hashlib.sha256()
  with path.open("rb") as source:
    for chunk in iter(lambda: source.read(1024 * 1024), b""):
      digest.update(chunk)
  return digest.hexdigest()


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--output-dir", type=Path, default=Path("backups"))
  args = parser.parse_args()
  source_path = sqlite_path(get_settings().database_url)
  if not source_path.is_file():
    raise SystemExit(f"Database not found: {source_path}")
  output_dir = args.output_dir.resolve()
  output_dir.mkdir(parents=True, exist_ok=True)
  timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
  backup_path = output_dir / f"buybetter-{timestamp}.sqlite3"
  if backup_path.exists():
    raise SystemExit(f"Refusing to overwrite: {backup_path}")
  with sqlite3.connect(source_path) as source, sqlite3.connect(backup_path) as destination:
    source.backup(destination)
    result = destination.execute("PRAGMA integrity_check").fetchone()[0]
  if result != "ok":
    backup_path.unlink(missing_ok=True)
    raise SystemExit(f"Backup integrity check failed: {result}")
  manifest = {"created_at": datetime.now(UTC).isoformat(), "source": str(source_path), "backup": backup_path.name, "sha256": sha256(backup_path)}
  manifest_path = backup_path.with_suffix(".json")
  manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
  print(f"Verified backup: {backup_path}")
  print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
  main()
