import os

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.skipif(
    not os.getenv("RUN_POSTGRES_INTEGRATION"),
    reason="Set RUN_POSTGRES_INTEGRATION=1 with PostgreSQL and Alembic ready",
)
def test_item_persists_through_postgres():
    with TestClient(app) as client:
        created = client.post("/items", json={"name": "postgres-integration"})
        assert created.status_code == 201
        item_id = created.json()["id"]
        assert client.get(f"/items/{item_id}").json()["name"] == "postgres-integration"
        assert client.delete(f"/items/{item_id}").status_code == 204
