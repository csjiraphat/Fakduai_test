from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.models import ParcelStatus


def _valid_payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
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
    base.update(overrides)
    return base


def test_create_parcel_trims_fields_composes_destination_and_starts_pending(
    client: TestClient,
) -> None:
    res = client.post(
        "/parcels",
        json=_valid_payload(
            tracking_number="  TH001  ",
            sender_name="  Alice ",
            receiver_name=" Bob  ",
            receiver_phone=" 0812345678 ",
            address_line="  99/1 ถ.พระราม 4  ",
            subdistrict=" คลองเตย ",
            district=" คลองเตย ",
            province=" กรุงเทพมหานคร ",
            postal_code=" 10110 ",
            notes="  ฝากไว้ที่นิติบุคคล  ",
        ),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["tracking_number"] == "TH001"
    assert body["sender_name"] == "Alice"
    assert body["receiver_name"] == "Bob"
    assert body["receiver_phone"] == "0812345678"
    assert body["postal_code"] == "10110"
    assert body["destination"] == "99/1 ถ.พระราม 4, คลองเตย, คลองเตย, กรุงเทพมหานคร 10110"
    assert body["notes"] == "ฝากไว้ที่นิติบุคคล"
    assert body["status"] == "PENDING"
    assert body["allowed_transitions"] == ["PACKED", "CANCELLED"]


def test_create_parcel_blank_notes_becomes_none(client: TestClient) -> None:
    res = client.post("/parcels", json=_valid_payload(tracking_number="TH-NOTE", notes="   "))
    assert res.status_code == 201
    assert res.json()["notes"] is None


def test_create_parcel_rejects_extra_status_field(client: TestClient) -> None:
    res = client.post(
        "/parcels",
        json=_valid_payload(tracking_number="TH002", status="DELIVERED"),
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "field",
    [
        "tracking_number",
        "sender_name",
        "receiver_name",
        "receiver_phone",
        "address_line",
        "subdistrict",
        "district",
        "province",
        "postal_code",
    ],
)
@pytest.mark.parametrize("blank_value", ["", "   ", "\t\n"])
def test_create_parcel_rejects_blank_fields(
    client: TestClient, field: str, blank_value: str
) -> None:
    payload = _valid_payload(tracking_number="TH003")
    payload[field] = blank_value

    res = client.post("/parcels", json=payload)
    assert res.status_code == 422
    error = res.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0]["field"] == field


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("receiver_phone", "12345"),
        ("receiver_phone", "081-234-5678"),
        ("postal_code", "1011"),
        ("postal_code", "ABCDE"),
    ],
)
def test_create_parcel_rejects_invalid_phone_or_postal_code(
    client: TestClient, field: str, bad_value: str
) -> None:
    res = client.post(
        "/parcels",
        json=_valid_payload(tracking_number="TH-FMT", **{field: bad_value}),
    )
    assert res.status_code == 422
    error = res.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0]["field"] == field


def test_create_parcel_duplicate_tracking_number_returns_409(
    client: TestClient,
) -> None:
    payload = _valid_payload(tracking_number="TH-DUP")
    first = client.post("/parcels", json=payload)
    assert first.status_code == 201

    second = client.post("/parcels", json=payload)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "DUPLICATE_TRACKING_NUMBER"


def test_get_unknown_parcel_returns_404(client: TestClient) -> None:
    res = client.get("/parcels/99999")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "PARCEL_NOT_FOUND"


def test_unknown_route_returns_404_not_found(client: TestClient) -> None:
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "NOT_FOUND"


