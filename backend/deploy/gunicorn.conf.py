"""Gunicorn production/staging configuration for V Nalini Vidyalaya Notice API (Linux).

Run from backend/:
    gunicorn -c deploy/gunicorn.conf.py main:app

Database connection pool math (CRITICAL):
- Default PostgreSQL max_connections = 100.
- Total app max connections = workers * (DB_POOL_SIZE + DB_MAX_OVERFLOW).
- Reserve at least 20 connections for migrations, pgAdmin/psql, health/monitoring, and backup jobs.
- Recommended Linux presets (without PgBouncer):
    * 2 workers (2 vCPU):  DB_POOL_SIZE=15, DB_MAX_OVERFLOW=15  -> max 60 conns (40 headroom)
    * 4 workers (4 vCPU):  DB_POOL_SIZE=10, DB_MAX_OVERFLOW=10  -> max 80 conns (20 headroom)
- For > 4 workers, place PgBouncer (transaction pooling) in front of PostgreSQL.
- Do NOT use multi-worker Uvicorn/Gunicorn on Windows (accept-socket contention observed).
"""

import multiprocessing
import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:8000")
worker_class = "uvicorn.workers.UvicornWorker"

# Cap default workers to 4 so default 10+10 pool settings stay within PG max_connections=100
_default_workers = min(4, max(2, multiprocessing.cpu_count()))
workers = int(os.getenv("WEB_CONCURRENCY", str(_default_workers)))

backlog = int(os.getenv("GUNICORN_BACKLOG", "2048"))
keepalive = int(os.getenv("GUNICORN_KEEPALIVE", "5"))
timeout = int(os.getenv("GUNICORN_TIMEOUT", "30"))
graceful_timeout = int(os.getenv("GUNICORN_GRACEFUL_TIMEOUT", "30"))

# Recycle workers periodically to avoid gradual memory growth
max_requests = int(os.getenv("GUNICORN_MAX_REQUESTS", "2000"))
max_requests_jitter = int(os.getenv("GUNICORN_MAX_REQUESTS_JITTER", "200"))

# Logging to stdout/stderr for systemd/container collection
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("LOG_LEVEL", "info")
forwarded_allow_ips = os.getenv("FORWARDED_ALLOW_IPS", "127.0.0.1")
