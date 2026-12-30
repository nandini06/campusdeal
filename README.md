# CampusDeal

A campus marketplace with independent buyer and seller AI agents negotiating price and fulfillment through MCP. Both humans must approve the same agreement.

## Quick start
Copy .env.example to .env, then run `docker compose up --build`. Frontend: http://localhost:5173; API: http://localhost:8000/docs. Apply the initial migration with `docker compose exec api alembic upgrade head`.

PR-01 is scaffolding only: no authentication, listings, negotiation or MCP services are implemented yet. See [roadmap](docs/PR_ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [development](docs/DEVELOPMENT.md), [ownership](docs/OWNERSHIP.md) and [contracts](contracts/api.md).
