import io
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import server


class StateDatabaseTests(unittest.TestCase):
  def setUp(self):
    self.temp_dir = tempfile.TemporaryDirectory()
    self.original_data_dir = server.DATA_DIR
    self.original_db_path = server.DB_PATH
    server.DATA_DIR = Path(self.temp_dir.name)
    server.DB_PATH = server.DATA_DIR / "test.db"

  def tearDown(self):
    server.DATA_DIR = self.original_data_dir
    server.DB_PATH = self.original_db_path
    self.temp_dir.cleanup()

  def test_empty_database_has_no_state(self):
    self.assertEqual(
      server.read_state(),
      {"state": None, "version": None, "updated_at": None},
    )

  def test_state_round_trip(self):
    expected = {"people": [{"id": "U-001"}], "tickets": []}
    result = server.write_state(expected)

    self.assertTrue(result["ok"])
    stored = server.read_state()
    self.assertEqual(stored["state"], expected)
    self.assertEqual(stored["version"], result["version"])

  def test_state_write_creates_an_event(self):
    server.write_state({"people": [], "tickets": []})
    with closing(server.get_connection()) as connection:
      count = connection.execute("SELECT COUNT(*) FROM state_events").fetchone()[0]
    self.assertEqual(count, 1)


class RequestBodyTests(unittest.TestCase):
  def make_handler(self, body: bytes, content_length=None):
    handler = object.__new__(server.BuyBetterHandler)
    handler.rfile = io.BytesIO(body)
    handler.headers = {}
    if content_length is not None:
      handler.headers["Content-Length"] = str(content_length)
    return handler

  def test_reads_body_within_limit(self):
    handler = self.make_handler(b"hello", 5)
    self.assertEqual(handler.read_body(5), b"hello")

  def test_rejects_body_over_limit(self):
    handler = self.make_handler(b"hello", 5)
    with self.assertRaisesRegex(ValueError, "exceeds"):
      handler.read_body(4)

  def test_requires_content_length(self):
    handler = self.make_handler(b"")
    with self.assertRaisesRegex(ValueError, "required"):
      handler.read_body(5)


if __name__ == "__main__":
  unittest.main()
