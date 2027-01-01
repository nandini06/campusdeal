# REST v1
GET /api/v1/health, PR-02 authentication and PR-04 seller listing routes are implemented. Other routes remain integration contracts.
- B: POST /auth/register, POST /auth/login, POST /auth/logout, GET /me, PATCH /me; authenticated principal derived server-side.
- B: POST /listings, PATCH /listings/{id}, DELETE /listings/{id}, GET /me/listings; private seller constraints PUT/GET /me/listings/{id}/constraints.
- A: GET /listings?q=&category=&limit=&offset= (returns items: PublicListing[], total), GET /listings/{id}; GET/PUT /me/buyer-constraints (BuyerConstraints).
- A: POST /negotiations {listing_id}, GET /negotiations/{id} (NegotiationView), GET /negotiations/{id}/events (SSE), POST /negotiations/{id}/approval (Approval), POST /negotiations/{id}/cancel (version and idempotency key).
- B: GET /me/negotiations (NegotiationView[]), operational dashboard routes restricted to authorized operators.

All routes prefixed /api/v1. UUID IDs; JSON snake_case. Offer price includes all fees, no hidden delivery surcharge. 401 unauthenticated, 403 unauthorized, 404 absent, 409 stale version/conflict, 422 invalid input. Private fields never in PublicListing. SSE event IDs monotonic per negotiation; reconnect via Last-Event-ID; authorize subscription and redact payloads. Auth schemas are finalized in PR-02; image upload is finalized in PR-04. Generate frontend types from implemented OpenAPI; no independent incompatible schema.

## Authentication (PR-02)
All request and response schemas are in `contracts/schemas.py`. Register and login return `UserProfile` plus a server-set HttpOnly session cookie. No bearer token is returned to the browser.
| Route | Request | Success |
|---|---|---|
| POST /auth/register | RegisterRequest (email, password, display_name, campus) | 201 UserProfile |
| POST /auth/login | LoginRequest (email, password) | 200 UserProfile |
| POST /auth/logout | None | 204; current session revoked (idempotent) |
| GET /me | Session cookie | 200 UserProfile |
| PATCH /me | ProfileUpdate (display_name and/or campus, non-null) | 200 UserProfile |

UserProfile contains id, email, display_name, campus, is_operator (read-only). Email and operator privileges cannot be changed by these endpoints. Authenticated routes use the server-verified session principal. Duplicate registration is 409, invalid credentials/session 401, disallowed origin 403, validation 422. Browser mutations use same-origin requests. See [auth handoff](../docs/AUTH.md) for session and server-only delegation details.

## Seller listing management (PR-04)
Use the auth cookie for all owner endpoints. Money is integer USD cents. Public catalog GET routes remain Developer A's responsibility.

| Route | Request | Success |
|---|---|---|
| POST /listings | ListingCreate | 201 OwnedListing |
| GET /me/listings | None | 200 OwnedListing[] (excludes deleted) |
| GET /me/listings/{id} | None | 200 OwnedListing |
| PATCH /listings/{id} | ListingUpdate | 200 OwnedListing |
| DELETE /listings/{id} | None | 204 soft deletion (owner retries safe) |
| GET /me/listings/{id}/constraints | None | 200 SellerConstraints |
| PUT /me/listings/{id}/constraints | SellerConstraints | 200 SellerConstraints |
| POST /listings/{id}/images | multipart/form-data, `file` | 201 OwnedListing |
| DELETE /listings/{id}/images/{image_id} | None | 200 OwnedListing |
| GET /listing-images/{image_id} | None | 200 image/jpeg for active public listings; owner-only for reserved/sold |

All routes remain under /api/v1. ListingCreate includes title, description, category, condition, asking_price_cents, constraints. ListingUpdate accepts the same fields partially, including optional full replacement of constraints so asking price and minimum can change atomically. Minimum cannot exceed asking price. Public fulfillment options are derived from the same allowed_fulfillment setting; availability and instructions stay private. Image URLs and identity/status are server-managed, not accepted in request bodies. OwnedListing adds private constraints, status and timestamps to PublicListing; never use it for public catalog responses. Missing or inaccessible owner resources return 404, immutable state/image limit returns 409, oversized upload returns 413, validation returns 422. See [listing handoff](../docs/SELLER_LISTINGS.md).
