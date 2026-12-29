# Development Status — V Nalini Vidyalaya School CMS

Last Updated: 2026-12-10

## Completed Phases

### Phase 1: Backend Foundation — COMPLETE
- Independent `backend/` directory with Python 3.9 virtual environment (`backend/.venv`).
- Environment-based configuration (`backend/app/core/config.py`) and `.gitignore` excluding `.env` and runtime uploads.
- SQLAlchemy 2.0 ORM models and Alembic initial migration (`0001_initial_schema`) verified against PostgreSQL 16.14 (`nalinividyalaya_db`).

### Phase 2: Backend Functionality — COMPLETE
- Administrator JWT authentication, `bcrypt` hashing, protected routes, and `jti` token revocation (`logout`).
- Complete Notice Board CRUD, publish/archive transitions, pinning, featuring, expiry filtering, category filtering, search, and pagination.
- Multipart image & PDF upload validation (extension, MIME type, binary verification, size limit, path-traversal protection) with pluggable `BaseStorageProvider` (`LocalStorageProvider` + `CloudinaryStorageProvider` stub).
- Dashboard summary & category breakdown endpoints.
- Idempotent seed script (`backend/scripts/seed_data.py`) and secure CLI admin creator (`backend/scripts/create_admin.py`).

### Phase 3: Backend Verification — COMPLETE
- `alembic upgrade head` executed cleanly on `nalinividyalaya_db` (`0001_initial_schema (head)`).
- `seed_data.py` executed twice idempotently (`8` categories, `1` school profile, `6` notices [5 published + 1 draft], `8` media files, `3` gallery items).
- Automated `pytest` suite executed against isolated `nalinividyalaya_db_test`: **10 passed, 0 failed, 0 skipped**.
- Verified `nalinividyalaya_db` remained isolated from test runs and `ecostream` was untouched.

### Phase 4 & 5: Temporary Frontend & API Integration — COMPLETE
- Independent `frontend/` React 18 + TypeScript + Vite + Tailwind CSS project created.
- Centralized API services (`apiClient.ts`, `authService.ts`, `noticeService.ts`, `mediaService.ts`, `dashboardService.ts`).
- 9 public pages (`Home`, `About Us`, `Academics`, `Infrastructure`, `Faculty`, `Gallery`, `Achievements`, `Notice Board`, `Contact Us`) connected to live `/api/v1/public/*` APIs.
- Separate protected admin panel (`/admin/login`, `/admin/dashboard`, `/admin/notices`, `/admin/notices/create`, `/admin/notices/edit/:id`, `/admin/media`) with Recharts analytics, multipart upload progress, draft/publish/archive/delete workflows.
- `tsc --noEmit && vite build` passed with zero errors.
- Live Chrome E2E verification passed for: public homepage (`/`), Notice Board (`/notices`) with category filtering, `"Holiday"` search, draft exclusion, featured image (`1200x675`), embedded PDF circular + download links, `/about`, `/gallery`, `/contact`, responsive `1024px+` desktop navbar, `390x844` mobile layout (`0px` horizontal overflow), and unauthenticated redirect from `/admin/dashboard` to `/admin/login`.

### Automatic Notice Expiry & Visibility Duration System — COMPLETE
- Added `NoticeStatus.EXPIRED` (`notice_status_enum`) and `visibility_duration_days` via Alembic migration `0002_notice_expiry_duration`.
- Added timezone-aware UTC storage and `Asia/Kolkata` display helpers (`backend/app/utils/datetime_utils.py`, `tzdata`).
- Implemented visibility presets (`1`, `3`, `7`, `15`, `30`, `60` days), custom expiry date/duration, and no-expiry support across notice creation, editing, and republishing (`PATCH /api/v1/admin/notices/{notice_id}/publish`).
- Added background `NoticeExpiryScheduler` (`backend/app/services/expiry_scheduler.py`) and manual `POST /api/v1/admin/notices/process-expired` endpoint.
- Full backend `pytest` suite (`test_api_comprehensive.py` + `test_notice_expiry.py`) passed: **15 passed, 0 failed, 0 skipped**.

### Notice Backend Reliability, Security & Concurrency Hardening — COMPLETE (2026-12-27)
- Verified against Python `3.12.10` and PostgreSQL `19.0` (isolated `nalinividyalaya_db_test` database).
- Fixed test DB safety guard (`sqlalchemy.engine.make_url()` + strict `*_test` enforcement in `backend/tests/conftest.py`).
- Fixed `NoticeUpdatePayload` whitespace stripping, added `remove_video_url`, blocked `PUT` publishing with past `expires_at`, validated notice fields before uploading media (with orphan cleanup on failure), prevented silent `Gallery` cascade on media deletion (`409`), escaped SQL `LIKE` wildcards, and aligned `dashboard`/`admin` `PUBLISHED` vs `EXPIRED` counts to be mutually exclusive.
- Eliminated a threadpool-vs-DB-pool deadlock discovered at `c=150` by replacing `BaseHTTPMiddleware` with pure ASGI `SecurityHeadersMiddleware` and using shared `Depends(get_db, scope="function", max_concurrency=...)`.
- Added chunked bounded upload reads, canonical Pillow image extensions, `DecompressionBombError` handling, `Path.is_relative_to()`, immutable image caching + `ETag`/`304`/`HEAD`, `503` readiness health checks, per-IP login rate limiting (`429`), active-JWT revocation on password change, PostgreSQL advisory locking + `revoked_tokens` purging in `NoticeExpiryScheduler`, production config guardrails, `COUNT(*) OVER()` single-query public listing, and cached `DISPLAY_TIMEZONE` handling.
- Full backend `pytest` suite (`test_api_comprehensive.py`, `test_notice_expiry.py`, `test_notice_reliability.py`): **27 passed, 0 failed, 1 Starlette deprecation warning**.
- Safe staged load test script added at `backend/scripts/load_test_notices.py` (strictly targets `*_test` DB + temp upload dir); measured `0%` error rate up to `500` concurrent users (`120.7 req/s`, `p50=766ms`, `p95=5068ms` with 2s think time on 1 worker sharing host CPU with Postgres & load client).

## Pending / Client Action Items
- Create local administrator credentials in `nalinividyalaya_db` via `scripts/create_admin.py` to test authenticated admin flows (`login -> create -> upload image/PDF -> publish -> edit -> delete`) live in the browser UI.
- Replace clearly marked `[Demonstration Content]` placeholders on portfolio pages with official V Nalini Vidyalaya content in the production frontend phase.
