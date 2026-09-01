import json
import mimetypes
import os
import sqlite3
import time
import zipfile
from contextlib import closing
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("BUYBETTER_DATA_DIR", ROOT / "data"))
DB_PATH = DATA_DIR / "buybetter_service_desk.db"
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
MAX_JSON_BODY_BYTES = int(os.environ.get("MAX_JSON_BODY_BYTES", str(5 * 1024 * 1024)))
MAX_ASSET_UPLOAD_BYTES = int(os.environ.get("MAX_ASSET_UPLOAD_BYTES", str(20 * 1024 * 1024)))


def get_connection() -> sqlite3.Connection:
  DATA_DIR.mkdir(parents=True, exist_ok=True)
  conn = sqlite3.connect(DB_PATH)
  conn.row_factory = sqlite3.Row
  conn.execute("PRAGMA journal_mode = WAL")
  conn.execute(
    """CREATE TABLE IF NOT EXISTS app_state (
         id INTEGER PRIMARY KEY CHECK (id = 1),
         state_json TEXT,
         version TEXT NOT NULL,
         updated_at TEXT NOT NULL
       )"""
  )
  conn.execute(
    """CREATE TABLE IF NOT EXISTS state_events (
         id INTEGER PRIMARY KEY AUTOINCREMENT,
         version TEXT NOT NULL,
         created_at TEXT NOT NULL
       )"""
  )
  conn.commit()
  return conn


def next_version() -> str:
  return str(int(time.time() * 1000))


def read_state() -> dict:
  with closing(get_connection()) as conn:
    row = conn.execute("SELECT state_json, version, updated_at FROM app_state WHERE id=1").fetchone()
  if not row:
    return {"state": None, "version": None, "updated_at": None}
  return {
    "state": json.loads(row["state_json"]) if row["state_json"] else None,
    "version": row["version"],
    "updated_at": row["updated_at"],
  }


def write_state(state: dict) -> dict:
  version = next_version()
  updated_at = time.strftime("%Y-%m-%d %H:%M:%S")
  state_json = json.dumps(state, separators=(",", ":"))
  with closing(get_connection()) as conn:
    conn.execute(
      """INSERT INTO app_state (id, state_json, version, updated_at)
         VALUES (1, ?, ?, ?)
         ON CONFLICT(id) DO UPDATE SET
           state_json=excluded.state_json,
           version=excluded.version,
           updated_at=excluded.updated_at""",
      (state_json, version, updated_at),
    )
    conn.execute("INSERT INTO state_events (version, created_at) VALUES (?, ?)", (version, updated_at))
    conn.commit()
  return {"ok": True, "version": version, "updated_at": updated_at}


def parse_xlsx_rows(content: bytes) -> list[list[str]]:
  namespace = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
  with zipfile.ZipFile(BytesIO(content)) as workbook:
    shared_strings = []
    if "xl/sharedStrings.xml" in workbook.namelist():
      shared_root = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
      for item in shared_root.findall("x:si", namespace):
        shared_strings.append("".join(text.text or "" for text in item.findall(".//x:t", namespace)))
    sheet_name = next((name for name in workbook.namelist() if name.startswith("xl/worksheets/sheet")), None)
    if not sheet_name:
      return []
    sheet_root = ElementTree.fromstring(workbook.read(sheet_name))
    rows = []
    for row in sheet_root.findall(".//x:row", namespace):
      values = []
      for cell in row.findall("x:c", namespace):
        reference = cell.attrib.get("r", "")
        column_index = column_number(reference) - 1
        while len(values) < column_index:
          values.append("")
        values.append(cell_value(cell, shared_strings, namespace))
      rows.append(values)
    return rows


def column_number(reference: str) -> int:
  letters = "".join(char for char in reference if char.isalpha()).upper()
  total = 0
  for char in letters:
    total = total * 26 + (ord(char) - ord("A") + 1)
  return total or 1


def cell_value(cell, shared_strings: list[str], namespace: dict) -> str:
  cell_type = cell.attrib.get("t")
  if cell_type == "inlineStr":
    return "".join(text.text or "" for text in cell.findall(".//x:t", namespace)).strip()
  value = cell.find("x:v", namespace)
  if value is None or value.text is None:
    return ""
  if cell_type == "s":
    index = int(value.text)
    return shared_strings[index] if index < len(shared_strings) else ""
  return value.text.strip()


class BuyBetterHandler(SimpleHTTPRequestHandler):
  server_version = "BuyBetterServiceDesk"
  sys_version = ""

  def __init__(self, *args, **kwargs):
    super().__init__(*args, directory=str(ROOT), **kwargs)

  def end_headers(self):
    self.send_header("Cache-Control", "no-store")
    self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'")
    self.send_header("Referrer-Policy", "no-referrer")
    self.send_header("X-Content-Type-Options", "nosniff")
    self.send_header("X-Frame-Options", "DENY")
    self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    super().end_headers()

  def do_GET(self):
    parsed = urlparse(self.path)
    if parsed.path == "/api/health":
      return self.send_json({"ok": True})
    if parsed.path == "/api/state":
      return self.send_json(read_state())
    if parsed.path == "/":
      self.path = "/index.html"
    return super().do_GET()

  def do_POST(self):
    parsed = urlparse(self.path)
    if parsed.path == "/api/parse-assets":
      try:
        return self.send_json({"ok": True, "rows": parse_xlsx_rows(self.read_body(MAX_ASSET_UPLOAD_BYTES))})
      except Exception as exc:
        return self.send_json({"ok": False, "error": str(exc)}, status=400)
    if parsed.path != "/api/state":
      return self.send_error(404, "Not found")
    try:
      body = self.read_body(MAX_JSON_BODY_BYTES).decode("utf-8")
      payload = json.loads(body or "{}")
      state = payload.get("state")
      if not isinstance(state, dict):
        raise ValueError("state must be an object")
      return self.send_json(write_state(state))
    except Exception as exc:
      return self.send_json({"ok": False, "error": str(exc)}, status=400)

  def read_body(self, maximum_bytes: int) -> bytes:
    raw_length = self.headers.get("Content-Length")
    if raw_length is None:
      raise ValueError("Content-Length is required")
    length = int(raw_length)
    if length < 0 or length > maximum_bytes:
      raise ValueError(f"Request body exceeds the {maximum_bytes}-byte limit")
    return self.rfile.read(length)

  def send_json(self, payload: dict, status: int = 200):
    encoded = json.dumps(payload).encode("utf-8")
    self.send_response(status)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Content-Length", str(len(encoded)))
    self.end_headers()
    self.wfile.write(encoded)

  def guess_type(self, path):
    if path.endswith(".js"):
      return "application/javascript"
    return mimetypes.guess_type(path)[0] or "application/octet-stream"


def main():
  get_connection().close()
  server = ThreadingHTTPServer((HOST, PORT), BuyBetterHandler)
  print(f"BuyBetter Service Desk running on http://{HOST}:{PORT}")
  print(f"SQLite database: {DB_PATH}")
  server.serve_forever()


if __name__ == "__main__":
  main()
