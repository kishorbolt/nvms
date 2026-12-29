# API Documentation — V Nalini Vidyalaya School CMS

Base URL (local development): `http://localhost:8000`  
API Version Prefix: `/api/v1`  
Interactive Swagger UI: `/docs` | OpenAPI JSON: `/openapi.json`  
Health Check: `GET /health`

---

## Authentication

Protected administrator endpoints require a Bearer JWT token in the `Authorization` header:

```http
Authorization: Bearer <access_token>
```

Tokens include a unique `jti` claim. Calling `POST /api/v1/admin/auth/logout` revokes the token server-side in PostgreSQL (`revoked_tokens`).

---

## 1. System Health

### `GET /health`
- **Auth**: None
- **Response (`200 OK` when connected, `503 Service Unavailable` when disconnected)**:
```json
{
  "status": "ok",
  "database": "connected",
  "version": "1.0.0"
}
```

---

## 2. Public Endpoints (`/api/v1/public`)

All public endpoints are read-only and require **no authentication**. Only `PUBLISHED` notices where `published_at <= now` (or `null`) and `expires_at > now` (or `null`) are returned. `DRAFT`, `EXPIRED`, `ARCHIVED`, and overdue notices (`expires_at <= now`) are never exposed.

### Timezone & Expiry Lifecycle
- **Storage**: All timestamps (`published_at`, `expires_at`, `created_at`, `updated_at`) are stored in PostgreSQL as timezone-aware **UTC** (`TIMESTAMPTZ`).
- **Display**: Notice responses include `display_timezone: "Asia/Kolkata"`, ISO-8601 IST fields (`published_at_ist`, `expires_at_ist`), and formatted strings (`published_at_display`, `expires_at_display`).
- **Lifecycle**: `DRAFT` → `PUBLISHED` → (background scheduler or manual sweep once `expires_at <= now`) → `EXPIRED` → (republish with new duration/expiry) → `PUBLISHED`, or manual `ARCHIVED`.

### `GET /api/v1/public/notices`
List active published notices (ordered by `is_pinned DESC`, `published_at DESC`).

- **Query Parameters**:
  - `page` (int, default `1`, min `1`)
  - `page_size` (int, default `12`, min `1`, max `50`)
  - `category_slug` (string, optional)
  - `category_id` (UUID, optional)
  - `search` (string, optional, matches title or description case-insensitively)
  - `pinned_only` (bool, default `false`)
- **Response (`200 OK`)**:
```json
{
  "items": [
    {
      "id": "uuid",
      "title": "string",
      "slug": "string",
      "description": "string",
      "category": {
        "id": "uuid",
        "name": "Circulars",
        "slug": "circulars",
        "description": "string",
        "display_order": 7,
        "is_active": true
      },
      "featured_image": {
        "id": "uuid",
        "original_filename": "banner.png",
        "mime_type": "image/png",
        "file_size": 24512,
        "media_type": "IMAGE",
        "storage_provider": "local",
        "public_url": "/uploads/images/<uuid>.png",
        "width": 1200,
        "height": 675,
        "created_at": "2026-12-09T12:00:00Z"
      },
      "pdf_attachment": {
        "id": "uuid",
        "original_filename": "circular.pdf",
        "mime_type": "application/pdf",
        "file_size": 18240,
        "media_type": "PDF",
        "storage_provider": "local",
        "public_url": "/uploads/pdfs/<uuid>.pdf",
        "width": null,
        "height": null,
        "created_at": "2026-12-09T12:00:00Z"
      },
      "video_url": "https://www.youtube.com/watch?v=...",
      "published_at": "2026-12-09T12:00:00Z",
      "visibility_duration_days": 90,
      "expires_at": "2027-03-09T12:00:00Z",
      "display_timezone": "Asia/Kolkata",
      "published_at_ist": "2026-12-09T17:30:00+05:30",
      "expires_at_ist": "2027-03-09T17:30:00+05:30",
      "published_at_display": "09 Dec 2026, 05:30 PM IST",
      "expires_at_display": "09 Mar 2027, 05:30 PM IST",
      "is_pinned": true,
      "is_featured": true,
      "created_at": "2026-12-09T12:00:00Z",
      "updated_at": "2026-12-09T12:00:00Z"
    }
  ],
  "meta": {
    "page": 1,
    "page_size": 12,
    "total_items": 5,
    "total_pages": 1,
    "has_next": false,
    "has_prev": false
  }
}
```

