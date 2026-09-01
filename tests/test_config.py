import unittest

from pydantic import ValidationError

from backend.config import Settings


class ProductionConfigTests(unittest.TestCase):
  def production_values(self) -> dict:
    return {
      "environment": "production",
      "database_url": "postgresql+psycopg://user:password@db/buybetter",
      "secure_cookies": True,
      "metrics_token": "m" * 32,
      "allowed_hosts": ["support.example.test"],
    }

  def test_production_attachments_require_malware_scanner(self):
    with self.assertRaisesRegex(ValidationError, "BUYBETTER_CLAMAV_HOST"):
      Settings(**self.production_values(), attachments_enabled=True, clamav_host=None)

  def test_production_can_explicitly_disable_attachments(self):
    settings = Settings(**self.production_values(), attachments_enabled=False)
    self.assertFalse(settings.attachments_enabled)


if __name__ == "__main__":
  unittest.main()
