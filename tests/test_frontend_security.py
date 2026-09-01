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


if __name__ == "__main__":
  unittest.main()
