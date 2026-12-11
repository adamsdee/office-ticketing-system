import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from backend.database import Base, get_db
from backend.main import app, settings
from backend.models import Asset, AssetHistory, AuditEvent, EmailOutbox, LoginAttempt, Notification, PasswordResetToken, RateLimitEvent, Ticket, TicketAttachment, User, utcnow
from backend.security import password_hasher
from backend.sla import process_sla


class ProductionApiTests(unittest.TestCase):
  def setUp(self):
    self.temp_dir = tempfile.TemporaryDirectory()
    database_path = Path(self.temp_dir.name) / "api.db"
    self.original_attachment_storage_dir = settings.attachment_storage_dir
    settings.attachment_storage_dir = Path(self.temp_dir.name) / "attachments"
    settings.attachments_enabled = True
    settings.clamav_host = None
    self.engine = create_engine(f"sqlite:///{database_path.as_posix()}", connect_args={"check_same_thread": False})
    self.session_factory = sessionmaker(bind=self.engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(self.engine)

    def override_db():
      with self.session_factory() as session:
        yield session

    app.dependency_overrides[get_db] = override_db
    self.client = TestClient(app)
    with self.session_factory.begin() as db:
      db.add_all([
        User(
          id="U-SUPER", username="superadmin", password_hash=password_hasher.hash("SecureSuper123!"),
          first_name="Super", last_name="Admin", email="super@example.test", role="super_admin",
          department="Executive Support", team="IT Support",
        ),
        User(
          id="U-ADMIN", username="admin", password_hash=password_hasher.hash("SecureAdmin123!"),
          first_name="Admin", last_name="User", email="admin@example.test", role="admin",
          department="IT", team="IT Support",
        ),
        User(
          id="U-ONE", username="userone", password_hash=password_hasher.hash("SecureUser123!"),
          first_name="User", last_name="One", email="one@example.test", role="user",
          department="Finance", team="Finance",
        ),
        User(
          id="U-TWO", username="usertwo", password_hash=password_hasher.hash("SecureUser456!"),
          first_name="User", last_name="Two", email="two@example.test", role="user",
          department="Operations", team="Operations",
        ),
      ])
      now = utcnow()
      db.add_all([
        Ticket(
          id="TK-ONE", title="Own ticket", description="Visible", requester_id="U-ONE",
          category="General", priority="Medium", impact="Medium", urgency="Medium",
          channel="Portal", team="Finance", status="Open", due_at=now + timedelta(hours=24),
        ),
        Ticket(
          id="TK-TWO", title="Other ticket", description="Hidden", requester_id="U-TWO",
          category="General", priority="Medium", impact="Medium", urgency="Medium",
          channel="Portal", team="Operations", status="Open", due_at=now + timedelta(hours=24),
        ),
      ])

  def tearDown(self):
    settings.metrics_token = None
    settings.trusted_proxy_ips = []
    settings.attachment_storage_dir = self.original_attachment_storage_dir
    settings.attachments_enabled = True
    settings.clamav_host = None
    self.client.close()
    app.dependency_overrides.clear()
    self.engine.dispose()
    self.temp_dir.cleanup()

  def login(self, username="userone", password="SecureUser123!"):
    response = self.client.post("/api/auth/login", json={"username": username, "password": password})
    self.assertEqual(response.status_code, 200, response.text)
    return response.json()["csrf_token"]

  def test_protected_endpoint_requires_authentication(self):
    self.assertEqual(self.client.get("/api/tickets").status_code, 401)

  def test_only_super_admin_can_delete_ticket(self):
    csrf = self.login("admin", "SecureAdmin123!")
    denied = self.client.delete("/api/tickets/TK-ONE", headers={"X-CSRF-Token": csrf})
    self.assertEqual(denied.status_code, 403, denied.text)
    csrf = self.login("superadmin", "SecureSuper123!")
    deleted = self.client.delete("/api/tickets/TK-ONE", headers={"X-CSRF-Token": csrf})
    self.assertEqual(deleted.status_code, 204, deleted.text)
    with self.session_factory() as db:
      self.assertIsNone(db.get(Ticket, "TK-ONE"))
      self.assertIsNotNone(db.scalar(select(AuditEvent).where(AuditEvent.action == "ticket.deleted", AuditEvent.entity_id == "TK-ONE")))

  def test_super_admin_archives_audit_log_without_deleting_it(self):
    with self.session_factory.begin() as db:
      event = AuditEvent(action="ticket.updated", entity_type="ticket", entity_id="TK-ONE", request_id="archive-test")
      db.add(event)
      db.flush()
      event_id = event.id
    csrf = self.login("superadmin", "SecureSuper123!")
    archived = self.client.post(f"/api/audit/{event_id}/archive", headers={"X-CSRF-Token": csrf})
    self.assertEqual(archived.status_code, 204, archived.text)
    with self.session_factory() as db:
      retained = db.get(AuditEvent, event_id)
      self.assertIsNotNone(retained)
      self.assertIsNotNone(retained.archived_at)

  def test_request_id_is_bounded_and_malformed_content_length_is_rejected(self):
    response = self.client.get("/api/health/live", headers={"X-Request-ID": "x" * 500})
    self.assertEqual(response.status_code, 200)
    self.assertEqual(len(response.headers["X-Request-ID"]), 32)
    malformed = self.client.post("/api/auth/login", content=b"{}", headers={"Content-Length": "invalid"})
    self.assertEqual(malformed.status_code, 400)

  def test_health_probes_and_protected_metrics(self):
    self.assertEqual(self.client.get("/api/health/live").status_code, 200)
    self.assertEqual(self.client.get("/api/health/ready").status_code, 200)
    self.assertEqual(self.client.get("/api/metrics").status_code, 404)
    settings.metrics_token = "test-metrics-token"
    response = self.client.get("/api/metrics", headers={"Authorization": "Bearer test-metrics-token"})
    self.assertEqual(response.status_code, 200, response.text)
    self.assertIn("buybetter_tickets_open 2", response.text)

  def test_login_cookie_is_http_only(self):
    response = self.client.post("/api/auth/login", json={"username": "userone", "password": "SecureUser123!"})
    self.assertEqual(response.status_code, 200)
    self.assertIn("HttpOnly", response.headers["set-cookie"])
    self.assertIn("SameSite=strict", response.headers["set-cookie"])

  def test_forwarded_ip_is_used_only_for_a_trusted_proxy(self):
    self.client.post(
      "/api/auth/login", json={"username": "missing", "password": "incorrect"},
      headers={"X-Forwarded-For": "203.0.113.10"},
    )
    with self.session_factory() as db:
      self.assertNotEqual(db.scalar(select(LoginAttempt.ip_address).order_by(LoginAttempt.id.desc())), "203.0.113.10")
    settings.trusted_proxy_ips = ["testclient"]
    self.client.post(
      "/api/auth/login", json={"username": "still-missing", "password": "incorrect"},
      headers={"X-Forwarded-For": "203.0.113.11, 10.0.0.2"},
    )
    with self.session_factory() as db:
      self.assertEqual(db.scalar(select(LoginAttempt.ip_address).order_by(LoginAttempt.id.desc())), "203.0.113.11")

  def test_password_reset_requests_are_rate_limited(self):
    for _ in range(5):
      self.assertEqual(self.client.post("/api/auth/request-password-reset", json={"identity": "unknown"}).status_code, 202)
    response = self.client.post("/api/auth/request-password-reset", json={"identity": "unknown"})
    self.assertEqual(response.status_code, 429)
    with self.session_factory() as db:
      self.assertEqual(db.scalar(select(func.count(RateLimitEvent.id))), 5)

  def test_user_only_sees_own_ticket(self):
    self.login()
    response = self.client.get("/api/tickets")
    self.assertEqual(response.status_code, 200)
    self.assertEqual([ticket["id"] for ticket in response.json()], ["TK-ONE"])

  def test_requester_can_reopen_closed_ticket_within_24_hours(self):
    with self.session_factory.begin() as db:
      ticket = db.get(Ticket, "TK-ONE")
      ticket.status = "Closed"
      ticket.closed_at = utcnow() - timedelta(hours=2)
    csrf = self.login()
    current = self.client.get("/api/tickets").json()[0]
    self.assertIsNotNone(current["reopenUntil"])
    response = self.client.post(
      "/api/tickets/TK-ONE/reopen",
      json={"version": current["version"], "reason": "The issue returned."},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 200, response.text)
    self.assertEqual(response.json()["status"], "Reopened")
    self.assertIsNone(response.json()["closedAt"])

  def test_closed_ticket_becomes_permanent_after_24_hours(self):
    with self.session_factory.begin() as db:
      ticket = db.get(Ticket, "TK-ONE")
      ticket.status = "Closed"
      ticket.closed_at = utcnow() - timedelta(hours=25)
    csrf = self.login()
    current = self.client.get("/api/tickets").json()[0]
    response = self.client.post(
      "/api/tickets/TK-ONE/reopen",
      json={"version": current["version"], "reason": "Too late"},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 422, response.text)
    self.assertEqual(response.json()["detail"], "The reopen window has expired")

  def test_incremental_sync_returns_only_changed_scoped_records(self):
    csrf = self.login()
    bootstrap = self.client.get("/api/bootstrap")
    self.assertEqual(bootstrap.status_code, 200)
    cursor = bootstrap.json()["serverTime"]
    comment = self.client.post(
      "/api/tickets/TK-ONE/comments", json={"body": "Incremental update", "internal": False},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(comment.status_code, 201, comment.text)
    response = self.client.get("/api/sync", params={"since": cursor})
    self.assertEqual(response.status_code, 200, response.text)
    payload = response.json()
    self.assertEqual([ticket["id"] for ticket in payload["tickets"]], ["TK-ONE"])
    self.assertEqual(payload["tickets"][0]["comments"][-1]["body"], "Incremental update")
    self.assertNotIn("TK-TWO", response.text)
    self.assertIn("serverTime", payload)

  def test_incremental_sync_requires_valid_timestamp(self):
    self.login()
    self.assertEqual(self.client.get("/api/sync", params={"since": "not-a-date"}).status_code, 422)

  def test_bootstrap_is_role_scoped_and_contains_no_password_data(self):
    self.login()
    response = self.client.get("/api/bootstrap")
    self.assertEqual(response.status_code, 200, response.text)
    payload = response.json()
    self.assertEqual([ticket["id"] for ticket in payload["tickets"]], ["TK-ONE"])
    self.assertEqual([person["id"] for person in payload["people"]], ["U-ONE"])
    self.assertNotIn("password", response.text.lower().replace("mustchangepassword", ""))

  def test_mutation_requires_csrf(self):
    csrf = self.login()
    payload = {
      "title": "A new request", "description": "Please investigate this issue", "category": "General",
      "priority": "Medium", "impact": "Medium", "urgency": "Medium", "channel": "Portal", "team": "Finance",
    }
    self.assertEqual(self.client.post("/api/tickets", json=payload).status_code, 403)
    response = self.client.post("/api/tickets", json=payload, headers={"X-CSRF-Token": csrf})
    self.assertEqual(response.status_code, 201, response.text)

  def test_ticket_creation_rejects_unconfigured_classification(self):
    csrf = self.login()
    payload = {
      "title": "Invalid category request", "description": "This category must not be accepted",
      "category": "Invented Category", "priority": "Medium", "impact": "Medium", "urgency": "Medium",
      "channel": "Portal", "team": "Finance",
    }
    response = self.client.post("/api/tickets", json=payload, headers={"X-CSRF-Token": csrf})
    self.assertEqual(response.status_code, 422)

  def test_whitespace_only_ticket_content_and_comments_are_rejected(self):
    csrf = self.login()
    ticket = {
      "title": "   ", "description": "Valid description", "category": "General",
      "priority": "Medium", "impact": "Medium", "urgency": "Medium",
      "channel": "Portal", "team": "Finance",
    }
    response = self.client.post("/api/tickets", json=ticket, headers={"X-CSRF-Token": csrf})
    self.assertEqual(response.status_code, 422)
    comment = self.client.post(
      "/api/tickets/TK-ONE/comments", json={"body": "   ", "internal": False},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(comment.status_code, 422)

  def test_ticket_cannot_be_assigned_to_regular_user(self):
    csrf = self.login("admin", "SecureAdmin123!")
    response = self.client.patch(
      "/api/tickets/TK-ONE", json={"version": 1, "assigned_to_id": "U-TWO"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 422)

  def test_last_active_super_admin_cannot_remove_own_access(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    response = self.client.patch(
      "/api/users/U-SUPER", json={"version": 1, "active": False}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 422)
    with self.session_factory() as db:
      self.assertTrue(db.get(User, "U-SUPER").active)

  def test_admin_can_issue_a_temporary_password_and_force_change(self):
    csrf = self.login("admin", "SecureAdmin123!")
    response = self.client.post(
      "/api/users/U-TWO/reset-password",
      json={"temporary_password": "Replacement789!"},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 204, response.text)
    activity = self.client.get("/api/bootstrap").json()["activityLogs"]
    reset = next(item for item in activity if item["action"] == "user.password_reset")
    self.assertEqual(reset["actorId"], "U-ADMIN")
    self.assertEqual(reset["details"], "User User Two")
    self.client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})

    old_login = self.client.post("/api/auth/login", json={"username": "usertwo", "password": "SecureUser456!"})
    self.assertEqual(old_login.status_code, 401)
    new_login = self.client.post("/api/auth/login", json={"username": "usertwo", "password": "Replacement789!"})
    self.assertEqual(new_login.status_code, 200, new_login.text)
    self.assertTrue(new_login.json()["user"]["must_change_password"])
    with self.session_factory() as db:
      self.assertEqual(db.scalar(select(func.count(LoginAttempt.id)).where(LoginAttempt.identity == "usertwo")), 2)
      event = db.scalar(select(AuditEvent).where(AuditEvent.action == "user.password_reset"))
      self.assertEqual(event.entity_id, "U-TWO")
      self.assertNotIn("Replacement789!", repr(event.after))

  def test_team_lead_relationship_requires_active_team_lead(self):
    csrf = self.login("admin", "SecureAdmin123!")
    response = self.client.post(
      "/api/users",
      json={
        "username": "report", "first_name": "Direct", "last_name": "Report", "email": "report@example.com",
        "role": "user", "department": "Finance", "team": "Finance", "lead_id": "U-ONE",
        "temporary_password": "Temporary123!",
      },
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 422)

  def test_user_creation_rejects_invalid_email(self):
    csrf = self.login("admin", "SecureAdmin123!")
    response = self.client.post(
      "/api/users",
      json={
        "username": "invalid-email", "first_name": "Invalid", "last_name": "Email",
        "email": "not-an-email", "role": "user", "department": "Finance", "team": "Finance",
        "lead_id": None, "temporary_password": "Temporary123!",
      },
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 422)

  def test_lookup_values_are_case_insensitively_unique_and_statuses_are_controlled(self):
    csrf = self.login("admin", "SecureAdmin123!")
    first = self.client.post("/api/lookups", json={"kind": "category", "value": "General"}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(first.status_code, 201, first.text)
    duplicate = self.client.post("/api/lookups", json={"kind": "category", "value": "general"}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(duplicate.status_code, 409)
    custom_status = self.client.post("/api/lookups", json={"kind": "status", "value": "Escalated"}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(custom_status.status_code, 422)

  def test_lookup_can_be_renamed_with_usage_migrated_and_deleted_when_unused(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    baseline = self.client.post(
      "/api/lookups", json={"kind": "category", "value": "General"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(baseline.status_code, 201, baseline.text)
    created = self.client.post(
      "/api/lookups", json={"kind": "category", "value": "Procurement"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(created.status_code, 201, created.text)
    lookup_id = created.json()["id"]
    with self.session_factory.begin() as db:
      db.get(Ticket, "TK-ONE").category = "Procurement"
    renamed = self.client.patch(
      f"/api/lookups/{lookup_id}", json={"value": "Purchasing"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(renamed.status_code, 200, renamed.text)
    with self.session_factory() as db:
      self.assertEqual(db.get(Ticket, "TK-ONE").category, "Purchasing")
    in_use = self.client.delete(f"/api/lookups/{lookup_id}", headers={"X-CSRF-Token": csrf})
    self.assertEqual(in_use.status_code, 409, in_use.text)
    with self.session_factory.begin() as db:
      db.get(Ticket, "TK-ONE").category = "General"
    deleted = self.client.delete(f"/api/lookups/{lookup_id}", headers={"X-CSRF-Token": csrf})
    self.assertEqual(deleted.status_code, 204, deleted.text)
    values = self.client.get("/api/lookups").json().get("category", [])
    self.assertNotIn(lookup_id, [item["id"] for item in values])

  def test_workflow_status_options_cannot_be_renamed_or_deleted(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    created = self.client.post(
      "/api/lookups", json={"kind": "status", "value": "Open"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(created.status_code, 201, created.text)
    lookup_id = created.json()["id"]
    renamed = self.client.patch(
      f"/api/lookups/{lookup_id}", json={"value": "Started"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(renamed.status_code, 422, renamed.text)
    deleted = self.client.delete(f"/api/lookups/{lookup_id}", headers={"X-CSRF-Token": csrf})
    self.assertEqual(deleted.status_code, 422, deleted.text)

  def test_custom_lookup_list_can_manage_values_and_be_deleted(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    created = self.client.post(
      "/api/lookup-lists", json={"name": "Office Location", "initial_value": "Lagos"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(created.status_code, 201, created.text)
    kind = created.json()["kind"]
    added = self.client.post(
      "/api/lookups", json={"kind": kind, "value": "Abuja"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(added.status_code, 201, added.text)
    bootstrap = self.client.get("/api/bootstrap")
    self.assertIn({"kind": kind, "label": "Office Location"}, bootstrap.json()["lookupLists"])
    self.assertEqual(set(bootstrap.json()["lookups"][kind]), {"Lagos", "Abuja"})
    removed = self.client.delete(f"/api/lookup-lists/{kind}", headers={"X-CSRF-Token": csrf})
    self.assertEqual(removed.status_code, 204, removed.text)
    after = self.client.get("/api/bootstrap").json()
    self.assertNotIn(kind, after["lookups"])

  def test_article_can_be_edited_archived_hidden_from_users_and_deleted(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    created = self.client.post(
      "/api/knowledge",
      json={"title": "VPN Guide", "category": "Network", "visibility": "All employees", "content": "Original steps", "published": True},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(created.status_code, 201, created.text)
    article = created.json()
    archived = self.client.put(
      f"/api/knowledge/{article['id']}",
      json={**{key: article[key] for key in ("title", "category", "visibility", "content", "published", "version")}, "content": "Updated steps", "published": False},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(archived.status_code, 200, archived.text)
    self.assertFalse(archived.json()["published"])
    self.assertIn(article["id"], [item["id"] for item in self.client.get("/api/knowledge").json()])
    user_client = TestClient(app)
    self.addCleanup(user_client.close)
    user_login = user_client.post("/api/auth/login", json={"username": "userone", "password": "SecureUser123!"})
    self.assertEqual(user_login.status_code, 200, user_login.text)
    self.assertNotIn(article["id"], [item["id"] for item in user_client.get("/api/knowledge").json()])
    deleted = self.client.delete(f"/api/knowledge/{article['id']}", headers={"X-CSRF-Token": csrf})
    self.assertEqual(deleted.status_code, 204, deleted.text)

  def test_builtin_lookup_list_cannot_be_deleted(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    response = self.client.delete("/api/lookup-lists/category", headers={"X-CSRF-Token": csrf})
    self.assertEqual(response.status_code, 422, response.text)

  def test_user_cannot_update_ticket(self):
    csrf = self.login()
    response = self.client.patch(
      "/api/tickets/TK-ONE", json={"version": 1, "status": "Waiting for User"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 403)

  def test_attachment_upload_is_private_validated_and_audited(self):
    csrf = self.login()
    upload = self.client.post(
      "/api/tickets/TK-ONE/attachments",
      files={"file": ("../evidence.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(upload.status_code, 201, upload.text)
    attachment_id = upload.json()["id"]
    with self.session_factory() as db:
      attachment = db.get(TicketAttachment, attachment_id)
      self.assertEqual(attachment.original_name, "evidence.pdf")
      self.assertEqual(attachment.scan_status, "not_configured")
      self.assertTrue((settings.attachment_storage_dir / attachment.stored_name).is_file())
    download = self.client.get(f"/api/tickets/TK-ONE/attachments/{attachment_id}")
    self.assertEqual(download.status_code, 200)
    self.assertEqual(download.content, b"%PDF-1.4\n%%EOF")
    self.assertIn("attachment", download.headers["content-disposition"])
    with self.session_factory.begin() as db:
      db.get(Ticket, "TK-ONE").status = "Closed"
    closed_ticket = next(item for item in self.client.get("/api/bootstrap").json()["tickets"] if item["id"] == "TK-ONE")
    self.assertEqual(closed_ticket["status"], "Closed")
    self.assertEqual([item["id"] for item in closed_ticket["attachments"]], [attachment_id])
    preview = self.client.get(f"/api/tickets/TK-ONE/attachments/{attachment_id}?view=true")
    self.assertEqual(preview.status_code, 200)
    self.assertIn("inline", preview.headers["content-disposition"])
    self.login("admin", "SecureAdmin123!")
    self.assertEqual(self.client.get(f"/api/tickets/TK-ONE/attachments/{attachment_id}").status_code, 200)
    with self.session_factory.begin() as db:
      db.get(User, "U-ADMIN").role = "team_lead"
      db.get(User, "U-ONE").lead_id = "U-ADMIN"
    lead_ticket = next(item for item in self.client.get("/api/bootstrap").json()["tickets"] if item["id"] == "TK-ONE")
    self.assertEqual([item["id"] for item in lead_ticket["attachments"]], [attachment_id])
    self.assertEqual(self.client.get(f"/api/tickets/TK-ONE/attachments/{attachment_id}?view=true").status_code, 200)
    self.login("usertwo", "SecureUser456!")
    self.assertEqual(self.client.get(f"/api/tickets/TK-ONE/attachments/{attachment_id}").status_code, 404)

  def test_attachment_rejects_disallowed_or_mismatched_content(self):
    csrf = self.login()
    executable = self.client.post(
      "/api/tickets/TK-ONE/attachments", files={"file": ("payload.exe", b"MZ", "application/octet-stream")},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(executable.status_code, 415)
    disguised = self.client.post(
      "/api/tickets/TK-ONE/attachments", files={"file": ("payload.pdf", b"not a pdf", "application/pdf")},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(disguised.status_code, 422)
    with self.session_factory() as db:
      self.assertEqual(db.scalar(select(func.count(TicketAttachment.id))), 0)

  def test_legacy_state_api_is_not_available(self):
    self.login()
    self.assertEqual(self.client.get("/api/state").status_code, 404)

  def test_imported_user_must_change_password_before_access(self):
    with self.session_factory.begin() as db:
      db.get(User, "U-ONE").must_change_password = True
    csrf = self.login()
    self.assertEqual(self.client.get("/api/tickets").status_code, 403)
    response = self.client.post(
      "/api/auth/change-password",
      json={"current_password": "SecureUser123!", "new_password": "Replacement123!"},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 204, response.text)
    self.assertEqual(self.client.get("/api/tickets").status_code, 200)

  def test_admin_can_create_user_without_exposing_password(self):
    csrf = self.login("admin", "SecureAdmin123!")
    response = self.client.post(
      "/api/users",
      json={
        "username": "newuser", "first_name": "New", "last_name": "User", "email": "new@example.com",
        "role": "user", "department": "Finance", "team": "Finance", "temporary_password": "Temporary123!",
      },
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 201, response.text)
    response_data = response.json()
    self.assertNotIn("password_hash", response_data)
    self.assertNotIn("temporary_password", response_data)
    self.assertTrue(response_data["must_change_password"])

  def test_archived_user_can_be_permanently_deleted_without_losing_ticket_history(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    archived = self.client.patch(
      "/api/users/U-TWO",
      json={"version": 1, "active": False, "archived": True},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(archived.status_code, 200, archived.text)
    deleted = self.client.delete("/api/users/U-TWO", headers={"X-CSRF-Token": csrf})
    self.assertEqual(deleted.status_code, 204, deleted.text)
    with self.session_factory() as db:
      self.assertIsNone(db.get(User, "U-TWO"))
      self.assertIsNone(db.get(Ticket, "TK-TWO").requester_id)
      event = db.scalar(select(AuditEvent).where(AuditEvent.action == "user.deleted"))
      self.assertIsNotNone(event)
      self.assertEqual(event.entity_id, "U-TWO")

  def test_user_must_be_archived_before_permanent_deletion(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    response = self.client.delete("/api/users/U-TWO", headers={"X-CSRF-Token": csrf})
    self.assertEqual(response.status_code, 409, response.text)
    with self.session_factory() as db:
      self.assertIsNotNone(db.get(User, "U-TWO"))

  def test_user_cannot_create_asset(self):
    csrf = self.login()
    response = self.client.post(
      "/api/assets",
      json={
        "device": "Laptop", "brand_model": "Test Model", "serial_number": "SER-001",
        "operating_system": "Windows 11", "status": "assigned", "condition": "good",
        "assigned_user_id": "U-ONE", "assigned_date": "2026-09-02",
      },
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(response.status_code, 403)

  def test_admin_can_create_asset_and_duplicate_is_rejected(self):
    csrf = self.login("admin", "SecureAdmin123!")
    payload = {
      "device": "Laptop", "brand_model": "Test Model", "serial_number": "SER-001",
      "asset_tag": "BB-001", "operating_system": "Windows 11", "status": "assigned", "condition": "good",
      "assigned_user_id": "U-ONE", "assigned_date": "2026-09-02",
    }
    first = self.client.post("/api/assets", json=payload, headers={"X-CSRF-Token": csrf})
    second = self.client.post("/api/assets", json=payload, headers={"X-CSRF-Token": csrf})
    same_user_second_device = self.client.post(
      "/api/assets",
      json={**payload, "asset_tag": "BB-002", "serial_number": "SER-002"},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(first.status_code, 201, first.text)
    self.assertEqual(second.status_code, 409, second.text)
    self.assertEqual(same_user_second_device.status_code, 201, same_user_second_device.text)

  def test_unassigned_asset_requires_returned_date(self):
    csrf = self.login("admin", "SecureAdmin123!")
    payload = {
      "device": "Laptop", "brand_model": "Returned Model", "serial_number": "RETURN-001",
      "operating_system": "Windows 11", "status": "unassigned", "condition": "good",
      "assigned_user_id": "U-ONE", "assigned_date": "2026-09-01",
    }
    rejected = self.client.post("/api/assets", json=payload, headers={"X-CSRF-Token": csrf})
    self.assertEqual(rejected.status_code, 422, rejected.text)
    accepted = self.client.post(
      "/api/assets", json={**payload, "returned_date": "2026-09-02"}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(accepted.status_code, 201, accepted.text)

  def test_asset_can_be_edited_archived_or_permanently_deleted(self):
    csrf = self.login("superadmin", "SecureSuper123!")
    payload = {
      "device": "Laptop", "brand_model": "Original Model", "serial_number": "ASSET-EDIT-1",
      "asset_tag": "EDIT-1", "operating_system": "Windows 11", "status": "assigned", "condition": "good",
      "assigned_user_id": "U-ONE", "assigned_date": "2026-09-02",
    }
    created = self.client.post("/api/assets", json=payload, headers={"X-CSRF-Token": csrf})
    self.assertEqual(created.status_code, 201, created.text)
    asset_id = created.json()["id"]
    updated = self.client.put(
      f"/api/assets/{asset_id}",
      json={**payload, "brand_model": "Updated Model", "version": created.json()["version"]},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(updated.status_code, 200, updated.text)
    self.assertEqual(updated.json()["brand_model"], "Updated Model")
    archived = self.client.post(f"/api/assets/{asset_id}/archive", headers={"X-CSRF-Token": csrf})
    self.assertEqual(archived.status_code, 204, archived.text)
    with self.session_factory() as db:
      self.assertIsNotNone(db.get(Asset, asset_id).archived_at)
      self.assertGreaterEqual(db.query(AssetHistory).filter(AssetHistory.asset_id == asset_id).count(), 3)

    delete_payload = {**payload, "serial_number": "ASSET-DELETE-1", "asset_tag": "DELETE-1"}
    deletable = self.client.post("/api/assets", json=delete_payload, headers={"X-CSRF-Token": csrf})
    self.assertEqual(deletable.status_code, 201, deletable.text)
    delete_id = deletable.json()["id"]
    deleted = self.client.delete(f"/api/assets/{delete_id}", headers={"X-CSRF-Token": csrf})
    self.assertEqual(deleted.status_code, 204, deleted.text)
    with self.session_factory() as db:
      self.assertIsNone(db.get(Asset, delete_id))
      self.assertEqual(db.query(AssetHistory).filter(AssetHistory.asset_id == delete_id).count(), 0)
      self.assertIsNotNone(db.scalar(select(AuditEvent).where(AuditEvent.action == "asset.deleted", AuditEvent.entity_id == delete_id)))

  def test_password_reset_request_does_not_expose_token(self):
    response = self.client.post("/api/auth/request-password-reset", json={"identity": "one@example.test"})
    self.assertEqual(response.status_code, 202)
    self.assertNotIn("token", response.text.lower())
    with self.session_factory() as db:
      self.assertEqual(db.query(PasswordResetToken).count(), 1)
      self.assertEqual(db.query(EmailOutbox).count(), 1)

  def test_admin_can_pause_and_resume_ticket_timer(self):
    csrf = self.login("admin", "SecureAdmin123!")
    paused = self.client.post(
      "/api/tickets/TK-ONE/pause", json={"version": 1, "reason": "Awaiting vendor"},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(paused.status_code, 200, paused.text)
    self.assertTrue(paused.json()["slaPaused"])
    resumed = self.client.post(
      "/api/tickets/TK-ONE/resume", json={"version": paused.json()["version"]},
      headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(resumed.status_code, 200, resumed.text)
    self.assertFalse(resumed.json()["slaPaused"])

  def test_sla_job_is_idempotent(self):
    with self.session_factory.begin() as db:
      ticket = db.get(Ticket, "TK-ONE")
      ticket.assigned_to_id = "U-ADMIN"
      ticket.due_at = utcnow() - timedelta(hours=2)
    with self.session_factory() as db:
      first = process_sla(db)
      second = process_sla(db)
      self.assertEqual(first["late_notifications"], 1)
      self.assertEqual(second["late_notifications"], 0)
      self.assertEqual(db.query(Notification).filter(Notification.kind == "ticket_late").count(), 1)

  def test_sla_job_closes_resolved_ticket_after_window(self):
    with self.session_factory.begin() as db:
      ticket = db.get(Ticket, "TK-ONE")
      ticket.status = "Resolved"
      ticket.resolved_at = utcnow() - timedelta(hours=25)
    with self.session_factory() as db:
      result = process_sla(db)
      self.assertEqual(result["closed_tickets"], 1)
      self.assertEqual(db.get(Ticket, "TK-ONE").status, "Closed")

  def test_sla_job_closes_ticket_after_requester_account_is_deleted(self):
    with self.session_factory.begin() as db:
      ticket = db.get(Ticket, "TK-ONE")
      ticket.requester_id = None
      ticket.status = "Resolved"
      ticket.resolved_at = utcnow() - timedelta(hours=25)
    with self.session_factory() as db:
      result = process_sla(db)
      self.assertEqual(result["closed_tickets"], 1)
      self.assertEqual(db.get(Ticket, "TK-ONE").status, "Closed")

  def test_critical_ticket_lifecycle_acceptance(self):
    requester_csrf = self.login()
    created = self.client.post(
      "/api/tickets",
      json={
        "title": "Finance printer unavailable",
        "description": "The shared finance printer cannot be reached.",
        "category": "Hardware",
        "priority": "High",
        "impact": "Medium",
        "urgency": "High",
        "channel": "Portal",
        "team": "IT Support",
      },
      headers={"X-CSRF-Token": requester_csrf},
    )
    self.assertEqual(created.status_code, 201, created.text)
    ticket = created.json()
    ticket_id = ticket["id"]
    self.assertEqual(ticket["displayId"], "TK-01")
    self.assertEqual(ticket["assignedToId"], "U-ADMIN")
    self.assertEqual(ticket["status"], "Waiting")

    requester_cannot_open = self.client.post(
      f"/api/tickets/{ticket_id}/open",
      json={"version": ticket["version"]},
      headers={"X-CSRF-Token": requester_csrf},
    )
    self.assertEqual(requester_cannot_open.status_code, 403, requester_cannot_open.text)

    comment = self.client.post(
      f"/api/tickets/{ticket_id}/comments",
      json={"body": "Printer display shows an offline warning.", "internal": False},
      headers={"X-CSRF-Token": requester_csrf},
    )
    self.assertEqual(comment.status_code, 201, comment.text)
    attachment = self.client.post(
      f"/api/tickets/{ticket_id}/attachments",
      files={"file": ("printer-error.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
      headers={"X-CSRF-Token": requester_csrf},
    )
    self.assertEqual(attachment.status_code, 201, attachment.text)

    support_client = TestClient(app)
    self.addCleanup(support_client.close)
    login = support_client.post("/api/auth/login", json={"username": "admin", "password": "SecureAdmin123!"})
    self.assertEqual(login.status_code, 200, login.text)
    support_csrf = login.json()["csrf_token"]
    support_notifications = support_client.get("/api/notifications").json()
    self.assertTrue(any(item["title"].startswith("New reply:") for item in support_notifications))
    self.assertTrue(any(item["title"].startswith("New attachment:") for item in support_notifications))
    support_ticket = next(item for item in support_client.get("/api/tickets").json() if item["id"] == ticket_id)
    started = support_client.post(
      f"/api/tickets/{ticket_id}/open",
      json={"version": support_ticket["version"]},
      headers={"X-CSRF-Token": support_csrf},
    )
    self.assertEqual(started.status_code, 200, started.text)
    self.assertEqual(started.json()["status"], "Open")
    internal = support_client.post(
      f"/api/tickets/{ticket_id}/comments",
      json={"body": "Restarted the print service.", "internal": True},
      headers={"X-CSRF-Token": support_csrf},
    )
    self.assertEqual(internal.status_code, 201, internal.text)
    public_reply = support_client.post(
      f"/api/tickets/{ticket_id}/comments",
      json={"body": "We are investigating the printer issue.", "internal": False},
      headers={"X-CSRF-Token": support_csrf},
    )
    self.assertEqual(public_reply.status_code, 201, public_reply.text)
    current_ticket = next(item for item in support_client.get("/api/tickets").json() if item["id"] == ticket_id)
    resolved = support_client.patch(
      f"/api/tickets/{ticket_id}",
      json={"version": current_ticket["version"], "status": "Resolved"},
      headers={"X-CSRF-Token": support_csrf},
    )
    self.assertEqual(resolved.status_code, 200, resolved.text)

    requester_view = self.client.get("/api/bootstrap")
    self.assertEqual(requester_view.status_code, 200, requester_view.text)
    visible_ticket = next(item for item in requester_view.json()["tickets"] if item["id"] == ticket_id)
    self.assertEqual(visible_ticket["status"], "Resolved")
    self.assertEqual(
      [item["body"] for item in visible_ticket["comments"]],
      ["Printer display shows an offline warning.", "We are investigating the printer issue."],
    )
    self.assertEqual(
      [item["authorName"] for item in visible_ticket["comments"]],
      ["User One", "Admin User"],
    )
    self.assertNotIn("Added internal note", [item["action"] for item in visible_ticket["history"]])
    requester_notification_titles = [item["title"] for item in requester_view.json()["notifications"]]
    self.assertTrue(any(title.startswith("Ticket opened:") for title in requester_notification_titles))
    self.assertTrue(any(title.startswith("New reply:") for title in requester_notification_titles))
    self.assertTrue(any(title.startswith("Ticket updated:") for title in requester_notification_titles))
    self.assertFalse(any(title.startswith("Internal note:") for title in requester_notification_titles))
    cleared = self.client.post(
      f"/api/notifications/ticket/{ticket_id}/read",
      headers={"X-CSRF-Token": requester_csrf},
    )
    self.assertEqual(cleared.status_code, 204, cleared.text)
    ticket_notifications = [item for item in self.client.get("/api/notifications").json() if item["entityId"] == ticket_id]
    self.assertTrue(ticket_notifications)
    self.assertTrue(all(item["readAt"] for item in ticket_notifications))
    self.assertEqual(len(visible_ticket["attachments"]), 1)
    download = self.client.get(f"/api/tickets/{ticket_id}/attachments/{attachment.json()['id']}")
    self.assertEqual(download.status_code, 200, download.text)
    self.assertEqual(download.content, b"%PDF-1.4\n%%EOF")
    reopened = self.client.post(
      f"/api/tickets/{ticket_id}/reopen",
      json={"version": resolved.json()["version"], "reason": "The printer went offline again."},
      headers={"X-CSRF-Token": requester_csrf},
    )
    self.assertEqual(reopened.status_code, 200, reopened.text)
    self.assertEqual(reopened.json()["status"], "Reopened")

  def test_asset_bulk_import_previews_then_commits_atomically(self):
    csrf = self.login("admin", "SecureAdmin123!")
    rows = [{
      "device": "Laptop", "brand_model": "Bulk Model", "serial_number": "BULK-001",
      "operating_system": "Windows 11", "status": "assigned", "condition": "good",
      "assigned_user_id": "U-ONE", "assigned_date": "2026-09-02",
    }]
    preview = self.client.post("/api/imports/assets", json={"rows": rows, "commit": False}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(preview.status_code, 200, preview.text)
    self.assertEqual(preview.json()["created"], 1)
    committed = self.client.post(
      "/api/imports/assets", json={"rows": preview.json()["rows"], "commit": True}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(committed.status_code, 200, committed.text)
    self.assertEqual(committed.json()["created"], 1)

  def test_asset_bulk_import_rejects_duplicates_without_writes(self):
    csrf = self.login("admin", "SecureAdmin123!")
    row = {
      "device": "Laptop", "brand_model": "Bulk Model", "serial_number": "DUP-001",
      "operating_system": "Windows 11", "status": "assigned", "condition": "good",
      "assigned_user_id": "U-ONE", "assigned_date": "2026-09-02",
    }
    response = self.client.post("/api/imports/assets", json={"rows": [row, row], "commit": False}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(response.status_code, 422)

  def test_user_bulk_import_requires_password_for_new_account(self):
    csrf = self.login("admin", "SecureAdmin123!")
    row = {
      "username": "bulkuser", "first_name": "Bulk", "last_name": "User", "email": "bulk@example.com",
      "role": "user", "department": "Finance", "team": "Finance",
    }
    rejected = self.client.post("/api/imports/users", json={"rows": [row], "commit": False}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(rejected.status_code, 422)
    row["temporary_password"] = "Temporary123!"
    preview = self.client.post("/api/imports/users", json={"rows": [row], "commit": False}, headers={"X-CSRF-Token": csrf})
    self.assertEqual(preview.status_code, 200, preview.text)
    committed = self.client.post(
      "/api/imports/users", json={"rows": preview.json()["rows"], "commit": True}, headers={"X-CSRF-Token": csrf},
    )
    self.assertEqual(committed.status_code, 200, committed.text)


if __name__ == "__main__":
  unittest.main()
