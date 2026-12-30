# Ownership
A owns buyer preferences, public catalog read APIs, buyer agent/MCP, coordinator and negotiation persistence, negotiation UI, evaluations and integration tests.
B owns users/auth, listing tables and write APIs, seller constraints, seller agent/MCP, shared Marketplace MCP, dashboard, reservation transaction, traces and deployment.

B defines listing ORM model in PR-04; A consumes it without duplicating tables. A owns approval state transition, B implements reservation service in PR-12; completion must occur in one transaction. B owns auth principal/delegation contract implementation in PR-02. Shared contract changes require both developers' review. Migrations must have a single head; rebase before adding migration or merge heads explicitly. Do not edit already-applied migrations.
