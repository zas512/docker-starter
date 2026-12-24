# Docker starter

A small notes app with a browser UI, FastAPI and PostgreSQL. The point is the container setup: a multi-stage image, a non-root application process, separate networks, health checks and a persistent database volume.

```mermaid
flowchart LR
    Browser -->|localhost:8080| Web[FastAPI + HTML]
    Web -->|private data network| DB[(PostgreSQL)]
    DB --- Volume[(Named volume)]
```

## Run it

Requires Docker Engine or Docker Desktop with Linux containers, Compose v2 supporting `--wait`, Bash and Python 3. On Windows use WSL with Docker Desktop integration. No cloud account or API key is needed.

```sh
bash scripts/setup.sh
docker compose up --build --wait
python3 scripts/check.py smoke
```

Open [localhost:8080](http://localhost:8080) to save a note. API docs are at `/docs`. Change `APP_PORT` in `.env` if port 8080 is already in use; supply the corresponding `--url` to the check script.

```sh
docker compose ps
docker compose logs -f web db
docker compose down
docker compose up --wait
```

The final command starts the same database volume; notes remain. Use `docker compose down -v` **only** when you want to erase all lab data.

## What the files do

| File | Purpose |
|---|---|
| `Dockerfile` | Installs Python dependencies in a build stage and copies the virtual environment into a smaller runtime image. Runs the API as UID 10001. |
| `compose.yaml` | Defines networking, data storage, startup order, health and the runtime restrictions. |
| `.env.example` | Local port configuration, no credentials. |
| `postgres/01-init.sh` | Creates the notes schema and an application role with access to those tables, not database administration. |
| `scripts/setup.sh` | Generates two passwords once, and creates the local configuration. |
| `scripts/check.py` | Saves and retrieves notes over HTTP. |

The API listens on port 8080 inside the container. Only the local host can reach that port; PostgreSQL has no host port mapping. The API filesystem is read-only apart from temporary storage. The Compose secret files are readable inside the containers; their parent directory is private on the host. They are intentionally excluded from Git and the Docker build context.

## Use it with your own project

1. Keep the Dockerfile's build/runtime pattern, but replace the dependency install, copied source and start command with your application's equivalents.
2. Set the internal listening port and HTTP health check in the Dockerfile. Update the Compose port mapping if you change the internal port.
3. Implement separate liveness and readiness endpoints. Readiness should check required dependencies and return a non-2xx response when they cannot be used.
4. Replace the demonstration schema with your own migrations and restricted database role. Read the database credentials from the mounted secret files or use the equivalent secret manager in your environment.
5. Run `docker compose config -q`, build the image, then test startup, restart and a real application operation before deployment.

For a second independent local instance, reuse the same Compose file with a different project name and port:

```sh
docker compose --env-file examples/alternate.env -p notes-alt up --build --wait
python3 scripts/check.py smoke --url http://127.0.0.1:18082
docker compose --env-file examples/alternate.env -p notes-alt down -v
```

Both instances use the same local secret files, but project names isolate their networks and data volumes. The last command deletes only the alternate instance's data; omit `-v` to preserve it. Generate distinct secret files for separate real deployments.

The example uses Python; an Express or NestJS app can use the same Compose layout after replacing the Dockerfile and probes. For a frontend/backend split, add another service and publish only the entry point.

## Try a failure

```sh
bash scripts/outage-demo.sh
```

The script starts a separate throwaway Compose project on localhost:18080, saves a note, stops the database, and checks that the application still answers liveness while readiness and writes fail with 503. It starts the database again, verifies the saved note, recreates the containers (preserving the volume), and checks once more. The demo removes only its own containers, network and volume when it exits. Override `DEMO_PORT` if needed.

Read the [failure walkthrough](docs/outage.md) for manual diagnosis and recovery.

## Tests

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt httpx==0.28.1
python -m unittest discover -s tests -v
docker compose config -q
```

The included GitHub Actions workflow runs the unit tests and full outage drill on an Ubuntu runner. Unit tests use an in-memory store to exercise HTTP behavior. They are not PostgreSQL integration tests; run the smoke and outage scripts against Compose for that.

## Before using this in production

This is a working local reference, not a complete production deployment. Use a supported patch version or digest for base images, lock transitive dependencies, scan images, replace local secret files with managed secret storage, and run a tested migration and backup/restore process. Add TLS, authentication and authorization before exposing the API. The sample frontend and API intentionally have no user accounts.

See Docker's [multi-stage builds](https://docs.docker.com/build/building/multi-stage/), [secrets](https://docs.docker.com/compose/how-tos/use-secrets/) and [startup order](https://docs.docker.com/compose/how-tos/startup-order/) for the underlying mechanisms.
