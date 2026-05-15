import bcrypt

def hash_password(plain_password: str) -> str:
    """
    Hashea una contraseña usando bcrypt.
    """
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
