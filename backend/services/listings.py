"""Listing lifecycle, owner-only constraints, and the shared public SQL projection."""

from datetime import UTC, datetime
from io import BytesIO
from uuid import UUID, uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from backend.models.listing import Listing, ListingImage
from contracts.schemas import (
    ListingCreate,
    ListingStatus,
    ListingUpdate,
    OwnedListing,
    PublicListing,
    SellerConstraints,
)

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGES = 5
MAX_PIXELS = 16_000_000


def public_listing_projection() -> Select:
    """PR-03 can directly use this selectable, with no private fields or duplicate ORM."""
    return select(*(getattr(Listing, field) for field in PublicListing.model_fields)).where(
        Listing.status == ListingStatus.ACTIVE
    )


def _utc(timestamp: datetime) -> datetime:
    # PostgreSQL always returns timezone-aware values; SQLite test adapter does not.
    return timestamp.replace(tzinfo=UTC) if timestamp.tzinfo is None else timestamp.astimezone(UTC)


def _constraints(listing: Listing) -> SellerConstraints:
    return SellerConstraints(
        minimum_price_cents=listing.minimum_price_cents,
        allowed_fulfillment=listing.fulfillment_options,
        availability=listing.availability,
        instructions=listing.instructions,
    )


def owner_view(listing: Listing) -> OwnedListing:
    return OwnedListing(
        **{field: getattr(listing, field) for field in PublicListing.model_fields},
        constraints=_constraints(listing),
        status=listing.status,
        created_at=_utc(listing.created_at),
        updated_at=_utc(listing.updated_at),
    )


def owned_listing(db: Session, seller_id: UUID, listing_id: UUID, *, lock: bool = False) -> Listing:
    # 404 for inaccessible IDs avoids confirming the existence of other users' private listings.
    stmt = select(Listing).where(
        Listing.id == listing_id,
        Listing.seller_id == seller_id,
        Listing.status != ListingStatus.DELETED,
    )
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    listing = db.scalar(stmt)
    if listing is None:
        raise HTTPException(404, "Listing not found")
    return listing


def active_owned_listing(db: Session, seller_id: UUID, listing_id: UUID) -> Listing:
    listing = owned_listing(db, seller_id, listing_id, lock=True)
    if listing.status != ListingStatus.ACTIVE:
        raise HTTPException(409, "Only active listings can be changed")
    return listing


def _apply_constraints(listing: Listing, constraints: SellerConstraints) -> None:
    if constraints.minimum_price_cents > listing.asking_price_cents:
        raise HTTPException(422, "Minimum price must not exceed asking price")
    listing.minimum_price_cents = constraints.minimum_price_cents
    listing.fulfillment_options = [option.value for option in constraints.allowed_fulfillment]
    listing.availability = [
        {"start": _utc(window.start).isoformat(), "end": _utc(window.end).isoformat()}
        for window in constraints.availability
    ]
    listing.instructions = constraints.instructions


def _save(db: Session, listing: Listing) -> OwnedListing:
    db.flush()
    result = owner_view(listing)
    db.commit()
    return result


def create_listing(db: Session, seller_id: UUID, data: ListingCreate) -> OwnedListing:
    listing = Listing(
        seller_id=seller_id,
        **data.model_dump(exclude={"constraints"}, mode="json"),
    )
    _apply_constraints(listing, data.constraints)
    db.add(listing)
    return _save(db, listing)


def my_listings(db: Session, seller_id: UUID) -> list[OwnedListing]:
    listings = db.scalars(
        select(Listing)
        .where(
            Listing.seller_id == seller_id,
            Listing.status != ListingStatus.DELETED,
        )
        .order_by(Listing.updated_at.desc(), Listing.id)
    )
    return [owner_view(listing) for listing in listings]


