---
status: accepted (2026-12-17)
supersedes: nothing. Amends the demo-mode rule "uploads are off in the public demo" (README, "Put the site online").
---

# Guest sandbox: try the product with your own file

## Decision
1. **Guest session.** In demo mode, `POST /v1/dev/guest` (no body; the body is never read) creates a guest: tenant `guest-<random>`, user `guest-<random>`, groups `["finance"]`. The server picks the id (never the caller). The token carries it like any other identity. A guest lasts `GUEST_TTL_HOURS` (24).
2. **Public samples (access rule change).** Sample workbooks get `is_public = true` (new column on `workbooks`, `chunks`, `workbook_tables`). The one access rule (`access/rule.py`) becomes: `(tenant_id = :tenant_id OR is_public) AND is_current AND access_groups && :groups`. The group check still applies to public rows. The three forms of the rule (SQL clause, ORM, in-memory) change together in that one file. Only the loader of samples can set `is_public`; no API route sets it.
3. **Uploads.** In demo mode an upload is allowed only for a guest token. The shared `demo` identity stays read-only. A guest upload always gets `access_groups = ["finance"]` (the form field is ignored) and `is_public = false`.
4. **Name clash.** An upload whose file name equals the name of a public workbook is refused (HTTP 409). This keeps SQL view names unique (`executor.py` creates one table per `view_name`).
5. **Limits (Medium, decided 2026-12-17).** 5 MB per file, 5 files per guest, 60 questions per hour per guest, 24 h life, an upload rate limit per IP, a cap on new guests per day. Limits come from `core/config.py`.
6. **Expiry.** `make purge-guests` (and a loop in the worker) deletes expired guest tenants: workbooks, chunks, tables, files on disk, threads, memories.

## Reasons
- The tenant filter already sits inside every SQL (BM25, vector, DuckDB views). A guest tenant reuses it: no second isolation mechanism.
- `versioning.publish()` retires the current version by `(tenant_id, name)`. A guest inside the `demo` tenant could replace a shared sample for all visitors. Own tenants remove that risk.
- Visitors want to see the product work at once (samples) and then try their own file.

## Limits
- This changes the security core (CLAUDE.md §10). The tests for the rule must show: guest A cannot read guest B; a guest can read public samples (and only samples); a restricted group of a sample is still hidden; no route can set `is_public`.
- Parsing untrusted files stays inside the worker container. The upload checks (size, type, magic bytes, zip bomb, defusedxml) stay as they are.
- The API process keeps the counters in memory (one API instance). A restart resets them.
- Not in scope: accounts, passwords, payment, more than one API instance.

## Considered
- Guests inside the `demo` tenant with a private group: no change to the rule, but the name clash with `publish()` replaces shared samples. Rejected unless `publish()` also learns an owner.
- Copy the samples into every guest tenant: no rule change, but each guest costs a full embedding run on a CPU. Rejected.
- Browser-only processing: the search, SQL and model work run in Python on the server. Rejected.
- Supabase for the files: it stores files but cannot run the processing, and `pg_search` (BM25) may be missing there. Rejected.

## Consequences
One Alembic migration (new column, default false). `access/rule.py`, `ingest/service.py`, `api/routers/dev_auth.py`, `workbooks.py`, config, a purge command and the frontend change. `architecture.md` (access section) and the glossary (guest, public workbook) change with the code.
