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

    async def login(self, payload, response):
        self.calls.append(("login", payload))
        response.set_cookie(
            key="refreshToken",
            value="refresh-token",
            httponly=True,
            secure=True,
            path="/api/v1/auth",
        )
        return {
            "accessToken": "access-token",
            "tokenType": "bearer",
            "expiresIn": 900,
            "user": PUBLIC_USER,
        }

    async def refresh(self, refresh_token, response):
        self.calls.append(("refresh", refresh_token))
        response.set_cookie(
            key="refreshToken",
            value="new-refresh-token",
            httponly=True,
            secure=True,
            path="/api/v1/auth",
        )
        return {
            "accessToken": "new-access-token",
            "tokenType": "bearer",
            "expiresIn": 900,
        }

    async def logout(self, refresh_token, response):
        self.calls.append(("logout", refresh_token))
        response.delete_cookie(key="refreshToken", path="/api/v1/auth")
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
    assert "refreshToken" not in body
    assert "refreshToken=refresh-token" in response.headers["set-cookie"]
    assert auth_service.calls[0][0] == "login"
    assert auth_service.calls[0][1].identifier == "reader@example.com"


def test_refresh_endpoint_delegates_to_auth_service(client):
    auth_service = FakeAuthService()
    client.app.dependency_overrides[get_auth_service] = lambda: auth_service
    client.cookies.set("refreshToken", "r" * 20, path="/api/v1/auth")

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    assert response.json()["accessToken"] == "new-access-token"
    assert "refreshToken" not in response.json()
    assert "refreshToken=new-refresh-token" in response.headers["set-cookie"]
    assert auth_service.calls[0][0] == "refresh"
    assert auth_service.calls[0][1] == "r" * 20


def test_logout_endpoint_delegates_to_auth_service(client):
    auth_service = FakeAuthService()
    client.app.dependency_overrides[get_auth_service] = lambda: auth_service
    client.cookies.set("refreshToken", "r" * 20, path="/api/v1/auth")

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 200
    assert response.json() == {"message": "Session closed."}
    assert "refreshToken=" in response.headers["set-cookie"]
    assert auth_service.calls[0][0] == "logout"
    assert auth_service.calls[0][1] == "r" * 20


def test_refresh_endpoint_requires_cookie(client):
    auth_service = FakeAuthService()
    client.app.dependency_overrides[get_auth_service] = lambda: auth_service

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401
    assert auth_service.calls == []


def test_me_endpoint_returns_current_public_user(client):
    client.app.dependency_overrides[get_current_public_user] = override_public_user

    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    assert response.json()["_id"] == "user-1"
