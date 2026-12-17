from typing import Any

from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base application error mapped to the standard JSON error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Any = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        super().__init__(message)


class ParcelNotFound(AppError):
    """Raised when a parcel ID does not exist."""

    def __init__(self, parcel_id: int) -> None:
        super().__init__(
            status_code=404,
            code="PARCEL_NOT_FOUND",
            message=f"Parcel {parcel_id} not found",
            details={"parcel_id": parcel_id},
        )


class DuplicateTrackingNumber(AppError):
    """Raised when creating a parcel with an existing tracking number."""

    def __init__(self, tracking_number: str) -> None:
        super().__init__(
            status_code=409,
            code="DUPLICATE_TRACKING_NUMBER",
            message=f"Tracking number '{tracking_number}' already exists",
            details={"tracking_number": tracking_number},
        )


class InvalidStatusTransition(AppError):
    """Raised when a status change violates the transition table."""

    def __init__(
        self,
        current_status: str,
        requested_status: str,
        allowed_transitions: list[str],
    ) -> None:
        super().__init__(
            status_code=409,
            code="INVALID_STATUS_TRANSITION",
            message=f"Cannot change status from {current_status} to {requested_status}",
            details={
                "current_status": current_status,
                "requested_status": requested_status,
                "allowed_transitions": allowed_transitions,
            },
        )


class ParcelActionNotAllowed(AppError):
    """Raised when editing or deleting a parcel is forbidden in its current status."""

    def __init__(
        self,
        action: str,
        current_status: str,
        allowed_statuses: list[str],
    ) -> None:
        super().__init__(
            status_code=409,
            code="PARCEL_ACTION_NOT_ALLOWED",
            message=f"Cannot {action} parcel in {current_status} status",
            details={
                "action": action,
                "current_status": current_status,
                "allowed_statuses": allowed_statuses,
            },
        )


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
) -> JSONResponse:
    """Build a JSONResponse matching the standard error envelope."""
    payload: dict[str, Any] = {
        "error": {
            "code": code,
            "message": message,
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=payload)
