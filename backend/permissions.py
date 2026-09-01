from fastapi import HTTPException, status

from .models import Ticket, User


MANAGER_ROLES = {"super_admin", "admin"}
SUPPORT_ROLES = {"super_admin", "admin", "team_lead"}


def require_roles(user: User, *allowed: str) -> None:
  if user.role not in allowed:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")


def can_view_user(actor: User, target: User) -> bool:
  if actor.role in MANAGER_ROLES:
    return True
  if actor.role == "team_lead":
    return target.id == actor.id or target.lead_id == actor.id
  return target.id == actor.id


def can_manage_user(actor: User, target: User) -> bool:
  if actor.role == "super_admin":
    return True
  return actor.role == "admin" and target.role != "super_admin" and target.id != actor.id


def can_view_ticket(actor: User, ticket: Ticket, team_member_ids: set[str] | None = None) -> bool:
  if actor.role in MANAGER_ROLES:
    return True
  if actor.role == "team_lead":
    return ticket.requester_id == actor.id or ticket.assigned_to_id == actor.id or ticket.requester_id in (team_member_ids or set())
  return ticket.requester_id == actor.id


def can_work_ticket(actor: User, ticket: Ticket, team_member_ids: set[str] | None = None) -> bool:
  if actor.role in MANAGER_ROLES:
    return True
  if actor.role == "team_lead":
    return can_view_ticket(actor, ticket, team_member_ids)
  return False
