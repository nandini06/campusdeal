# CampusDeal

A campus marketplace with independent buyer and seller AI agents negotiating price and fulfillment through MCP. Both humans must approve the same agreement.

## Quick start
Copy .env.example to .env, then run `docker compose up --build`. Frontend: http://localhost:5173; API: http://localhost:8000/docs. Apply database migrations with `docker compose exec api alembic upgrade head`.

PR-02 adds registration, sign-in, sign-out and editable account profiles. PR-04 adds seller listing creation, editing, deletion, photos and private seller preferences. Sign in and use Sell or My listings. See [seller listing setup and integration](docs/SELLER_LISTINGS.md). Public catalog browsing is supplied by PR-03; negotiation and MCP services are not implemented yet. Run `docker compose exec -e ALLOW_DEV_SEED=true api python -m backend.scripts.seed_users` for opt-in development accounts; see [authentication](docs/AUTH.md) for credentials and security configuration. See [roadmap](docs/PR_ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [development](docs/DEVELOPMENT.md), [ownership](docs/OWNERSHIP.md) and [contracts](contracts/api.md).
