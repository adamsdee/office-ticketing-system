from datetime import date, datetime

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def required_text(value: str) -> str:
  value = value.strip()
  if not value:
    raise ValueError("Field cannot be blank")
  return value


def user_email(value: str) -> str:
  value = required_text(value)
  domain = value.rsplit("@", 1)[-1].lower()
  try:
    validated = validate_email(
      value,
      check_deliverability=False,
      test_environment=domain.endswith(".test"),
    )
  except EmailNotValidError as error:
    raise ValueError("Enter a valid email address") from error
  return validated.normalized


class LoginRequest(BaseModel):
  username: str = Field(min_length=1, max_length=80)
  password: str = Field(min_length=1, max_length=1024)


class UserSummary(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  id: str
  username: str
  first_name: str
  last_name: str
  email: str
  role: str
  department: str
  team: str
  lead_id: str | None
  active: bool
  archived: bool
  must_change_password: bool
  version: int


class LoginResponse(BaseModel):
  user: UserSummary
  csrf_token: str


class TicketCreate(BaseModel):
  title: str = Field(min_length=3, max_length=240)
  description: str = Field(min_length=3, max_length=20_000)
  category: str = Field(min_length=1, max_length=120)
  priority: str = Field(min_length=1, max_length=40)
  impact: str = Field(min_length=1, max_length=40)
  urgency: str = Field(min_length=1, max_length=40)
  channel: str = Field(min_length=1, max_length=80)
  team: str = Field(min_length=1, max_length=120)

  @field_validator("title", "description", "category", "priority", "impact", "urgency", "channel", "team")
  @classmethod
  def strip_text(cls, value: str) -> str:
    return required_text(value)


class TicketUpdate(BaseModel):
  version: int = Field(ge=1)
  status: str | None = Field(default=None, min_length=1, max_length=60)
  assigned_to_id: str | None = Field(default=None, max_length=64)
  closure_reason: str | None = Field(default=None, max_length=240)


class CommentCreate(BaseModel):
  body: str = Field(min_length=1, max_length=10_000)
  internal: bool = False

  @field_validator("body")
  @classmethod
  def strip_body(cls, value: str) -> str:
    return required_text(value)


class TicketAction(BaseModel):
  version: int = Field(ge=1)
  reason: str | None = Field(default=None, max_length=500)


class PasswordChange(BaseModel):
  current_password: str = Field(min_length=1, max_length=1024)
  new_password: str = Field(min_length=6, max_length=1024)


class PasswordResetRequest(BaseModel):
  identity: str = Field(min_length=1, max_length=320)


class PasswordResetComplete(BaseModel):
  token: str = Field(min_length=20, max_length=256)
  new_password: str = Field(min_length=6, max_length=1024)


class UserCreate(BaseModel):
  username: str = Field(min_length=2, max_length=80)
  first_name: str = Field(min_length=1, max_length=100)
  last_name: str = Field(min_length=1, max_length=100)
  email: str = Field(max_length=320)
  role: str = Field(pattern="^(super_admin|admin|team_lead|user)$")
  department: str = Field(default="", max_length=120)
  team: str = Field(default="", max_length=120)
  lead_id: str | None = Field(default=None, max_length=64)
  temporary_password: str = Field(min_length=6, max_length=1024)

  @field_validator("username", "first_name", "last_name", "department", "team")
  @classmethod
  def strip_required_fields(cls, value: str) -> str:
    return required_text(value)

  @field_validator("email")
  @classmethod
  def validate_user_email(cls, value: str) -> str:
    return user_email(value)


class UserUpdate(BaseModel):
  version: int = Field(ge=1)
  first_name: str | None = Field(default=None, min_length=1, max_length=100)
  last_name: str | None = Field(default=None, min_length=1, max_length=100)
  email: str | None = Field(default=None, max_length=320)
  role: str | None = Field(default=None, pattern="^(super_admin|admin|team_lead|user)$")
  department: str | None = Field(default=None, max_length=120)
  team: str | None = Field(default=None, max_length=120)
  lead_id: str | None = Field(default=None, max_length=64)
  active: bool | None = None
  archived: bool | None = None

  @field_validator("first_name", "last_name")
  @classmethod
  def strip_optional_required_fields(cls, value: str | None) -> str | None:
    return required_text(value) if value is not None else None

  @field_validator("email")
  @classmethod
  def validate_optional_user_email(cls, value: str | None) -> str | None:
    return user_email(value) if value is not None else None


class AdminPasswordReset(BaseModel):
  temporary_password: str = Field(min_length=6, max_length=1024)


class AssetCreate(BaseModel):
  asset_tag: str | None = Field(default=None, max_length=120)
  device: str = Field(min_length=1, max_length=120)
  brand_model: str = Field(min_length=1, max_length=200)
  serial_number: str = Field(min_length=1, max_length=200)
  operating_system: str = Field(min_length=1, max_length=160)
  status: str = Field(pattern="^(assigned|unassigned|repair|lost|retired|disposed)$")
  condition: str = Field(pattern="^(good|fair|faulty|missing)$")
  remark: str = Field(default="", max_length=10_000)
  assigned_user_id: str = Field(min_length=1, max_length=64)
  assigned_date: date
  returned_date: date | None = None

  @field_validator("device", "brand_model", "serial_number", "operating_system", "assigned_user_id")
  @classmethod
  def strip_required_fields(cls, value: str) -> str:
    return required_text(value)

  @model_validator(mode="after")
  def require_returned_date_when_unassigned(self):
    if self.status == "unassigned" and self.returned_date is None:
      raise ValueError("Returned Date is required when Status is Unassigned")
    return self


class AssetUpdate(AssetCreate):
  version: int = Field(ge=1)


class ArticleCreate(BaseModel):
  title: str = Field(min_length=3, max_length=240)
  category: str = Field(min_length=1, max_length=120)
  visibility: str = Field(default="All employees", max_length=80)
  content: str = Field(min_length=1, max_length=100_000)
  published: bool = True

  @field_validator("title", "category", "visibility", "content")
  @classmethod
  def strip_required_fields(cls, value: str) -> str:
    return required_text(value)


class ArticleUpdate(ArticleCreate):
  version: int = Field(ge=1)


class LookupCreate(BaseModel):
  kind: str = Field(pattern="^[a-z][a-z0-9_]{0,79}$")
  value: str = Field(min_length=1, max_length=160)

  @field_validator("value")
  @classmethod
  def strip_value(cls, value: str) -> str:
    return required_text(value)


class LookupUpdate(BaseModel):
  value: str = Field(min_length=1, max_length=160)

  @field_validator("value")
  @classmethod
  def strip_value(cls, value: str) -> str:
    return required_text(value)


class LookupListCreate(BaseModel):
  name: str = Field(min_length=1, max_length=80)
  initial_value: str | None = Field(default=None, max_length=160)

  @field_validator("name")
  @classmethod
  def strip_name(cls, value: str) -> str:
    return required_text(value)

  @field_validator("initial_value")
  @classmethod
  def strip_initial_value(cls, value: str | None) -> str | None:
    return required_text(value) if value is not None else None


class SettingUpdate(BaseModel):
  value: dict


class BulkAssetRow(AssetCreate):
  expected_version: int = Field(default=0, ge=0)


class BulkAssetRequest(BaseModel):
  rows: list[BulkAssetRow] = Field(min_length=1, max_length=1000)
  commit: bool = False


class BulkUserRow(BaseModel):
  username: str = Field(min_length=2, max_length=80)
  first_name: str = Field(min_length=1, max_length=100)
  last_name: str = Field(min_length=1, max_length=100)
  email: str = Field(max_length=320)
  role: str = Field(pattern="^(super_admin|admin|team_lead|user)$")
  department: str = Field(default="", max_length=120)
  team: str = Field(default="", max_length=120)
  lead_id: str | None = Field(default=None, max_length=64)
  temporary_password: str | None = Field(default=None, min_length=6, max_length=1024)
  expected_version: int = Field(default=0, ge=0)

  @field_validator("username", "first_name", "last_name", "department", "team")
  @classmethod
  def strip_required_fields(cls, value: str) -> str:
    return required_text(value)

  @field_validator("email")
  @classmethod
  def validate_user_email(cls, value: str) -> str:
    return user_email(value)


class BulkUserRequest(BaseModel):
  rows: list[BulkUserRow] = Field(min_length=1, max_length=1000)
  commit: bool = False


class HealthResponse(BaseModel):
  ok: bool
  database: str
  timestamp: datetime
