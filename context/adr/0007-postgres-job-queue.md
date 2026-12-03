---
status: accepted
---

# Ingest jobs: a Postgres table with `SKIP LOCKED`, no Redis

Parsing and embedding take seconds to minutes, so `POST /v1/workbooks` answers 202 and a worker does the work.

- The queue is the table `ingest_jobs`. A worker takes one job with `SELECT ... FOR UPDATE SKIP LOCKED`, so two workers never take the same job and never wait for each other.
- A job has `attempts` (maximum 3). A failed job goes back to `queued` until the attempts are used, then `failed`. A job left `processing` for more than 10 minutes (a dead worker) can be taken again.
- The upload file is saved as `<UPLOAD_DIR>/<sha256><ext>`; the job holds the path.

Considered: Redis with a queue library. One more service to run and to secure, and no gain at this volume.
Consequence: if the volume grows, the queue code in `workers/queue.py` is the one place to replace.
