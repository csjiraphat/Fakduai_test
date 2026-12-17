from datetime import datetime, timezone
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.models import ParcelStatus

NonBlankStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]


class ParcelCreate(BaseModel):
    """Request body for creating a new parcel."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "tracking_number": "TH001",
                "sender_name": "Alice",
                "receiver_name": "Bob",
                "destination": "Bangkok",
            }
        },
    )

    tracking_number: NonBlankStr = Field(max_length=50)
    sender_name: NonBlankStr = Field(max_length=100)
    receiver_name: NonBlankStr = Field(max_length=100)
    destination: NonBlankStr = Field(max_length=255)


class StatusUpdate(BaseModel):
    """Request body for updating a parcel's status."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"example": {"status": "PACKED"}},
    )

    status: ParcelStatus


class ParcelOut(BaseModel):
    """Parcel representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_number: str
    sender_name: str
    receiver_name: str
    destination: str
    status: ParcelStatus
    allowed_transitions: list[ParcelStatus]
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at", mode="after")
    @classmethod
    def ensure_utc(cls, value: datetime) -> datetime:
        # SQLite returns naive datetimes; normalize to UTC for consistent ISO 8601 output.
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class ParcelPage(BaseModel):
    """Paginated list of parcels."""

    items: list[ParcelOut]
    total: int
    page: int
    page_size: int


class ErrorDetail(BaseModel):
    """Structured error payload inside the error envelope."""

    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    """Standard error envelope returned on all non-2xx responses."""

    error: ErrorDetail
