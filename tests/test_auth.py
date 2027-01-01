import os
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.database.base import Base
from backend.database.session import get_session
from backend.main import app
from backend.models.user import AgentDelegation, AuthSession, User, utc_now
from backend.services.auth import (
    COOKIE_NAME,
    Audience,
    Principal,
    digest,
    issue_delegation,
    require_operator,
    revoke_delegations,
    verify_delegation,
)
from contracts.schemas import Role

PASSWORD = "CampusDeal-demo-123!"
REGISTRATION = {
    "email": "Student@example.com",
    "password": PASSWORD,
    "display_name": "Test Student",
    "campus": "University of Florida",
}


@pytest.fixture
def db_engine():
    # CI and local PostgreSQL use an isolated schema; local unit tests can use SQLite.
    url = os.getenv("AUTH_TEST_DATABASE_URL")
    if not url:
        engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(engine)
        yield engine
        engine.dispose()
        return
    engine = create_engine(url)
    schema = "auth_test_" + uuid4().hex
    with engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    scoped = engine.execution_options(schema_translate_map={None: schema})
    try:
        Base.metadata.create_all(scoped)
        yield scoped
    finally:
        with engine.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


@pytest.fixture
def client(db_engine, monkeypatch):
    monkeypatch.setenv("AUTH_COOKIE_SECURE", "true")
    monkeypatch.delenv("AUTH_ALLOWED_ORIGINS", raising=False)

    def override():
        with Session(db_engine) as db:
            yield db

    app.dependency_overrides[get_session] = override
    try:
        with TestClient(app, base_url="https://testserver") as c:
            yield c
    finally:
        app.dependency_overrides.clear()


def register(client, **fields):
    return client.post("/api/v1/auth/register", json={**REGISTRATION, **fields})


def login(client, email="student@example.com", password=PASSWORD):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_registration_hash_cookie_and_profile(client, db_engine):
    response = register(client)
    assert response.status_code == 201
    assert response.json() == {
        "id": response.json()["id"],
        "email": "student@example.com",
        "display_name": "Test Student",
        "campus": "University of Florida",
        "is_operator": False,
    }
    assert response.headers["cache-control"] == "no-store"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    token = client.cookies.get(COOKIE_NAME)
    with Session(db_engine) as db:
        user = db.scalar(select(User))
        assert user.password_hash.startswith("$argon2id$")
        assert PASSWORD not in user.password_hash
        session = db.scalar(select(AuthSession))
        assert session.token_hash == digest(token) and session.token_hash != token
    assert client.get("/api/v1/me").json() == response.json()


def test_duplicate_email_case_insensitive(client):
    assert register(client).status_code == 201
    assert register(client, email="STUDENT@EXAMPLE.COM").status_code == 409


def test_login_rotate_logout_and_unauthorized(client):
    assert client.get("/api/v1/me").status_code == 401
    assert register(client).status_code == 201
    old_token = client.cookies.get(COOKIE_NAME)
    assert login(client, email="STUDENT@example.com").status_code == 200
    new_token = client.cookies.get(COOKIE_NAME)
    assert new_token != old_token
    client.cookies.clear()
    assert (
        client.get("/api/v1/me", headers={"Cookie": f"{COOKIE_NAME}={old_token}"}).status_code
        == 401
    )
    client.cookies.set(COOKIE_NAME, new_token)
    assert client.post("/api/v1/auth/logout").status_code == 204
    client.cookies.clear()
    assert (
        client.get("/api/v1/me", headers={"Cookie": f"{COOKIE_NAME}={new_token}"}).status_code
        == 401
    )
    assert client.post("/api/v1/auth/logout").status_code == 204


def test_wrong_password_and_missing_account_indistinguishable(client):
    assert register(client).status_code == 201
    wrong = login(client, password="incorrect")
    missing = login(client, email="unknown@example.com", password="incorrect")
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json() == missing.json()


@pytest.mark.parametrize(
    "fields",
    [
        {"password": "short"},
        {"email": "not-an-email"},
        {"campus": "   "},
        {"display_name": ""},
        {"is_operator": True},
        {"id": str(uuid4())},
    ],
)
def test_invalid_registration(client, fields):
    response = register(client, **fields)
    assert response.status_code == 422
    assert PASSWORD not in response.text
    assert all("input" not in error for error in response.json()["detail"])


def test_profile_patch_is_self_only(client, db_engine):
    first = register(client).json()
    second = register(client, email="second@example.com").json()
    assert (
        client.patch(
            "/api/v1/me", json={"display_name": "Updated", "campus": "Other Campus"}
        ).status_code
        == 200
    )
    assert client.get("/api/v1/me").json()["id"] == second["id"]
    for fields in (
        {"id": first["id"]},
        {"is_operator": True},
        {"email": "new@example.com"},
        {"campus": None},
        {},
    ):
        assert client.patch("/api/v1/me", json=fields).status_code == 422
    with Session(db_engine) as db:
        assert db.get(User, UUID(first["id"])).display_name == first["display_name"]
    assert login(client).status_code == 200
    assert client.get("/api/v1/me").json() == first


