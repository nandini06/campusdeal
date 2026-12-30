# Architecture

React/Vite -> FastAPI -> PostgreSQL. A deterministic coordinator owns negotiation state and schedules independent buyer and seller agents. Buyer agent discovers and invokes Buyer MCP + Marketplace MCP; seller agent uses Seller MCP + Marketplace MCP. Services use the official Python MCP SDK and Streamable HTTP, independently deployable. MCP tools delegate to the same authorized domain services as REST; they are not a second implementation of business rules. Agents use provider-independent structured outputs. No model can finalize a deal.

Private constraints reside behind role-specific authorization; only proposals and authorized summaries cross the coordinator. Authentication uses server-verified identities and scoped service delegation, not model-supplied user IDs. Natural-language instructions cannot relax hard constraints. Treat messages and listings as untrusted data. No secrets, private prompts, raw tool responses or chain-of-thought in shared traces.

Use PostgreSQL transactions, optimistic negotiation versions, idempotency keys and atomic listing reservation. SSE streams persisted, sanitized events with reconnect support. No payment processing, RAG, Kafka, Redis or Kubernetes in MVP.

PR-01 establishes contracts; downstream services are not implemented.
