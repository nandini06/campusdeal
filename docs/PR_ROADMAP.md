# Roadmap
Identifiers are roadmap IDs, not GitHub PR numbers. A = Nandini; B = collaborator.

| PR | Owner | Scope | Merge dependencies |
|---|---|---|---|
| 01 | A | Monorepo, contracts, CI, DB, design | none |
| 02 | B | Auth, profile, campus, seed users, login/register UI | 01 |
| 03 | A | Catalog, search, detail UI, buyer preferences/availability | 02; listing read integration with 04 |
| 04 | B | Listing CRUD, images, seller constraints, listing UI | 02 |
| 05 | A | Buyer MCP, reusable client, discovery, permissions and tests | 03,04 |
| 06 | B | Seller MCP, inventory, fulfillment and tests | 04 |
| 07 | A | Coordinator, persistence, turns, versions, deadlines, approvals | 03,04 |
| 08 | B | Shared Marketplace MCP, participant auth, retry-safe actions | 07 |
| 09 | A | Buyer agent, tools, structured decisions, privacy, tests | 05,07,08 |
| 10 | B | Seller agent, tools, structured decisions, privacy, tests | 06,07,08 |
| 11 | A | Start negotiation, SSE, chat, approvals, responsive room | 09,10 |
| 12 | B | Dashboard, deals, reservation, approval integration | 07,09,10 |
| 13 | A | Rule baseline, mediator, two agents; reproducible utility, agreement, privacy, cost, latency | 09,10 |
| 14 | B | Redacted traces, token/cost/latency, developer UI | 09,10 |
| 15 | A | E2E, concurrency, guardrails, failure recovery, Playwright | 11,12,13,14 |
| 16 | B | Deployment, CI, seed/demo, docs, README | 15 |

03 and 04 can develop against shared listing contract in parallel; merge 04 before the final catalog integration if needed. 07 and 08 can develop against agreed interfaces. MVP demo after 11 and 12. Each PR includes tests, limitations, and handoff notes; no automatic merges. Benchmark results must be measured, not invented.
