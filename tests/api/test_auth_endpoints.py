from app.dependencies.auth import get_current_public_user
from app.dependencies.services import get_auth_service


PUBLIC_USER = {
    "_id": "user-1",
    "displayName": "Reader One",
    "handle": "@reader",
    "initials": "RO",
}


class FakeAuthService:
    def __init__(self):
        self.calls = []

    async def login(self, payload):
        self.calls.append(("login", payload))
        return {
            "accessToken": "access-token",
            "refreshToken": "refresh-token",
            "tokenType": "bearer",
            "expiresIn": 900,
            "refreshExpiresIn": 2592000,
            "user": PUBLIC_USER,
        }

    async def refresh(self, payload):
        self.calls.append(("refresh", payload))
        return {
            "accessToken": "new-access-token",
            "refreshToken": "new-refresh-token",
            "tokenType": "bearer",
            "expiresIn": 900,
            "refreshExpiresIn": 2592000,
        }

    async def logout(self, payload):
        self.calls.append(("logout", payload))
        return {"message": "Session closed."}


def override_public_user():
    return PUBLIC_USER


def test_login_endpoint_delegates_to_auth_service(client):
    auth_service = FakeAuthService()
    client.app.dependency_overrides[get_auth_service] = lambda: auth_service

    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "reader@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["accessToken"] == "access-token"
    assert body["user"]["_id"] == "user-1"
    assert auth_service.calls[0][0] == "login"
    assert auth_service.calls[0][1].identifier == "reader@example.com"


def test_refresh_endpoint_delegates_to_auth_service(client):
    auth_service = FakeAuthService()
    client.app.dependency_overrides[get_auth_service] = lambda: auth_service

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": "r" * 20},
    )

    assert response.status_code == 200
    assert response.json()["accessToken"] == "new-access-token"
    assert auth_service.calls[0][0] == "refresh"
    assert auth_service.calls[0][1].refreshToken == "r" * 20


def test_logout_endpoint_delegates_to_auth_service(client):
    auth_service = FakeAuthService()
    client.app.dependency_overrides[get_auth_service] = lambda: auth_service

    response = client.post(
        "/api/v1/auth/logout",
        json={"refreshToken": "r" * 20},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Session closed."}
    assert auth_service.calls[0][0] == "logout"


def test_me_endpoint_returns_current_public_user(client):
    client.app.dependency_overrides[get_current_public_user] = override_public_user

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["_id"] == "user-1"
