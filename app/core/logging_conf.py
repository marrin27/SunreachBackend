import logging, structlog, os
from logging.handlers import TimedRotatingFileHandler

# ── carpeta y handler de rotación diaria ─────────────────────────
os.makedirs("logs", exist_ok=True)
file_handler = TimedRotatingFileHandler(
    "logs/acciones.log", when="midnight", backupCount=7, encoding="utf-8"
)
file_handler.setFormatter(
    logging.Formatter("%(message)s")        # Structlog ya formatea a JSON
)

# ── Config global de logging + Structlog ─────────────────────────
logging.basicConfig(handlers=[file_handler], level=logging.INFO)

structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    processors=[
        structlog.contextvars.merge_contextvars,          # <-- request_id
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(ensure_ascii=False),
    ],
)
