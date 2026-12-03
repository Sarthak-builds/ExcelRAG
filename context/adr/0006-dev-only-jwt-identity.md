---
status: accepted
---

# Identity: a dev-only JWT, signed by the app

User groups must come only from a verified token (`CLAUDE.md` §10). Phase 3 needs an uploader with a tenant and groups, before any real login exists (Phase 8 or later).

- The API checks `Authorization: Bearer <JWT>` (HS256, key `JWT_SECRET`) in `core/security.py`. The claims are `sub`, `tenant`, `groups`, `exp`.
- `POST /v1/dev/token` creates the tenant and the user and signs a token. The router is included **only when `ENV=dev`**. With `ENV=prod` the app refuses to start on the default secret.
- A request header such as `X-User` is not an option: the caller could write any group.

Consequences: a real identity provider replaces `/v1/dev/token` later; `verify_token` stays the same if the provider signs with a key we can verify.
