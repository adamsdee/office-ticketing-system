import json
import logging
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
  STANDARD = {"name", "msg", "args", "levelname", "levelno", "pathname", "filename", "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName", "created", "msecs", "relativeCreated", "thread", "threadName", "processName", "process", "taskName"}

  def format(self, record: logging.LogRecord) -> str:
    payload = {
      "timestamp": datetime.now(UTC).isoformat(),
      "level": record.levelname,
      "logger": record.name,
      "event": record.getMessage(),
    }
    for key, value in record.__dict__.items():
      if key not in self.STANDARD and not key.startswith("_"):
        payload[key] = value
    if record.exc_info:
      payload["exception"] = self.formatException(record.exc_info)
    return json.dumps(payload, default=str, separators=(",", ":"))


def configure_logging(production: bool) -> None:
  handler = logging.StreamHandler()
  handler.setFormatter(JsonFormatter() if production else logging.Formatter("%(levelname)s %(name)s %(message)s"))
  root = logging.getLogger()
  root.handlers.clear()
  root.addHandler(handler)
  root.setLevel(logging.INFO if production else logging.WARNING)
