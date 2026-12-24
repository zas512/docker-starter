#!/usr/bin/env python3
"""HTTP smoke check; no external Python packages required."""
import argparse
import json
import time
import urllib.error
import urllib.request
import uuid

def call(base, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(
        base + path, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = response.read()
            try:
                payload = json.loads(payload)
            except ValueError:
                pass
            return response.status, payload
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()

def wait_status(base, path, code, timeout=45):
    until = time.monotonic() + timeout
    while True:
        try:
            if call(base, path)[0] == code:
                return
        except (OSError, urllib.error.URLError):
            pass
        if time.monotonic() > until:
            raise SystemExit(f"{path} did not return {code} in {timeout}s")
        time.sleep(1)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["smoke", "unready", "ready", "verify"])
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--note")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    if args.command == "unready":
        wait_status(base, "/readyz", 503)
        assert call(base, "/healthz")[0] == 200
        assert call(base, "/notes", {"text": "must not save"})[0] == 503
        print("API alive; readiness and write correctly fail during outage")
    elif args.command == "ready":
        wait_status(base, "/readyz", 200)
        print("Database ready")
    elif args.command == "verify":
        if not args.note:
            parser.error("--note is required")
        wait_status(base, "/readyz", 200)
        status, notes = call(base, "/notes")
        assert status == 200 and any(row["text"] == args.note for row in notes)
        print("Previously saved note still exists")
    else:
        wait_status(base, "/readyz", 200)
        assert call(base, "/healthz")[0] == 200
        assert call(base, "/")[0] == 200
        assert call(base, "/notes", {"text": " "})[0] == 422
        note = args.note or f"smoke-{uuid.uuid4()}"
        code, result = call(base, "/notes", {"text": note})
        assert code == 201 and result["text"] == note
        status, notes = call(base, "/notes")
        assert status == 200 and any(row["text"] == note for row in notes)
        print("Saved and retrieved:", note)

if __name__ == "__main__":
    main()
