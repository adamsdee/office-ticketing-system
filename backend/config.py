from functools import lru_cache
from pathlib import Path

from pydantic import Field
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
  smtp_from_email: str | None = None
  smtp_from_name: str = "BuyBetter Service Desk"
  smtp_use_tls: bool = True
  allowed_hosts: list[str] = Field(default_factory=lambda: ["127.0.0.1", "localhost", "testserver"])
  max_request_bytes: int = 5 * 1024 * 1024
  bootstrap_admin_username: str | None = None
  bootstrap_admin_password: str | None = None

  @property
  def is_production(self) -> bool:
    return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
  return Settings()
