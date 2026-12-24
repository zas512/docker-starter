"""Small notes API used to exercise the container setup."""
import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

log = logging.getLogger(__name__)
class NoteInput(BaseModel):
    text: str = Field(min_length=1, max_length=200)

class PostgresNotes:
    def connect(self):
        import psycopg
        password = Path(os.environ["DB_PASSWORD_FILE"]).read_text().strip()
        return psycopg.connect(
            host=os.environ.get("DB_HOST", "db"),
            port=int(os.environ.get("DB_PORT", "5432")),
            user=os.environ.get("DB_USER", "app"),
            dbname=os.environ.get("DB_NAME", "app"),
            password=password,
            connect_timeout=2,
            options="-c statement_timeout=3000",
        )

    def ready(self):
        with self.connect() as conn:
            conn.execute("SELECT 1 FROM notes LIMIT 1")

    def list(self):
        with self.connect() as conn:
            return [
                {"id": row[0], "text": row[1]}
                for row in conn.execute("SELECT id, text FROM notes ORDER BY id DESC LIMIT 100")
            ]

    def create(self, text):
        with self.connect() as conn:
            row = conn.execute(
                "INSERT INTO notes (text) VALUES (%s) RETURNING id, text", (text,)
            ).fetchone()
            return {"id": row[0], "text": row[1]}

def create_app(store=None):
    if store is None:
        store = PostgresNotes()
    api = FastAPI(title="Notes")

    def storage_call(operation, *args):
        try:
            return operation(*args)
        except Exception as exc:
            # Log the exception type, not credentials or raw DB messages.
            log.warning("Storage unavailable: %s", type(exc).__name__)
            raise HTTPException(503, "Storage unavailable") from None

    @api.get("/", include_in_schema=False)
    def index():
        return FileResponse(Path(__file__).with_name("index.html"))

    @api.get("/healthz")
    def health():
        return {"status": "ok"}

    @api.get("/readyz")
    def ready():
        storage_call(store.ready)
        return {"status": "ready"}

    @api.get("/notes")
    def list_notes():
        return storage_call(store.list)

    @api.post("/notes", status_code=201)
    def create_note(note: NoteInput):
        text = note.text.strip()
        if not text:
            raise HTTPException(422, "Note must not be blank")
        return storage_call(store.create, text)

    return api

app = create_app()
