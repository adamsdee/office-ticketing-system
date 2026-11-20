import hashlib
import socket
import struct
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from fastapi import HTTPException, status


ALLOWED_TYPES = {
  ".pdf": "application/pdf",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".txt": "text/plain",
  ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  ".csv": "text/csv",
}


def validate_attachment(filename: str, content: bytes) -> tuple[str, str]:
  name = Path(filename or "").name.strip()
  if not name or len(name) > 240 or any(ord(char) < 32 for char in name):
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid attachment filename")
  extension = Path(name).suffix.lower()
  content_type = ALLOWED_TYPES.get(extension)
  if not content_type:
    raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Attachment type is not allowed")
  valid = False
  if extension == ".pdf":
    valid = content.startswith(b"%PDF-")
  elif extension == ".png":
    valid = content.startswith(b"\x89PNG\r\n\x1a\n")
  elif extension in {".jpg", ".jpeg"}:
    valid = content.startswith(b"\xff\xd8\xff") and content.endswith(b"\xff\xd9")
  elif extension in {".txt", ".csv"}:
    try:
      content.decode("utf-8")
      valid = b"\x00" not in content
    except UnicodeDecodeError:
      valid = False
  else:
    try:
      with ZipFile(BytesIO(content)) as archive:
        names = set(archive.namelist())
        valid = "[Content_Types].xml" in names and any(
          item.startswith("word/") if extension == ".docx" else item.startswith("xl/") for item in names
        )
    except BadZipFile:
      valid = False
  if not valid:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Attachment content does not match its file type")
  return name, content_type


def scan_attachment(content: bytes, host: str | None, port: int) -> str:
  if not host:
    return "not_configured"
  try:
    with socket.create_connection((host, port), timeout=10) as connection:
      connection.sendall(b"zINSTREAM\0")
      for offset in range(0, len(content), 64 * 1024):
        chunk = content[offset:offset + 64 * 1024]
        connection.sendall(struct.pack(">I", len(chunk)) + chunk)
      connection.sendall(struct.pack(">I", 0))
      response = connection.recv(4096).decode("utf-8", errors="replace")
  except OSError as exc:
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Attachment scanner is unavailable") from exc
  if "FOUND" in response:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Attachment was rejected by malware scanning")
  if "OK" not in response:
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Attachment scanner returned an invalid response")
  return "clean"


def content_hash(content: bytes) -> str:
  return hashlib.sha256(content).hexdigest()
