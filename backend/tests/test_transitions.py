import pytest
from fastapi.testclient import TestClient

from app.errors import InvalidStatusTransition
from app.models import ParcelStatus
from app.service import ensure_transition

ALL_STATUSES = list(ParcelStatus)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (ParcelStatus.PENDING, ParcelStatus.PACKED),
        (ParcelStatus.PENDING, ParcelStatus.CANCELLED),
        (ParcelStatus.PACKED, ParcelStatus.SHIPPED),
        (ParcelStatus.PACKED, ParcelStatus.CANCELLED),
        (ParcelStatus.SHIPPED, ParcelStatus.DELIVERED),
    ],
)
def test_ensure_transition_allows_valid_transitions(
    current: ParcelStatus, target: ParcelStatus
) -> None:
    ensure_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (ParcelStatus.PENDING, ParcelStatus.SHIPPED),
        (ParcelStatus.PENDING, ParcelStatus.DELIVERED),
        (ParcelStatus.PACKED, ParcelStatus.DELIVERED),
    ],
)
def test_ensure_transition_rejects_skipping_step(
    current: ParcelStatus, target: ParcelStatus
) -> None:
    with pytest.raises(InvalidStatusTransition) as exc_info:
        ensure_transition(current, target)
    assert exc_info.value.code == "INVALID_STATUS_TRANSITION"
    assert exc_info.value.details["current_status"] == current.value
    assert exc_info.value.details["requested_status"] == target.value


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (ParcelStatus.PACKED, ParcelStatus.PENDING),
        (ParcelStatus.SHIPPED, ParcelStatus.PACKED),
        (ParcelStatus.SHIPPED, ParcelStatus.PENDING),
        (ParcelStatus.DELIVERED, ParcelStatus.SHIPPED),
        (ParcelStatus.DELIVERED, ParcelStatus.PACKED),
        (ParcelStatus.DELIVERED, ParcelStatus.PENDING),
    ],
)
def test_ensure_transition_rejects_going_backwards(
    current: ParcelStatus, target: ParcelStatus
) -> None:
    with pytest.raises(InvalidStatusTransition) as exc_info:
        ensure_transition(current, target)
    assert exc_info.value.code == "INVALID_STATUS_TRANSITION"


def test_ensure_transition_rejects_cancel_after_shipped() -> None:
    with pytest.raises(InvalidStatusTransition) as exc_info:
        ensure_transition(ParcelStatus.SHIPPED, ParcelStatus.CANCELLED)
    assert exc_info.value.code == "INVALID_STATUS_TRANSITION"


@pytest.mark.parametrize("current", [ParcelStatus.DELIVERED, ParcelStatus.CANCELLED])
@pytest.mark.parametrize("target", ALL_STATUSES)
def test_ensure_transition_rejects_leaving_final_states(
    current: ParcelStatus, target: ParcelStatus
) -> None:
    with pytest.raises(InvalidStatusTransition) as exc_info:
        ensure_transition(current, target)
    assert exc_info.value.code == "INVALID_STATUS_TRANSITION"
    assert exc_info.value.details["allowed_transitions"] == []


@pytest.mark.parametrize("status", ALL_STATUSES)
def test_ensure_transition_rejects_same_status(status: ParcelStatus) -> None:
    with pytest.raises(InvalidStatusTransition) as exc_info:
        ensure_transition(status, status)
    assert exc_info.value.code == "INVALID_STATUS_TRANSITION"


def test_happy_path_pending_to_delivered_via_patch(
    client: TestClient, make_parcel
) -> None:
    parcel = make_parcel(status=ParcelStatus.PENDING)

    for next_status, expected_allowed in [
        ("PACKED", ["SHIPPED", "CANCELLED"]),
        ("SHIPPED", ["DELIVERED"]),
        ("DELIVERED", []),
    ]:
        res = client.patch(
            f"/parcels/{parcel.id}/status", json={"status": next_status}
        )
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == next_status
        assert body["allowed_transitions"] == expected_allowed


@pytest.mark.parametrize(
    ("start", "target"),
    [
        (ParcelStatus.PENDING, "SHIPPED"),
        (ParcelStatus.PENDING, "DELIVERED"),
        (ParcelStatus.PACKED, "DELIVERED"),
    ],
)
def test_cannot_skip_status_step(
    client: TestClient, make_parcel, start: ParcelStatus, target: str
) -> None:
    parcel = make_parcel(status=start)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": target})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


@pytest.mark.parametrize(
    ("start", "target"),
    [
        (ParcelStatus.PACKED, "PENDING"),
        (ParcelStatus.SHIPPED, "PACKED"),
        (ParcelStatus.DELIVERED, "SHIPPED"),
    ],
)
def test_cannot_go_backwards(
    client: TestClient, make_parcel, start: ParcelStatus, target: str
) -> None:
    parcel = make_parcel(status=start)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": target})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


@pytest.mark.parametrize("start", [ParcelStatus.PENDING, ParcelStatus.PACKED])
def test_can_cancel_from_pending_or_packed(
    client: TestClient, make_parcel, start: ParcelStatus
) -> None:
    parcel = make_parcel(status=start)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": "CANCELLED"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "CANCELLED"
    assert body["allowed_transitions"] == []


def test_cannot_cancel_after_shipped(client: TestClient, make_parcel) -> None:
    parcel = make_parcel(status=ParcelStatus.SHIPPED)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": "CANCELLED"})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


@pytest.mark.parametrize("start", [ParcelStatus.DELIVERED, ParcelStatus.CANCELLED])
@pytest.mark.parametrize("target", [s.value for s in ALL_STATUSES])
def test_cannot_transition_from_final_state(
    client: TestClient, make_parcel, start: ParcelStatus, target: str
) -> None:
    parcel = make_parcel(status=start)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": target})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_cannot_transition_to_same_status(client: TestClient, make_parcel) -> None:
    parcel = make_parcel(status=ParcelStatus.PENDING)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": "PENDING"})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_patch_unknown_status_enum_returns_422(
    client: TestClient, make_parcel
) -> None:
    parcel = make_parcel(status=ParcelStatus.PENDING)
    res = client.patch(f"/parcels/{parcel.id}/status", json={"status": "LOST"})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_patch_unknown_id_returns_404(client: TestClient) -> None:
    res = client.patch("/parcels/99999/status", json={"status": "PACKED"})
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "PARCEL_NOT_FOUND"
