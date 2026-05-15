# app/general_config.py
from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import EmailStr

class Settings(BaseSettings):
    # FastAPI / JWT
    SECRET_KEY: str
    OLD_SECRET_KEY: str
    NEW_SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15

    # Base de datos
    DB_HOST: str
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    DB_CHARSET: str = "utf8mb4"
    DB_PORT: int
    DB_POOL_MIN_SIZE: int
    DB_POOL_MAX_SIZE:int
    DB_POOL_TIMEOUT:int
    DB_POOL_RECYCLE: int = 3600  # tiempo en segundos

    # SMTP
    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USER: str
    SMTP_PASSWORD: str
    EMAIL_FROM: EmailStr

    #FIREBASE

    GOOGLE_APPLICATION_CREDENTIALS: str

    #BLOQUEO DE IP

    # Protección anti-abuso
    ABUSE_WINDOW: int = 60
    ABUSE_THRESHOLD: int = 5
    ABUSE_BASE_BAN: int = 300
    ABUSE_BAN_FACTOR: float = 2.0

    #SLOW API
    RATE_LIMIT: str

    class Config:
        env_file = "app/.env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
