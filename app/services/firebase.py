"""Firebase initialization helper for optional firebase-admin integration."""

import firebase_admin
from firebase_admin import credentials, initialize_app

from app.core.config import get_settings

settings = get_settings()

def init_firebase():
    """Initialize the default Firebase app once, if not already initialized."""
    if not settings.google_application_credentials:
        raise RuntimeError("GOOGLE_APPLICATION_CREDENTIALS is required when FIREBASE_ENABLED=true.")

    if not firebase_admin._apps:
        cred = credentials.Certificate(settings.google_application_credentials)
        initialize_app(cred)
    else:
        firebase_admin.get_app()
