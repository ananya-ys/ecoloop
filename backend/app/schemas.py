"""Request and response schemas for the ECO-LOOP API."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PositiveInt, field_validator

WASTE_CATEGORIES = {"paper", "cardboard", "plastic", "glass", "metal", "organic", "trash"}


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    # bcrypt uses a maximum input size of 72 bytes.
    password: str = Field(min_length=10, max_length=72)
    role: Literal["operator", "analyst", "stakeholder"] = "operator"

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Full name must contain at least two non-space characters.")
        return value

    @field_validator("password")
    @classmethod
    def check_password_byte_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes for bcrypt.")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserOut(ORMModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class CollectionPointIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    capacity_kg: float = Field(gt=0, le=1_000_000)
    service_minutes: int = Field(default=10, ge=1, le=600)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Collection point name must not be blank.")
        return value


class CollectionPointOut(ORMModel):
    id: int
    name: str
    latitude: float
    longitude: float
    capacity_kg: float
    service_minutes: int
    active: bool


class WasteRecordIn(BaseModel):
    scope: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=2, max_length=40)
    quantity_kg: float = Field(gt=0, le=1_000_000)
    observed_at: datetime | None = None

    @field_validator("scope")
    @classmethod
    def clean_scope(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Scope must not be blank.")
        return value

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in WASTE_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(sorted(WASTE_CATEGORIES))}.")
        return value

    @field_validator("observed_at")
    @classmethod
    def normalize_date(cls, value: datetime | None) -> datetime | None:
        if value and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class WasteRecordOut(ORMModel):
    id: int
    scope: str
    category: str
    quantity_kg: float
    source: str
    observed_at: datetime
    classification_confidence: float | None
    model_version: str | None


class ForecastIn(BaseModel):
    scope: str = Field(min_length=1, max_length=120)
    horizon_days: int = Field(default=7, ge=1, le=30)
    category: str | None = None

    @field_validator("scope")
    @classmethod
    def clean_scope(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Scope must not be blank.")
        return value

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        value = value.strip().lower()
        if value not in WASTE_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(sorted(WASTE_CATEGORIES))}.")
        return value


class ForecastOut(ORMModel):
    id: int
    scope: str
    target_date: datetime
    predicted_kg: float
    category: str | None
    model_version: str
    metadata_json: dict


class ScheduleIn(BaseModel):
    scope: str = Field(min_length=1, max_length=120)
    forecast_ids: list[PositiveInt] = Field(default_factory=list, max_length=100)
    scheduled_date: datetime | None = None

    @field_validator("scope")
    @classmethod
    def clean_scope(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Scope must not be blank.")
        return value

    @field_validator("forecast_ids")
    @classmethod
    def unique_forecast_ids(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("forecast_ids must not contain duplicates.")
        return value

    @field_validator("scheduled_date")
    @classmethod
    def normalize_schedule_date(cls, value: datetime | None) -> datetime | None:
        if value and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class ScheduleOut(ORMModel):
    id: int
    collection_point_id: int
    forecast_id: int | None
    scheduled_for: datetime
    planned_kg: float
    priority: str
    status: str
    rationale: str


class RouteIn(BaseModel):
    schedule_ids: list[PositiveInt] = Field(min_length=1, max_length=100)
    start_latitude: float = Field(ge=-90, le=90)
    start_longitude: float = Field(ge=-180, le=180)

    @field_validator("schedule_ids")
    @classmethod
    def unique_schedule_ids(cls, value: list[int]) -> list[int]:
        if len(value) != len(set(value)):
            raise ValueError("schedule_ids must not contain duplicates.")
        return value


class StakeholderIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    stakeholder_type: str = Field(min_length=2, max_length=40)
    accepted_categories: list[str] = Field(min_length=1, max_length=30)
    capacity_kg: float = Field(gt=0, le=10_000_000)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("name", "stakeholder_type")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Value must not be blank.")
        return value

    @field_validator("accepted_categories")
    @classmethod
    def clean_categories(cls, values: list[str]) -> list[str]:
        normalized = [value.strip().lower() for value in values]
        invalid = sorted(set(normalized) - WASTE_CATEGORIES)
        if invalid:
            raise ValueError(f"Unknown waste categories: {', '.join(invalid)}.")
        if len(normalized) != len(set(normalized)):
            raise ValueError("accepted_categories must not contain duplicates.")
        return normalized


class StakeholderOut(ORMModel):
    id: int
    name: str
    stakeholder_type: str
    accepted_categories: list[str]
    capacity_kg: float
    latitude: float | None
    longitude: float | None
    active: bool
