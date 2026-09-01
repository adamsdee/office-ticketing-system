import io
import json
import logging
import unittest

from backend.logging_config import JsonFormatter


class StructuredLoggingTests(unittest.TestCase):
  def test_json_log_contains_operational_fields_without_secrets(self):
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("test.structured")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.info("request_completed", extra={
      "request_id": "REQ-1", "method": "GET", "path": "/api/tickets", "status_code": 200, "duration_ms": 12.5,
    })
    payload = json.loads(stream.getvalue())
    self.assertEqual(payload["event"], "request_completed")
    self.assertEqual(payload["request_id"], "REQ-1")
    self.assertEqual(payload["path"], "/api/tickets")
    self.assertNotIn("cookie", payload)
    self.assertNotIn("authorization", payload)
    self.assertNotIn("query", payload)


if __name__ == "__main__":
  unittest.main()
