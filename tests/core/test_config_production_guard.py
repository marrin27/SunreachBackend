import pytest
from pydantic import ValidationError

from app.core.config import Settings

STRONG_SECRET = "a" * 64


def build_settings(**overrides) -> Settings:
    values = {
        "MONGO_URI": "mongodb://localhost:27017",
        "JWT_SECRET_KEY": STRONG_SECRET,
        "MINIO_ENDPOINT": "localhost:9000",
        "MINIO_ACCESS_KEY": "devuser",
        "MINIO_SECRET_KEY": "devpassword",
        "MINIO_BUCKET": "media",
        "DEBUG": "false",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_development_accepts_debug_and_a_short_secret():
    settings = build_settings(ENVIRONMENT="development", DEBUG="true", JWT_SECRET_KEY="short-dev")

    assert settings.debug is True
    assert not settings.is_production


def test_production_accepts_a_safe_configuration():
    settings = build_settings(ENVIRONMENT="production")

    assert settings.is_production


@pytest.mark.parametrize("environment", ["production", "prod", "PRODUCTION"])
def test_production_rejects_debug(environment):
    with pytest.raises(ValidationError, match="DEBUG must be false"):
        build_settings(ENVIRONMENT=environment, DEBUG="true")


def test_production_rejects_a_short_jwt_secret():
    with pytest.raises(ValidationError, match="at least 32 characters"):
        build_settings(ENVIRONMENT="production", JWT_SECRET_KEY="x" * 31)


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError, match="must not contain '\\*'"):
        build_settings(ENVIRONMENT="production", CORS_ALLOWED_ORIGINS="https://app.example,*")


def test_production_reports_every_problem_at_once():
    with pytest.raises(ValidationError) as error:
        build_settings(
            ENVIRONMENT="production",
            DEBUG="true",
            JWT_SECRET_KEY="short",
            CORS_ALLOWED_ORIGINS="*",
        )

    message = str(error.value)
    assert "DEBUG must be false" in message
    assert "at least 32 characters" in message
    assert "must not contain '*'" in message


@pytest.mark.parametrize(
    "secret", ["JWT_secret_key", "jwt_secret_key", "  JWT_SECRET_KEY  "]
)
@pytest.mark.parametrize("environment", ["development", "production"])
def test_example_jwt_secret_is_rejected_everywhere(secret, environment):
    with pytest.raises(ValidationError, match="example value"):
        build_settings(ENVIRONMENT=environment, JWT_SECRET_KEY=secret)
