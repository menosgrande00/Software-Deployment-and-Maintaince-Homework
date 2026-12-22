import pytest

from app.main import app, notes


@pytest.fixture
def client():
    notes.clear()  # every test starts with no notes
    return app.test_client()


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_create_and_read_note(client):
    created = client.post("/notes", json={"title": "First", "content": "Hello"})
    assert created.status_code == 201

    note_id = created.get_json()["id"]
    assert client.get(f"/notes?id={note_id}").get_json()["title"] == "First"
    assert len(client.get("/notes").get_json()) == 1


def test_errors(client):
    assert client.post("/notes", json={"content": "no title"}).status_code == 400
    assert client.get("/notes?id=abc").status_code == 400
    assert client.get("/notes?id=999").status_code == 404
    assert client.get("/notes?fail=1").status_code == 500


def test_metrics(client):
    client.get("/notes")
    assert b"http_requests_total" in client.get("/metrics").data
