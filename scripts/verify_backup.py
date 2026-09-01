"""Verify a SQLite backup against its adjacent SHA-256 manifest."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path


def sha256(path: Path) -> str:
  digest = hashlib.sha256()
  with path.open("rb") as source:
    for chunk in iter(lambda: source.read(1024 * 1024), b""):
      digest.update(chunk)
  return digest.hexdigest()


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("backup", type=Path)
  args = parser.parse_args()
  backup = args.backup.resolve()
  manifest_path = backup.with_suffix(".json")
  manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
  if manifest["backup"] != backup.name or manifest["sha256"] != sha256(backup):
    raise SystemExit("Backup checksum or filename does not match its manifest")
  with sqlite3.connect(f"file:{backup.as_posix()}?mode=ro", uri=True) as connection:
    result = connection.execute("PRAGMA integrity_check").fetchone()[0]
  if result != "ok":
    raise SystemExit(f"Backup integrity check failed: {result}")
  print(f"Backup verified: {backup}")


if __name__ == "__main__":
  main()
