import sys
from collections.abc import Callable, Iterator
from datetime import datetime, timezone
from itertools import count
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.cache import get_cache  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Parcel, ParcelStatus  # noqa: E402

_TEST_ENGINE = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestingSessionLocal = sessionmaker(
    bind=_TEST_ENGINE,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class FakeCache:
    """In-memory dict-backed cache matching app.cache.Cache and recording calls."""

    def __init__(self) -> None:
        self.store: dict[str, str] = {}
        self.gets: list[str] = []
        self.hits: list[str] = []
        self.misses: list[str] = []
        self.sets: list[tuple[str, str, int]] = []
        self.deletes: list[str] = []

    def get(self, key: str) -> str | None:
        self.gets.append(key)
        value = self.store.get(key)
        if value is None:
            self.misses.append(key)
            return None
        self.hits.append(key)
        return value

    def set(self, key: str, value: str, ttl: int) -> None:
        self.sets.append((key, value, ttl))
        self.store[key] = value

    def delete(self, key: str) -> None:
        self.deletes.append(key)
        self.store.pop(key, None)


class BrokenCache:
    """Cache stub simulating Redis being down (all reads miss, writes are no-ops)."""

    def __init__(self) -> None:
        self.gets: list[str] = []
        self.sets: list[tuple[str, str, int]] = []
        self.deletes: list[str] = []

    def get(self, key: str) -> str | None:
        self.gets.append(key)
        return None

    def set(self, key: str, value: str, ttl: int) -> None:
        self.sets.append((key, value, ttl))

    def delete(self, key: str) -> None:
        self.deletes.append(key)


@pytest.fixture()
def db_session() -> Iterator[Session]:
    """Provide a clean SQLite in-memory database session per test."""
    Base.metadata.create_all(bind=_TEST_ENGINE)
    session = _TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=_TEST_ENGINE)


@pytest.fixture()
def fake_cache() -> FakeCache:
    """Provide a fresh FakeCache per test."""
    return FakeCache()


@pytest.fixture()
def client(db_session: Session, fake_cache: FakeCache) -> Iterator[TestClient]:
    """Provide a TestClient with get_db and get_cache overridden."""

    def _override_get_db() -> Iterator[Session]:
        yield db_session

    def _override_get_cache() -> FakeCache:
        return fake_cache

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_cache] = _override_get_cache
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def make_parcel(db_session: Session) -> Callable[..., Parcel]:
    """Factory fixture to insert a Parcel directly into the test database."""
    seq = count(1)

    def _make_parcel(
        *,
        status: ParcelStatus = ParcelStatus.PENDING,
        tracking_number: str | None = None,
        sender_name: str = "Alice",
        receiver_name: str = "Bob",
        receiver_phone: str = "0812345678",
        address_line: str = "99/1 ถ.พระราม 4",
        subdistrict: str = "คลองเตย",
        district: str = "คลองเตย",
        province: str = "กรุงเทพมหานคร",
        postal_code: str = "10110",
        destination: str | None = None,
        notes: str | None = None,
        created_at: datetime | None = None,
    ) -> Parcel:
        idx = next(seq)
        now = created_at or datetime.now(timezone.utc)
        resolved_dest = (
            destination
            or f"{address_line}, {subdistrict}, {district}, {province} {postal_code}"
        )
        parcel = Parcel(
            tracking_number=tracking_number or f"TRK-{idx:04d}",
            sender_name=sender_name,
            receiver_name=receiver_name,
            receiver_phone=receiver_phone,
            address_line=address_line,
            subdistrict=subdistrict,
            district=district,
            province=province,
            postal_code=postal_code,
            destination=resolved_dest,
            notes=notes,
            status=status,
            created_at=now,
            updated_at=now,
        )
        db_session.add(parcel)
        db_session.commit()
        db_session.refresh(parcel)
        return parcel

    return _make_parcel
