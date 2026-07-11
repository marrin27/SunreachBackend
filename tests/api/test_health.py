class FakeMongoAdmin:
    async def command(self, command: str):
        assert command == "ping"
        return {"ok": 1}


class FakeMongoClient:
    admin = FakeMongoAdmin()


def test_healthz(client):
    response = client.get("/api/v1/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "api",
    }


def test_readyz(client):
    client.app.state.mongo_client = FakeMongoClient()

    response = client.get("/api/v1/readyz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "mongodb",
    }
