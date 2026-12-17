from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.cache import Cache
from app.config import settings
from app.errors import (
    DuplicateTrackingNumber,
    InvalidStatusTransition,
    ParcelActionNotAllowed,
    ParcelNotFound,
)
from app.models import Parcel, ParcelStatus
from app.schemas import ParcelCreate, ParcelOut, ParcelPage, ParcelUpdate

EDITABLE_STATUSES: frozenset[ParcelStatus] = frozenset(
    {ParcelStatus.PENDING, ParcelStatus.PACKED}
)
DELETABLE_STATUSES: frozenset[ParcelStatus] = frozenset(
    {ParcelStatus.PENDING, ParcelStatus.CANCELLED}
)

ALLOWED_TRANSITIONS: dict[ParcelStatus, frozenset[ParcelStatus]] = {
    ParcelStatus.PENDING: frozenset({ParcelStatus.PACKED, ParcelStatus.CANCELLED}),
    ParcelStatus.PACKED: frozenset({ParcelStatus.SHIPPED, ParcelStatus.CANCELLED}),
    ParcelStatus.SHIPPED: frozenset({ParcelStatus.DELIVERED}),
    ParcelStatus.DELIVERED: frozenset(),
    ParcelStatus.CANCELLED: frozenset(),
}

_STATUS_ORDER: dict[ParcelStatus, int] = {
    status: idx for idx, status in enumerate(ParcelStatus)
}


def cache_key(parcel_id: int) -> str:
    """Return the Redis key for a single parcel."""
    return f"parcel:{parcel_id}"


def _ordered_allowed(status: ParcelStatus) -> list[ParcelStatus]:
    return sorted(ALLOWED_TRANSITIONS[status], key=_STATUS_ORDER.__getitem__)


def ensure_transition(current: ParcelStatus | str, target: ParcelStatus) -> None:
    """Validate that moving from current to target is permitted."""
    current_status = ParcelStatus(current)
    allowed = _ordered_allowed(current_status)
    if target not in ALLOWED_TRANSITIONS[current_status]:
        raise InvalidStatusTransition(
            current_status=current_status.value,
            requested_status=target.value,
            allowed_transitions=[s.value for s in allowed],
        )


def format_destination(
    address_line: str,
    subdistrict: str,
    district: str,
    province: str,
    postal_code: str,
) -> str:
    """Compose a single human-readable destination string from structured fields."""
    return f"{address_line}, {subdistrict}, {district}, {province} {postal_code}"


def to_out(parcel: Parcel) -> ParcelOut:
    """Convert an ORM Parcel into ParcelOut with computed allowed_transitions."""
    status = ParcelStatus(parcel.status)
    return ParcelOut(
        id=parcel.id,
        tracking_number=parcel.tracking_number,
        sender_name=parcel.sender_name,
        receiver_name=parcel.receiver_name,
        receiver_phone=parcel.receiver_phone,
        address_line=parcel.address_line,
        subdistrict=parcel.subdistrict,
        district=parcel.district,
        province=parcel.province,
        postal_code=parcel.postal_code,
        destination=parcel.destination,
        notes=parcel.notes,
        status=status,
        allowed_transitions=_ordered_allowed(status),
        created_at=parcel.created_at,
        updated_at=parcel.updated_at,
    )


def create_parcel(db: Session, payload: ParcelCreate) -> ParcelOut:
    """Create a new parcel in PENDING status, enforcing unique tracking_number."""
    destination = format_destination(
        address_line=payload.address_line,
        subdistrict=payload.subdistrict,
        district=payload.district,
        province=payload.province,
        postal_code=payload.postal_code,
    )
    parcel = Parcel(
        tracking_number=payload.tracking_number,
        sender_name=payload.sender_name,
        receiver_name=payload.receiver_name,
        receiver_phone=payload.receiver_phone,
        address_line=payload.address_line,
        subdistrict=payload.subdistrict,
        district=payload.district,
        province=payload.province,
        postal_code=payload.postal_code,
        destination=destination,
        notes=payload.notes,
        status=ParcelStatus.PENDING,
    )
    db.add(parcel)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateTrackingNumber(payload.tracking_number) from exc
    db.refresh(parcel)
    return to_out(parcel)


