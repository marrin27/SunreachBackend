from app.dependencies.services import get_user_service


class FakeUserService:
    async def list_featured_sources(self):
        return [
            {
                "id": "canonical-user-id",
                "handle": "@registered_handle",
                "displayName": "Registered user",
                "initials": "RU",
                "avatarUrl": None,
                "bio": "",
            }
        ]


def test_get_featured_sources_returns_registered_user_array(client):
    client.app.dependency_overrides[get_user_service] = lambda: FakeUserService()

    response = client.get("/api/v1/lists/featured-sources")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "canonical-user-id",
            "handle": "@registered_handle",
            "displayName": "Registered user",
            "initials": "RU",
            "avatarUrl": None,
            "bio": "",
        }
    ]
