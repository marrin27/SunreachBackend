"""Gunicorn worker configuration for the FastAPI application."""

import multiprocessing

# 2 × cores + 1 is the common Gunicorn worker formula.
workers = (multiprocessing.cpu_count() * 2) + 1

# Uvicorn ASGI worker class
worker_class = "uvicorn.workers.UvicornWorker"

bind = "0.0.0.0:8000"

# Keep connections alive with the client
keepalive = 5                 # s

# Hard timeout for worker requests
timeout = 60                  # s

# Extra grace time for workers to finish in-flight requests
graceful_timeout = 30         # s

# Load the app once for faster startup and lower memory use
preload_app = True

# Log to STDOUT/STDERR for Docker or system journals
accesslog = "-"
errorlog  = "-"