### `GET /api/v1/public/notices/featured`
List featured and pinned active notices for homepage highlights.
- **Query Parameters**: `limit` (int, default `6`, max `20`)
- **Response (`200 OK`)**: Array of `NoticePublicResponse`.

### `GET /api/v1/public/notices/categories`
List active notice categories with counts of currently visible published notices.
- **Response (`200 OK`)**: Array of categories including `published_notice_count`.

### `GET /api/v1/public/notices/{notice_id}`
Retrieve a single active published notice by UUID.
- **Response (`200 OK`)**: `NoticePublicResponse`
- **Errors**: `404 Not Found` if draft, archived, expired, or missing.

### `GET /api/v1/public/school-profile`
Retrieve institutional profile metadata from PostgreSQL.

### `GET /api/v1/public/gallery`
List published campus/event gallery items (`category` optional, `limit` default `50`).

---

## 3. Administrator Authentication Endpoints (`/api/v1/admin/auth`)

### `POST /api/v1/admin/auth/login`
- **Auth**: None
- **Body (`application/json`)**:
```json
{
  "identifier": "username_or_email",
  "password": "admin_password"
}
```
- **Response (`200 OK`)**: `TokenResponse` (`access_token`, `token_type`, `expires_in`, `admin`).
- **Errors**: `401 Unauthorized` on invalid credentials, `403 Forbidden` if inactive, `429 Too Many Requests` (with `Retry-After`) after exceeding `LOGIN_RATE_LIMIT_MAX_ATTEMPTS` within `LOGIN_RATE_LIMIT_WINDOW_SECONDS`.

### `POST /api/v1/admin/auth/logout`
- **Auth**: Bearer JWT required
- **Response (`200 OK`)**: `{"message": "Logged out successfully"}`

### `GET /api/v1/admin/auth/me`
- **Auth**: Bearer JWT required
- **Response (`200 OK`)**: `AdminProfileResponse`

### `POST /api/v1/admin/auth/change-password`
- **Auth**: Bearer JWT required
- **Body**: `{"current_password": "...", "new_password": "..."}`
- **Response (`200 OK`)**: `{"message": "Password updated successfully. Please sign in again."}`
- **Notes**: Rejects reusing the current password (`422`), increments `admins.token_version` (immediately invalidating **all** active JWTs across all devices), and revokes the caller's active JWT `jti`.

---

## 4. Administrator Dashboard Endpoint (`/api/v1/admin/dashboard`)

### `GET /api/v1/admin/dashboard`
- **Auth**: Bearer JWT required
- **Query Parameters**: `recent_limit` (default `5`, max `20`)
- **Response (`200 OK`)**:
  - `total_notices`, `published_notices` (all non-expired `PUBLISHED`, live + future-scheduled), `scheduled_notices` (subset where `published_at > now`), `draft_notices`, `archived_notices`, `pinned_notices`, `expired_notices` (includes overdue `PUBLISHED` notices not yet swept), `total_media_files`
  - `recent_notices`: array of `NoticeAdminResponse`
  - `category_breakdown`: array of `{category_id, category_name, category_slug, total_count, published_count}` (matches `published_notices` & `GET /admin/notices?status=PUBLISHED`)

---

## 5. Administrator Notice Endpoints (`/api/v1/admin/notices`)

All endpoints require Bearer JWT authentication.

### `GET /api/v1/admin/notices/categories`
Return all active categories for the notice editor dropdown.

### `GET /api/v1/admin/notices/visibility-options`
Return supported visibility duration presets (`1`, `3`, `7`, `15`, `30`, `60` days), custom mode, no-expiry mode, and `display_timezone` (`Asia/Kolkata`).

### `POST /api/v1/admin/notices/process-expired`
Manually trigger an immediate expiry sweep transitioning overdue `PUBLISHED` notices (`expires_at <= now`) to `EXPIRED`. Returns `{expired_count, processed_at, processed_at_ist}`.

