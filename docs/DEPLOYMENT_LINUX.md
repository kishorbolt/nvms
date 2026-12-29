# Linux Staging & Production Deployment — Notice Announcement Backend

## 1. Architecture Overview (Single-Instance Local Storage)

```text
Internet (HTTPS)
   └── Nginx or Caddy
         ├── /uploads/images/*  ──► Direct disk read (sendfile, ETag/304, immutable 24h)
         ├── /uploads/pdfs/*    ──► Direct disk read (sendfile, ETag/304, immutable 24h)
         ├── /api/v1/admin/auth/login ──► Shared rate limit (10r/m) ──► Gunicorn
         └── /api/v1/*, /health ──► Gunicorn (2–4 UvicornWorkers, :8000)
                                       ├── Short-lived public notice micro-cache (5s TTL)
                                       ├── Bounded DB semaphore + pool (<= PG max_connections)
                                       ├── Advisory-locked expiry & token-purge scheduler
                                       └── PostgreSQL
```

> **Multi-instance limitation:** Direct proxy offload via local disk (`/var/www/vnv/uploads`) works **only on a single VM/host** where Nginx/Caddy and Gunicorn share the same filesystem. Do **not** scale to multiple backend instances until durable object storage (S3 / Cloudflare R2 / Cloudinary) and a CDN are implemented and verified.

---

## 2. Worker & PostgreSQL Pool Sizing

Default PostgreSQL `max_connections` is **`100`**. Keep total app connections below that limit with **at least 20 headroom** for migrations, admin tools, and backups:

| Linux Host | `WEB_CONCURRENCY` | `DB_POOL_SIZE` | `DB_MAX_OVERFLOW` | Max App Conns | Headroom (PG=100) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 2 vCPU | `2` | `15` | `15` | `60` | `40` |
| 4 vCPU (recommended) | `4` | `10` | `10` | `80` | `20` |
| 8+ vCPU | `> 4` | Use **PgBouncer** (`transaction` pooling) | — | Pooled | Safe |

> **Do not** run multi-worker Uvicorn/Gunicorn on Windows; benchmark testing showed accept-socket contention and sporadic `ReadTimeout` errors on Windows multi-worker mode.

---

## 3. Running Gunicorn (Linux)

1. Install Gunicorn in the backend venv on Linux (`pip install gunicorn`).
2. Configure production `.env` (must satisfy `config.py` production guardrails):
   - `APP_ENV=production`
   - `DEBUG=false`
   - `JWT_SECRET_KEY=<64+ random characters>`
   - `CORS_ORIGINS=["https://your-school-domain.edu.in"]` (never `"*"`)
   - `UPLOAD_DIR=/var/www/vnv/uploads`
   - `DB_POOL_SIZE=10` and `DB_MAX_OVERFLOW=10` (for 4 workers)
   - `PUBLIC_NOTICE_CACHE_TTL_SECONDS=5` (0 disables micro-cache)
   - Optional: `MEDIA_PROXY_ACCEL_PREFIX=/_protected_uploads` only if routing `/uploads/*` through FastAPI with Nginx `X-Accel-Redirect` instead of direct Nginx `alias`.
3. Run migrations once before starting workers:
   ```bash
   cd /opt/vnv/backend
   .venv/bin/alembic upgrade head
   ```
4. Start Gunicorn using [gunicorn.conf.py](../backend/deploy/gunicorn.conf.py):
   ```bash
   .venv/bin/gunicorn -c deploy/gunicorn.conf.py main:app
   ```
5. Enable either [vnv-notice-api.conf](../backend/deploy/nginx/vnv-notice-api.conf) (Nginx) or [Caddyfile](../backend/deploy/caddy/Caddyfile) (Caddy), updating domain names and certificate paths.

---

## 4. Remaining Object Storage & Multi-Instance Requirements

`CloudinaryStorageProvider` in `backend/app/services/storage_service.py` is currently a placeholder stub. Before scaling beyond one server or running ephemeral containers:
1. Implement durable object storage (S3, Cloudflare R2, or Cloudinary) inside `BaseStorageProvider` (`save_bytes` + `delete_file`).
2. Serve uploaded images/PDFs from the object store's **CDN** domain with `immutable` caching.
3. Add a Redis-backed login rate limiter if running multiple proxy nodes (single-proxy Nginx `limit_req` covers all Gunicorn workers on one host).
4. Add a `password_changed_at` or `token_version` migration on `admins` if full multi-device JWT revocation on password change is required.
5. Configure automated daily `pg_dump` backups and uptime alerting on `GET /health` (expects HTTP `200`; returns `503` when DB is disconnected).