def test_expired_and_invalid_session(client, db_engine):
    register(client)
    with Session(db_engine) as db:
        db.scalar(select(AuthSession)).expires_at = utc_now() - timedelta(seconds=1)
        db.commit()
    assert client.get("/api/v1/me").status_code == 401
    client.cookies.clear()
    assert client.get("/api/v1/me", headers={"Cookie": f"{COOKIE_NAME}=forged"}).status_code == 401


def test_cross_origin_browser_writes_rejected(client):
    assert register(client).status_code == 201
    for endpoint, method, data in [
        ("/api/v1/me", "PATCH", {"campus": "Attacker"}),
        ("/api/v1/auth/logout", "POST", None),
        ("/api/v1/auth/login", "POST", {"email": REGISTRATION["email"], "password": PASSWORD}),
        ("/api/v1/auth/register", "POST", REGISTRATION),
    ]:
        assert (
            client.request(
                method, endpoint, json=data, headers={"Origin": "https://evil.example"}
            ).status_code
            == 403
        )
    assert (
        client.patch(
            "/api/v1/me",
            json={"campus": "Updated"},
            headers={
                "Origin": "https://testserver",
                "Sec-Fetch-Site": "same-origin",
            },
        ).status_code
        == 200
    )
    assert (
        client.post("/api/v1/auth/logout", headers={"Sec-Fetch-Site": "same-site"}).status_code
        == 403
    )


def test_operator_authorization(client):
    user = register(client).json()
    with pytest.raises(HTTPException) as exc:
        require_operator(Principal(UUID(user["id"]), False))
    assert exc.value.status_code == 403
    assert require_operator(Principal(UUID(user["id"]), True)).is_operator


def test_delegation_scope_and_revocation(client, db_engine):
    user_id = UUID(register(client).json()["id"])
    negotiation_id = uuid4()
    with Session(db_engine) as db:
        token = issue_delegation(
            db,
            user_id=user_id,
            negotiation_id=negotiation_id,
            actor=Role.SELLER,
            audience=Audience.SELLER,
        )
        marketplace = issue_delegation(
            db,
            user_id=user_id,
            negotiation_id=negotiation_id,
            actor=Role.SELLER,
            audience=Audience.MARKETPLACE,
        )
        db.commit()
        principal = verify_delegation(db, token, Audience.SELLER)
        assert principal.user_id == user_id and principal.negotiation_id == negotiation_id
        assert principal.actor == Role.SELLER
        assert (
            verify_delegation(db, marketplace, Audience.MARKETPLACE).audience
            == Audience.MARKETPLACE
        )
        for audience in (Audience.BUYER, Audience.MARKETPLACE):
            with pytest.raises(HTTPException) as ex:
                verify_delegation(db, token, audience)
            assert ex.value.status_code == 403
        with pytest.raises(HTTPException):
            issue_delegation(
                db,
                user_id=user_id,
                negotiation_id=negotiation_id,
                actor=Role.SELLER,
                audience=Audience.BUYER,
            )
        with pytest.raises(HTTPException):
            verify_delegation(db, client.cookies.get(COOKIE_NAME), Audience.SELLER)
        assert db.get(AgentDelegation, digest(token)) is not None
        client.cookies.clear()
        assert (
            client.get("/api/v1/me", headers={"Cookie": f"{COOKIE_NAME}={token}"}).status_code
            == 401
        )
        revoke_delegations(db, negotiation_id)
        db.commit()
        with pytest.raises(HTTPException):
            verify_delegation(db, token, Audience.SELLER)


def test_expired_delegation(client, db_engine):
    user_id = UUID(register(client).json()["id"])
    with Session(db_engine) as db:
        token = issue_delegation(
            db, user_id=user_id, negotiation_id=uuid4(), actor=Role.BUYER, audience=Audience.BUYER
        )
        db.flush()
        db.get(AgentDelegation, digest(token)).expires_at = utc_now() - timedelta(seconds=1)
        db.commit()
        with pytest.raises(HTTPException) as exc:
            verify_delegation(db, token, Audience.BUYER)
        assert exc.value.status_code == 401


def test_concurrent_registration_postgres(client, db_engine):
    if db_engine.dialect.name != "postgresql":
        pytest.skip("Requires PostgreSQL concurrent transactions")
    from concurrent.futures import ThreadPoolExecutor

    def attempt():
        with TestClient(app, base_url="https://testserver") as other:
            return register(other).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(lambda _: attempt(), range(2))) == [201, 409]
    with Session(db_engine) as db:
        assert len(db.scalars(select(User)).all()) == 1
