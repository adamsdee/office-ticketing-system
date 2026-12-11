from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from secrets import compare_digest
from time import perf_counter
from uuid import uuid4
import logging
import re

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import and_, delete as sa_delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased
from sqlalchemy.orm.exc import StaleDataError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .audit import record_audit
from .attachments import content_hash, scan_attachment, validate_attachment
from .auth import authenticate, client_ip, enforce_rate_limit, get_active_user, get_current_session, get_current_user, require_csrf
from .config import ROOT, Settings, get_settings
from .database import Base, engine, get_db
from .models import AppSetting, Asset, AssetHistory, AuditEvent, EmailOutbox, KnowledgeArticle, LoginAttempt, LookupValue, Notification, PasswordResetToken, SessionToken, Ticket, TicketAttachment, TicketComment, TicketHistory, User, new_id, utcnow
from .permissions import MANAGER_ROLES, can_manage_user, can_view_ticket, require_roles
from .schemas import AdminPasswordReset, ArticleCreate, ArticleUpdate, AssetCreate, AssetUpdate, BulkAssetRequest, BulkUserRequest, CommentCreate, HealthResponse, LoginRequest, LoginResponse, LookupCreate, LookupListCreate, LookupUpdate, PasswordChange, PasswordResetComplete, PasswordResetRequest, SettingUpdate, TicketAction, TicketCreate, TicketUpdate, UserCreate, UserSummary, UserUpdate
from .security import expires_in, hash_password, new_secret, token_hash, verify_password
from .sla import ensure_notification, queue_email
from .logging_config import configure_logging


ALLOWED_TRANSITIONS = {
  "Waiting": {"Open"},
  "Open": {"Waiting for User", "Resolved", "Closed"},
  "Waiting for User": {"Open", "Resolved", "Closed"},
  "Resolved": {"Reopened", "Closed"},
  "Reopened": {"Open", "Waiting for User", "Resolved", "Closed"},
  "Closed": set(),
}

DEFAULT_LOOKUPS = {
  "category": {"Hardware", "Software", "Network", "Access", "Facilities", "General"},
  "priority": {"Critical", "High", "Medium", "Low"},
  "impact": {"High", "Medium", "Low"},
  "urgency": {"High", "Medium", "Low"},
  "channel": {"Portal", "Email", "Phone", "Walk-in", "Teams"},
  "status": set(ALLOWED_TRANSITIONS),
  "team": {"IT Support", "Infrastructure", "Applications", "Facilities", "HR Services", "Finance", "Operations"},
  "department": {"Executive Support", "IT", "Applications", "Finance", "Operations", "Facilities", "HR"},
}
BUILTIN_LOOKUP_KINDS = frozenset(DEFAULT_LOOKUPS)


def custom_lookup_lists(db: Session) -> list[dict[str, str]]:
  setting = db.get(AppSetting, "customLookupLists")
  lists = setting.value.get("lists", []) if setting and isinstance(setting.value, dict) else []
  return [item for item in lists if isinstance(item, dict) and item.get("kind") and item.get("label")]


def lookup_kind_exists(db: Session, kind: str) -> bool:
  return kind in BUILTIN_LOOKUP_KINDS or any(item["kind"] == kind for item in custom_lookup_lists(db))


def validate_lookup_value(db: Session, kind: str, value: str) -> str:
  normalized = value.strip()
  configured = set(db.scalars(select(LookupValue.value).where(LookupValue.kind == kind, LookupValue.active.is_(True))))
  has_configuration = bool(db.scalar(select(func.count(LookupValue.id)).where(LookupValue.kind == kind)))
  allowed = configured if has_configuration else DEFAULT_LOOKUPS.get(kind, set())
  match = next((item for item in allowed if item.casefold() == normalized.casefold()), None)
  if not match:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Invalid {kind} value")
  return match


def lookup_payload(db: Session) -> tuple[dict[str, list[str]], dict[str, list[dict]]]:
  rows = list(db.scalars(select(LookupValue).where(LookupValue.active.is_(True)).order_by(LookupValue.kind, LookupValue.sort_order, LookupValue.value)))
  values: dict[str, list[str]] = {}
  options: dict[str, list[dict]] = {}
  for row in rows:
    values.setdefault(row.kind, []).append(row.value)
    options.setdefault(row.kind, []).append({"id": row.id, "value": row.value, "locked": row.kind == "status"})
  for item in custom_lookup_lists(db):
    values.setdefault(item["kind"], [])
    options.setdefault(item["kind"], [])
  return values, options


LOOKUP_USAGE_COLUMNS = {
  "category": ((Ticket, Ticket.category),),
  "priority": ((Ticket, Ticket.priority),),
  "impact": ((Ticket, Ticket.impact),),
  "urgency": ((Ticket, Ticket.urgency),),
  "channel": ((Ticket, Ticket.channel),),
  "status": ((Ticket, Ticket.status),),
  "team": ((Ticket, Ticket.team), (User, User.team)),
  "department": ((User, User.department),),
}


def lookup_usage_count(db: Session, kind: str, value: str) -> int:
  return sum(
    db.scalar(select(func.count()).select_from(model).where(column == value)) or 0
    for model, column in LOOKUP_USAGE_COLUMNS.get(kind, ())
  )


def validate_team_lead(db: Session, lead_id: str | None, team: str, user_id: str | None = None) -> None:
  if not lead_id:
    return
  lead = db.get(User, lead_id)
  if not lead or lead.role != "team_lead" or not lead.active or lead.archived:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Team lead must be an active Team Lead account")
  if lead.id == user_id:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A user cannot report to themselves")
  if lead.team.casefold() != team.strip().casefold():
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Team lead must belong to the same team")


def protect_last_super_admin(db: Session, target: User, payload: UserUpdate) -> None:
  resulting_role = payload.role if "role" in payload.model_fields_set else target.role
  resulting_active = payload.active if "active" in payload.model_fields_set else target.active
  resulting_archived = payload.archived if "archived" in payload.model_fields_set else target.archived
  removes_access = target.role == "super_admin" and target.active and not target.archived and (
    resulting_role != "super_admin" or not resulting_active or resulting_archived
  )
  if removes_access:
    active_ids = set(db.scalars(select(User.id).where(
      User.role == "super_admin", User.active.is_(True), User.archived.is_(False),
    ).with_for_update()))
    if not (active_ids - {target.id}):
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="At least one active Super Admin is required")


@asynccontextmanager
async def lifespan(_app: FastAPI):
  if not settings.is_production:
    Base.metadata.create_all(engine)
  yield


settings = get_settings()
configure_logging(settings.is_production)
logger = logging.getLogger("buybetter.api")
app = FastAPI(
  title="BuyBetter Service Desk API",
  version="2.0.0",
  docs_url=None if settings.is_production else "/api/docs",
  redoc_url=None,
  lifespan=lifespan,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)


