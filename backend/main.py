"""FastAPI application entrypoint for V Nalini Vidyalaya School CMS."""

from contextlib import asynccontextmanager
from email.utils import formatdate, parsedate_to_datetime
import hashlib
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.database.session import check_database_connection
from app.services.expiry_scheduler import NoticeExpiryScheduler

_SAFE_MEDIA_MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


def _compute_etag(file_stat) -> str:
    """Generate a fast, deterministic ETag from size and mtime without re-reading the file."""
    raw = f"{file_stat.st_size}-{file_stat.st_mtime_ns}".encode("ascii")
    return f'"{hashlib.blake2b(raw, digest_size=12).hexdigest()}"'


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    (settings.upload_path / "images").mkdir(parents=True, exist_ok=True)
    (settings.upload_path / "pdfs").mkdir(parents=True, exist_ok=True)

    scheduler = None
    if settings.ENABLE_EXPIRY_SCHEDULER:
        scheduler = NoticeExpiryScheduler(
            interval_seconds=settings.EXPIRY_CHECK_INTERVAL_SECONDS
        )
        scheduler.start()
    try:
        yield
    finally:
        if scheduler is not None:
            await scheduler.stop()


class SecurityHeadersMiddleware:
    """Pure ASGI middleware adding security headers without BaseHTTPMiddleware overhead."""

    def __init__(self, app, is_production: bool = False) -> None:
        self.app = app
        self.base_headers = [
            (b"x-content-type-options", b"nosniff"),
            (b"x-frame-options", b"SAMEORIGIN"),
            (b"referrer-policy", b"strict-origin-when-cross-origin"),
        ]
        if is_production:
            self.base_headers.append(
                (b"strict-transport-security", b"max-age=31536000; includeSubDomains")
            )

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in headers}
                for key, value in self.base_headers:
                    if key not in existing:
                        headers.append((key, value))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_headers)


def create_application() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "Production-oriented REST API for V Nalini Vidyalaya Matriculation School "
            "Portfolio & Digital Notice Board CMS (Developed by PIYROWARE)."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    if settings.ENABLE_SECURITY_HEADERS:
        is_prod = settings.APP_ENV.strip().lower() == "production"
        app.add_middleware(SecurityHeadersMiddleware, is_production=is_prod)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    upload_dir = settings.upload_path
    (upload_dir / "images").mkdir(parents=True, exist_ok=True)
    (upload_dir / "pdfs").mkdir(parents=True, exist_ok=True)

    @app.api_route(
        "/uploads/{subdir}/{filename}",
        methods=["GET", "HEAD"],
        include_in_schema=False,
    )
    async def serve_uploaded_file(subdir: str, filename: str, request: Request):
        """Serve local uploaded media safely with caching, ETag/304, and optional X-Accel-Redirect.

        Implemented as async def so fast 304/HEAD checks and proxy-offload redirects
        do not contend for AnyIO DB worker threads.
        """
        if subdir not in {"images", "pdfs"}:
            raise HTTPException(status_code=404, detail="Media resource not found")
        safe_name = Path(filename).name
        if safe_name != filename or ".." in filename or "/" in filename or "\\" in filename:
            raise HTTPException(status_code=400, detail="Invalid filename")
        target = (upload_dir / subdir / safe_name).resolve()
        if not target.is_relative_to(upload_dir) or not target.is_file():
            raise HTTPException(status_code=404, detail="Media file not found")

        media_type = _SAFE_MEDIA_MIME_TYPES.get(target.suffix.lower())
        if media_type is None:
            raise HTTPException(status_code=404, detail="Media file not found")

        stat = target.stat()
        etag = _compute_etag(stat)
        last_modified = formatdate(stat.st_mtime, usegmt=True)
        cache_control = f"public, max-age={settings.MEDIA_CACHE_MAX_AGE_SECONDS}, immutable"
        common_headers = {
            "Cache-Control": cache_control,
            "ETag": etag,
            "Last-Modified": last_modified,
            "X-Content-Type-Options": "nosniff",
        }
        if subdir == "images":
            common_headers["Content-Security-Policy"] = "default-src 'none'"

        if_none_match = request.headers.get("if-none-match")
        if if_none_match and (if_none_match.strip() == "*" or etag in {t.strip() for t in if_none_match.split(",")}):
            return Response(status_code=304, headers=common_headers)

        if_modified_since = request.headers.get("if-modified-since")
        if if_modified_since and not if_none_match:
            try:
                ims_dt = parsedate_to_datetime(if_modified_since)
                if int(stat.st_mtime) <= int(ims_dt.timestamp()):
                    return Response(status_code=304, headers=common_headers)
            except (TypeError, ValueError):
                pass

        # Optional reverse-proxy offload (Nginx internal location)
        accel_prefix = get_settings().MEDIA_PROXY_ACCEL_PREFIX.strip().rstrip("/")
        if accel_prefix:
            return Response(
                status_code=200,
                media_type=media_type,
                headers={
                    **common_headers,
                    "Content-Disposition": f'inline; filename="{safe_name}"',
                    "X-Accel-Redirect": f"{accel_prefix}/{subdir}/{safe_name}",
                },
            )

        return FileResponse(
            path=target,
            media_type=media_type,
            filename=safe_name,
            content_disposition_type="inline",
            headers=common_headers,
            stat_result=stat,
        )

    @app.get("/health", tags=["System Health"])
    def health_check():
        """Verify API process and PostgreSQL database connectivity (503 when degraded)."""
        db_ok = False
        try:
            db_ok = check_database_connection()
        except Exception:
            db_ok = False
        payload = {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "disconnected",
            "version": "1.0.0",
        }
        return JSONResponse(status_code=200 if db_ok else 503, content=payload)

    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_application()
