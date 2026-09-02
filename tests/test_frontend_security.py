import unittest
from pathlib import Path


class FrontendSecurityTests(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    root = Path(__file__).resolve().parent.parent
    cls.javascript = (root / "app.js").read_text(encoding="utf-8")
    cls.html = (root / "index.html").read_text(encoding="utf-8")

  def test_user_content_rendering_uses_output_encoding(self):
    unsafe_fragments = [
      "${ticket.title}</", "${ticket.description}</", "${comment.body}<", "${asset.remark || \"-\"}<",
      "${person.email}<", "${article.title}</", "${article.content}</", "${log.details}</",
    ]
    for fragment in unsafe_fragments:
      self.assertNotIn(fragment, self.javascript, fragment)
    required_fragments = [
      "escapeHtml(ticket.title)", "escapeHtml(ticket.description)", "escapeHtml(comment.body)",
      "escapeHtml(asset.remark", "escapeHtml(person.email)", "escapeHtml(article.title)",
      "escapeHtml(paragraph.trim())", "escapeHtml(log.details)", "escapeAttribute(ticket.id)",
    ]
    for fragment in required_fragments:
      self.assertIn(fragment, self.javascript, fragment)

  def test_dialogs_have_accessible_names(self):
    self.assertNotIn("<dialog id=\"ticketDialog\">", self.html)
    for dialog_id in ("ticketDialog", "passwordChangeDialog", "userDialog", "assetDialog", "historyDialog", "lookupDialog"):
      marker = f'<dialog id="{dialog_id}" aria-labelledby='
      self.assertIn(marker, self.html)

  def test_incremental_sync_prevents_overlapping_requests(self):
    self.assertIn("if (!backendAvailable || syncInFlight || !syncCursor) return", self.javascript)
    self.assertIn("/api/sync?since=", self.javascript)
    self.assertIn("syncInFlight = false", self.javascript)
    self.assertNotIn("setInterval(fetchRealtimeUpdates, 15000)", self.javascript)

  def test_user_archive_and_delete_controls_are_state_aware(self):
    self.assertIn('data-toggle-user-archive=', self.javascript)
    self.assertIn('person.archived ? "Unarchive" : "Archive"', self.javascript)
    self.assertIn('canArchiveOrDeleteUser(person) && person.archived', self.javascript)
    self.assertIn('>Delete</button>', self.javascript)
    self.assertNotIn('data-archive-user=', self.javascript)
    self.assertNotIn('data-restore-user=', self.javascript)

  def test_backend_state_does_not_restore_prototype_records(self):
    self.assertIn("function normalizeState(savedState, includePrototypeData = true)", self.javascript)
    self.assertIn("}, false),", self.javascript)
    self.assertIn("}, false);", self.javascript)
    self.assertIn(": (savedState.people || [])", self.javascript)

  def test_structured_api_errors_are_human_readable(self):
    self.assertIn("function apiErrorMessage(detail)", self.javascript)
    self.assertIn("item?.msg", self.javascript)
    self.assertIn("throw new Error(apiErrorMessage(payload.detail))", self.javascript)

  def test_create_user_password_has_visibility_control(self):
    self.assertIn('id="showUserPassword" type="checkbox"', self.html)
    self.assertIn('autocomplete="new-password" minlength="12"', self.html)
    self.assertIn('byId("showUserPassword").addEventListener("change", toggleUserPasswordVisibility)', self.javascript)
    self.assertIn('byId("userPassword").type = byId("showUserPassword").checked ? "text" : "password"', self.javascript)
    self.assertIn('byId("showUserPassword").checked = false', self.javascript)


if __name__ == "__main__":
  unittest.main()
