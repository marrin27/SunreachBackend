import pytest
from pydantic import ValidationError

from app.models.auth import LoginRequest, RefreshTokenRequest


def test_login_request_accepts_email_identifier():
    payload = LoginRequest(identifier="user@example.com", password="password123")

    assert payload.identifier == "user@example.com"


def test_login_request_keeps_handle_identifier():
    payload = LoginRequest(identifier="@Reporter", password="password123")

    assert payload.identifier == "@Reporter"


def test_login_request_rejects_invalid_email_identifier():
    with pytest.raises(ValidationError):
        LoginRequest(identifier="bad@email", password="password123")


def test_refresh_token_request_requires_non_trivial_token():
    with pytest.raises(ValidationError):
        RefreshTokenRequest(refreshToken="short")
