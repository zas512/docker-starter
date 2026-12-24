# Database outage

Use the isolated `scripts/outage-demo.sh` for repeatable testing. The following commands are for a disposable lab only.

1. On a healthy lab, save a note using the UI. Check `curl -i http://127.0.0.1:8080/readyz`.
2. Run `docker compose stop db`. Liveness at `/healthz` should remain HTTP 200; readiness at `/readyz` and requests to `/notes` become HTTP 503. The API logs only the exception type, not SQL or credentials.
3. Inspect `docker compose ps` and `docker compose logs web db`. A missing database does not mean that the application image is broken.
4. Run `docker compose start db` and wait for `python3 scripts/check.py ready`. Previously saved notes should reappear. A failed write is not reported as successful.
5. Recreate the stack with `docker compose down && docker compose up --wait` and confirm the data remains.

The schema initializer is executed by the PostgreSQL image only when the persistent data directory is first created. Do not delete a live volume to apply schema changes or rotate passwords. Use a migration and an explicit role password change with a backup.
