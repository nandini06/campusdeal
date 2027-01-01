from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import Select

from backend.services.auth import CurrentPrincipal, SessionDependency
from backend.services.buyer import get_constraints, save_constraints
from backend.services.catalog import get_listing, public_listing_projection, search_listings
from contracts.schemas import BuyerConstraints, ListingPage, PublicListing

router = APIRouter(prefix="/api/v1", tags=["Buyer marketplace"])
Projection = Annotated[Select, Depends(public_listing_projection)]


@router.get("/listings", response_model=ListingPage)
def listings(
    db: SessionDependency,
    projection: Projection,
    q: Annotated[str, Query(max_length=120)] = "",
    category: Annotated[str, Query(max_length=60)] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 24,
    offset: Annotated[int, Query(ge=0, le=100000)] = 0,
):
    return search_listings(db, projection, q.strip(), category.strip(), limit, offset)


@router.get("/listings/{listing_id}", response_model=PublicListing)
def listing(listing_id: UUID, db: SessionDependency, projection: Projection):
    return get_listing(db, projection, listing_id)


@router.get("/me/buyer-constraints", response_model=BuyerConstraints | None)
def preferences(response: Response, db: SessionDependency, principal: CurrentPrincipal):
    response.headers["Cache-Control"] = "no-store"
    return get_constraints(db, principal.user_id)


@router.put("/me/buyer-constraints", response_model=BuyerConstraints)
def put_preferences(
    data: BuyerConstraints, response: Response, db: SessionDependency, principal: CurrentPrincipal
):
    response.headers["Cache-Control"] = "no-store"
    return save_constraints(db, principal.user_id, data)
