from uuid import uuid4

import pytest
from sqlalchemy import JSON, Column, Integer, MetaData, String, Table, Uuid, select
from sqlalchemy.orm import Session
from test_auth import client as auth_client
from test_auth import db_engine as auth_db_engine
from test_auth import login, register

from backend.main import app
from backend.services.catalog import public_listing_projection

client = auth_client
db_engine = auth_db_engine

PREFERENCES = {
    "preferred_price_cents": 6000,
    "max_price_cents": 8500,
    "allowed_fulfillment": ["pickup", "delivery"],
    "availability": [{"start": "2027-01-02T14:00:00Z", "end": "2027-01-02T16:00:00Z"}],
    "instructions": "Private buyer note",
}


def test_preferences_auth_and_isolation(client):
    path = "/api/v1/me/buyer-constraints"
    assert client.get(path).status_code == 401
    assert client.put(path, json=PREFERENCES).status_code == 401
    assert register(client).status_code == 201
    assert client.get(path).json() is None
    response = client.put(path, json=PREFERENCES)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert client.get(path).json() == PREFERENCES
    assert register(client, email="other@example.com").status_code == 201
    assert client.get(path).json() is None
    assert client.put(path, json={**PREFERENCES, "max_price_cents": 10000}).status_code == 200
    assert login(client).status_code == 200
    assert client.get(path).json() == PREFERENCES


def test_update_and_utc_normalization(client):
    assert register(client).status_code == 201
    path = "/api/v1/me/buyer-constraints"
    assert client.put(path, json=PREFERENCES).status_code == 200
    updated = {**PREFERENCES, "availability": [
        {"start": "2027-01-02T09:00:00-05:00", "end": "2027-01-02T11:00:00-05:00"}
    ], "max_price_cents": 9000}
    expected = {**PREFERENCES, "max_price_cents": 9000}
    assert client.put(path, json=updated).json() == expected
    assert client.get(path).json() == expected


@pytest.mark.parametrize("change", [
    {"max_price_cents": 5000}, {"allowed_fulfillment": []}, {"user_id": str(uuid4())},
    {"preferred_price_cents": 1.25}, {"instructions": "a" * 2001},
])
def test_invalid_constraints(client, change):
    assert register(client).status_code == 201
    assert client.put("/api/v1/me/buyer-constraints", json={**PREFERENCES, **change}).status_code == 422
    assert client.get("/api/v1/me/buyer-constraints").json() is None


def test_cross_origin_preferences(client):
    assert register(client).status_code == 201
    assert client.put("/api/v1/me/buyer-constraints", json=PREFERENCES,
                      headers={"Origin": "https://evil.example"}).status_code == 403


def test_catalog_unavailable_until_pr04(client):
    assert client.get("/api/v1/listings").status_code == 503


def test_catalog_queries_against_public_projection(client, db_engine):
    # A fixture for the read contract, not a production listing ORM or migration.
    metadata = MetaData()
    table = Table("test_listing_projection", metadata,
                  Column("id", Uuid, primary_key=True), Column("seller_id", Uuid),
                  Column("title", String), Column("description", String),
                  Column("asking_price_cents", Integer), Column("category", String),
                  Column("condition", String), Column("image_urls", JSON),
                  Column("fulfillment_options", JSON), Column("private_minimum", Integer))
    metadata.create_all(db_engine)
    desk_id = uuid4()
    seller = uuid4()
    with Session(db_engine) as db:
        for id_, title, category in [(desk_id, "Study desk", "Furniture"),
                                      (uuid4(), "Monitor", "Electronics")]:
            db.execute(table.insert().values(id=id_, seller_id=seller, title=title,
                description="Used item", asking_price_cents=10000, category=category,
                condition="Good", image_urls=[], fulfillment_options=["pickup"],
                private_minimum=7000))
        db.commit()
    app.dependency_overrides[public_listing_projection] = lambda: select(table)
    try:
        response = client.get("/api/v1/listings", params={"q": "DESK", "category": "furniture"})
        assert response.status_code == 200
        assert response.json()["total"] == 1
        assert response.json()["items"][0]["id"] == str(desk_id)
        assert "private_minimum" not in response.json()["items"][0]
        assert client.get("/api/v1/listings", params={"q": "%"}).json()["total"] == 0
        assert client.get("/api/v1/listings", params={"limit": 1}).json()["total"] == 2
        assert len(client.get("/api/v1/listings", params={"offset": 1}).json()["items"]) == 1
        assert client.get("/api/v1/listings/" + str(desk_id)).json()["title"] == "Study desk"
        assert client.get("/api/v1/listings/" + str(uuid4())).status_code == 404
    finally:
        app.dependency_overrides.pop(public_listing_projection, None)
        metadata.drop_all(db_engine)
