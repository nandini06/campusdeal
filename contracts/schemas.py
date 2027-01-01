from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)

Money = Annotated[int, Field(strict=True, ge=0, le=100_000_000)]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Role(StrEnum):
    BUYER = "buyer"
    SELLER = "seller"


class Status(StrEnum):
    CREATED = "CREATED"
    NEGOTIATING = "NEGOTIATING"
    OFFER_PROPOSED = "OFFER_PROPOSED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    DEADLOCKED = "DEADLOCKED"


class Fulfillment(StrEnum):
    PICKUP = "pickup"
    DELIVERY = "delivery"


class TimeWindow(Contract):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def ordered(self):
        if self.end <= self.start:
            raise ValueError("end must follow start")
        return self


class OfferTerms(Contract):
    price_cents: Money
    fulfillment: Fulfillment
    window: TimeWindow


class SubmitOffer(Contract):
    negotiation_id: UUID
    idempotency_key: UUID
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    terms: OfferTerms


class Offer(Contract):
    id: UUID
    negotiation_id: UUID
    proposer: Role
    terms: OfferTerms
    created_at: AwareDatetime


class Approval(Contract):
    offer_id: UUID
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    idempotency_key: UUID
    approve: Annotated[bool, Field(strict=True)]


class BuyerConstraints(Contract):
    preferred_price_cents: Money
    max_price_cents: Money
    allowed_fulfillment: Annotated[list[Fulfillment], Field(min_length=1)]
    availability: list[TimeWindow]
    instructions: str = ""

    @model_validator(mode="after")
    def budget(self):
        if self.preferred_price_cents > self.max_price_cents:
            raise ValueError("preferred price exceeds budget")
        return self


class SellerConstraints(Contract):
    minimum_price_cents: Money
    allowed_fulfillment: Annotated[list[Fulfillment], Field(min_length=1)]
    availability: Annotated[list[TimeWindow], Field(max_length=30)]
    instructions: Annotated[str, Field(max_length=2000)] = ""

    @model_validator(mode="after")
    def unique_fulfillment(self):
        if len(set(self.allowed_fulfillment)) != len(self.allowed_fulfillment):
            raise ValueError("fulfillment options must be unique")
        return self


class PublicListing(Contract):
    id: UUID
    seller_id: UUID
    title: str
    description: str
    asking_price_cents: Money
    category: str
    condition: str
    image_urls: list[str]
    fulfillment_options: list[Fulfillment]


class NegotiationView(Contract):
    id: UUID
    listing_id: UUID
    status: Status
    version: int
    round: int
    next_actor: Role | None = None
    current_offer: Offer | None = None


class ProposalDecision(Contract):
    negotiation_id: UUID
    offer_id: UUID
    expected_version: Annotated[int, Field(strict=True, ge=0)]
    idempotency_key: UUID


class ValidationResult(Contract):
    valid: bool
    reason_codes: list[str] = []


# Role remains a negotiation actor, not an account type.
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CampusName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Password = Annotated[SecretStr, Field(min_length=12, max_length=128)]


class RegisterRequest(Contract):
    email: EmailStr
    password: Password
    display_name: DisplayName
    campus: CampusName


class LoginRequest(Contract):
    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=1, max_length=128)]


class UserProfile(Contract):
    id: UUID
    email: EmailStr
    display_name: str
    campus: str
    is_operator: bool


class ProfileUpdate(Contract):
    display_name: DisplayName | None = None
    campus: CampusName | None = None

    @model_validator(mode="after")
    def nonempty_update(self):
        if not self.model_fields_set or any(
            getattr(self, name) is None for name in self.model_fields_set
        ):
            raise ValueError("provide a non-null display name or campus")
        return self


class ListingCategory(StrEnum):
    FURNITURE = "Furniture"
    ELECTRONICS = "Electronics"
    BOOKS = "Books"
    APPLIANCES = "Appliances"
    OTHER = "Other"


class ListingCondition(StrEnum):
    NEW = "New"
    LIKE_NEW = "Like new"
    GOOD = "Good"
    FAIR = "Fair"
    POOR = "Poor"


class ListingStatus(StrEnum):
    ACTIVE = "ACTIVE"
    RESERVED = "RESERVED"
    SOLD = "SOLD"
    DELETED = "DELETED"


ListingTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
ListingDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
]


class ListingCreate(Contract):
    title: ListingTitle
    description: ListingDescription
    asking_price_cents: Money
    category: ListingCategory
    condition: ListingCondition
    constraints: SellerConstraints

    @model_validator(mode="after")
    def valid_price(self):
        if self.constraints.minimum_price_cents > self.asking_price_cents:
            raise ValueError("minimum price must not exceed asking price")
        return self


class ListingUpdate(Contract):
    title: ListingTitle | None = None
    description: ListingDescription | None = None
    asking_price_cents: Money | None = None
    category: ListingCategory | None = None
    condition: ListingCondition | None = None
    constraints: SellerConstraints | None = None

    @model_validator(mode="after")
    def nonempty_update(self):
        if not self.model_fields_set or any(
            getattr(self, name) is None for name in self.model_fields_set
        ):
            raise ValueError("provide at least one non-null listing field")
        return self


class OwnedListing(PublicListing):
    status: ListingStatus
    constraints: SellerConstraints
    created_at: AwareDatetime
    updated_at: AwareDatetime
