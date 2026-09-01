import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.config import get_settings  # noqa: E402
from backend.database import SessionLocal  # noqa: E402
from backend.email_delivery import deliver_outbox  # noqa: E402


with SessionLocal() as session:
  print(json.dumps(deliver_outbox(session, get_settings())))
