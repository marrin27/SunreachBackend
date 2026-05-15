import firebase_admin
from firebase_admin import credentials, initialize_app
from app.configuraciones.general_config import get_settings

settings = get_settings()

def init_firebase():
    if not firebase_admin._apps:          # ➊ no hay ninguna app cargada
        cred = credentials.Certificate(settings.GOOGLE_APPLICATION_CREDENTIALS)
        initialize_app(cred)             # ➋ crea la app “default”
    else:
        # Opcional: recuperar la ya existente
        firebase_admin.get_app()         # devuelve la app default