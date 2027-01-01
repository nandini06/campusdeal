"""Explicitly opt-in local demo accounts. No password reset on repeat runs."""

import os

from sqlalchemy import select

from backend.database.session import session_factory
from backend.models.user import User
from backend.services.auth import create_user
from contracts.schemas import RegisterRequest


def main():
    if os.getenv("ALLOW_DEV_SEED") != "true" or os.getenv("AUTH_COOKIE_SECURE", "true") != "false":
        raise SystemExit("Development only: set ALLOW_DEV_SEED=true and AUTH_COOKIE_SECURE=false")
    with session_factory()() as db:
        for name, email in (
            ("Demo Buyer", "buyer@example.com"),
            ("Demo Seller", "seller@example.com"),
        ):
            if not db.scalar(select(User).where(User.email == email)):
                create_user(
                    db,
                    RegisterRequest(
                        email=email,
                        password="CampusDeal-demo-2027!",
                        display_name=name,
                        campus="University of Florida",
                    ),
                )
        db.commit()
    print("Development accounts ready (buyer@example.com, seller@example.com)")


if __name__ == "__main__":
    main()