### `POST /api/v1/admin/notices`
Create a notice with optional multipart image and PDF uploads and visibility duration settings.
- **Content-Type**: `multipart/form-data`
- **Form Fields**:
  - `title` (required, 3–255 chars)
  - `description` (required, 10–20000 chars)
  - `category_id` (required, UUID)
  - `status` (`DRAFT` | `PUBLISHED`, default `DRAFT`; `EXPIRED` and `ARCHIVED` rejected with `422`; `PUBLISHED` with past `expires_at` rejected with `422`)
  - `video_url` (optional, `http://` or `https://`)
  - `published_at` (optional ISO-8601 datetime; naive inputs interpreted in `Asia/Kolkata`, stored in UTC)
  - `visibility_duration_days` (optional int `1..3650`; presets: `1`, `3`, `7`, `15`, `30`, `60`, or custom)
  - `expires_at` (optional ISO-8601 datetime; must be after `published_at`)
  - `no_expiry` (bool, default `false`; clears duration and `expires_at`)
  - `is_pinned` (bool, default `false`)
  - `is_featured` (bool, default `false`)
  - `featured_image_id` (optional UUID)
  - `pdf_attachment_id` (optional UUID)
  - `featured_image` (optional file: `.jpg`, `.jpeg`, `.png`, `.webp`)
  - `pdf_attachment` (optional file: `.pdf`)
- **Response (`201 Created`)**: `NoticeAdminResponse` (includes `status` and computed `is_expired`)

### `GET /api/v1/admin/notices`
List all notices (`DRAFT`, `PUBLISHED`, `EXPIRED`, `ARCHIVED`) with pagination, `status`, `category_id`, `search`, and `is_pinned` filters.

### `GET /api/v1/admin/notices/{notice_id}`
Retrieve a single notice regardless of status.

### `PUT /api/v1/admin/notices/{notice_id}`
Update notice fields, status, expiry duration (`visibility_duration_days`, `expires_at`, `no_expiry`), or replace/remove image, PDF, and video URL (`multipart/form-data`).
Supports `remove_featured_image=true`, `remove_pdf_attachment=true`, and `remove_video_url=true`. Whitespace-only `title`/`description` values are rejected (`422`). Manual status changes to `EXPIRED` or `ARCHIVED`, and direct `EXPIRED`/`ARCHIVED` → `PUBLISHED` transitions, are rejected (`422` — use `PATCH /publish` or `PATCH /archive`). Transitioning `DRAFT` → `PUBLISHED` with an `expires_at` in the past is rejected (`422`). Notice fields and new attachments commit atomically in a single DB transaction; if storage cleanup fails after rollback, returns `500` referencing the failed storage key(s).

### `DELETE /api/v1/admin/notices/{notice_id}`
Permanently delete a notice.

### `PATCH /api/v1/admin/notices/{notice_id}/publish`
Publish a `DRAFT` or republish/extend an `EXPIRED` or `ARCHIVED` notice.
- **Optional JSON Body**:
```json
{
  "visibility_duration_days": 15,
  "expires_at": null,
  "no_expiry": false
}
```
- When called with an empty body on a draft, uses the notice's configured `visibility_duration_days` (or no expiry). When republishing an `EXPIRED` notice, refreshes `published_at` to current UTC time and recalculates `expires_at` (rejects with `422` if `expires_at` remains in the past).

### `PATCH /api/v1/admin/notices/{notice_id}/archive`
Transition a notice to `ARCHIVED` (removes it from public endpoints).

---

## 6. Administrator Media Endpoints (`/api/v1/admin/media`)

All endpoints require Bearer JWT authentication.

### `POST /api/v1/admin/media/upload`
- **Content-Type**: `multipart/form-data` (`file` field, optional query `media_type=IMAGE|PDF`)
- **Validation**: Extension, MIME type, image binary verification (Pillow) or `%PDF-` signature, and configured size limits (`MAX_IMAGE_SIZE_MB`, `MAX_PDF_SIZE_MB`).
- **Response (`201 Created`)**: `MediaResponse`

### `GET /api/v1/admin/media`
List uploaded media assets (`page`, `page_size`, `media_type`, `search`).

### `DELETE /api/v1/admin/media/{media_id}`
Delete a media record and remove its local stored object. Returns `409 Conflict` if referenced by any `gallery` item. Returns `500` if metadata was removed but deleting the stored object failed (manual cleanup required).

---

## 7. Static Media Retrieval

### `GET / HEAD /uploads/{subdir}/{filename}`
Serves validated files from `images` or `pdfs` with `Path.is_relative_to()` traversal protection, canonical MIME types, `X-Content-Type-Options: nosniff`, `Cache-Control: public, max-age=<MEDIA_CACHE_MAX_AGE_SECONDS>, immutable`, `ETag`, `Last-Modified`, and `304 Not Modified` conditional request support (`If-None-Match` / `If-Modified-Since`). Images also include `Content-Security-Policy: default-src 'none'`.
