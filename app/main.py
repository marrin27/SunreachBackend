from fastapi import FastAPI,Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.configuraciones.general_config import get_settings
from app.middlewares.logs.logging import LoggingMiddleware
from app.middlewares.logs.errors import http_exception_handler, validation_exception_handler

from .services.firebase import init_firebase
from app.middlewares.BloqueoIP.anti_abuse import AbuseGuard, GuardConfig
from contextlib import asynccontextmanager
from app.database.db_async import _create_pool    # reutiliza lo que ya tienes
from app.services.rate_limit import limiter          # 1️⃣  ANTES de importar routers


settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = await _create_pool()
    yield
    app.state.db_pool.close()
    await app.state.db_pool.wait_closed()

app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(429, _rate_limit_exceeded_handler)

# Inicializar Firebase una sola vez
init_firebase()

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Anti-Abuso por IP
abuse_config = GuardConfig(
    window=settings.ABUSE_WINDOW,
    threshold=settings.ABUSE_THRESHOLD,
    base_ban=settings.ABUSE_BASE_BAN,
    ban_factor=settings.ABUSE_BAN_FACTOR,
)
app.add_middleware(AbuseGuard, config=abuse_config)

# Logging y manejo de errores
app.add_middleware(LoggingMiddleware)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
# Routers
app.include_router('[router de una api del directorio \"api\"]', prefix="/[prefijo_ruta]", tags=["etiqueta_ruta"])

@app.get("/healthz", tags=["health"])
async def healthz():
    """
    Endpoint de liveness: solo indica que el proceso está corriendo.
    """

@app.get("/readyz", tags=["health"])
async def readyz(request: Request):
    """
    Endpoint de readiness: prueba que la conexión a la base de datos funciona.
    """
    
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("[el main que tiene que correr]", host="[IP donde alberga]", port="[puerto donde sale]", reload=True)