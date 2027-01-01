"""Authentication and server-only credential issuance/verification."""

import hashlib
import os
import secrets
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request
from fastapi.security import APIKeyCookie
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database.session import get_session
from backend.models.user import AgentDelegation, AuthSession, User, utc_now
from contracts.schemas import ProfileUpdate, RegisterRequest, Role, UserProfile

COOKIE_NAME = "campusdeal_session"
SESSION_TTL = timedelta(days=7)
DELEGATION_TTL = timedelta(minutes=10)
hasher = PasswordHasher()
# Accounts that don't exist still incur a password verification operation.
_DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))
SessionDependency = Annotated[Session, Depends(get_session)]
CookieToken = Annotated[str | None, Depends(APIKeyCookie(name=COOKIE_NAME, auto_error=False))]


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    is_operator: bool


class Audience(StrEnum):
    BUYER = "buyer"
    SELLER = "seller"
    MARKETPLACE = "marketplace"


@dataclass(frozen=True)
class DelegatedPrincipal:
    user_id: UUID
    negotiation_id: UUID
    actor: Role
    audience: Audience


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def normalized_email(email: str) -> str:
    normalized = email.casefold()
    if len(normalized) > 254:
        raise HTTPException(422, "Email address is too long")
    return normalized


def profile(user: User) -> UserProfile:
    return UserProfile(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        campus=user.campus,
        is_operator=user.is_operator,
    )


def create_user(db: Session, data: RegisterRequest) -> User:
    user = User(
        email=normalized_email(data.email),
        display_name=data.display_name,
        campus=data.campus,
        password_hash=hasher.hash(data.password.get_secret_value()),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        # The unique email constraint also resolves concurrent registration.
        if db.scalar(select(User.id).where(User.email == normalized_email(data.email))):
            raise HTTPException(409, "An account with this email already exists") from exc
        raise
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == normalized_email(email)))
    try:
        valid = hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except VerificationError:
        valid = False
    if not user or not valid:
        raise HTTPException(401, "Invalid email or password")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(password)
    return user


def create_session(db: Session, user: User, previous_token: str | None = None) -> str:
    if previous_token:
        revoke_session(db, previous_token)
    token = secrets.token_urlsafe(32)
    db.add(
        AuthSession(token_hash=digest(token), user_id=user.id, expires_at=utc_now() + SESSION_TTL)
    )
    return token


def revoke_session(db: Session, token: str) -> None:
    db.execute(delete(AuthSession).where(AuthSession.token_hash == digest(token)))


def sign_in(db: Session, user: User, previous_token: str | None) -> tuple[UserProfile, str]:
    token = create_session(db, user, previous_token)
    result = profile(user)
    db.commit()
    return result, token


def sign_out(db: Session, token: str | None) -> None:
    if token:
        revoke_session(db, token)
        db.commit()


def get_user(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Authentication required")
    return user


def update_profile(db: Session, user_id: UUID, data: ProfileUpdate) -> UserProfile:
    user = get_user(db, user_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    result = profile(user)
    db.commit()
    return result


def current_principal(request: Request, db: SessionDependency, token: CookieToken) -> Principal:
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        verify_browser_origin(request)
    user = None
    if token:
        user = db.scalar(
            select(User)
            .join(AuthSession)
            .where(
                AuthSession.token_hash == digest(token),
                AuthSession.expires_at > utc_now(),
            )
        )
    if user is None:
        raise HTTPException(401, "Authentication required")
    return Principal(user.id, user.is_operator)


CurrentPrincipal = Annotated[Principal, Depends(current_principal)]


def require_operator(principal: CurrentPrincipal) -> Principal:
    if not principal.is_operator:
        raise HTTPException(403, "Operator access required")
    return principal


def cookie_secure() -> bool:
    return os.getenv("AUTH_COOKIE_SECURE", "true").lower() != "false"


def verify_browser_origin(request: Request) -> None:
    """Same-origin browser mutations; non-browser clients may omit Origin."""
    if request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}:
        raise HTTPException(403, "Cross-origin request denied")
    origin = request.headers.get("origin")
    allowed = {str(request.base_url).rstrip("/")}
    allowed.update(x.strip() for x in os.getenv("AUTH_ALLOWED_ORIGINS", "").split(",") if x.strip())
    if origin is not None and origin not in allowed:
        raise HTTPException(403, "Cross-origin request denied")


def issue_delegation(
    db: Session,
    *,
    user_id: UUID,
    negotiation_id: UUID,
    actor: Role,
    audience: Audience,
) -> str:
    """Trusted coordinator only. Caller must first verify actor membership and authorization.

    One audience per short-lived token. No public issuance endpoint and no human session scope.
    The coordinator owns the transaction and negotiation-level revocation.
    """
    actor, audience = Role(actor), Audience(audience)
    if audience != Audience.MARKETPLACE and audience.value != actor.value:
        raise HTTPException(403, "Delegation audience denied")
    if db.get(User, user_id) is None:
        raise HTTPException(404, "Account not found")
    token = secrets.token_urlsafe(32)
    db.add(
        AgentDelegation(
            token_hash=digest(token),
            user_id=user_id,
            negotiation_id=negotiation_id,
            actor=actor.value,
            audience=audience.value,
            expires_at=utc_now() + DELEGATION_TTL,
        )
    )
    return token


def verify_delegation(db: Session, token: str, audience: Audience) -> DelegatedPrincipal:
    """MCP transport supplies verified credential; compare tool context to this principal."""
    if not token:
        raise HTTPException(401, "Delegation required")
    delegation = db.scalar(
        select(AgentDelegation).where(
            AgentDelegation.token_hash == digest(token),
            AgentDelegation.expires_at > utc_now(),
        )
    )
    if delegation is None:
        raise HTTPException(401, "Invalid or expired delegation")
    if delegation.audience != Audience(audience).value:
        raise HTTPException(403, "Delegation audience denied")
    return DelegatedPrincipal(
        delegation.user_id,
        delegation.negotiation_id,
        Role(delegation.actor),
        Audience(delegation.audience),
    )


def revoke_delegations(db: Session, negotiation_id: UUID) -> None:
    db.execute(delete(AgentDelegation).where(AgentDelegation.negotiation_id == negotiation_id))
