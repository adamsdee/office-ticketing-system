import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.database import SessionLocal  # noqa: E402
from backend.sla import process_sla  # noqa: E402


with SessionLocal() as session:
  print(json.dumps(process_sla(session)))