def test_list_parcels_pagination_filter_and_ordering(
    client: TestClient, make_parcel
) -> None:
    t0 = datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(minutes=1)
    # Two parcels share t1 so id DESC tie-breaking is exercised.
    p1 = make_parcel(
        status=ParcelStatus.PENDING, tracking_number="P1", created_at=t0
    )
    p2 = make_parcel(
        status=ParcelStatus.PENDING, tracking_number="P2", created_at=t1
    )
    p3 = make_parcel(
        status=ParcelStatus.PENDING, tracking_number="P3", created_at=t1
    )
    make_parcel(status=ParcelStatus.PACKED, tracking_number="P4", created_at=t1)

    page1 = client.get("/parcels", params={"page": 1, "page_size": 2, "status": "PENDING"})
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 3
    assert body1["page"] == 1
    assert body1["page_size"] == 2
    assert [item["id"] for item in body1["items"]] == [p3.id, p2.id]

    page2 = client.get("/parcels", params={"page": 2, "page_size": 2, "status": "PENDING"})
    assert page2.status_code == 200
    body2 = page2.json()
    assert body2["total"] == 3
    assert [item["id"] for item in body2["items"]] == [p1.id]

    page3 = client.get("/parcels", params={"page": 3, "page_size": 2, "status": "PENDING"})
    assert page3.status_code == 200
    assert page3.json()["items"] == []
    assert page3.json()["total"] == 3


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 0},
        {"page_size": 101},
        {"status": "FOO"},
    ],
)
def test_list_parcels_validation_errors(
    client: TestClient, params: dict[str, object]
) -> None:
    res = client.get("/parcels", params=params)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("status", [ParcelStatus.PENDING, ParcelStatus.PACKED])
def test_edit_parcel_allowed_when_pending_or_packed(
    client: TestClient, make_parcel, status: ParcelStatus
) -> None:
    parcel = make_parcel(status=status, tracking_number="EDIT-1")
    res = client.patch(
        f"/parcels/{parcel.id}",
        json=_valid_payload(
            tracking_number="EDIT-1-UPDATED",
            receiver_name="สมศรี",
            receiver_phone="0899998888",
            address_line="100/2 ถ.สีลม",
            subdistrict="สีลม",
            district="บางรัก",
            province="กรุงเทพมหานคร",
            postal_code="10500",
            notes="โทรแจ้งก่อน",
        ),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["tracking_number"] == "EDIT-1-UPDATED"
    assert body["receiver_name"] == "สมศรี"
    assert body["destination"] == "100/2 ถ.สีลม, สีลม, บางรัก, กรุงเทพมหานคร 10500"
    assert body["notes"] == "โทรแจ้งก่อน"


@pytest.mark.parametrize(
    "status", [ParcelStatus.SHIPPED, ParcelStatus.DELIVERED, ParcelStatus.CANCELLED]
)
def test_edit_parcel_forbidden_after_shipped_or_final(
    client: TestClient, make_parcel, status: ParcelStatus
) -> None:
    parcel = make_parcel(status=status, tracking_number=f"NOEDIT-{status.value}")
    res = client.patch(f"/parcels/{parcel.id}", json=_valid_payload())
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "PARCEL_ACTION_NOT_ALLOWED"


def test_edit_parcel_duplicate_tracking_number_returns_409(
    client: TestClient, make_parcel
) -> None:
    make_parcel(status=ParcelStatus.PENDING, tracking_number="EXISTING-TRK")
    target = make_parcel(status=ParcelStatus.PENDING, tracking_number="TARGET-TRK")
    res = client.patch(
        f"/parcels/{target.id}",
        json=_valid_payload(tracking_number="EXISTING-TRK"),
    )
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "DUPLICATE_TRACKING_NUMBER"


@pytest.mark.parametrize("status", [ParcelStatus.PENDING, ParcelStatus.CANCELLED])
def test_delete_parcel_allowed_when_pending_or_cancelled(
    client: TestClient, make_parcel, status: ParcelStatus
) -> None:
    parcel = make_parcel(status=status, tracking_number=f"DEL-{status.value}")
    res = client.delete(f"/parcels/{parcel.id}")
    assert res.status_code == 204
    assert client.get(f"/parcels/{parcel.id}").status_code == 404


@pytest.mark.parametrize(
    "status", [ParcelStatus.PACKED, ParcelStatus.SHIPPED, ParcelStatus.DELIVERED]
)
def test_delete_parcel_forbidden_when_packed_shipped_or_delivered(
    client: TestClient, make_parcel, status: ParcelStatus
) -> None:
    parcel = make_parcel(status=status, tracking_number=f"NODEL-{status.value}")
    res = client.delete(f"/parcels/{parcel.id}")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "PARCEL_ACTION_NOT_ALLOWED"


def test_edit_and_delete_unknown_parcel_return_404(client: TestClient) -> None:
    assert client.patch("/parcels/99999", json=_valid_payload()).status_code == 404
    assert client.delete("/parcels/99999").status_code == 404
