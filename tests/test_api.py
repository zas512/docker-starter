import unittest
from fastapi.testclient import TestClient
from app.main import create_app

class MemoryNotes:
    def __init__(self):
        self.rows = []
        self.offline = False

    def ready(self):
        if self.offline:
            raise ConnectionError("test outage")

    def list(self):
        self.ready()
        return self.rows

    def create(self, text):
        self.ready()
        row = {"id": len(self.rows) + 1, "text": text}
        self.rows.append(row)
        return row

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryNotes()
        self.client = TestClient(create_app(self.store))

    def test_save_and_retrieve(self):
        response = self.client.post("/notes", json={"text": "A note"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.get("/notes").json(), [{"id": 1, "text": "A note"}])

    def test_input_validation(self):
        for text in ("", " ", "x" * 201):
            self.assertEqual(self.client.post("/notes", json={"text": text}).status_code, 422)
        self.assertEqual(self.store.rows, [])

    def test_outage_and_recovery(self):
        self.client.post("/notes", json={"text": "saved"})
        self.store.offline = True
        self.assertEqual(self.client.get("/healthz").status_code, 200)
        self.assertEqual(self.client.get("/readyz").status_code, 503)
        self.assertEqual(self.client.post("/notes", json={"text": "lost"}).status_code, 503)
        self.store.offline = False
        self.assertEqual(self.client.get("/readyz").status_code, 200)
        self.assertEqual(len(self.client.get("/notes").json()), 1)

    def test_frontend(self):
        self.assertEqual(self.client.get("/").status_code, 200)

if __name__ == "__main__":
    unittest.main()