def update_listing(
    db: Session, seller_id: UUID, listing_id: UUID, data: ListingUpdate
) -> OwnedListing:
    listing = active_owned_listing(db, seller_id, listing_id)
    constraints = data.constraints or _constraints(listing)
    asking_price = (
        listing.asking_price_cents if data.asking_price_cents is None else data.asking_price_cents
    )
    if constraints.minimum_price_cents > asking_price:
        raise HTTPException(422, "Minimum price must not exceed asking price")
    for field, value in data.model_dump(
        exclude={"constraints"}, exclude_unset=True, mode="json"
    ).items():
        setattr(listing, field, value)
    _apply_constraints(listing, constraints)
    return _save(db, listing)


def delete_listing(db: Session, seller_id: UUID, listing_id: UUID) -> None:
    # Retry-safe soft deletion: preserve identity for future negotiation history.
    listing = db.scalar(
        select(Listing)
        .where(Listing.id == listing_id, Listing.seller_id == seller_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if listing is None:
        raise HTTPException(404, "Listing not found")
    if listing.status == ListingStatus.DELETED:
        return
    if listing.status != ListingStatus.ACTIVE:
        raise HTTPException(409, "Only active listings can be deleted")
    listing.status = ListingStatus.DELETED
    db.commit()


def get_seller_constraints(db: Session, seller_id: UUID, listing_id: UUID) -> SellerConstraints:
    return _constraints(owned_listing(db, seller_id, listing_id))


def save_seller_constraints(
    db: Session, seller_id: UUID, listing_id: UUID, data: SellerConstraints
) -> SellerConstraints:
    listing = active_owned_listing(db, seller_id, listing_id)
    _apply_constraints(listing, data)
    return _save(db, listing).constraints


def normalize_image(raw: bytes) -> bytes:
    """Decode actual image bytes, reject oversized/animated input and strip metadata."""
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Image must be between 1 byte and 5 MiB")
    try:
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as source:
            if source.width * source.height > MAX_PIXELS or getattr(source, "is_animated", False):
                raise HTTPException(422, "Image must be static and at most 16 megapixels")
            source.load()
            oriented = ImageOps.exif_transpose(source)
            oriented.thumbnail((1600, 1600))
            # Flatten transparency onto white; output is always a safe JPEG.
            rgba = oriented.convert("RGBA")
            rgb = Image.new("RGB", rgba.size, "white")
            rgb.paste(rgba, mask=rgba.getchannel("A"))
            output = BytesIO()
            rgb.save(output, format="JPEG", quality=85)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Upload a valid JPEG, PNG or WebP image") from exc


def image_url(image_id: UUID) -> str:
    return f"/api/v1/listing-images/{image_id}"


def add_image(db: Session, seller_id: UUID, listing_id: UUID, raw: bytes) -> OwnedListing:
    listing = active_owned_listing(db, seller_id, listing_id)
    if len(listing.image_urls) >= MAX_IMAGES:
        raise HTTPException(409, "A listing can have at most five photos")
    encoded = normalize_image(raw)
    image_id = uuid4()
    db.add(ListingImage(id=image_id, listing_id=listing.id, data=encoded))
    listing.image_urls = [*listing.image_urls, image_url(image_id)]
    return _save(db, listing)


def remove_image(db: Session, seller_id: UUID, listing_id: UUID, image_id: UUID) -> OwnedListing:
    listing = active_owned_listing(db, seller_id, listing_id)
    photo = db.scalar(
        select(ListingImage).where(
            ListingImage.id == image_id, ListingImage.listing_id == listing.id
        )
    )
    if photo is None:
        raise HTTPException(404, "Photo not found")
    db.delete(photo)
    listing.image_urls = [url for url in listing.image_urls if url != image_url(image_id)]
    return _save(db, listing)


def get_public_image(db: Session, image_id: UUID) -> bytes | None:
    return db.scalar(
        select(ListingImage.data)
        .join(Listing)
        .where(ListingImage.id == image_id, Listing.status == ListingStatus.ACTIVE)
    )


def get_owned_image(db: Session, seller_id: UUID, image_id: UUID) -> bytes | None:
    return db.scalar(
        select(ListingImage.data)
        .join(Listing)
        .where(
            ListingImage.id == image_id,
            Listing.seller_id == seller_id,
            Listing.status != ListingStatus.DELETED,
        )
    )
