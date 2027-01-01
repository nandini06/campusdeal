"""Catalog query implementation using a public-only listing projection.

PR-04 owns storage. Its adapter must supply an active-listing SQL selectable
with exactly the PublicListing columns (no private fields).
"""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from contracts.schemas import ListingPage, PublicListing


def public_listing_projection() -> Select:
    # Fail closed until PR-04 provides the agreed projection.
    raise HTTPException(503, "Marketplace listings are not available yet")


def search_listings(
    db: Session, projection: Select, q: str, category: str, limit: int, offset: int
) -> ListingPage:
    listing = projection.subquery()
    columns = [listing.c[name] for name in PublicListing.model_fields]
    query = select(*columns)
    if q:
        query = query.where(or_(
            listing.c.title.icontains(q, autoescape=True),
            listing.c.description.icontains(q, autoescape=True),
        ))
    if category:
        query = query.where(func.lower(listing.c.category) == category.lower())
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(listing.c.id).offset(offset).limit(limit)).mappings()
    return ListingPage(items=[PublicListing.model_validate(dict(row)) for row in rows], total=total)


def get_listing(db: Session, projection: Select, listing_id: UUID) -> PublicListing:
    listing = projection.subquery()
    columns = [listing.c[name] for name in PublicListing.model_fields]
    row = db.execute(select(*columns).where(listing.c.id == listing_id)).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Listing not found")
    return PublicListing.model_validate(dict(row))
