# Seller listings (PR-04)

## Run and test

Apply migrations with `docker compose exec api alembic upgrade head`. Sign in using an account or the development seed credentials in [AUTH.md](AUTH.md). Navigate to **Sell**, create a listing with its private minimum and preferences, then upload photos on the edit screen. **My listings** supports edit and confirmed deletion; only active listings are mutable. No fake marketplace records are seeded. Public browsing remains PR-03.

- `ruff check backend contracts tests`
- `pytest -q` (use `AUTH_TEST_DATABASE_URL` for PostgreSQL concurrency checks; without it, SQLite skips two PostgreSQL-only tests).
- Disposable PostgreSQL: `alembic upgrade head && alembic check && alembic downgrade base`.
- With the Python environment active: `cd frontend && npm ci && npm run generate:api && npm run lint && npm run build`.
- With disposable migrated DB, `DATABASE_URL` exported, and Playwright Chromium installed: `cd frontend && npx playwright test tests/seller.spec.ts` (desktop/mobile, real API). Tests create independent accounts and listings.

## Developer A integration

`backend.models.listing.Listing` is the single listing ORM table (UUID primary key, seller FK `users.id`). The canonical public-only selectable is:

```python
from backend.services.listings import public_listing_projection
```

Use it in PR-03's `backend/services/catalog.py` in place of the current fail-closed projection stub (import or delegate). It selects **exactly** PublicListing's nine columns, one row per ACTIVE listing; no private minimum, instructions, availability, status or internal image bytes are selected. It is directly compatible with PR-03's `search_listings` and `get_listing` query shape. Keep PR-03's search/read routes and buyer preference implementation. Replace the temporary 503 test with real listings; do not change public results to OwnedListing. Categories are exactly Furniture, Electronics, Books, Appliances, Other, matching PR-03. Conditions: New, Like new, Good, Fair, Poor.

Routes added to the existing React Router: `/sell`, `/my-listings`, `/my-listings/:id/edit`. Keep these and the Sell/My listings navigation alongside the buyer routes during rebase. The API wrapper supports FormData without manually setting a multipart boundary. Regenerate `frontend/src/services/api.generated.ts` from the combined backend rather than merging generated text by hand.

### Migration and shared-file handoff

PR-04 revision `0003_listing` depends on merged `0002`, while the outstanding PR-03 draft has `0003_buyer` also based on `0002`. Merge PR-04 first, then rebase the unapplied buyer migration's down_revision on `0003_listing` (or explicitly merge heads if already applied). Preserve BOTH ORM imports in Alembic env.py, BOTH routers in backend/main.py, BOTH sets of navigation/routes, buyer and seller schema additions, API docs, and both Playwright CI steps. Do not rewrite an applied migration. PR-03 continues to own the actual catalog adapter integration; neither its branch nor its public API was modified by PR-04. A read-only integration check loaded the existing PR-03 search/detail query functions and its ListingPage definition, used real PR-04 rows/projection in isolation (SQLite), and confirmed search/category filtering, detail lookup, private-field exclusion and hiding deleted listings. The full combined-branch CI remains PR-03 integration work.

## Seller data and security

`get_seller_constraints(db, seller_id, listing_id)` supplies the later Seller MCP service after transport delegation/negotiation ownership verification. All owner calls derive identity from CurrentPrincipal. No agent/user-supplied seller identifier is accepted in REST bodies. The private minimum and asking price are constrained in the DB; the same row stores public fulfillment options and private availability/instructions. An empty availability list is unconfigured, not permission to invent a window. Windows are entered in device-local time, normalized to UTC in storage; server rejects naive or reversed timestamps. Both prices can be changed atomically via PATCH with constraints.

Listings start ACTIVE; seller deletion is retry-safe soft deletion (DELETED), preserving IDs. RESERVED and SOLD are read-only to sellers and excluded from the public projection. PR-07/12 own the transition/atomic reservation workflow; they must use the same row lock/transaction, verify ACTIVE and revalidate exact constraints before reserving or completing. PR-04 does not reserve or sell items. All owner mutations lock the listing row in PostgreSQL (including image count and delete). Future coordinator changes must use compatible locks. Listing changes have no optimistic version yet; simultaneous valid owner edits are last-write-wins.

Images: at most five per listing, 5 MiB per upload, maximum 16 megapixels; static JPEG, PNG or WebP decoded by Pillow, resized to 1600px within aspect, flattened if transparent and re-encoded to metadata-free JPEG. Original files/filenames and arbitrary external URLs are not stored. Small binaries live in PostgreSQL for transactional image/URL updates; URLs are relative `/api/v1/listing-images/{uuid}`. Public access only while ACTIVE, authenticated owner access for RESERVED/SOLD, none for deleted; no-store prevents stale HTTP caching. The image removal endpoint deletes the image bytes, listing deletion retains them with the inaccessible historical listing. Before public deployment, add ingress request-body limits (multipart parsing occurs before per-file read), account-level quotas and a storage/retention policy. Database-backed photos are a deliberate simple MVP tradeoff; use an object-store adapter when volume warrants.

Initial listing creation and subsequent images are separate requests; if an upload fails, the listing remains saved and the user may retry that photo. No automatic retries of non-idempotent create/upload calls; user may create multiple similar listings. No catalog read routes, negotiation, AI agent or sale completion was added in this PR.
