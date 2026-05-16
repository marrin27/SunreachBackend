"""Password hashing utilities for the application."""

import bcrypt


def hash_password(plain_password: str) -> str:
    """Hash a plain text password with bcrypt."""
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
