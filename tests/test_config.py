import unittest
from pathlib import Path

from pydantic import ValidationError

from backend.config import Settings


class ProductionConfigTests(unittest.TestCase):
  def production_values(self) -> dict:
    return {
      "environment": "production",
      "database_url": "postgresql+psycopg://user:password@db/buybetter",
      "secure_cookies": True,
      "public_base_url": "https://support.example.test",
      "metrics_token": "m" * 32,
      "allowed_hosts": ["support.example.test"],
      "smtp_host": "smtp.example.test",
      "smtp_from_email": "support@example.com",
    }

  def test_production_attachments_require_malware_scanner(self):
    with self.assertRaisesRegex(ValidationError, "BUYBETTER_CLAMAV_HOST"):
      Settings(**self.production_values(), attachments_enabled=True, clamav_host=None)

  def test_production_can_explicitly_disable_attachments(self):
    settings = Settings(**self.production_values(), attachments_enabled=False)
    self.assertFalse(settings.attachments_enabled)

  def test_production_requires_https_public_origin(self):
    values = self.production_values()
    values["public_base_url"] = "http://support.example.test/reset"
    with self.assertRaisesRegex(ValidationError, "BUYBETTER_PUBLIC_BASE_URL"):
      Settings(**values, attachments_enabled=False)

  def test_public_hostname_must_be_allowed(self):
    values = self.production_values()
    values["allowed_hosts"] = ["other.example.test"]
    with self.assertRaisesRegex(ValidationError, "public hostname"):
      Settings(**values, attachments_enabled=False)

  def test_production_requires_email_delivery_configuration(self):
    values = self.production_values()
    values["smtp_host"] = None
    with self.assertRaisesRegex(ValidationError, "BUYBETTER_SMTP_HOST"):
      Settings(**values, attachments_enabled=False)

  def test_smtp_credentials_must_be_complete(self):
    values = self.production_values()
    values["smtp_username"] = "mailer"
    with self.assertRaisesRegex(ValidationError, "must be set together"):
      Settings(**values, attachments_enabled=False)

  def test_production_rejects_invalid_sender_email(self):
    values = self.production_values()
    values["smtp_from_email"] = "not-an-email"
    with self.assertRaises(ValidationError):
      Settings(**values, attachments_enabled=False)

  def test_trusted_proxies_must_be_ip_networks(self):
    values = self.production_values()
    values["trusted_proxy_ips"] = ["proxy.internal"]
    with self.assertRaisesRegex(ValidationError, "IP addresses or CIDRs"):
      Settings(**values, attachments_enabled=False)

  def test_compose_passes_every_required_production_setting(self):
    compose = (Path(__file__).resolve().parent.parent / "compose.yml").read_text(encoding="utf-8")
    for name in (
      "BUYBETTER_DATABASE_URL", "BUYBETTER_PUBLIC_BASE_URL", "BUYBETTER_ALLOWED_HOSTS",
      "BUYBETTER_SECURE_COOKIES", "BUYBETTER_METRICS_TOKEN", "BUYBETTER_SMTP_HOST",
      "BUYBETTER_SMTP_FROM_EMAIL", "BUYBETTER_ATTACHMENTS_ENABLED",
    ):
      self.assertIn(f"{name}:", compose)


if __name__ == "__main__":
  unittest.main()
