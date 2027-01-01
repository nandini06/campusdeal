from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session
from test_auth import client as auth_client
from test_auth import db_engine as auth_db_engine
from test_auth import register

from backend.main import app
from backend.models.listing import Listing, ListingImage
from backend.services.listings import MAX_IMAGE_BYTES, public_listing_projection
from contracts.schemas import ListingStatus, PublicListing

client = auth_client
db_engine = auth_db_engine

DATA = {
    "title": "Oak study desk",
    "description": "Good condition, fits small rooms",
    "category": "Furniture",
    "condition": "Good",
    "asking_price_cents": 8000,
    "constraints": {
        "minimum_price_cents": 6500,
        "allowed_fulfillment": ["pickup", "delivery"],
        "availability": [
            {
                "start": "2027-01-03T10:00:00-05:00",
                "end": "2027-01-03T12:00:00-05:00",
            }
        ],
        "instructions": "Private: prefer weekend pickup",
    },
}


def create(client, **fields):
    return client.post("/api/v1/listings", json={**DATA, **fields})


def png():
    data = BytesIO()
    Image.new("RGBA", (32, 24), (0, 150, 140, 200)).save(data, format="PNG")
    return data.getvalue()


def upload(client, listing_id, data=None, filename="photo.png"):
    return client.post(
        f"/api/v1/listings/{listing_id}/images",
        files={"file": (filename, png() if data is None else data, "image/png")},
    )


def test_create_edit_and_projection(client, db_engine):
    assert create(client).status_code == 401
    owner = register(client).json()
    response = create(client)
    assert response.status_code == 201, response.text
    item = response.json()
    assert response.headers["cache-control"] == "no-store"
    assert item["seller_id"] == owner["id"] and item["status"] == "ACTIVE"
    assert item["constraints"]["minimum_price_cents"] == 6500
    assert item["constraints"]["availability"][0]["start"] == "2027-01-03T15:00:00Z"
    listing_id = item["id"]
    assert client.get("/api/v1/me/listings").json() == [item]
    assert client.get(f"/api/v1/me/listings/{listing_id}").json() == item
    with Session(db_engine) as db:
        projection = public_listing_projection()
        row = db.execute(projection).mappings().one()
        assert set(row) == set(PublicListing.model_fields)
        assert PublicListing.model_validate(dict(row)).id == UUID(listing_id)
        assert "minimum_price_cents" not in row and "instructions" not in row
        assert "availability" not in row and "constraints" not in row

    assert (
        client.patch(
            f"/api/v1/listings/{listing_id}", json={"asking_price_cents": 5000}
        ).status_code
        == 422
    )
    assert client.get(f"/api/v1/me/listings/{listing_id}").json()["asking_price_cents"] == 8000
    revised = client.patch(
        f"/api/v1/listings/{listing_id}",
        json={
            "title": "Updated desk",
            "asking_price_cents": 5000,
            "constraints": {**DATA["constraints"], "minimum_price_cents": 4500},
        },
    )
    assert revised.status_code == 200
    assert revised.json()["constraints"]["minimum_price_cents"] == 4500
    private = client.get(f"/api/v1/me/listings/{listing_id}/constraints")
    assert private.json()["minimum_price_cents"] == 4500
    assert (
        client.put(
            f"/api/v1/me/listings/{listing_id}/constraints",
            json={
                **DATA["constraints"],
                "minimum_price_cents": 5100,
            },
        ).status_code
        == 422
    )
    updated = client.put(
        f"/api/v1/me/listings/{listing_id}/constraints",
        json={
            **DATA["constraints"],
            "minimum_price_cents": 3500,
            "allowed_fulfillment": ["delivery"],
        },
    )
    assert updated.status_code == 200
    with Session(db_engine) as db:
        row = db.execute(public_listing_projection()).mappings().one()
        assert row["fulfillment_options"] == ["delivery"]


@pytest.mark.parametrize(
    "fields",
    [
        {"category": "Unknown"},
        {"condition": "Unknown"},
        {"asking_price_cents": 3.5},
        {"asking_price_cents": -1},
        {"asking_price_cents": True},
        {"title": "  "},
        {"seller_id": str(uuid4())},
        {"status": "SOLD"},
        {"image_urls": ["https://evil.example/track"]},
        {"constraints": {**DATA["constraints"], "minimum_price_cents": 8001}},
        {"constraints": {**DATA["constraints"], "allowed_fulfillment": []}},
        {"constraints": {**DATA["constraints"], "allowed_fulfillment": ["pickup", "pickup"]}},
        {
            "constraints": {
                **DATA["constraints"],
                "availability": [
                    {"start": "2027-01-03T10:00:00", "end": "2027-01-03T11:00:00Z"},
                ],
            }
        },
        {
            "constraints": {
                **DATA["constraints"],
                "availability": [
                    {"start": "2027-01-03T11:00:00Z", "end": "2027-01-03T10:00:00Z"},
                ],
            }
        },
    ],
)
def test_invalid_listing(client, fields):
    register(client)
    assert create(client, **fields).status_code == 422
    assert client.get("/api/v1/me/listings").json() == []


