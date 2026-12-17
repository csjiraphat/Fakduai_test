from datetime import datetime, timezone
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.models import ParcelStatus

NonBlankStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
PhoneStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^0[0-9]{8,9}$"),
]
PostalCodeStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{5}$"),
]
OptionalNoteStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=500),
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
                "receiver_phone": "0812345678",
                "address_line": "99/1 ถ.พระราม 4",
                "subdistrict": "คลองเตย",
                "district": "คลองเตย",
                "province": "กรุงเทพมหานคร",
                "postal_code": "10110",
                "notes": "ฝากไว้ที่นิติบุคคล",
            }
        },
    )

    tracking_number: NonBlankStr = Field(max_length=50)
    sender_name: NonBlankStr = Field(max_length=100)
    receiver_name: NonBlankStr = Field(max_length=100)
    receiver_phone: PhoneStr
    address_line: NonBlankStr = Field(max_length=200)
    subdistrict: NonBlankStr = Field(max_length=100)
    district: NonBlankStr = Field(max_length=100)
    province: NonBlankStr = Field(max_length=100)
    postal_code: PostalCodeStr
    notes: OptionalNoteStr | None = None

    @field_validator("notes", mode="before")
    @classmethod
    def blank_note_to_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class ParcelUpdate(ParcelCreate):
    """Request body for editing a parcel's details before shipment."""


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
    receiver_phone: str
    address_line: str
    subdistrict: str
    district: str
    province: str
    postal_code: str
    destination: str
    notes: str | None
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
