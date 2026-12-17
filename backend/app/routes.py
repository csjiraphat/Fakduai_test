from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app import service
from app.cache import Cache, get_cache
from app.db import get_db
from app.models import ParcelStatus
from app.schemas import (
    ErrorResponse,
    ParcelCreate,
    ParcelOut,
    ParcelPage,
    ParcelUpdate,
    StatusUpdate,
)

router = APIRouter(prefix="/parcels", tags=["parcels"])


@router.post(
    "",
    status_code=201,
    response_model=ParcelOut,
    summary="Create a new parcel",
    responses={
        409: {"model": ErrorResponse, "description": "Duplicate tracking number"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
def create_parcel(
    payload: ParcelCreate,
    db: Session = Depends(get_db),
) -> ParcelOut:
    """Create a parcel in PENDING status."""
    return service.create_parcel(db=db, payload=payload)


@router.get(
    "",
    status_code=200,
    response_model=ParcelPage,
    summary="List parcels",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid query parameters"},
    },
)
def list_parcels(
    page: int = Query(default=1, ge=1, description="1-based page number"),
    page_size: int = Query(default=10, ge=1, le=100, description="Items per page (1-100)"),
    status: ParcelStatus | None = Query(default=None, description="Filter by parcel status"),
    db: Session = Depends(get_db),
) -> ParcelPage:
    """Return a paginated list of parcels ordered newest first."""
    return service.list_parcels(db=db, page=page, page_size=page_size, status=status)


@router.get(
    "/{parcel_id}",
    status_code=200,
    response_model=ParcelOut,
    summary="Get parcel by ID",
    responses={
        404: {"model": ErrorResponse, "description": "Parcel not found"},
        422: {"model": ErrorResponse, "description": "Invalid parcel ID"},
    },
)
def get_parcel(
    parcel_id: int,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
) -> ParcelOut:
    """Fetch parcel details by ID using Redis cache-aside."""
    return service.get_parcel(db=db, cache=cache, parcel_id=parcel_id)


@router.patch(
    "/{parcel_id}/status",
    status_code=200,
    response_model=ParcelOut,
    summary="Update parcel status",
    responses={
        404: {"model": ErrorResponse, "description": "Parcel not found"},
        409: {"model": ErrorResponse, "description": "Invalid status transition"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
def update_parcel_status(
    parcel_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
) -> ParcelOut:
    """Transition a parcel's status according to the allowed state machine."""
    return service.update_status(
        db=db,
        cache=cache,
        parcel_id=parcel_id,
        target=payload.status,
    )


@router.patch(
    "/{parcel_id}",
    status_code=200,
    response_model=ParcelOut,
    summary="Edit parcel details",
    responses={
        404: {"model": ErrorResponse, "description": "Parcel not found"},
        409: {
            "model": ErrorResponse,
            "description": "Duplicate tracking number or parcel cannot be edited in current status",
        },
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
def update_parcel(
    parcel_id: int,
    payload: ParcelUpdate,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
) -> ParcelOut:
    """Edit parcel contact, address, or notes while PENDING or PACKED."""
    return service.update_parcel(
        db=db,
        cache=cache,
        parcel_id=parcel_id,
        payload=payload,
    )


@router.delete(
    "/{parcel_id}",
    status_code=204,
    summary="Delete parcel",
    responses={
        404: {"model": ErrorResponse, "description": "Parcel not found"},
        409: {"model": ErrorResponse, "description": "Parcel cannot be deleted in current status"},
        422: {"model": ErrorResponse, "description": "Invalid parcel ID"},
    },
)
def delete_parcel(
    parcel_id: int,
    db: Session = Depends(get_db),
    cache: Cache = Depends(get_cache),
) -> None:
    """Delete a parcel while PENDING or CANCELLED."""
    service.delete_parcel(db=db, cache=cache, parcel_id=parcel_id)
