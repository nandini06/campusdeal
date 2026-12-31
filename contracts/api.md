# REST v1
Only GET /api/v1/health is implemented in PR-01. Proposed routes below are integration contracts.
- B: POST /auth/register, POST /auth/login, GET /me, PATCH /me; authenticated principal derived server-side.
- B: POST /listings, PATCH /listings/{id}, DELETE /listings/{id}, GET /me/listings; private seller constraints PUT/GET /me/listings/{id}/constraints.
- A: GET /listings?q=&category=&limit=&offset= (returns items: PublicListing[], total), GET /listings/{id}; GET/PUT /me/buyer-constraints (BuyerConstraints).
- A: POST /negotiations {listing_id}, GET /negotiations/{id} (NegotiationView), GET /negotiations/{id}/events (SSE), POST /negotiations/{id}/approval (Approval), POST /negotiations/{id}/cancel (version and idempotency key).
- B: GET /me/negotiations (NegotiationView[]), operational dashboard routes restricted to authorized operators.

All routes prefixed /api/v1. UUID IDs; JSON snake_case. Offer price includes all fees, no hidden delivery surcharge. 401 unauthenticated, 403 unauthorized, 404 absent, 409 stale version/conflict, 422 invalid input. Private fields never in PublicListing. SSE event IDs monotonic per negotiation; reconnect via Last-Event-ID; authorize subscription and redact payloads. Finalize precise auth/image-upload schemas in PR-02/04 before consumers integrate. Generate frontend types from implemented OpenAPI; no independent incompatible schema.
