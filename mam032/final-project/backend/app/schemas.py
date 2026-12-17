from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .models import TicketStatus


# --------------------------------------------------------------------------- #
# auth
# --------------------------------------------------------------------------- #
class TextInput(BaseModel):
    @field_validator("*", mode="before")
    @classmethod
    def clean_text(cls, value, info):
        if isinstance(value, str) and info.field_name != "password":
            if "\x00" in value:
                raise ValueError("Invalid text")
            return value.strip()
        return value


class RegisterIn(TextInput):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --------------------------------------------------------------------------- #
# tickets
# --------------------------------------------------------------------------- #
class TicketCreate(TextInput):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=5)
    campus: str = Field(min_length=1)
    area_type: str = "dormitory"
    apartment: str | None = None
    building_no: int | None = Field(default=None, strict=True, ge=1, le=2147483647)
    room: str = Field(min_length=1)


class TicketEventOut(BaseModel):
    id: int
    status: str
    note: str
    author: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketOut(BaseModel):
    id: int
    title: str
    description: str
    campus: str | None
    area_type: str | None
    apartment: str | None
    building_no: int | None
    room: str | None
    main_category: str
    sub_category: str
    priority: str
    summary: str
    status: TicketStatus
    eta_days: int = 3
    user_id: int | None = None
    reporter_name: str | None = None
    reporter_email: str | None = None
    similarity: float | None = None
    created_at: datetime
    updated_at: datetime | None = None
    resolved_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class TicketDetailOut(TicketOut):
    events: list[TicketEventOut] = Field(default_factory=list)


class TicketSearchResponse(BaseModel):
    mode: str          # "semantic" | "keyword"
    count: int
    items: list[TicketOut]


class TicketStatusUpdate(TextInput):
    status: TicketStatus
    note: str = ""
    eta_days: int | None = Field(default=None, ge=1, le=30)


# --------------------------------------------------------------------------- #
# notifications
# --------------------------------------------------------------------------- #
class NotificationOut(BaseModel):
    id: int
    ticket_id: int | None
    title: str
    body: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------- #
# admin dashboard
# --------------------------------------------------------------------------- #
class StatsOut(BaseModel):
    total: int
    open: int
    in_progress: int
    resolved: int
    urgent: int
    users: int
    by_category: dict[str, int]
    by_priority: dict[str, int]
    avg_resolution_hours: float | None = None
