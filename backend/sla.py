from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import EmailOutbox, Notification, Ticket, TicketHistory, User, utcnow


ACTIVE_STATUSES = {"Open", "In Progress", "Waiting for User", "Reopened"}


def ensure_notification(db: Session, user_id: str, kind: str, title: str, body: str, ticket_id: str) -> bool:
  exists = db.scalar(select(Notification.id).where(
    Notification.user_id == user_id,
    Notification.kind == kind,
    Notification.entity_type == "ticket",
    Notification.entity_id == ticket_id,
  ))
  if exists:
    return False
  db.add(Notification(user_id=user_id, kind=kind, title=title, body=body, entity_type="ticket", entity_id=ticket_id))
  return True


def queue_email(db: Session, recipient: str, subject: str, body: str, kind: str, entity_id: str) -> None:
  exists = db.scalar(select(EmailOutbox.id).where(EmailOutbox.kind == kind, EmailOutbox.entity_id == entity_id, EmailOutbox.recipient == recipient))
  if not exists:
    db.add(EmailOutbox(recipient=recipient, subject=subject, text_body=body, kind=kind, entity_id=entity_id))


def process_sla(db: Session) -> dict[str, int]:
  now = utcnow()
  counts = {"late_notifications": 0, "closed_tickets": 0}
  active = db.scalars(select(Ticket).where(Ticket.status.in_(ACTIVE_STATUSES), Ticket.timer_paused_at.is_(None), Ticket.due_at <= now))
  admins = list(db.scalars(select(User).where(User.role.in_(["super_admin", "admin"]), User.active.is_(True), User.archived.is_(False))))
  for ticket in active:
    recipients = {ticket.assigned_to_id} if ticket.assigned_to_id else {user.id for user in admins}
    for user_id in recipients - {None}:
      if ensure_notification(db, user_id, "ticket_late", f"Ticket {ticket.id} is late", ticket.title, ticket.id):
        counts["late_notifications"] += 1
        user = db.get(User, user_id)
        if user and user.email:
          queue_email(db, user.email, f"Late ticket: {ticket.id}", f"{ticket.title}\n\nThis ticket has passed its treatment deadline.", "ticket_late", ticket.id)
  resolved = db.scalars(select(Ticket).where(Ticket.status == "Resolved", Ticket.resolved_at.is_not(None), Ticket.resolved_at <= now - timedelta(hours=24)))
  for ticket in resolved:
    ticket.status = "Closed"
    ticket.closed_at = now
    db.add(TicketHistory(ticket_id=ticket.id, actor_id=None, action="Auto-closed after 24-hour requester confirmation window", details={"source": "sla_job"}))
    ensure_notification(db, ticket.requester_id, "ticket_auto_closed", f"Ticket {ticket.id} was closed", ticket.title, ticket.id)
    counts["closed_tickets"] += 1
  db.commit()
  return counts