def test_owner_authorization_and_csrf(client):
    register(client)
    listing = create(client).json()
    listing_id = listing["id"]
    for bad in (
        {"seller_id": str(uuid4())},
        {"status": "SOLD"},
        {"image_urls": []},
        {"title": None},
        {},
    ):
        assert client.patch(f"/api/v1/listings/{listing_id}", json=bad).status_code == 422
    assert (
        client.patch(
            f"/api/v1/listings/{listing_id}",
            json={"title": "evil"},
            headers={"Origin": "https://evil.example"},
        ).status_code
        == 403
    )
    photo = upload(client, listing_id).json()["image_urls"][0]
    image_id = photo.rsplit("/", 1)[1]
    register(client, email="another@example.com")
    assert client.get("/api/v1/me/listings").json() == []
    for method, path, body in (
        ("GET", f"/api/v1/me/listings/{listing_id}", None),
        ("GET", f"/api/v1/me/listings/{listing_id}/constraints", None),
        ("PUT", f"/api/v1/me/listings/{listing_id}/constraints", DATA["constraints"]),
        ("PATCH", f"/api/v1/listings/{listing_id}", {"title": "Stolen"}),
        ("DELETE", f"/api/v1/listings/{listing_id}", None),
        ("DELETE", f"/api/v1/listings/{listing_id}/images/{image_id}", None),
    ):
        assert client.request(method, path, json=body).status_code == 404
    assert upload(client, listing_id).status_code == 404
    # The photo of an active listing is deliberately public.
    assert client.get(photo).status_code == 200


def test_image_validation_lifecycle_and_listing_delete(client, db_engine):
    register(client)
    listing_id = create(client).json()["id"]
    assert upload(client, listing_id, b"<svg>bad</svg>").status_code == 422
    assert upload(client, listing_id, b"x" * (MAX_IMAGE_BYTES + 1)).status_code == 413
    assert upload(client, listing_id, b"").status_code == 413
    photo_url = upload(client, listing_id, filename="untrusted.svg").json()["image_urls"][0]
    image = client.get(photo_url)
    assert image.status_code == 200 and image.headers["content-type"] == "image/jpeg"
    assert image.headers["x-content-type-options"] == "nosniff"
    assert Image.open(BytesIO(image.content)).format == "JPEG"
    for _ in range(4):
        assert upload(client, listing_id).status_code == 201
    assert upload(client, listing_id).status_code == 409
    image_id = photo_url.rsplit("/", 1)[1]
    deleted = client.delete(f"/api/v1/listings/{listing_id}/images/{image_id}")
    assert deleted.status_code == 200 and len(deleted.json()["image_urls"]) == 4
    assert client.get(photo_url).status_code == 404
    retained = deleted.json()["image_urls"][0]
    assert client.delete(f"/api/v1/listings/{listing_id}").status_code == 204
    assert client.delete(f"/api/v1/listings/{listing_id}").status_code == 204
    assert client.get("/api/v1/me/listings").json() == []
    assert client.get(retained).status_code == 404
    with Session(db_engine) as db:
        assert db.get(Listing, UUID(listing_id)).status == ListingStatus.DELETED
        assert db.execute(public_listing_projection()).all() == []


@pytest.mark.parametrize("status", [ListingStatus.RESERVED, ListingStatus.SOLD])
def test_nonactive_listing_is_readonly_and_not_public(client, db_engine, status):
    register(client)
    listing_id = create(client).json()["id"]
    photo = upload(client, listing_id).json()["image_urls"][0]
    with Session(db_engine) as db:
        item = db.get(Listing, UUID(listing_id))
        item.status = status.value
        db.commit()
        assert db.execute(public_listing_projection()).all() == []
    assert client.get(f"/api/v1/me/listings/{listing_id}").json()["status"] == status.value
    assert client.get(photo).status_code == 200
    assert (
        client.patch(f"/api/v1/listings/{listing_id}", json={"title": "Try edit"}).status_code
        == 409
    )
    assert client.delete(f"/api/v1/listings/{listing_id}").status_code == 409
    assert upload(client, listing_id).status_code == 409
    assert (
        client.put(
            f"/api/v1/me/listings/{listing_id}/constraints", json=DATA["constraints"]
        ).status_code
        == 409
    )
    client.cookies.clear()
    assert client.get(photo).status_code == 404


def test_concurrent_image_limit_postgres(client, db_engine):
    if db_engine.dialect.name != "postgresql":
        pytest.skip("Requires PostgreSQL row locks")
    register(client)
    listing_id = create(client).json()["id"]
    cookie = client.cookies.get("campusdeal_session")
    for _ in range(4):
        assert upload(client, listing_id).status_code == 201

    def attempt():
        with TestClient(app, base_url="https://testserver") as other:
            other.cookies.set("campusdeal_session", cookie)
            return upload(other, listing_id).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(lambda _: attempt(), range(2))) == [201, 409]
    with Session(db_engine) as db:
        assert len(db.get(Listing, UUID(listing_id)).image_urls) == 5
        assert len(db.scalars(select(ListingImage)).all()) == 5
