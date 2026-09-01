from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    return value.strip()


class TicketUpdate(BaseModel):
  version: int = Field(ge=1)
  status: str | None = Field(default=None, min_length=1, max_length=60)
  assigned_to_id: str | None = Field(default=None, max_length=64)
  closure_reason: str | None = Field(default=None, max_length=240)


class CommentCreate(BaseModel):
  body: str = Field(min_length=1, max_length=10_000)
  internal: bool = False


class PasswordChange(BaseModel):
  current_password: str = Field(min_length=1, max_length=1024)
  new_password: str = Field(min_length=12, max_length=1024)


class HealthResponse(BaseModel):
  ok: bool
  database: str
  timestamp: datetime
