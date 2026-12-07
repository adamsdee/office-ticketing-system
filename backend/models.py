from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
  return datetime.now(UTC)


def new_id(prefix: str) -> str:
  return f"{prefix}-{uuid4().hex}"


class TimestampMixin:
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class VersionMixin:
  version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
  __mapper_args__ = {"version_id_col": version}


class User(Base, TimestampMixin, VersionMixin):
  __tablename__ = "users"
  __table_args__ = (Index("ix_users_lead_updated", "lead_id", "updated_at"),)

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("USR"))
  username: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
  password_hash: Mapped[str] = mapped_column(Text, nullable=False)
  first_name: Mapped[str] = mapped_column(String(100), nullable=False)
  last_name: Mapped[str] = mapped_column(String(100), nullable=False)
  email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
  role: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
  department: Mapped[str] = mapped_column(String(120), default="", nullable=False)
  team: Mapped[str] = mapped_column(String(120), default="", nullable=False)
  lead_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
  active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
  archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
  password_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
  must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

  lead: Mapped["User | None"] = relationship(remote_side=[id], foreign_keys=[lead_id])


class SessionToken(Base):
  __tablename__ = "sessions"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("SES"))
  user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
  token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
  csrf_hash: Mapped[str] = mapped_column(String(64), nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
  expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
  last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
  revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
  ip_address: Mapped[str | None] = mapped_column(String(64))
  user_agent: Mapped[str | None] = mapped_column(String(512))

  user: Mapped[User] = relationship()


class LoginAttempt(Base):
  __tablename__ = "login_attempts"
  __table_args__ = (Index("ix_login_attempt_identity_created", "identity", "created_at"),)

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  identity: Mapped[str] = mapped_column(String(160), nullable=False)
  ip_address: Mapped[str] = mapped_column(String(64), nullable=False)
  succeeded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RateLimitEvent(Base):
  __tablename__ = "rate_limit_events"
  __table_args__ = (
    Index("ix_rate_limit_action_identity_created", "action", "identity", "created_at"),
    Index("ix_rate_limit_action_ip_created", "action", "ip_address", "created_at"),
  )

  id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
  action: Mapped[str] = mapped_column(String(80), nullable=False)
  identity: Mapped[str] = mapped_column(String(320), nullable=False)
  ip_address: Mapped[str] = mapped_column(String(64), nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PasswordResetToken(Base):
  __tablename__ = "password_reset_tokens"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("RST"))
  user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
  token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
  expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
  used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Ticket(Base, TimestampMixin, VersionMixin):
  __tablename__ = "tickets"
  __table_args__ = (
    Index("ix_tickets_requester_updated", "requester_id", "updated_at"),
    Index("ix_tickets_assignee_updated", "assigned_to_id", "updated_at"),
  )

  id: Mapped[str] = mapped_column(String(64), primary_key=True)
  display_number: Mapped[int | None] = mapped_column(Integer, unique=True, index=True)
  title: Mapped[str] = mapped_column(String(240), nullable=False)
  description: Mapped[str] = mapped_column(Text, nullable=False)
  requester_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
  assigned_to_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
  category: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
  priority: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
  impact: Mapped[str] = mapped_column(String(40), nullable=False)
  urgency: Mapped[str] = mapped_column(String(40), nullable=False)
  channel: Mapped[str] = mapped_column(String(80), nullable=False)
  team: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
  status: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
  due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
  treated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
  resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
  closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
  timer_paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
  paused_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
  closure_reason: Mapped[str | None] = mapped_column(String(240))


class TicketComment(Base):
  __tablename__ = "ticket_comments"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("COM"))
  ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True, nullable=False)
  author_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
  body: Mapped[str] = mapped_column(Text, nullable=False)
  internal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
  edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TicketHistory(Base):
  __tablename__ = "ticket_history"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("HIS"))
  ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True, nullable=False)
  actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
  action: Mapped[str] = mapped_column(String(120), nullable=False)
  details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class TicketAttachment(Base):
  __tablename__ = "ticket_attachments"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ATT"))
  ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True, nullable=False)
  uploaded_by_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
  original_name: Mapped[str] = mapped_column(String(240), nullable=False)
  stored_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
  content_type: Mapped[str] = mapped_column(String(120), nullable=False)
  size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
  sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
  scan_status: Mapped[str] = mapped_column(String(40), nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class Asset(Base, TimestampMixin, VersionMixin):
  __tablename__ = "assets"
  __table_args__ = (Index("ix_assets_updated", "updated_at"),)

  id: Mapped[str] = mapped_column(String(64), primary_key=True)
  asset_tag: Mapped[str | None] = mapped_column(String(120), unique=True)
  device: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
  brand_model: Mapped[str] = mapped_column(String(200), nullable=False)
  serial_number: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
  operating_system: Mapped[str] = mapped_column(String(160), default="", nullable=False)
  status: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
  condition: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
  remark: Mapped[str] = mapped_column(Text, default="", nullable=False)
  assigned_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
  assigned_to_text: Mapped[str] = mapped_column(String(200), default="", nullable=False)
  assigned_date: Mapped[date | None] = mapped_column(Date)
  returned_date: Mapped[date | None] = mapped_column(Date)
  archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AssetHistory(Base):
  __tablename__ = "asset_history"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("AHI"))
  asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"), index=True, nullable=False)
  actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
  assigned_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
  action: Mapped[str] = mapped_column(String(160), nullable=False)
  details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class KnowledgeArticle(Base, TimestampMixin, VersionMixin):
  __tablename__ = "knowledge_articles"
  __table_args__ = (Index("ix_articles_published_updated", "published", "updated_at"),)

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("ART"))
  title: Mapped[str] = mapped_column(String(240), unique=True, nullable=False)
  category: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
  visibility: Mapped[str] = mapped_column(String(80), default="All employees", nullable=False)
  content: Mapped[str] = mapped_column(Text, nullable=False)
  published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
  author_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class LookupValue(Base, TimestampMixin):
  __tablename__ = "lookup_values"
  __table_args__ = (UniqueConstraint("kind", "value", name="uq_lookup_kind_value"), Index("ix_lookups_updated", "updated_at"))

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("LKP"))
  kind: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
  value: Mapped[str] = mapped_column(String(160), nullable=False)
  active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
  sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class AppSetting(Base):
  __tablename__ = "app_settings"

  key: Mapped[str] = mapped_column(String(120), primary_key=True)
  value: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, index=True, nullable=False)
  updated_by_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class AuditEvent(Base):
  __tablename__ = "audit_events"
  __table_args__ = (Index("ix_audit_entity", "entity_type", "entity_id", "created_at"),)

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("AUD"))
  actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
  action: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
  entity_type: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
  entity_id: Mapped[str | None] = mapped_column(String(80), index=True)
  before: Mapped[dict[str, Any] | None] = mapped_column(JSON)
  after: Mapped[dict[str, Any] | None] = mapped_column(JSON)
  request_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
  ip_address: Mapped[str | None] = mapped_column(String(64))
  user_agent: Mapped[str | None] = mapped_column(String(512))
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
  archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class Notification(Base):
  __tablename__ = "notifications"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("NOT"))
  user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
  kind: Mapped[str] = mapped_column(String(80), nullable=False)
  title: Mapped[str] = mapped_column(String(240), nullable=False)
  body: Mapped[str] = mapped_column(Text, nullable=False)
  entity_type: Mapped[str | None] = mapped_column(String(80))
  entity_id: Mapped[str | None] = mapped_column(String(80))
  read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)


class EmailOutbox(Base):
  __tablename__ = "email_outbox"

  id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("EML"))
  recipient: Mapped[str] = mapped_column(String(320), index=True, nullable=False)
  subject: Mapped[str] = mapped_column(String(240), nullable=False)
  text_body: Mapped[str] = mapped_column(Text, nullable=False)
  kind: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
  entity_id: Mapped[str | None] = mapped_column(String(80))
  attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
  available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
  sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
  claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
  claimed_by: Mapped[str | None] = mapped_column(String(120), index=True)
  last_error: Mapped[str | None] = mapped_column(Text)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class JobLease(Base):
  __tablename__ = "job_leases"

  name: Mapped[str] = mapped_column(String(120), primary_key=True)
  owner: Mapped[str] = mapped_column(String(120), nullable=False)
  expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
