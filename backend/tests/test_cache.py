from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.orm import Session

from app.cache import Cache, get_cache
from app.main import app
from app.models import Parcel, ParcelStatus
from tests.conftest import BrokenCache, FakeCache


def test_get_parcel_second_request_is_cache_hit(
    client: TestClient,
    db_session: Session,
    fake_cache: FakeCache,
    make_parcel,
) -> None:
    parcel = make_parcel(status=ParcelStatus.PENDING, tracking_number="CACHE-1")
    key = f"parcel:{parcel.id}"

    first = client.get(f"/parcels/{parcel.id}")
    assert first.status_code == 200
    assert fake_cache.misses == [key]
    assert fake_cache.hits == []
    assert len(fake_cache.sets) == 1

    # Remove the row from DB to prove the second GET is served from cache without DB read.
    db_session.delete(db_session.get(Parcel, parcel.id))
    db_session.commit()

    second = client.get(f"/parcels/{parcel.id}")
    assert second.status_code == 200
    assert second.json() == first.json()
    assert fake_cache.gets == [key, key]
    assert fake_cache.hits == [key]


def test_patch_invalidates_cache_and_next_get_returns_new_status(
    client: TestClient,
    fake_cache: FakeCache,
    make_parcel,
) -> None:
    parcel = make_parcel(status=ParcelStatus.PENDING, tracking_number="CACHE-2")
    key = f"parcel:{parcel.id}"

    warm = client.get(f"/parcels/{parcel.id}")
    assert warm.status_code == 200
    assert key in fake_cache.store

    patched = client.patch(
        f"/parcels/{parcel.id}/status", json={"status": "PACKED"}
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "PACKED"
    assert key in fake_cache.deletes
    assert key not in fake_cache.store

    after = client.get(f"/parcels/{parcel.id}")
    assert after.status_code == 200
    assert after.json()["status"] == "PACKED"
    assert after.json()["allowed_transitions"] == ["SHIPPED", "CANCELLED"]


def test_get_parcel_404_is_not_cached(
    client: TestClient, fake_cache: FakeCache
) -> None:
    res = client.get("/parcels/40404")
    assert res.status_code == 404
    assert fake_cache.sets == []


def test_get_parcel_with_broken_cache_returns_200_from_db(
    client: TestClient, make_parcel
) -> None:
    parcel = make_parcel(status=ParcelStatus.PENDING, tracking_number="BROKEN-1")
    broken = BrokenCache()
    app.dependency_overrides[get_cache] = lambda: broken

    res = client.get(f"/parcels/{parcel.id}")
    assert res.status_code == 200
    assert res.json()["tracking_number"] == "BROKEN-1"
    assert broken.gets == [f"parcel:{parcel.id}"]


def test_cache_wrapper_swallows_redis_connection_error(
    client: TestClient, make_parcel
) -> None:
    class FailingRedisClient:
        def get(self, _key: str) -> None:
            raise RedisConnectionError("Redis unavailable")

        def set(self, _key: str, _value: str, ex: int | None = None) -> None:
            raise RedisConnectionError("Redis unavailable")

        def delete(self, _key: str) -> None:
            raise RedisConnectionError("Redis unavailable")

    parcel = make_parcel(status=ParcelStatus.PENDING, tracking_number="REDIS-DOWN")
    app.dependency_overrides[get_cache] = lambda: Cache(FailingRedisClient())  # type: ignore[arg-type]

    get_res = client.get(f"/parcels/{parcel.id}")
    assert get_res.status_code == 200
    assert get_res.json()["status"] == "PENDING"

    patch_res = client.patch(
        f"/parcels/{parcel.id}/status", json={"status": "PACKED"}
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "PACKED"
