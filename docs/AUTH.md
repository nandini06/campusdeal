# Authentication and accounts (PR-02)

## Local start

Follow README and apply `alembic upgrade head`. Navigate to `/register`, `/login`, or `/account` on the frontend. Registration signs the user in immediately. Sign out revokes the current session. The account screen edits display name and campus.

Optional development accounts (never seed production):

```sh
docker compose exec -e ALLOW_DEV_SEED=true api python -m backend.scripts.seed_users
```

Use `buyer@example.com` or `seller@example.com`, both with password `CampusDeal-demo-2027!`. These accounts are regular users, not exclusive buyer/seller roles. The script requires explicit opt-in and insecure-cookie development mode, does not reset existing passwords, and uses the normal password hashing path.

## HTTP authentication

- Argon2id password hashing (library's recommended defaults); password length 12–128 characters on registration. Email addresses are case-insensitive and unique across accounts.
- Browser session: 256-bit random opaque credential in a host-only, HttpOnly, SameSite=Strict cookie named `campusdeal_session` with a seven-day absolute expiry. Only the SHA-256 digest is persisted. The raw credential never appears in response JSON. Login or registration rotates the current session. Logout revokes it server-side.
- Production: HTTPS, `AUTH_COOKIE_SECURE=true` (default), same-origin UI and API, configure trusted reverse proxy/host; if TLS terminates upstream, `AUTH_ALLOWED_ORIGINS` can specify the exact public origin(s) for origin validation. Cross-site and same-site cross-origin browser write requests are denied. `AUTH_COOKIE_SECURE=false` is for local HTTP only.
- Authenticated mutations automatically enforce the browser-origin check when using the principal dependency. Register/login/logout also check the browser origin. Use the same dependency for future routes; no CORS is enabled.
- User UUID is derived from the verified session, never from a body, query parameter, or arbitrary header. `is_operator` is server-only and false for new accounts. The role-specific operator UI/API will come in PR-14.
- Registration and profile fields are validated; auth validation avoids reflecting raw request values. Do not log request bodies, cookies, password hashes, or delegation tokens.

## Developer A integration

```python
from backend.services.auth import CurrentPrincipal, SessionDependency

# Example signature for a future authenticated route:
# def browse_preferences(db: SessionDependency, principal: CurrentPrincipal):
#     ... derive ownership from principal.user_id
```

Use `User.id` as UUID FK in feature tables; get the shared ORM model from `backend.models.user`. Accounts can both buy and sell. `contracts.schemas.Role` describes the negotiation actor, not a user role. Do not accept actor/user identity in browser requests. Use `require_operator` for privileged routes.

React integration: `useAuth()` (from `frontend/src/features/auth/AuthProvider.tsx`) exposes the authenticated user, loading/error and auth actions; the existing app uses React Router. Add feature routes to the existing router. `apiRequest` uses same-origin credentials. Auth types are generated from implemented OpenAPI, not hand-maintained copies. With the Python environment active and frontend dependencies installed, run `cd frontend && npm run generate:api` when changing API schemas.

### Scoped agent delegation

The coordinator verifies negotiation participant membership and authority before calling the server-only `issue_delegation(db, user_id=..., negotiation_id=..., actor=..., audience=...)`. It may issue separate buyer/seller-role and marketplace credentials, each expiring after ten minutes. The coordinator commits its transaction before passing a raw credential directly to the intended service transport (never the model). MCP servers call `verify_delegation(db, token, Audience.BUYER|SELLER|MARKETPLACE)` on trusted transport credentials, enforce both `principal.negotiation_id` and `principal.user_id` against the actual resource and verify current negotiation membership/status. Role-specific servers cannot use another role's token. Call `revoke_delegations(db, negotiation_id)` on terminal/cancelled negotiations. Browser and agent tokens use separate storage and are not interchangeable. No HTTP issuance or agent approval endpoint exists.

This establishes the credential contract, not the coordinator or MCP protocol implementation. Those owners still need to connect these functions to their actual processes and maintain membership and turn enforcement.

## Checks

- `ruff check backend contracts tests`
- `pytest -q` uses SQLite unless `AUTH_TEST_DATABASE_URL` is set to a PostgreSQL test database. PostgreSQL tests use isolated temporary schemas.
- Against a disposable PostgreSQL database: `alembic upgrade head`, `alembic check`, `alembic downgrade base`.
- Frontend: `npm ci`, `npm run lint`, `npm run build`.
- With a disposable database migrated and `DATABASE_URL` exported (and the Python environment active): `cd frontend && npx playwright install chromium && npm run test:auth`. The test starts both services, covers desktop and mobile registration/profile/reload/logout/login, and creates unique test accounts. Do not run it against production.

## MVP boundaries and production requirements

Campus affiliation and email ownership are self-reported (email format validated, not verified). No password recovery, SSO, MFA, or email-change flow yet. Add campus/email verification and recovery if needed before public launch. Add deployment-level rate limiting/throttling for login and registration, monitoring without credentials, an expired-session/delegation cleanup job, HTTPS and security review before production. No public profile directory; user profile responses are self-only. This PR does not modify the negotiation state machine or implement buyer, seller, or catalog features.
