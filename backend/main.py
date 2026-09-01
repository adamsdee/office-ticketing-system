from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .audit import record_audit
from .auth import authenticate, client_ip, get_active_user, get_current_session, get_current_user, require_csrf
from .config import ROOT, Settings, get_settings
from .database import Base, engine, get_db
from .models import Asset, AuditEvent, KnowledgeArticle, SessionToken, Ticket, TicketComment, TicketHistory, User, new_id, utcnow
from .permissions import MANAGER_ROLES, can_view_ticket, require_roles
from .schemas import CommentCreate, HealthResponse, LoginRequest, LoginResponse, PasswordChange, TicketCreate, TicketUpdate, UserSummary
from .security import expires_in, hash_password, new_secret, token_hash, verify_password


ALLOWED_TRANSITIONS = {
  "Open": {"In Progress", "Waiting for User", "Resolved", "Closed"},
  "In Progress": {"Waiting for User", "Resolved", "Closed"},
  "Waiting for User": {"In Progress", "Resolved", "Closed"},
  "Resolved": {"Reopened", "Closed"},
  "Reopened": {"In Progress", "Waiting for User", "Resolved", "Closed"},
  "Closed": set(),
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
  Base.metadata.create_all(engine)
  yield


settings = get_settings()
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
  request.state.request_id = request.headers.get("X-Request-ID", uuid4().hex)
  content_length = request.headers.get("content-length")
  if content_length and int(content_length) > settings.max_request_bytes:
    return Response("Request too large", status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
  response = await call_next(request)
  response.headers["X-Request-ID"] = request.state.request_id
  response.headers["Cache-Control"] = "no-store"
  response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
  response.headers["Referrer-Policy"] = "no-referrer"
  response.headers["X-Content-Type-Options"] = "nosniff"
  response.headers["X-Frame-Options"] = "DENY"
  response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
  return response


@app.get("/api/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)):
  db.scalar(select(func.count(User.id)))
  return {"ok": True, "database": "ready", "timestamp": datetime.now(UTC)}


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


def team_member_ids(db: Session, user: User) -> set[str]:
  if user.role != "team_lead":
    return set()
  return set(db.scalars(select(User.id).where(User.lead_id == user.id, User.active.is_(True), User.archived.is_(False))))


def ticket_dict(ticket: Ticket) -> dict:
  return {
    "id": ticket.id, "title": ticket.title, "description": ticket.description,
    "requesterId": ticket.requester_id, "assignedToId": ticket.assigned_to_id,
    "category": ticket.category, "priority": ticket.priority, "impact": ticket.impact,
    "urgency": ticket.urgency, "channel": ticket.channel, "team": ticket.team,
    "status": ticket.status, "createdAt": ticket.created_at.isoformat(),
    "dueAt": ticket.due_at.isoformat(), "treatedAt": ticket.treated_at.isoformat() if ticket.treated_at else None,
    "resolvedAt": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
    "closedAt": ticket.closed_at.isoformat() if ticket.closed_at else None, "version": ticket.version,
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
  ticket = Ticket(
    id=new_id("TK"), requester_id=user.id, status="Open", due_at=now + timedelta(hours=24),
    **payload.model_dump(),
  )
  db.add(ticket)
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=user.id, action="Created ticket", details={}))
  record_audit(db, request, user, "ticket.created", "ticket", ticket.id, after=payload.model_dump())
  db.commit()
  db.refresh(ticket)
  return ticket_dict(ticket)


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
  if payload.status and payload.status != ticket.status:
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
  if "assigned_to_id" in payload.model_fields_set:
    if payload.assigned_to_id and not db.get(User, payload.assigned_to_id):
      raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Assignee not found")
    ticket.assigned_to_id = payload.assigned_to_id
  if payload.closure_reason is not None:
    ticket.closure_reason = payload.closure_reason.strip()
  try:
    record_audit(db, request, user, "ticket.updated", "ticket", ticket.id, before=before, after=ticket_dict(ticket))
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
  db.add(comment)
  db.add(TicketHistory(ticket_id=ticket.id, actor_id=user.id, action="Added internal note" if payload.internal else "Added comment", details={"comment_id": comment.id}))
  record_audit(db, request, user, "ticket.comment_created", "ticket", ticket.id, after={"comment_id": comment.id, "internal": payload.internal})
  db.commit()
  return {"id": comment.id, "ticketId": ticket.id, "authorId": user.id, "body": comment.body, "internal": comment.internal, "createdAt": comment.created_at.isoformat()}


@app.get("/api/users", response_model=list[UserSummary])
def list_users(user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  if user.role in MANAGER_ROLES:
    query = select(User).order_by(User.first_name, User.last_name)
  elif user.role == "team_lead":
    query = select(User).where(or_(User.id == user.id, User.lead_id == user.id)).order_by(User.first_name, User.last_name)
  else:
    query = select(User).where(User.id == user.id)
  return list(db.scalars(query))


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


@app.get("/api/knowledge")
def list_knowledge(_user: User = Depends(get_active_user), db: Session = Depends(get_db)):
  articles = db.scalars(select(KnowledgeArticle).where(KnowledgeArticle.published.is_(True)).order_by(KnowledgeArticle.title))
  return [{"id": item.id, "title": item.title, "category": item.category, "visibility": item.visibility, "content": item.content, "version": item.version} for item in articles]


@app.get("/api/audit")
def list_audit(user: User = Depends(get_active_user), db: Session = Depends(get_db), limit: int = 100, offset: int = 0):
  require_roles(user, "super_admin", "admin")
  query = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(min(max(limit, 1), 200)).offset(max(offset, 0))
  if user.role == "admin":
    super_ids = select(User.id).where(User.role == "super_admin")
    query = query.where(or_(AuditEvent.actor_id.is_(None), AuditEvent.actor_id.not_in(super_ids)))
  return [{"id": event.id, "actorId": event.actor_id, "action": event.action, "entityType": event.entity_type, "entityId": event.entity_id, "createdAt": event.created_at.isoformat(), "requestId": event.request_id} for event in db.scalars(query)]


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
