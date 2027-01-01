# REST v1
GET /api/v1/health and the PR-02 authentication routes are implemented. Remaining routes are integration contracts.
- B: POST /auth/register, POST /auth/login, POST /auth/logout, GET /me, PATCH /me; authenticated principal derived server-side.
- B: POST /listings, PATCH /listings/{id}, DELETE /listings/{id}, GET /me/listings; private seller constraints PUT/GET /me/listings/{id}/constraints.
- A: GET /listings?q=&category=&limit=&offset= (returns items: PublicListing[], total), GET /listings/{id}; GET/PUT /me/buyer-constraints (BuyerConstraints).
- A: POST /negotiations {listing_id}, GET /negotiations/{id} (NegotiationView), GET /negotiations/{id}/events (SSE), POST /negotiations/{id}/approval (Approval), POST /negotiations/{id}/cancel (version and idempotency key).
- B: GET /me/negotiations (NegotiationView[]), operational dashboard routes restricted to authorized operators.

All routes prefixed /api/v1. UUID IDs; JSON snake_case. Offer price includes all fees, no hidden delivery surcharge. 401 unauthenticated, 403 unauthorized, 404 absent, 409 stale version/conflict, 422 invalid input. Private fields never in PublicListing. SSE event IDs monotonic per negotiation; reconnect via Last-Event-ID; authorize subscription and redact payloads. Auth schemas are finalized in PR-02; finalize image upload in PR-04. Generate frontend types from implemented OpenAPI; no independent incompatible schema.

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


## Buyer and catalog (PR-03)
- GET /me/buyer-constraints: 200 BuyerConstraints or null (not set); authenticated, no-store.
- PUT /me/buyer-constraints: 200 BuyerConstraints; full replacement, same-origin auth, no-store.
- GET /listings: ListingPage; literal title/description search and exact category filter
  (case-insensitive), limit 1–100 defaults to 24, offset 0–100000 defaults to 0.
- GET /listings/{listing_id}: PublicListing, 404 if missing or not publicly active.
- Catalog currently returns 503 until PR-04 supplies the active public projection. No fake listings.
