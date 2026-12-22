import re

from app.core import security


def test_password_hash_and_verify():
    hashed = security.hash_password("my-secret")
    assert security.verify_password("my-secret", hashed)
    assert not security.verify_password("wrong", hashed)
    assert not security.verify_password("any", None)


def test_access_and_refresh_tokens_roundtrip():
    token, jti, expires = security.create_access_token(user_id="u1", handle="h1")
    payload = security.decode_token(token, expected_type="access")
    assert payload["sub"] == "u1"
    assert payload["type"] == "access"
    assert payload["jti"] == jti

    rtoken, rjti, family, rexpires = security.create_refresh_token(user_id="u1")
    rpayload = security.decode_token(rtoken, expected_type="refresh")
    assert rpayload["familyId"] == family


def test_hash_refresh_token_format():
    sample = "refresh-token-xyz"
    h = security.hash_refresh_token(sample)
    # should be a 64 char hex
    assert re.fullmatch(r"[0-9a-f]{64}", h)
