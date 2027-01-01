"""Seller-owned listing storage; public readers use the explicit projection."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.user import utc_now


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (
        CheckConstraint(
            "asking_price_cents BETWEEN 0 AND 100000000", name="ck_listing_asking_price"
        ),
        CheckConstraint(
            "minimum_price_cents >= 0 AND minimum_price_cents <= asking_price_cents",
            name="ck_listing_minimum_price",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'RESERVED', 'SOLD', 'DELETED')", name="ck_listing_status"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    seller_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(30), index=True)
    condition: Mapped[str] = mapped_column(String(20))
    asking_price_cents: Mapped[int] = mapped_column(Integer)
    minimum_price_cents: Mapped[int] = mapped_column(Integer)
    # One canonical set of allowed fulfillment options, also used in the public projection.
    fulfillment_options: Mapped[list[str]] = mapped_column(JSON)
    availability: Mapped[list[dict]] = mapped_column(JSON)
    instructions: Mapped[str] = mapped_column(Text)
    image_urls: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, server_default=func.now(), onupdate=utc_now
    )


class ListingImage(Base):
    __tablename__ = "listing_images"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    listing_id: Mapped[UUID] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    # Canonical, metadata-stripped JPEG, not original untrusted bytes.
    data: Mapped[bytes] = mapped_column(LargeBinary)
