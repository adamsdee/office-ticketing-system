from functools import lru_cache
from ipaddress import ip_network
from pathlib import Path
from urllib.parse import urlparse

from pydantic import EmailStr, Field
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
  model_config = SettingsConfigDict(env_file=".env", env_prefix="BUYBETTER_", extra="ignore")

  environment: str = "development"
  database_url: str = f"sqlite:///{(ROOT / 'data' / 'buybetter_production.db').as_posix()}"
  host: str = "127.0.0.1"
  port: int = 8000
  session_cookie_name: str = "buybetter_session"
  csrf_cookie_name: str = "buybetter_csrf"
  session_hours: int = 12
  secure_cookies: bool = False
  public_base_url: str = "http://127.0.0.1:8000"
  smtp_host: str | None = None
  smtp_port: int = 587
  smtp_username: str | None = None
  smtp_password: str | None = None
  smtp_from_email: EmailStr | None = None
  smtp_from_name: str = "BuyBetter Service Desk"
  smtp_use_tls: bool = True
  metrics_token: str | None = None
  allowed_hosts: list[str] = Field(default_factory=lambda: ["127.0.0.1", "localhost", "testserver"])
  trusted_proxy_ips: list[str] = Field(default_factory=list)
  max_request_bytes: int = 12 * 1024 * 1024
  attachments_enabled: bool = True
  attachment_storage_dir: Path = ROOT / "data" / "attachments"
  max_attachment_bytes: int = 10 * 1024 * 1024
  clamav_host: str | None = None
  clamav_port: int = 3310

  @property
  def is_production(self) -> bool:
    return self.environment.lower() == "production"

  @model_validator(mode="after")
  def validate_production_settings(self):
    if not self.is_production:
      return self
    problems = []
    if not self.database_url.startswith(("postgresql://", "postgresql+psycopg://")):
      problems.append("BUYBETTER_DATABASE_URL must use PostgreSQL")
    if not self.secure_cookies:
      problems.append("BUYBETTER_SECURE_COOKIES must be true")
    public_url = urlparse(self.public_base_url)
    if public_url.scheme != "https" or not public_url.hostname or public_url.path not in {"", "/"}:
      problems.append("BUYBETTER_PUBLIC_BASE_URL must be an HTTPS origin without a path")
    if not self.metrics_token or len(self.metrics_token) < 32:
      problems.append("BUYBETTER_METRICS_TOKEN must contain at least 32 characters")
    if not self.allowed_hosts or any(host in {"localhost", "127.0.0.1", "testserver", "*"} for host in self.allowed_hosts):
      problems.append("BUYBETTER_ALLOWED_HOSTS must contain only explicit production hostnames")
    elif public_url.hostname and public_url.hostname not in self.allowed_hosts:
      problems.append("BUYBETTER_ALLOWED_HOSTS must include the public hostname")
    if not self.smtp_host or not self.smtp_from_email:
      problems.append("BUYBETTER_SMTP_HOST and BUYBETTER_SMTP_FROM_EMAIL are required")
    if bool(self.smtp_username) != bool(self.smtp_password):
      problems.append("BUYBETTER_SMTP_USERNAME and BUYBETTER_SMTP_PASSWORD must be set together")
    for value in self.trusted_proxy_ips:
      try:
        ip_network(value, strict=False)
      except ValueError:
        problems.append("BUYBETTER_TRUSTED_PROXY_IPS must contain only IP addresses or CIDRs")
        break
    if self.attachments_enabled and not self.clamav_host:
      problems.append("BUYBETTER_CLAMAV_HOST is required when production attachments are enabled")
    if problems:
      raise ValueError("Invalid production configuration: " + "; ".join(problems))
    return self


@lru_cache
def get_settings() -> Settings:
  return Settings()
