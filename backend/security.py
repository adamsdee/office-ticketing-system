import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from pwdlib import PasswordHash


password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hasher.hash("not-a-real-password")


def hash_password(password: str) -> str:
  validate_password(password)
  return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
  try:
    return password_hasher.verify(password, password_hash)
  except Exception:
    return False


def validate_password(password: str) -> None:
  if len(password) < 12:
    raise ValueError("Password must contain at least 12 characters")
  if len(password) > 1024:
    raise ValueError("Password is too long")
  if not any(char.isalpha() for char in password) or not any(char.isdigit() for char in password):
    raise ValueError("Password must contain letters and numbers")


def new_secret() -> str:
  return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
  return hashlib.sha256(token.encode("utf-8")).hexdigest()


def expires_in(hours: int) -> datetime:
  return datetime.now(UTC) + timedelta(hours=hours)
