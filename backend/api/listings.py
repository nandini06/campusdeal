from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response, UploadFile

from backend.services import listings as service
from backend.services.auth import (
    CookieToken,
    CurrentPrincipal,
    SessionDependency,
    current_principal,
)
from contracts.schemas import ListingCreate, ListingUpdate, OwnedListing, SellerConstraints

router = APIRouter(prefix="/api/v1", tags=["Seller listings"])


def private(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@router.post("/listings", response_model=OwnedListing, status_code=201)
def create(
    data: ListingCreate, response: Response, db: SessionDependency, principal: CurrentPrincipal
):
    private(response)
    return service.create_listing(db, principal.user_id, data)


@router.get("/me/listings", response_model=list[OwnedListing])
def mine(response: Response, db: SessionDependency, principal: CurrentPrincipal):
    private(response)
    return service.my_listings(db, principal.user_id)


@router.get("/me/listings/{listing_id}", response_model=OwnedListing)
def get_owned(
    listing_id: UUID, response: Response, db: SessionDependency, principal: CurrentPrincipal
):
    private(response)
    return service.owner_view(service.owned_listing(db, principal.user_id, listing_id))


@router.patch("/listings/{listing_id}", response_model=OwnedListing)
def update(
    listing_id: UUID,
    data: ListingUpdate,
    response: Response,
    db: SessionDependency,
    principal: CurrentPrincipal,
):
    private(response)
    return service.update_listing(db, principal.user_id, listing_id, data)


@router.delete("/listings/{listing_id}", status_code=204)
def delete(listing_id: UUID, db: SessionDependency, principal: CurrentPrincipal):
    service.delete_listing(db, principal.user_id, listing_id)
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@router.get("/me/listings/{listing_id}/constraints", response_model=SellerConstraints)
def get_constraints(
    listing_id: UUID, response: Response, db: SessionDependency, principal: CurrentPrincipal
):
    private(response)
    return service.get_seller_constraints(db, principal.user_id, listing_id)


@router.put("/me/listings/{listing_id}/constraints", response_model=SellerConstraints)
def put_constraints(
    listing_id: UUID,
    data: SellerConstraints,
    response: Response,
    db: SessionDependency,
    principal: CurrentPrincipal,
):
    private(response)
    return service.save_seller_constraints(db, principal.user_id, listing_id, data)


@router.post("/listings/{listing_id}/images", response_model=OwnedListing, status_code=201)
def upload(
    listing_id: UUID,
    file: UploadFile,
    response: Response,
    db: SessionDependency,
    principal: CurrentPrincipal,
):
    private(response)
    # Limit reads independently of the submitted filename or Content-Type.
    return service.add_image(
        db, principal.user_id, listing_id, file.file.read(service.MAX_IMAGE_BYTES + 1)
    )


@router.delete("/listings/{listing_id}/images/{image_id}", response_model=OwnedListing)
def remove(
    listing_id: UUID,
    image_id: UUID,
    response: Response,
    db: SessionDependency,
    principal: CurrentPrincipal,
):
    private(response)
    return service.remove_image(db, principal.user_id, listing_id, image_id)


@router.get(
    "/listing-images/{image_id}",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}},
)
def image(image_id: UUID, request: Request, db: SessionDependency, token: CookieToken):
    data = service.get_public_image(db, image_id)
    if data is None and token:
        try:
            principal = current_principal(request, db, token)
        except HTTPException as exc:
            if exc.status_code != 401:
                raise
        else:
            data = service.get_owned_image(db, principal.user_id, image_id)
    if data is None:
        raise HTTPException(404, "Photo not found")
    # No public caching: reservation/deletion must hide the image on subsequent requests.
    return Response(
        data,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