def list_parcels(
    db: Session,
    page: int,
    page_size: int,
    status: ParcelStatus | None = None,
) -> ParcelPage:
    """Return a paginated, newest-first list of parcels with optional status filter."""
    filters = [Parcel.status == status] if status is not None else []
    total = db.scalar(select(func.count(Parcel.id)).where(*filters)) or 0
    offset = (page - 1) * page_size
    rows = db.scalars(
        select(Parcel)
        .where(*filters)
        .order_by(Parcel.created_at.desc(), Parcel.id.desc())
        .offset(offset)
        .limit(page_size)
    ).all()
    return ParcelPage(
        items=[to_out(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_parcel(db: Session, cache: Cache, parcel_id: int) -> ParcelOut:
    """Fetch a single parcel using cache-aside on Redis."""
    key = cache_key(parcel_id)
    cached = cache.get(key)
    if cached is not None:
        try:
            return ParcelOut.model_validate_json(cached)
        except Exception:
            # Ignore malformed cache entry and fall back to PostgreSQL.
            pass

    parcel = db.get(Parcel, parcel_id)
    if parcel is None:
        raise ParcelNotFound(parcel_id)

    out = to_out(parcel)
    cache.set(key, out.model_dump_json(), settings.CACHE_TTL_SECONDS)
    return out


def update_status(
    db: Session,
    cache: Cache,
    parcel_id: int,
    target: ParcelStatus,
) -> ParcelOut:
    """Lock the parcel row, validate the transition, commit, then invalidate cache."""
    parcel = db.scalars(
        select(Parcel).where(Parcel.id == parcel_id).with_for_update()
    ).one_or_none()
    if parcel is None:
        raise ParcelNotFound(parcel_id)

    ensure_transition(parcel.status, target)
    parcel.status = target
    db.commit()
    cache.delete(cache_key(parcel_id))
    db.refresh(parcel)
    return to_out(parcel)


def update_parcel(
    db: Session,
    cache: Cache,
    parcel_id: int,
    payload: ParcelUpdate,
) -> ParcelOut:
    """Update editable parcel details when in PENDING or PACKED status."""
    parcel = db.scalars(
        select(Parcel).where(Parcel.id == parcel_id).with_for_update()
    ).one_or_none()
    if parcel is None:
        raise ParcelNotFound(parcel_id)

    current = ParcelStatus(parcel.status)
    if current not in EDITABLE_STATUSES:
        raise ParcelActionNotAllowed(
            action="edit",
            current_status=current.value,
            allowed_statuses=sorted((s.value for s in EDITABLE_STATUSES), key=_STATUS_ORDER.__getitem__),
        )

    parcel.tracking_number = payload.tracking_number
    parcel.sender_name = payload.sender_name
    parcel.receiver_name = payload.receiver_name
    parcel.receiver_phone = payload.receiver_phone
    parcel.address_line = payload.address_line
    parcel.subdistrict = payload.subdistrict
    parcel.district = payload.district
    parcel.province = payload.province
    parcel.postal_code = payload.postal_code
    parcel.destination = format_destination(
        address_line=payload.address_line,
        subdistrict=payload.subdistrict,
        district=payload.district,
        province=payload.province,
        postal_code=payload.postal_code,
    )
    parcel.notes = payload.notes

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateTrackingNumber(payload.tracking_number) from exc

    cache.delete(cache_key(parcel_id))
    db.refresh(parcel)
    return to_out(parcel)


def delete_parcel(db: Session, cache: Cache, parcel_id: int) -> None:
    """Delete a parcel when in PENDING or CANCELLED status."""
    parcel = db.scalars(
        select(Parcel).where(Parcel.id == parcel_id).with_for_update()
    ).one_or_none()
    if parcel is None:
        raise ParcelNotFound(parcel_id)

    current = ParcelStatus(parcel.status)
    if current not in DELETABLE_STATUSES:
        raise ParcelActionNotAllowed(
            action="delete",
            current_status=current.value,
            allowed_statuses=sorted((s.value for s in DELETABLE_STATUSES), key=_STATUS_ORDER.__getitem__),
        )

    db.delete(parcel)
    db.commit()
    cache.delete(cache_key(parcel_id))
