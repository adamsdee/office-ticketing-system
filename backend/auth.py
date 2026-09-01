from datetime import UTC, datetime, timedelta

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .database import get_db
from .models import LoginAttempt, SessionToken, User
from .security import DUMMY_PASSWORD_HASH, token_hash, verify_password


LOGIN_WINDOW_MINUTES = 15
MAX_FAILED_ATTEMPTS = 8


def client_ip(request: Request) -> str:
  return request.client.host if request.client else "unknown"


def ensure_login_allowed(db: Session, identity: str, ip_address: str) -> None:
  since = datetime.now(UTC) - timedelta(minutes=LOGIN_WINDOW_MINUTES)
  failures = db.scalar(
    select(func.count(LoginAttempt.id)).where(
      LoginAttempt.created_at >= since,
      LoginAttempt.succeeded.is_(False),
      (LoginAttempt.identity == identity) | (LoginAttempt.ip_address == ip_address),
    )
  )
  if failures and failures >= MAX_FAILED_ATTEMPTS:
    raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many login attempts; try again later")


def authenticate(db: Session, username: str, password: str, ip_address: str) -> User | None:
  identity = username.strip().lower()
  ensure_login_allowed(db, identity, ip_address)
  user = db.scalar(select(User).where(func.lower(User.username) == identity))
  valid = verify_password(password, user.password_hash if user else DUMMY_PASSWORD_HASH)
  succeeded = bool(user and valid and user.active and not user.archived)
  db.add(LoginAttempt(identity=identity, ip_address=ip_address, succeeded=succeeded))
  db.commit()
  return user if succeeded else None


def get_current_session(
  request: Request,
  db: Session = Depends(get_db),
  settings: Settings = Depends(get_settings),
  raw_token: str | None = Cookie(default=None, alias="buybetter_session"),
) -> SessionToken:
  cookie_token = request.cookies.get(settings.session_cookie_name) or raw_token
  if not cookie_token:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
  session = db.scalar(select(SessionToken).where(SessionToken.token_hash == token_hash(cookie_token)))
  now = datetime.now(UTC)
  if not session or session.revoked_at or _as_utc(session.expires_at) <= now:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
  if not session.user.active or session.user.archived:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account inactive")
  session.last_seen_at = now
  db.commit()
  return session


def get_current_user(session: SessionToken = Depends(get_current_session)) -> User:
  return session.user


def get_active_user(user: User = Depends(get_current_user)) -> User:
  if user.must_change_password:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Password change required")
  return user


def require_csrf(
  request: Request,
  session: SessionToken = Depends(get_current_session),
  settings: Settings = Depends(get_settings),
  csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
  cookie_value = request.cookies.get(settings.csrf_cookie_name)
  if not csrf_header or not cookie_value or csrf_header != cookie_value or token_hash(csrf_header) != session.csrf_hash:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token")


def _as_utc(value: datetime) -> datetime:
  return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
