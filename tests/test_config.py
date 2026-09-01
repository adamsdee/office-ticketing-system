import unittest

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
      "smtp_from_email": "support@example.test",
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

  def test_trusted_proxies_must_be_ip_networks(self):
    values = self.production_values()
    values["trusted_proxy_ips"] = ["proxy.internal"]
    with self.assertRaisesRegex(ValidationError, "IP addresses or CIDRs"):
      Settings(**values, attachments_enabled=False)


if __name__ == "__main__":
  unittest.main()
