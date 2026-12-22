from fastapi.testclient import TestClient

from app.main import app


def test_health_and_version():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/version").json() == {"version": "dev"}


def test_crud_items(client):
    created = client.post("/items", json={"name": "widget", "description": "demo"})
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert created.json()["name"] == "widget"

    assert client.get(f"/items/{item_id}").json()["description"] == "demo"
    updated = client.put(
        f"/items/{item_id}",
        json={"name": "updated", "description": None},
    )
    assert updated.json()["name"] == "updated"
    assert client.get("/items").json()[0]["name"] == "updated"
    assert client.delete(f"/items/{item_id}").status_code == 204
    assert client.get(f"/items/{item_id}").status_code == 404


def test_preview_is_disabled_by_default():
    response = TestClient(app).get("/features/preview")
    assert response.status_code == 404
