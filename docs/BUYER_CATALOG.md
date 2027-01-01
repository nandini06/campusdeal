# PR-03 buyer-side handoff (draft until PR-04 integration)

PR-02 authentication is reused. Buyer preferences are persisted per authenticated user in
`buyer_preferences`; GET returns null before setup; PUT replaces the full record.
No user UUID is accepted from the request. The service is reusable by PR-05 and PR-07
after their membership and delegation checks. Availability is timezone-aware; the form
explicitly uses UTC. An empty list is unconfigured; it is not permission to invent a window.

Catalog routes are public. Search is a literal case-insensitive title/description match,
category is case-insensitive exact, limit defaults to 24 (1–100), offset defaults to 0.
The read-only query selects only the existing PublicListing schema fields. PR-04 owns listing
storage and visibility. It must provide a SQLAlchemy Select with one row per active public
listing (including id, seller_id, title, description, asking_price_cents, category, condition,
image_urls and fulfillment_options). Exclude deleted, sold and non-public listings. A will wire
this into public_listing_projection after PR-04; there is no duplicate listing ORM or demo
catalog. Until then the API deliberately returns 503. Categories suggested: Furniture,
Electronics, Books, Appliances, Other; confirm canonical values with B. Seller names and
negotiation start are not available yet.

Parallel migrations: PR-03 adds revision 0003_buyer based on 0002. PR-04 should use a distinct
revision identifier, then the later merge must rebase its migration onto the earlier merged
head or explicitly merge heads. Never edit applied migrations. Both PRs need to register
their ORM imports in Alembic env.py and preserve the shared router.

Tests: pytest tests/test_buyer.py -q; ruff check backend contracts tests; regenerate API types,
npm run lint and npm run build. Run Alembic upgrade/check/downgrade on a disposable database.
Catalog tests use an isolated projection fixture; real listing integration is not tested yet.
