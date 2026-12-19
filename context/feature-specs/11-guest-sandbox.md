# Spec 11: Guest sandbox ("Try with your file")

Status: APPROVED (2026-12-17), ADR-0012 accepted. 11.2 to 11.5 built.

Goal: a visitor of the public site can upload one of their own workbooks, ask questions about it and about the shared samples, and nothing of theirs is visible to anyone else. Files and data vanish after 24 hours.

## Concepts
Tenant isolation, least privilege, abuse limits (rate limits, quotas), data expiry. Slide: access control.

## Acceptance criteria
- A guest token has a server-made random tenant. The request cannot choose the id, tenant or groups (CLAUDE.md §10).
- Guest A never gets a row, chunk, table or thread of guest B (test, at the SQL level).
- A guest sees the public sample workbooks, and only those from other tenants. A restricted group of a sample is still hidden.
- No API route can set `is_public`.
- The shared `demo` identity cannot upload. A guest can. A guest upload ignores the `access_groups` form field.
- A file named like a public workbook is refused (409).
- Limits (Medium): 5 MB per file, 5 files, 60 questions per hour, 24 h life, upload limit per IP, new guests per day. Each refusal has a clear message the UI shows.
- Expiry deletes the whole guest: database rows, files on disk, threads, memories. It never touches public samples or other guests.
- The sample questions in the eval set keep their numbers (`make eval-gate` unchanged).

## Tasks (all AI, one per session, tests first)
### 11.1 Spec and ADR
This file and ADR-0012. Done when you approve both.
### 11.2 Access rule: `is_public`
Build: Alembic migration (`is_public boolean not null default false` on `workbooks`, `chunks`, `workbook_tables`), the three forms of the rule in `access/rule.py`, the sample loader sets the flag.
Tests: the three forms agree; guest sees public rows only from another tenant; group check still applies to public rows; BM25, vector and DuckDB catalog all use the clause (integration).
### 11.3 Guest token
Build: `POST /v1/dev/guest` (demo mode only, no body), random ids, `GUEST_TTL_HOURS`, `GUEST_MAX_NEW_PER_DAY`. BUILT 2026-12-17.
Tests: id is random and server-made; the body is ignored; the cap answers 429; outside demo mode the call is refused (403).
### 11.4 Upload for guests
Build: demo-mode rule "guest only", forced groups, file cap, size limit, name-clash 409, upload limit per IP.
Tests: demo identity refused; guest accepted; the form groups are ignored; sixth file refused; same name as a sample refused. BUILT 2026-12-17.
### 11.5 Question limit
Build: per-guest sliding window (60 per hour) on `/v1/query`; the shared demo user is counted by address. The MCP server is not on the public path (only `/v1` goes through the Worker), so it has no limit. BUILT 2026-12-18.
Tests: the 61st question answers 429 with a retry time; another guest is not affected.
### 11.6 Expiry
Build: `purge_guests` (service) , `make purge-guests`, a loop in the worker.
Tests: deletes an expired guest and its files; keeps a live guest, the samples and other tenants. BUILT 2026-12-19 (`guest_purge.py`, `thread.py` and `preferences.py` forget guest memory, `workers/guest_cleanup.py`, `make purge-guests`; migration 0005 adds `tenants.created_at`). Integration tests not yet run (Docker was down).
### 11.7 Frontend
Build: "Try with your file" on the landing page and in the workspace; guest token in `sessionStorage`; upload and status screen; messages for each limit; "your files vanish in 24 hours".
Tests: token handling and limit messages (vitest, fake fetch).
### 11.8 Docs
`architecture.md` access section, glossary (guest, public workbook), README ("Put the site online"), `docs.ts`, tracker.

## Decisions (2026-12-17)
1. Limits: Medium (5 MB, 5 files, 60 questions per hour, 24 h).
2. Guests can ask about samples and their own files (needs the access-rule change, ADR-0012 decision 2).
3. Guests live in their own tenant, not in `demo` (see ADR-0012, "Considered").

## Open
- Who loads the public samples today, and how (a script, or by hand with `DEMO_MODE=false`)? The loader must set `is_public`.
- Daily cap of new guests (suggested: 200).
