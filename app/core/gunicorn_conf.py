# gunicorn_conf.py
import multiprocessing

# 2 × núcleos + 1  → regla habitual de Gunicorn
workers = (multiprocessing.cpu_count() * 2) + 1

# Uvicorn en modo worker ASGI
worker_class = "uvicorn.workers.UvicornWorker"

bind = "0.0.0.0:8000"

# Mantiene la conexión viva con el cliente
keepalive = 5                 # s

# --timeout mata el worker si la petición excede este límite duro
timeout = 60                  # s

# Tiempo extra para que el worker cierre peticiones en curso
graceful_timeout = 30         # s

# Carga la app una sola vez (menos RAM, arranque más rápido)
preload_app = True

# Logs a STDOUT/STDERR -» los recogerá Docker / journalctl
accesslog = "-"
errorlog  = "-"