---

## 5. Exact Linux Staging Verification Plan & Commands

### Step 5.1 — Pre-Flight Checks (On Staging Server)
```bash
# OS, CPU, RAM
uname -a && nproc && free -h

# Verify PostgreSQL connection limit & staging DB identity (never run against prod!)
psql "$DATABASE_URL" -c "SELECT current_database(), version();" -c "SHOW max_connections;"

# Confirm migration revision
cd /opt/vnv/backend && .venv/bin/alembic current

# Confirm health check returns HTTP 200 (expects 503 when DB is unreachable)
curl -i https://staging-api.example.edu.in/health

# Validate reverse proxy config
sudo nginx -t            # Nginx
# OR: caddy validate --config /etc/caddy/Caddyfile

# Verify direct media offload, headers, ETag/304, and traversal blocking
IMG_URL="https://staging-api.example.edu.in/uploads/images/<known-staging-uuid>.jpg"
curl -sI "$IMG_URL" | grep -iE "HTTP/|content-type|cache-control|etag|x-content-type-options|content-security-policy|strict-transport"
ETAG=$(curl -sI "$IMG_URL" | awk -F': ' 'tolower($1)=="etag"{gsub(/\r/,"",$2); print $2}')
curl -s -o /dev/null -w "Conditional 304 status: %{http_code}\n" -H "If-None-Match: $ETAG" "$IMG_URL"
curl -s -o /dev/null -w "Traversal check (expect 400/404): %{http_code}\n" "https://staging-api.example.edu.in/uploads/images/..%2F..%2Fmain.py"
curl -s -o /dev/null -w "Bad ext check (expect 404): %{http_code}\n" "https://staging-api.example.edu.in/uploads/images/test.exe"

# Verify shared login rate limiting triggers HTTP 429 (safe bogus username, never real creds)
for i in $(seq 1 16); do
  curl -s -o /dev/null -w "req $i: %{http_code}\n" -X POST \
    -H "Content-Type: application/json" \
    -d '{"identifier":"ratelimit_probe_nonexistent","password":"not-a-real-password"}' \
    https://staging-api.example.edu.in/api/v1/admin/auth/login
done
```

### Step 5.2 — Load Tests (From a **Separate** Linux Load-Generator Machine)
Set staging credentials via environment variables only (never on CLI flags or in committed files). Ensure staging holds synthetic notices with **500 KB–2 MB** banner images and representative PDFs.

```bash
export STAGING_URL="https://staging-api.example.edu.in"
export STAGING_ADMIN_IDENTIFIER="<synthetic-staging-admin>"
export STAGING_ADMIN_PASSWORD="<read-from-secret-manager>"

# Run 1: Realistic browsing (2s mean think time, 50 -> 150 -> 300 -> 500 clients)
python3 scripts/load_test_notices.py \
  --base-url "$STAGING_URL" \
  --stages 50,150,300,500 \
  --reqs-per-client 6 \
  --think-ms 2000 \
  --export-json staging_realistic.json

# Run 2: Zero-think-time burst (50 -> 150 -> 300 -> 500 clients)
python3 scripts/load_test_notices.py \
  --base-url "$STAGING_URL" \
  --stages 50,150,300,500 \
  --reqs-per-client 4 \
  --think-ms 0 \
  --export-json staging_burst.json

# Run 3: Concurrent synthetic admin create / publish / delete under 100 public readers
python3 scripts/load_test_notices.py \
  --base-url "$STAGING_URL" \
  --stages 500 \
  --reqs-per-client 4 \
  --think-ms 2000 \
  --run-admin-write \
  --confirm-staging \
  --export-json staging_admin_write.json
```

### Step 5.3 — Acceptance Targets (Realistic `c=500` Run)
- Notice API `p95 < 500 ms`
- Cached image (`304`) `p95 < 100 ms`
- Admin API `p95 < 500 ms`
- `0` failed requests or unhandled server errors (`0.0%` error rate)

Record zero-think burst results separately and never treat staging results alone as a production SLA.