@app.middleware("http")
async def production_guards(request: Request, call_next):
  supplied_request_id = request.headers.get("X-Request-ID", "")
  request.state.request_id = supplied_request_id if 1 <= len(supplied_request_id) <= 64 and all(
    char.isalnum() or char in "-_" for char in supplied_request_id
  ) else uuid4().hex
  started = perf_counter()
  content_length = request.headers.get("content-length")
  if content_length:
    try:
      if int(content_length) > settings.max_request_bytes:
        return Response("Request too large", status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    except ValueError:
      return Response("Invalid Content-Length", status_code=status.HTTP_400_BAD_REQUEST)
  try:
    response = await call_next(request)
  except Exception:
    logger.exception("request_failed", extra={
      "request_id": request.state.request_id, "method": request.method, "path": request.url.path,
      "duration_ms": round((perf_counter() - started) * 1000, 2),
    })
    raise
  response.headers["X-Request-ID"] = request.state.request_id
  response.headers["Cache-Control"] = "no-store"
  response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
  response.headers["Referrer-Policy"] = "no-referrer"
  response.headers["X-Content-Type-Options"] = "nosniff"
  response.headers["X-Frame-Options"] = "DENY"
  response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
  logger.info("request_completed", extra={
    "request_id": request.state.request_id, "method": request.method, "path": request.url.path,
    "status_code": response.status_code, "duration_ms": round((perf_counter() - started) * 1000, 2),
  })
  return response


@app.get("/api/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)):
  db.scalar(select(func.count(User.id)))
  return {"ok": True, "database": "ready", "timestamp": datetime.now(UTC)}


@app.get("/api/health/live")
def liveness():
  return {"ok": True}


@app.get("/api/health/ready")
def readiness(db: Session = Depends(get_db)):
  db.scalar(select(func.count(User.id)))
  return {"ok": True, "database": "ready"}


@app.get("/api/metrics", include_in_schema=False)
def metrics(request: Request, db: Session = Depends(get_db)):
  expected = settings.metrics_token
  supplied = request.headers.get("Authorization", "").removeprefix("Bearer ")
  if not expected or not supplied or not compare_digest(supplied, expected):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
  now = utcnow()
  values = {
    "buybetter_users_active": db.scalar(select(func.count(User.id)).where(User.active.is_(True), User.archived.is_(False))) or 0,
    "buybetter_tickets_open": db.scalar(select(func.count(Ticket.id)).where(Ticket.status.not_in(["Resolved", "Closed"]))) or 0,
    "buybetter_tickets_late": db.scalar(select(func.count(Ticket.id)).where(Ticket.status.not_in(["Resolved", "Closed"]), Ticket.due_at < now, Ticket.timer_paused_at.is_(None))) or 0,
    "buybetter_email_outbox_pending": db.scalar(select(func.count(EmailOutbox.id)).where(EmailOutbox.sent_at.is_(None))) or 0,
  }
  return Response("\n".join(f"{key} {value}" for key, value in values.items()) + "\n", media_type="text/plain; version=0.0.4")


@app.post("/api/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
  user = authenticate(db, payload.username, payload.password, client_ip(request))
  if not user:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
  raw_session = new_secret()
  raw_csrf = new_secret()
  session = SessionToken(
    user_id=user.id,
    token_hash=token_hash(raw_session),
    csrf_hash=token_hash(raw_csrf),
    expires_at=expires_in(settings.session_hours),
    ip_address=client_ip(request),
    user_agent=request.headers.get("user-agent", "")[:512],
  )
  db.add(session)
  record_audit(db, request, user, "auth.login", "session", session.id)
  db.commit()
  cookie_options = {"secure": settings.secure_cookies, "samesite": "strict", "path": "/", "max_age": settings.session_hours * 3600}
  response.set_cookie(settings.session_cookie_name, raw_session, httponly=True, **cookie_options)
  response.set_cookie(settings.csrf_cookie_name, raw_csrf, httponly=False, **cookie_options)
  return LoginResponse(user=UserSummary.model_validate(user), csrf_token=raw_csrf)


@app.post("/api/auth/logout", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def logout(request: Request, response: Response, session: SessionToken = Depends(get_current_session), db: Session = Depends(get_db)):
  session.revoked_at = utcnow()
  record_audit(db, request, session.user, "auth.logout", "session", session.id)
  db.commit()
  response.delete_cookie(settings.session_cookie_name, path="/")
  response.delete_cookie(settings.csrf_cookie_name, path="/")


@app.get("/api/auth/me", response_model=UserSummary)
def me(user: User = Depends(get_current_user)):
  return user


@app.post("/api/auth/change-password", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def change_password(
  payload: PasswordChange,
  request: Request,
  session: SessionToken = Depends(get_current_session),
  user: User = Depends(get_current_user),
  db: Session = Depends(get_db),
):
  if not verify_password(payload.current_password, user.password_hash):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
  try:
    user.password_hash = hash_password(payload.new_password)
  except ValueError as exc:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
  user.password_changed_at = utcnow()
  user.must_change_password = False
  db.query(SessionToken).filter(SessionToken.user_id == user.id, SessionToken.id != session.id).update({"revoked_at": utcnow()})
  record_audit(db, request, user, "auth.password_changed", "user", user.id)
  db.commit()


@app.post("/api/auth/request-password-reset", status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
  identity = payload.identity.strip().lower()
  enforce_rate_limit(
    db, action="password_reset", identity=identity, ip_address_value=client_ip(request), limit=5, window_minutes=60,
  )
  user = db.scalar(select(User).where(or_(func.lower(User.username) == identity, func.lower(User.email) == identity)))
  if user and user.active and not user.archived:
    now = utcnow()
    db.query(PasswordResetToken).filter(
      PasswordResetToken.user_id == user.id,
      PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now})
    raw_token = new_secret()
    reset = PasswordResetToken(user_id=user.id, token_hash=token_hash(raw_token), expires_at=now + timedelta(minutes=30))
    db.add(reset)
    db.add(EmailOutbox(
      recipient=user.email, subject="Reset your BuyBetter Service Desk password",
      text_body=f"Use this link within 30 minutes: {settings.public_base_url}/?reset={raw_token}",
      kind="password_reset", entity_id=reset.id,
    ))
    record_audit(db, request, user, "auth.password_reset_requested", "user", user.id)
  db.commit()
  return {"ok": True, "message": "If the account exists, reset instructions will be sent"}


@app.post("/api/auth/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(payload: PasswordResetComplete, request: Request, db: Session = Depends(get_db)):
  reset = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash(payload.token)))
  now = utcnow()
  if not reset or reset.used_at or reset.expires_at.replace(tzinfo=UTC) <= now:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token is invalid or expired")
  user = db.get(User, reset.user_id)
  try:
    user.password_hash = hash_password(payload.new_password)
  except ValueError as exc:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
  user.password_changed_at = now
  user.must_change_password = False
  reset.used_at = now
  db.query(SessionToken).filter(SessionToken.user_id == user.id, SessionToken.revoked_at.is_(None)).update({"revoked_at": now})
  record_audit(db, request, user, "auth.password_reset_completed", "user", user.id)
  db.commit()


def team_member_ids(db: Session, user: User) -> set[str]:
  if user.role != "team_lead":
    return set()
  return set(db.scalars(select(User.id).where(User.lead_id == user.id, User.active.is_(True), User.archived.is_(False))))


def treatment_sla_minutes(db: Session) -> int:
  setting = db.get(AppSetting, "slaSettings")
  try:
    value = setting.value if setting else {}
    hours = int(value.get("treatmentHours", 24))
    minutes = int(value.get("treatmentMinutes", 0))
    return min((720 * 60) + 59, max(1, (hours * 60) + minutes))
  except (TypeError, ValueError):
    return 24 * 60


def ticket_dict(ticket: Ticket) -> dict:
  reopen_anchor = ticket.closed_at if ticket.status == "Closed" else ticket.resolved_at if ticket.status == "Resolved" else None
  reopen_until = reopen_anchor + timedelta(hours=24) if reopen_anchor else None
  return {
    "id": ticket.id, "displayId": f"TK-{ticket.display_number:02d}" if ticket.display_number else ticket.id,
    "title": ticket.title, "description": ticket.description,
    "requesterId": ticket.requester_id, "assignedToId": ticket.assigned_to_id,
    "category": ticket.category, "priority": ticket.priority, "impact": ticket.impact,
    "urgency": ticket.urgency, "channel": ticket.channel, "team": ticket.team,
    "status": ticket.status, "createdAt": ticket.created_at.isoformat(),
    "dueAt": ticket.due_at.isoformat(), "treatedAt": ticket.treated_at.isoformat() if ticket.treated_at else None,
    "resolvedAt": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
    "closedAt": ticket.closed_at.isoformat() if ticket.closed_at else None,
    "reopenUntil": reopen_until.isoformat() if reopen_until else None, "version": ticket.version,
    "slaPaused": ticket.timer_paused_at is not None,
    "slaPausedAt": ticket.timer_paused_at.isoformat() if ticket.timer_paused_at else None,
    "slaPausedRemainingMs": max(0, int((ticket.due_at - ticket.timer_paused_at).total_seconds() * 1000)) if ticket.timer_paused_at else 0,
    "totalPausedMs": ticket.paused_seconds * 1000,
  }


def client_user(user: User) -> dict:
  return {
    "id": user.id, "username": user.username, "firstName": user.first_name, "lastName": user.last_name,
    "email": user.email, "role": user.role, "department": user.department, "team": user.team,
    "leadId": user.lead_id or "", "active": user.active, "archived": user.archived, "version": user.version,
    "mustChangePassword": user.must_change_password,
  }


def user_display_name(db: Session, user_id: str | None) -> str:
  user = db.get(User, user_id) if user_id else None
  return f"{user.first_name} {user.last_name}" if user else "Former user"


def notify_ticket_participants(db: Session, ticket: Ticket, actor: User, title: str, body: str, *, include_requester: bool = True, extra_user_ids: set[str] | None = None) -> None:
  """Create a fresh bell notification for each relevant ticket participant."""
  recipient_ids = set(extra_user_ids or set())
  if include_requester:
    recipient_ids.add(ticket.requester_id)
  if ticket.assigned_to_id:
    recipient_ids.add(ticket.assigned_to_id)
  else:
    recipient_ids.update(db.scalars(select(User.id).where(
      User.role.in_(["super_admin", "admin"]), User.active.is_(True), User.archived.is_(False),
    )))
  recipient_ids.discard(actor.id)
  recipient_ids.discard(None)
  for user_id in recipient_ids:
    db.add(Notification(user_id=user_id, kind="ticket_updated", title=title, body=body, entity_type="ticket", entity_id=ticket.id))


def notification_dict(item: Notification) -> dict:
  return {
    "id": item.id, "kind": item.kind, "title": item.title, "body": item.body,
    "entityType": item.entity_type, "entityId": item.entity_id,
    "readAt": item.read_at.isoformat() if item.read_at else None,
    "createdAt": item.created_at.isoformat(),
  }


def client_asset(item: Asset) -> dict:
  return {
    "id": item.id, "device": item.device, "brandModel": item.brand_model, "serialNumber": item.serial_number,
    "os": item.operating_system, "status": item.status, "condition": item.condition, "remark": item.remark,
    "currentUser": item.assigned_to_text, "assignedUserId": item.assigned_user_id,
    "assignedDate": item.assigned_date.isoformat() if item.assigned_date else "",
    "returnedDate": item.returned_date.isoformat() if item.returned_date else "", "history": [], "version": item.version,
  }


def scoped_ticket_query(db: Session, user: User):
  query = select(Ticket)
  if user.role == "user":
    return query.where(Ticket.requester_id == user.id)
  if user.role == "team_lead":
    members = team_member_ids(db, user)
    return query.where(or_(Ticket.requester_id == user.id, Ticket.assigned_to_id == user.id, Ticket.requester_id.in_(members)))
  return query


def scoped_people_query(user: User):
  if user.role in MANAGER_ROLES:
    return select(User)
  if user.role == "team_lead":
    return select(User).where(or_(User.id == user.id, User.lead_id == user.id))
  return select(User).where(User.id == user.id)


def audit_rows_for(db: Session, user: User, since: datetime | None = None, limit: int = 250) -> list[dict]:
  if user.role not in MANAGER_ROLES:
    return []
  target = aliased(User)
  query = (
    select(AuditEvent, target.first_name, target.last_name)
    .outerjoin(target, and_(AuditEvent.entity_type == "user", AuditEvent.entity_id == target.id))
    .where(AuditEvent.archived_at.is_(None))
    .order_by(AuditEvent.created_at.desc())
    .limit(limit)
  )
  if since:
    query = query.where(AuditEvent.created_at > since)
  if user.role == "admin":
    query = query.where(or_(AuditEvent.actor_id.is_(None), AuditEvent.actor_id.not_in(select(User.id).where(User.role == "super_admin"))))
  rows = []
  for item, first_name, last_name in db.execute(query):
    if item.entity_type == "user" and item.entity_id:
      name = " ".join(part for part in (first_name, last_name) if part)
      details = f"User {name}" if name else "Former user"
    else:
      details = f"{item.entity_type} {item.entity_id or ''}".strip()
    rows.append({
      "id": item.id, "actorId": item.actor_id, "action": item.action,
      "details": details, "at": item.created_at.isoformat(),
    })
  return rows


def client_ticket(db: Session, ticket: Ticket, actor: User) -> dict:
  result = ticket_dict(ticket)
  result["comments"] = [{
    "id": item.id, "authorId": item.author_id, "body": item.body, "internal": item.internal,
    "authorName": user_display_name(db, item.author_id), "at": item.created_at.isoformat(),
  } for item in db.scalars(select(TicketComment).where(
    TicketComment.ticket_id == ticket.id,
    (TicketComment.internal.is_(False)) if actor.role == "user" else True,
  ).order_by(TicketComment.created_at))]
  history_query = select(TicketHistory).where(TicketHistory.ticket_id == ticket.id)
  if actor.role == "user":
    history_query = history_query.where(TicketHistory.action != "Added internal note")
  result["history"] = [{
    "id": item.id, "actorId": item.actor_id, "actorName": user_display_name(db, item.actor_id),
    "action": item.action, "at": item.created_at.isoformat(),
  } for item in db.scalars(history_query.order_by(TicketHistory.created_at))]
  attachment_items = db.scalars(select(TicketAttachment).where(
    TicketAttachment.ticket_id == ticket.id,
  ).order_by(TicketAttachment.created_at))
  result["attachments"] = [{
    "id": item.id, "name": item.original_name, "contentType": item.content_type,
    "sizeBytes": item.size_bytes, "uploadedById": item.uploaded_by_id, "createdAt": item.created_at.isoformat(),
  } for item in attachment_items]
  return result


def can_access_ticket_attachments(actor: User, ticket: Ticket) -> bool:
  return actor.role in MANAGER_ROLES or ticket.requester_id == actor.id


@app.get("/api/bootstrap")
def bootstrap(user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  server_time = utcnow()
  ticket_query = scoped_ticket_query(db, user).order_by(Ticket.created_at.desc())
  people_query = scoped_people_query(user).order_by(User.first_name, User.last_name)
  people = list(db.scalars(people_query))
  tickets = list(db.scalars(ticket_query))
  lookups, lookup_options = lookup_payload(db)
  article_query = select(KnowledgeArticle).order_by(KnowledgeArticle.title)
  if user.role not in MANAGER_ROLES:
    article_query = article_query.where(KnowledgeArticle.published.is_(True))
  articles = list(db.scalars(article_query))
  assets = []
  if user.role in MANAGER_ROLES:
    assets = [client_asset(item) for item in db.scalars(select(Asset).where(Asset.archived_at.is_(None)).order_by(Asset.created_at.desc()))]
  settings_rows = {item.key: item.value for item in db.scalars(select(AppSetting))} if user.role in MANAGER_ROLES else {}
  audit_rows = audit_rows_for(db, user)
  notifications = list(db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(100)))
  return {
    "currentUser": client_user(user), "people": [client_user(item) for item in people],
    "tickets": [client_ticket(db, item, user) for item in tickets], "assets": assets,
    "articles": [article_snapshot(item) for item in articles],
    "lookups": lookups, "lookupOptions": lookup_options if user.role in MANAGER_ROLES else {}, "activityLogs": audit_rows,
    "notificationSettings": settings_rows.get("notificationSettings", {}),
    "timeSettings": settings_rows.get("timeSettings", {}),
    "assetCounterConfig": settings_rows.get("assetCounterConfig", {}).get("values", []),
    "slaSettings": settings_rows.get("slaSettings", {"treatmentHours": 24, "treatmentMinutes": 0}),
    "lookupLists": custom_lookup_lists(db) if user.role in MANAGER_ROLES else [],
    "notifications": [notification_dict(item) for item in notifications],
    "capabilities": {"attachments": settings.attachments_enabled},
    "serverTime": server_time.isoformat(),
  }


@app.get("/api/sync")
def incremental_sync(since: datetime, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  if since.tzinfo is None:
    since = since.replace(tzinfo=UTC)
  else:
    since = since.astimezone(UTC)
  server_time = utcnow()
  tickets = list(db.scalars(scoped_ticket_query(db, user).where(Ticket.updated_at > since).order_by(Ticket.updated_at)))
  people = list(db.scalars(scoped_people_query(user).where(User.updated_at > since).order_by(User.updated_at)))
  assets = []
  archived_asset_ids = []
  if user.role in MANAGER_ROLES:
    assets = [client_asset(item) for item in db.scalars(select(Asset).where(Asset.updated_at > since, Asset.archived_at.is_(None)).order_by(Asset.updated_at))]
    archived_asset_ids = list(db.scalars(select(Asset.id).where(Asset.archived_at > since)))
  article_query = select(KnowledgeArticle).where(KnowledgeArticle.updated_at > since).order_by(KnowledgeArticle.updated_at)
  if user.role not in MANAGER_ROLES:
    article_query = article_query.where(KnowledgeArticle.published.is_(True))
  articles = list(db.scalars(article_query))
  archived_article_ids = [] if user.role in MANAGER_ROLES else list(db.scalars(select(KnowledgeArticle.id).where(KnowledgeArticle.updated_at > since, KnowledgeArticle.published.is_(False))))
  lookup_changed = db.scalar(select(func.count(LookupValue.id)).where(LookupValue.updated_at > since)) or 0
  lookups = None
  lookup_options = None
  if lookup_changed:
    lookups, lookup_options = lookup_payload(db)
  settings_payload = None
  if user.role in MANAGER_ROLES and (db.scalar(select(func.count(AppSetting.key)).where(AppSetting.updated_at > since)) or 0):
    rows = {item.key: item.value for item in db.scalars(select(AppSetting))}
    settings_payload = {
      "notificationSettings": rows.get("notificationSettings", {}),
      "timeSettings": rows.get("timeSettings", {}),
      "assetCounterConfig": rows.get("assetCounterConfig", {}).get("values", []),
      "slaSettings": rows.get("slaSettings", {"treatmentHours": 24, "treatmentMinutes": 0}),
      "lookupLists": custom_lookup_lists(db),
    }
  notifications = list(db.scalars(select(Notification).where(
    Notification.user_id == user.id, Notification.created_at > since,
  ).order_by(Notification.created_at)))
  return {
    "serverTime": server_time.isoformat(),
    "tickets": [client_ticket(db, item, user) for item in tickets],
    "people": [client_user(item) for item in people],
    "assets": assets,
    "archivedAssetIds": archived_asset_ids,
    "articles": [article_snapshot(item) for item in articles],
    "archivedArticleIds": archived_article_ids,
    "lookups": lookups,
    "lookupOptions": lookup_options if user.role in MANAGER_ROLES else None,
    "activityLogs": audit_rows_for(db, user, since=since),
    "settings": settings_payload,
    "notifications": [notification_dict(item) for item in notifications],
  }


@app.get("/api/tickets")
def list_tickets(user: User = Depends(get_active_user), db: Session = Depends(get_db), limit: int = 100, offset: int = 0):
  limit = min(max(limit, 1), 200)
  query = select(Ticket).order_by(Ticket.created_at.desc()).limit(limit).offset(max(offset, 0))
  if user.role == "user":
    query = query.where(Ticket.requester_id == user.id)
  elif user.role == "team_lead":
    members = team_member_ids(db, user)
    query = query.where(or_(Ticket.requester_id == user.id, Ticket.assigned_to_id == user.id, Ticket.requester_id.in_(members)))
  return [ticket_dict(ticket) for ticket in db.scalars(query)]


@app.post("/api/tickets", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_ticket(payload: TicketCreate, request: Request, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  now = utcnow()
  normalized = payload.model_dump()
  for kind in ("category", "priority", "impact", "urgency", "channel", "team"):
    normalized[kind] = validate_lookup_value(db, kind, normalized[kind])
  admins = list(db.scalars(select(User).where(User.role == "admin", User.active.is_(True), User.archived.is_(False))))
  assignee = None
  if admins:
    loads = {
      admin.id: db.scalar(select(func.count(Ticket.id)).where(Ticket.assigned_to_id == admin.id, Ticket.status.not_in(["Resolved", "Closed"]))) or 0
      for admin in admins
    }
    assignee = min(admins, key=lambda admin: (loads[admin.id], admin.first_name, admin.last_name))
  ticket = Ticket(
    id=new_id("TK"), display_number=(db.scalar(select(func.max(Ticket.display_number))) or 0) + 1,
    requester_id=user.id, assigned_to_id=assignee.id if assignee else None,
    status="Waiting", due_at=now + timedelta(minutes=treatment_sla_minutes(db)),
    **normalized,
  )
  db.add(ticket)
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=user.id, action="Created ticket", details={}))
  record_audit(db, request, user, "ticket.created", "ticket", ticket.id, after=normalized)
  if assignee:
    display_id = f"TK-{ticket.display_number:02d}"
    ensure_notification(db, assignee.id, "ticket_assigned", f"Ticket {display_id} assigned to you", ticket.title, ticket.id)
    queue_email(db, assignee.email, f"Ticket assigned: {display_id}", f"{ticket.title}\n\nPriority: {ticket.priority}", "ticket_assigned", ticket.id)
  db.commit()
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.delete("/api/tickets/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_ticket(ticket_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  ticket = db.get(Ticket, ticket_id)
  if not ticket:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  before = ticket_dict(ticket)
  stored_names = list(db.scalars(select(TicketAttachment.stored_name).where(TicketAttachment.ticket_id == ticket.id)))
  db.execute(sa_delete(Notification).where(Notification.entity_type == "ticket", Notification.entity_id == ticket.id))
  db.execute(sa_delete(TicketAttachment).where(TicketAttachment.ticket_id == ticket.id))
  db.execute(sa_delete(TicketComment).where(TicketComment.ticket_id == ticket.id))
  db.execute(sa_delete(TicketHistory).where(TicketHistory.ticket_id == ticket.id))
  db.delete(ticket)
  record_audit(db, request, actor, "ticket.deleted", "ticket", ticket.id, before=before)
  db.commit()
  storage_root = settings.attachment_storage_dir.resolve()
  for stored_name in stored_names:
    path = storage_root / stored_name
    if path.parent == storage_root:
      path.unlink(missing_ok=True)
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.patch("/api/tickets/{ticket_id}", dependencies=[Depends(require_csrf)])
def update_ticket(ticket_id: str, payload: TicketUpdate, request: Request, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket or not can_view_ticket(user, ticket, team_member_ids(db, user)):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if user.role not in {"super_admin", "admin", "team_lead"}:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
  if ticket.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user")
  before = ticket_dict(ticket)
  previous_assignee_id = ticket.assigned_to_id
  update_descriptions = []
  if payload.status and payload.status != ticket.status:
    if ticket.status == "Waiting" and payload.status == "Open":
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Waiting tickets become Open when an Admin or Super Admin opens the ticket")
    if payload.status not in ALLOWED_TRANSITIONS.get(ticket.status, set()):
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid ticket status transition")
    old_status = ticket.status
    ticket.status = payload.status
    if not ticket.treated_at and payload.status != "Open":
      ticket.treated_at = utcnow()
    if payload.status == "Resolved":
      ticket.resolved_at = utcnow()
    if payload.status == "Closed":
      ticket.closed_at = utcnow()
    db.add(TicketHistory(ticket_id=ticket.id, actor_id=user.id, action=f"Status changed from {old_status} to {payload.status}", details={}))
    update_descriptions.append(f"Status changed from {old_status} to {payload.status}")
  if "assigned_to_id" in payload.model_fields_set:
    assignee = db.get(User, payload.assigned_to_id) if payload.assigned_to_id else None
    if payload.assigned_to_id and (not assignee or assignee.role not in {"super_admin", "admin", "team_lead"} or not assignee.active or assignee.archived):
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Assignee must be an active support account")
    ticket.assigned_to_id = payload.assigned_to_id
    update_descriptions.append(f"Assigned to {user_display_name(db, payload.assigned_to_id) if payload.assigned_to_id else 'no one'}")
  if payload.closure_reason is not None:
    ticket.closure_reason = payload.closure_reason.strip()
  try:
    notify_ticket_participants(
      db, ticket, user, f"Ticket updated: {ticket.title}",
      "; ".join(update_descriptions) or "Ticket details were updated.",
      extra_user_ids={previous_assignee_id} if previous_assignee_id else None,
    )
    audit_action = "ticket.assigned" if previous_assignee_id != ticket.assigned_to_id else "ticket.updated"
    record_audit(db, request, user, audit_action, "ticket", ticket.id, before=before, after=ticket_dict(ticket))
    db.commit()
  except StaleDataError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user") from exc
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.post("/api/tickets/{ticket_id}/open", dependencies=[Depends(require_csrf)])
def open_waiting_ticket(ticket_id: str, payload: TicketAction, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  ticket = db.get(Ticket, ticket_id)
  if not ticket:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if ticket.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user")
  if ticket.status != "Waiting":
    return ticket_dict(ticket)
  before = ticket_dict(ticket)
  now = utcnow()
  ticket.status = "Open"
  ticket.treated_at = ticket.treated_at or now
  db.add(TicketHistory(
    ticket_id=ticket.id, actor_id=actor.id,
    action="Status changed from Waiting to Open when ticket was opened", details={},
  ))
  notify_ticket_participants(db, ticket, actor, f"Ticket opened: {ticket.title}", "Status changed from Waiting to Open.")
  record_audit(db, request, actor, "ticket.opened", "ticket", ticket.id, before=before, after=ticket_dict(ticket))
  try:
    db.commit()
  except StaleDataError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user") from exc
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.post("/api/tickets/{ticket_id}/comments", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def add_comment(ticket_id: str, payload: CommentCreate, request: Request, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket or not can_view_ticket(user, ticket, team_member_ids(db, user)):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if payload.internal and user.role not in {"super_admin", "admin", "team_lead"}:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Internal notes require support access")
  comment = TicketComment(ticket_id=ticket.id, author_id=user.id, body=payload.body.strip(), internal=payload.internal)
  ticket.updated_at = utcnow()
  db.add(comment)
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=user.id, action="Added internal note" if payload.internal else "Added comment", details={"comment_id": comment.id}))
  notify_ticket_participants(
    db, ticket, user, f"{'Internal note' if payload.internal else 'New reply'}: {ticket.title}",
    "A support-only internal note was added." if payload.internal else f"{user_display_name(db, user.id)} added a reply.",
    include_requester=not payload.internal,
  )
  record_audit(db, request, user, "ticket.comment_created", "ticket", ticket.id, after={"comment_id": comment.id, "internal": payload.internal})
  db.commit()
  return {
    "id": comment.id, "ticketId": ticket.id, "authorId": user.id,
    "authorName": user_display_name(db, user.id), "body": comment.body,
    "internal": comment.internal, "createdAt": comment.created_at.isoformat(),
  }


@app.post("/api/tickets/{ticket_id}/attachments", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
async def upload_attachment(
  ticket_id: str,
  request: Request,
  file: UploadFile = File(...),
  user: User = Depends(get_active_user),
  db: Session = Depends(get_db),
):
  if not settings.attachments_enabled:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachments are disabled")
  ticket = db.get(Ticket, ticket_id)
  if not ticket or not can_access_ticket_attachments(user, ticket):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  content = await file.read(settings.max_attachment_bytes + 1)
  await file.close()
  if not content:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Attachment is empty")
  if len(content) > settings.max_attachment_bytes:
    raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Attachment exceeds the size limit")
  original_name, content_type = validate_attachment(file.filename or "", content)
  scan_status = scan_attachment(content, settings.clamav_host, settings.clamav_port)
  storage_root = settings.attachment_storage_dir.resolve()
  storage_root.mkdir(parents=True, exist_ok=True)
  stored_name = f"{uuid4().hex}{Path(original_name).suffix.lower()}"
  destination = storage_root / stored_name
  temporary = storage_root / f"{stored_name}.part"
  temporary.write_bytes(content)
  temporary.replace(destination)
  attachment = TicketAttachment(
    ticket_id=ticket.id, uploaded_by_id=user.id, original_name=original_name, stored_name=stored_name,
    content_type=content_type, size_bytes=len(content), sha256=content_hash(content), scan_status=scan_status,
  )
  ticket.updated_at = utcnow()
  db.add(attachment)
  try:
    db.flush()
    db.add(TicketHistory(ticket_id=ticket.id, actor_id=user.id, action="Added attachment", details={"attachment_id": attachment.id, "name": original_name}))
    notify_ticket_participants(db, ticket, user, f"New attachment: {ticket.title}", f"{user_display_name(db, user.id)} added {original_name}.")
    record_audit(db, request, user, "ticket.attachment_created", "ticket_attachment", attachment.id, after={
      "ticket_id": ticket.id, "name": original_name, "size_bytes": len(content), "sha256": attachment.sha256, "scan_status": scan_status,
    })
    db.commit()
  except Exception:
    db.rollback()
    destination.unlink(missing_ok=True)
    raise
  return {"id": attachment.id, "name": original_name, "contentType": content_type, "sizeBytes": len(content)}


@app.get("/api/tickets/{ticket_id}/attachments/{attachment_id}")
def download_attachment(
  ticket_id: str,
  attachment_id: str,
  view: bool = False,
  user: User = Depends(get_active_user),
  db: Session = Depends(get_db),
):
  if not settings.attachments_enabled:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachments are disabled")
  ticket = db.get(Ticket, ticket_id)
  if not ticket or not can_view_ticket(user, ticket, team_member_ids(db, user)):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
  attachment = db.get(TicketAttachment, attachment_id)
  if not attachment or attachment.ticket_id != ticket.id or attachment.scan_status not in {"clean", "not_configured"}:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
  path = settings.attachment_storage_dir.resolve() / attachment.stored_name
  if path.parent != settings.attachment_storage_dir.resolve() or not path.is_file():
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment file not found")
  return FileResponse(path, media_type=attachment.content_type, filename=attachment.original_name, content_disposition_type="inline" if view else "attachment")


@app.delete("/api/tickets/{ticket_id}/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_attachment(
  ticket_id: str,
  attachment_id: str,
  request: Request,
  actor: User = Depends(get_active_user),
  db: Session = Depends(get_db),
):
  require_roles(actor, "super_admin")
  attachment = db.get(TicketAttachment, attachment_id)
  if not attachment or attachment.ticket_id != ticket_id:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
  path = settings.attachment_storage_dir.resolve() / attachment.stored_name
  before = {"ticket_id": ticket_id, "name": attachment.original_name, "size_bytes": attachment.size_bytes, "sha256": attachment.sha256}
  db.delete(attachment)
  record_audit(db, request, actor, "ticket.attachment_deleted", "ticket_attachment", attachment.id, before=before)
  db.commit()
  if path.parent == settings.attachment_storage_dir.resolve():
    path.unlink(missing_ok=True)
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/tickets/{ticket_id}/pause", dependencies=[Depends(require_csrf)])
def pause_ticket(ticket_id: str, payload: TicketAction, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if actor.role not in {"super_admin", "admin"} and not (actor.role == "team_lead" and ticket.assigned_to_id == actor.id):
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
  if ticket.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user")
  if ticket.timer_paused_at or ticket.status in {"Resolved", "Closed"}:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Ticket timer cannot be paused")
  if not payload.reason or not payload.reason.strip():
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A pause reason is required")
  ticket.timer_paused_at = utcnow()
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=actor.id, action="SLA timer paused", details={"reason": payload.reason.strip()}))
  notify_ticket_participants(db, ticket, actor, f"SLA paused: {ticket.title}", payload.reason.strip())
  record_audit(db, request, actor, "ticket.timer_paused", "ticket", ticket.id, after={"reason": payload.reason.strip()})
  db.commit()
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.post("/api/tickets/{ticket_id}/resume", dependencies=[Depends(require_csrf)])
def resume_ticket(ticket_id: str, payload: TicketAction, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if actor.role not in {"super_admin", "admin"} and not (actor.role == "team_lead" and ticket.assigned_to_id == actor.id):
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
  if ticket.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user")
  if not ticket.timer_paused_at:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Ticket timer is not paused")
  paused_at = ticket.timer_paused_at.replace(tzinfo=UTC) if ticket.timer_paused_at.tzinfo is None else ticket.timer_paused_at
  elapsed = max(0, int((utcnow() - paused_at).total_seconds()))
  ticket.paused_seconds += elapsed
  ticket.due_at = ticket.due_at + timedelta(seconds=elapsed)
  ticket.timer_paused_at = None
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=actor.id, action="SLA timer resumed", details={"paused_seconds": elapsed}))
  notify_ticket_participants(db, ticket, actor, f"SLA resumed: {ticket.title}", "The ticket SLA timer was resumed.")
  record_audit(db, request, actor, "ticket.timer_resumed", "ticket", ticket.id, after={"paused_seconds": elapsed})
  db.commit()
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.post("/api/tickets/{ticket_id}/reopen", dependencies=[Depends(require_csrf)])
def reopen_ticket(ticket_id: str, payload: TicketAction, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket or ticket.requester_id != actor.id:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if ticket.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user")
  reopen_anchor = ticket.closed_at if ticket.status == "Closed" else ticket.resolved_at if ticket.status == "Resolved" else None
  reopen_anchor = reopen_anchor.replace(tzinfo=UTC) if reopen_anchor and reopen_anchor.tzinfo is None else reopen_anchor
  if ticket.status not in {"Resolved", "Closed"} or not reopen_anchor or reopen_anchor <= utcnow() - timedelta(hours=24):
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The reopen window has expired")
  previous_status = ticket.status
  ticket.status = "Reopened"
  ticket.resolved_at = None
  ticket.closed_at = None
  ticket.treated_at = None
  ticket.due_at = utcnow() + timedelta(minutes=treatment_sla_minutes(db))
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=actor.id, action=f"Ticket reopened by requester from {previous_status}", details={"reason": payload.reason or ""}))
  notify_ticket_participants(db, ticket, actor, f"Ticket reopened: {ticket.title}", payload.reason or "The requester reopened this ticket.")
  record_audit(db, request, actor, "ticket.reopened", "ticket", ticket.id, after={"reason": payload.reason or "", "previous_status": previous_status})
  db.commit()
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.post("/api/tickets/{ticket_id}/confirm-resolution", dependencies=[Depends(require_csrf)])
def confirm_ticket_resolution(ticket_id: str, payload: TicketAction, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket or ticket.requester_id != actor.id:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  if ticket.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ticket was updated by another user")
  if ticket.status != "Resolved":
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Only resolved tickets can be confirmed")
  before = ticket_dict(ticket)
  ticket.status = "Closed"
  ticket.closed_at = utcnow()
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=actor.id, action="Resolution confirmed and ticket closed", details={}))
  record_audit(db, request, actor, "ticket.resolution_confirmed", "ticket", ticket.id, before=before, after=ticket_dict(ticket))
  db.commit()
  db.refresh(ticket)
  return ticket_dict(ticket)


@app.get("/api/users", response_model=list[UserSummary])
def list_users(user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  if user.role in MANAGER_ROLES:
    query = select(User).order_by(User.first_name, User.last_name)
  elif user.role == "team_lead":
    query = select(User).where(or_(User.id == user.id, User.lead_id == user.id)).order_by(User.first_name, User.last_name)
  else:
    query = select(User).where(User.id == user.id)
  return list(db.scalars(query))


def user_snapshot(user: User) -> dict:
  return UserSummary.model_validate(user).model_dump()


@app.post("/api/users", response_model=UserSummary, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_user(payload: UserCreate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  if payload.role == "super_admin" and actor.role != "super_admin":
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Super Admin can create that role")
  team = validate_lookup_value(db, "team", payload.team)
  department = validate_lookup_value(db, "department", payload.department)
  validate_team_lead(db, payload.lead_id, team)
  try:
    user = User(
      username=payload.username.strip().lower(), password_hash=hash_password(payload.temporary_password),
      first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), email=payload.email.strip().lower(),
      role=payload.role, department=department, team=team, lead_id=payload.lead_id,
      must_change_password=True,
    )
  except ValueError as exc:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
  db.add(user)
  try:
    db.flush()
    record_audit(db, request, actor, "user.created", "user", user.id, after=user_snapshot(user))
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email already exists") from exc
  return user


@app.patch("/api/users/{user_id}", response_model=UserSummary, dependencies=[Depends(require_csrf)])
def update_user(user_id: str, payload: UserUpdate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  target = db.get(User, user_id)
  if not target or not can_manage_user(actor, target):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  if target.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User was updated by another administrator")
  if payload.role == "super_admin" and actor.role != "super_admin":
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Super Admin can grant that role")
  protect_last_super_admin(db, target, payload)
  resulting_team = payload.team if "team" in payload.model_fields_set else target.team
  if "team" in payload.model_fields_set:
    resulting_team = validate_lookup_value(db, "team", resulting_team)
    payload.team = resulting_team
  if "department" in payload.model_fields_set:
    payload.department = validate_lookup_value(db, "department", payload.department)
  resulting_lead = payload.lead_id if "lead_id" in payload.model_fields_set else target.lead_id
  validate_team_lead(db, resulting_lead, resulting_team, target.id)
  before = user_snapshot(target)
  for field in payload.model_fields_set - {"version"}:
    value = getattr(payload, field)
    if isinstance(value, str):
      value = value.strip()
    if field == "email" and value:
      value = value.lower()
    setattr(target, field, value)
  try:
    record_audit(db, request, actor, "user.updated", "user", target.id, before=before, after=user_snapshot(target))
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists") from exc
  except StaleDataError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User was updated by another administrator") from exc
  db.refresh(target)
  return target


@app.post("/api/users/{user_id}/reset-password", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def admin_reset_user_password(user_id: str, payload: AdminPasswordReset, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  target = db.get(User, user_id)
  if not target or not can_manage_user(actor, target):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  if target.archived or not target.active:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Unarchive this account before resetting its password")
  try:
    target.password_hash = hash_password(payload.temporary_password)
  except ValueError as exc:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
  target.password_changed_at = utcnow()
  target.must_change_password = True
  db.query(SessionToken).filter(SessionToken.user_id == target.id, SessionToken.revoked_at.is_(None)).update({"revoked_at": utcnow()})
  db.execute(sa_delete(LoginAttempt).where(LoginAttempt.identity == target.username.casefold()))
  record_audit(db, request, actor, "user.password_reset", "user", target.id, after={"must_change_password": True})
  db.commit()
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.delete("/api/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_user(user_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  target = db.get(User, user_id)
  if not target or not can_manage_user(actor, target) or target.id == actor.id:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  if target.active or not target.archived:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Archive the account before permanently deleting it")

  # Preserve operational history without retaining a foreign-key dependency on
  # the deleted login account. The UI renders these null actors as "Unknown".
  db.execute(update(Ticket).where(Ticket.requester_id == target.id).values(requester_id=None))
  db.execute(update(TicketComment).where(TicketComment.author_id == target.id).values(author_id=None))
  db.execute(update(TicketAttachment).where(TicketAttachment.uploaded_by_id == target.id).values(uploaded_by_id=None))
  record_audit(
    db, request, actor, "user.deleted", "user", target.id,
    before={"role": target.role, "active": target.active, "archived": target.archived},
  )
  db.delete(target)
  try:
    db.commit()
  except (IntegrityError, StaleDataError) as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User could not be deleted because the account changed") from exc
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/imports/users", dependencies=[Depends(require_csrf)])
def bulk_users(payload: BulkUserRequest, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  usernames = [row.username.strip().lower() for row in payload.rows]
  emails = [row.email.strip().lower() for row in payload.rows]
  if len(usernames) != len(set(usernames)) or len(emails) != len(set(emails)):
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Duplicate username or email within import")
  existing_users = list(db.scalars(select(User).where(or_(func.lower(User.username).in_(usernames), func.lower(User.email).in_(emails)))))
  by_username = {item.username.lower(): item for item in existing_users}
  email_owner = {item.email.lower(): item for item in existing_users}
  plan = []
  super_admin_removals = 0
  for index, row in enumerate(payload.rows, start=1):
    username = row.username.strip().lower()
    email = row.email.strip().lower()
    existing = by_username.get(username)
    if email in email_owner and email_owner[email] is not existing:
      raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Row {index}: email belongs to another account")
    if row.role == "super_admin" and actor.role != "super_admin":
      raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Row {index}: only Super Admin can grant that role")
    if existing and not can_manage_user(actor, existing):
      raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Row {index}: account cannot be managed")
    if not existing and not row.temporary_password:
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Row {index}: new account requires a temporary password")
    try:
      team = validate_lookup_value(db, "team", row.team)
      department = validate_lookup_value(db, "department", row.department)
      validate_team_lead(db, row.lead_id, team, existing.id if existing else None)
    except HTTPException as exc:
      raise HTTPException(status_code=exc.status_code, detail=f"Row {index}: {exc.detail}") from exc
    if payload.commit and row.expected_version != (existing.version if existing else 0):
      raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Row {index}: account changed after preview")
    normalized = row.model_dump()
    normalized.update({"username": username, "email": email, "team": team, "department": department, "expected_version": existing.version if existing else 0})
    if existing and existing.role == "super_admin" and existing.active and not existing.archived and row.role != "super_admin":
      super_admin_removals += 1
    plan.append({"row": index, "action": "update" if existing else "create", "data": normalized})
  active_super_admin_ids = set(db.scalars(select(User.id).where(
    User.role == "super_admin", User.active.is_(True), User.archived.is_(False),
  ).with_for_update()))
  if len(active_super_admin_ids) - super_admin_removals < 1:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="At least one active Super Admin is required")
  if not payload.commit:
    return {"valid": True, "created": sum(item["action"] == "create" for item in plan), "updated": sum(item["action"] == "update" for item in plan), "rows": [item["data"] for item in plan]}
  try:
    for item in plan:
      row = item["data"]
      existing = by_username.get(row["username"])
      if existing:
        before = user_snapshot(existing)
        for key in ("first_name", "last_name", "email", "role", "department", "team", "lead_id"):
          setattr(existing, key, row[key].strip() if isinstance(row[key], str) else row[key])
        record_audit(db, request, actor, "user.bulk_updated", "user", existing.id, before=before, after=user_snapshot(existing))
      else:
        created = User(
          username=row["username"], password_hash=hash_password(row["temporary_password"]),
          first_name=row["first_name"].strip(), last_name=row["last_name"].strip(), email=row["email"], role=row["role"],
          department=row["department"].strip(), team=row["team"].strip(), lead_id=row["lead_id"], must_change_password=True,
        )
        db.add(created)
        db.flush()
        record_audit(db, request, actor, "user.bulk_created", "user", created.id, after=user_snapshot(created))
    db.commit()
  except (IntegrityError, StaleDataError, ValueError) as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bulk user import was cancelled due to a conflict") from exc
  return {"ok": True, "created": sum(item["action"] == "create" for item in plan), "updated": sum(item["action"] == "update" for item in plan)}


@app.get("/api/assets")
def list_assets(user: User = Depends(get_active_user), db: Session = Depends(get_db), limit: int = 100, offset: int = 0):
  require_roles(user, "super_admin", "admin")
  assets = db.scalars(select(Asset).where(Asset.archived_at.is_(None)).order_by(Asset.created_at.desc()).limit(min(max(limit, 1), 200)).offset(max(offset, 0)))
  return [{
    "id": asset.id, "assetTag": asset.asset_tag, "device": asset.device, "brandModel": asset.brand_model,
    "serialNumber": asset.serial_number, "os": asset.operating_system, "status": asset.status,
    "condition": asset.condition, "remark": asset.remark, "assignedUserId": asset.assigned_user_id,
    "currentUser": asset.assigned_to_text, "assignedDate": asset.assigned_date, "returnedDate": asset.returned_date,
    "version": asset.version,
  } for asset in assets]


def asset_snapshot(asset: Asset) -> dict:
  return {
    "id": asset.id, "asset_tag": asset.asset_tag, "device": asset.device, "brand_model": asset.brand_model,
    "serial_number": asset.serial_number, "operating_system": asset.operating_system, "status": asset.status,
    "condition": asset.condition, "remark": asset.remark, "assigned_user_id": asset.assigned_user_id,
    "assigned_date": asset.assigned_date.isoformat() if asset.assigned_date else None,
    "returned_date": asset.returned_date.isoformat() if asset.returned_date else None, "version": asset.version,
  }


def apply_asset_payload(asset: Asset, payload: AssetCreate, db: Session):
  values = payload.model_dump()
  assigned = db.get(User, payload.assigned_user_id) if payload.assigned_user_id else None
  if not assigned or not assigned.active or assigned.archived:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Current User must be an active employee")
  for key, value in values.items():
    setattr(asset, key, value.strip() if isinstance(value, str) else value)
  asset.assigned_to_text = f"{assigned.first_name} {assigned.last_name}" if assigned else ""


@app.post("/api/assets", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_asset(payload: AssetCreate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  asset = Asset(id=new_id("AS"), device="pending", brand_model="pending", serial_number=new_id("serial"), status="unassigned", condition="good")
  apply_asset_payload(asset, payload, db)
  db.add(asset)
  try:
    db.flush()
    db.add(AssetHistory(asset_id=asset.id, actor_id=actor.id, assigned_user_id=asset.assigned_user_id, action="Asset created", details={}))
    record_audit(db, request, actor, "asset.created", "asset", asset.id, after=asset_snapshot(asset))
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Asset tag or serial number already exists") from exc
  return asset_snapshot(asset)


@app.put("/api/assets/{asset_id}", dependencies=[Depends(require_csrf)])
def update_asset(asset_id: str, payload: AssetUpdate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  asset = db.get(Asset, asset_id)
  if not asset or asset.archived_at:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
  if asset.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Asset was updated by another administrator")
  before = asset_snapshot(asset)
  apply_asset_payload(asset, AssetCreate(**payload.model_dump(exclude={"version"})), db)
  db.add(AssetHistory(asset_id=asset.id, actor_id=actor.id, assigned_user_id=asset.assigned_user_id, action="Asset updated", details={}))
  try:
    record_audit(db, request, actor, "asset.updated", "asset", asset.id, before=before, after=asset_snapshot(asset))
    db.commit()
  except (IntegrityError, StaleDataError) as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Asset conflict") from exc
  db.refresh(asset)
  return asset_snapshot(asset)


@app.post("/api/assets/{asset_id}/archive", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def archive_asset(asset_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  asset = db.get(Asset, asset_id)
  if not asset or asset.archived_at:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
  asset.archived_at = utcnow()
  db.add(AssetHistory(asset_id=asset.id, actor_id=actor.id, action="Asset archived", details={}))
  record_audit(db, request, actor, "asset.archived", "asset", asset.id, before=asset_snapshot(asset))
  db.commit()


@app.delete("/api/assets/{asset_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_asset(asset_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  asset = db.get(Asset, asset_id)
  if not asset:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
  before = asset_snapshot(asset)
  db.execute(sa_delete(AssetHistory).where(AssetHistory.asset_id == asset.id))
  db.delete(asset)
  record_audit(db, request, actor, "asset.deleted", "asset", asset.id, before=before)
  try:
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Asset could not be deleted") from exc


@app.post("/api/imports/assets", dependencies=[Depends(require_csrf)])
def bulk_assets(payload: BulkAssetRequest, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  serials = [row.serial_number.strip().lower() for row in payload.rows]
  tags = [row.asset_tag.strip().lower() for row in payload.rows if row.asset_tag]
  if len(serials) != len(set(serials)) or len(tags) != len(set(tags)):
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Duplicate serial number or asset tag within import")
  existing_assets = list(db.scalars(select(Asset).where(func.lower(Asset.serial_number).in_(serials))))
  by_serial = {item.serial_number.lower(): item for item in existing_assets}
  plan = []
  for index, row in enumerate(payload.rows, start=1):
    existing = by_serial.get(row.serial_number.strip().lower())
    if row.assigned_user_id and not db.get(User, row.assigned_user_id):
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Row {index}: assigned user not found")
    if payload.commit and row.expected_version != (existing.version if existing else 0):
      raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Row {index}: asset changed after preview")
    normalized = row.model_dump()
    normalized["expected_version"] = existing.version if existing else 0
    plan.append({"row": index, "action": "update" if existing else "create", "data": normalized})
  if not payload.commit:
    return {"valid": True, "created": sum(item["action"] == "create" for item in plan), "updated": sum(item["action"] == "update" for item in plan), "rows": [item["data"] for item in plan]}
  try:
    for item in plan:
      row = item["data"]
      existing = by_serial.get(row["serial_number"].strip().lower())
      values = AssetCreate(**{key: value for key, value in row.items() if key != "expected_version"})
      if existing:
        before = asset_snapshot(existing)
        apply_asset_payload(existing, values, db)
        db.add(AssetHistory(asset_id=existing.id, actor_id=actor.id, assigned_user_id=existing.assigned_user_id, action="Updated by bulk import", details={}))
        record_audit(db, request, actor, "asset.bulk_updated", "asset", existing.id, before=before, after=asset_snapshot(existing))
      else:
        created = Asset(id=new_id("AS"), device="pending", brand_model="pending", serial_number=new_id("serial"), status="unassigned", condition="good")
        apply_asset_payload(created, values, db)
        db.add(created)
        db.flush()
        db.add(AssetHistory(asset_id=created.id, actor_id=actor.id, assigned_user_id=created.assigned_user_id, action="Created by bulk import", details={}))
        record_audit(db, request, actor, "asset.bulk_created", "asset", created.id, after=asset_snapshot(created))
    db.commit()
  except (IntegrityError, StaleDataError) as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bulk asset import was cancelled due to a conflict") from exc
  return {"ok": True, "created": sum(item["action"] == "create" for item in plan), "updated": sum(item["action"] == "update" for item in plan)}


@app.get("/api/knowledge")
def list_knowledge(user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  query = select(KnowledgeArticle).order_by(KnowledgeArticle.title)
  if user.role not in MANAGER_ROLES:
    query = query.where(KnowledgeArticle.published.is_(True))
  return [article_snapshot(item) for item in db.scalars(query)]


def article_snapshot(article: KnowledgeArticle) -> dict:
  return {"id": article.id, "title": article.title, "category": article.category, "visibility": article.visibility, "content": article.content, "published": article.published, "version": article.version}


@app.post("/api/knowledge", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_article(payload: ArticleCreate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  article = KnowledgeArticle(author_id=actor.id, **payload.model_dump())
  db.add(article)
  try:
    db.flush()
    record_audit(db, request, actor, "article.created", "knowledge_article", article.id, after=article_snapshot(article))
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Article title already exists") from exc
  return article_snapshot(article)


@app.put("/api/knowledge/{article_id}", dependencies=[Depends(require_csrf)])
def update_article(article_id: str, payload: ArticleUpdate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  article = db.get(KnowledgeArticle, article_id)
  if not article:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
  if article.version != payload.version:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Article was updated by another administrator")
  before = article_snapshot(article)
  for key, value in payload.model_dump(exclude={"version"}).items():
    setattr(article, key, value.strip() if isinstance(value, str) else value)
  record_audit(db, request, actor, "article.updated", "knowledge_article", article.id, before=before, after=article_snapshot(article))
  try:
    db.commit()
  except (IntegrityError, StaleDataError) as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Article conflict") from exc
  db.refresh(article)
  return article_snapshot(article)


@app.delete("/api/knowledge/{article_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_article(article_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  article = db.get(KnowledgeArticle, article_id)
  if not article:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
  before = article_snapshot(article)
  db.delete(article)
  record_audit(db, request, actor, "article.deleted", "knowledge_article", article_id, before=before)
  db.commit()
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/lookups")
def list_lookups(_user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  rows = db.scalars(select(LookupValue).where(LookupValue.active.is_(True)).order_by(LookupValue.kind, LookupValue.sort_order, LookupValue.value))
  result = {}
  for row in rows:
    result.setdefault(row.kind, []).append({"id": row.id, "value": row.value, "locked": row.kind == "status"})
  return result


@app.post("/api/lookup-lists", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_lookup_list(payload: LookupListCreate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  label = " ".join(payload.name.split())
  existing_lists = custom_lookup_lists(db)
  if label.casefold() in {kind.casefold() for kind in BUILTIN_LOOKUP_KINDS} or any(item["label"].casefold() == label.casefold() for item in existing_lists):
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A list with that name already exists")
  base_kind = re.sub(r"[^a-z0-9]+", "_", label.casefold()).strip("_") or "list"
  kind = f"custom_{base_kind}"[:80]
  suffix = 2
  used_kinds = BUILTIN_LOOKUP_KINDS | {item["kind"] for item in existing_lists}
  while kind in used_kinds:
    suffix_text = f"_{suffix}"
    kind = f"custom_{base_kind}"[:80 - len(suffix_text)] + suffix_text
    suffix += 1
  item = {"kind": kind, "label": label}
  setting = db.get(AppSetting, "customLookupLists") or AppSetting(key="customLookupLists", value={"lists": []})
  setting.value = {"lists": [*existing_lists, item]}
  setting.updated_by_id = actor.id
  db.add(setting)
  initial_value = (payload.initial_value or "").strip()
  if initial_value:
    db.add(LookupValue(kind=kind, value=initial_value, sort_order=0))
  record_audit(db, request, actor, "lookup_list.created", "lookup_list", kind, after={**item, "initial_value": initial_value})
  db.commit()
  return {**item, "values": [initial_value] if initial_value else []}


@app.delete("/api/lookup-lists/{kind}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_lookup_list(kind: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  if kind in BUILTIN_LOOKUP_KINDS:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Built-in lists cannot be deleted")
  existing_lists = custom_lookup_lists(db)
  target = next((item for item in existing_lists if item["kind"] == kind), None)
  if not target:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Custom list not found")
  db.execute(update(LookupValue).where(LookupValue.kind == kind, LookupValue.active.is_(True)).values(active=False))
  setting = db.get(AppSetting, "customLookupLists")
  setting.value = {"lists": [item for item in existing_lists if item["kind"] != kind]}
  setting.updated_by_id = actor.id
  record_audit(db, request, actor, "lookup_list.deleted", "lookup_list", kind, before=target)
  db.commit()
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/lookups", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_lookup(payload: LookupCreate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  if not lookup_kind_exists(db, payload.kind):
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Dropdown list not found")
  value = payload.value.strip()
  if payload.kind == "status" and value not in ALLOWED_TRANSITIONS:
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Ticket statuses are controlled by the workflow")
  duplicate = db.scalar(select(LookupValue).where(LookupValue.kind == payload.kind, func.lower(LookupValue.value) == value.lower()))
  if duplicate and duplicate.active:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lookup value already exists")
  position = db.scalar(select(func.count(LookupValue.id)).where(LookupValue.kind == payload.kind)) or 0
  item = duplicate or LookupValue(kind=payload.kind, value=value, sort_order=position)
  if duplicate:
    item.active = True
    item.sort_order = position
  else:
    db.add(item)
  try:
    db.flush()
    record_audit(db, request, actor, "lookup.restored" if duplicate else "lookup.created", "lookup", item.id, after={"kind": item.kind, "value": item.value})
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lookup value already exists") from exc
  return {"id": item.id, "kind": item.kind, "value": item.value}


@app.patch("/api/lookups/{lookup_id}", dependencies=[Depends(require_csrf)])
def rename_lookup(lookup_id: str, payload: LookupUpdate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  item = db.get(LookupValue, lookup_id)
  if not item or not item.active:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dropdown option not found")
  if item.kind == "status":
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Ticket statuses are controlled by the workflow and cannot be renamed")
  value = payload.value.strip()
  duplicate = db.scalar(select(LookupValue.id).where(
    LookupValue.kind == item.kind, LookupValue.id != item.id, func.lower(LookupValue.value) == value.lower(),
  ))
  if duplicate:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lookup value already exists")
  before = {"kind": item.kind, "value": item.value}
  for model, column in LOOKUP_USAGE_COLUMNS.get(item.kind, ()):
    db.execute(update(model).where(column == item.value).values({column.key: value}))
  item.value = value
  try:
    record_audit(db, request, actor, "lookup.renamed", "lookup", item.id, before=before, after={"kind": item.kind, "value": value})
    db.commit()
  except IntegrityError as exc:
    db.rollback()
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lookup value already exists") from exc
  return {"id": item.id, "kind": item.kind, "value": item.value}


@app.delete("/api/lookups/{lookup_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def delete_lookup(lookup_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  item = db.get(LookupValue, lookup_id)
  if not item or not item.active:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dropdown option not found")
  if item.kind == "status":
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Ticket statuses are controlled by the workflow and cannot be deleted")
  active_count = db.scalar(select(func.count(LookupValue.id)).where(LookupValue.kind == item.kind, LookupValue.active.is_(True))) or 0
  if active_count <= 1:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Each dropdown must keep at least one option")
  usage = lookup_usage_count(db, item.kind, item.value)
  if usage:
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"This option is used by {usage} record(s). Rename it instead, or update those records before deleting it")
  item.active = False
  record_audit(db, request, actor, "lookup.deleted", "lookup", item.id, before={"kind": item.kind, "value": item.value})
  db.commit()
  return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/settings/{key}")
def get_setting(key: str, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(user, "super_admin", "admin")
  item = db.get(AppSetting, key)
  return {"key": key, "value": item.value if item else {}}


@app.put("/api/settings/{key}", dependencies=[Depends(require_csrf)])
def update_setting(key: str, payload: SettingUpdate, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin", "admin")
  if key not in {"notificationSettings", "timeSettings", "assetCounterConfig", "slaSettings"}:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown setting")
  item = db.get(AppSetting, key)
  before = item.value if item else None
  if item:
    item.value = payload.value
    item.updated_by_id = actor.id
  else:
    item = AppSetting(key=key, value=payload.value, updated_by_id=actor.id)
    db.add(item)
  record_audit(db, request, actor, "setting.updated", "setting", key, before=before, after=payload.value)
  db.commit()
  return {"key": key, "value": item.value}


@app.get("/api/notifications")
def list_notifications(user: User = Depends(get_active_user), db: Session = Depends(get_db), limit: int = 50):
  rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(min(max(limit, 1), 100)))
  return [notification_dict(row) for row in rows]


@app.post("/api/notifications/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def mark_notification_read(notification_id: str, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  item = db.get(Notification, notification_id)
  if not item or item.user_id != user.id:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
  item.read_at = item.read_at or utcnow()
  db.commit()


@app.post("/api/notifications/ticket/{ticket_id}/read", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def mark_ticket_notifications_read(ticket_id: str, user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  ticket = db.get(Ticket, ticket_id)
  if not ticket or not can_view_ticket(user, ticket, team_member_ids(db, user)):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
  db.execute(update(Notification).where(
    Notification.user_id == user.id,
    Notification.entity_type == "ticket",
    Notification.entity_id == ticket.id,
    Notification.read_at.is_(None),
  ).values(read_at=utcnow()))
  db.commit()


@app.get("/api/audit")
def list_audit(user: User = Depends(get_active_user), db: Session = Depends(get_db), limit: int = 100, offset: int = 0):
  require_roles(user, "super_admin", "admin")
  query = select(AuditEvent).where(AuditEvent.archived_at.is_(None)).order_by(AuditEvent.created_at.desc()).limit(min(max(limit, 1), 200)).offset(max(offset, 0))
  if user.role == "admin":
    super_ids = select(User.id).where(User.role == "super_admin")
    query = query.where(or_(AuditEvent.actor_id.is_(None), AuditEvent.actor_id.not_in(super_ids)))
  return [{"id": event.id, "actorId": event.actor_id, "action": event.action, "entityType": event.entity_type, "entityId": event.entity_id, "createdAt": event.created_at.isoformat(), "requestId": event.request_id} for event in db.scalars(query)]


@app.post("/api/audit/{event_id}/archive", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def archive_audit_event(event_id: str, request: Request, actor: User = Depends(get_active_user), db: Session = Depends(get_db)):
  require_roles(actor, "super_admin")
  event = db.get(AuditEvent, event_id)
  if not event or event.archived_at:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity log not found")
  event.archived_at = utcnow()
  record_audit(db, request, actor, "audit.archived", "audit_event", event.id, before={"action": event.action, "entity_type": event.entity_type, "entity_id": event.entity_id})
  db.commit()
  return Response(status_code=status.HTTP_204_NO_CONTENT)


app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")


@app.get("/", include_in_schema=False)
def index():
  return FileResponse(ROOT / "index.html")


@app.get("/{file_name:path}", include_in_schema=False)
def static_file(file_name: str):
  allowed = {"app.js", "styles.css", "favicon.ico"}
  if file_name not in allowed:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
  path = ROOT / file_name
  if not path.is_file():
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
  return FileResponse(path)
