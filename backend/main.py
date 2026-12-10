"""FastAPI application entrypoint for V Nalini Vidyalaya School CMS."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.database.session import check_database_connection
from app.services.expiry_scheduler import NoticeExpiryScheduler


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

    cors_kwargs = {
        "allow_origins": settings.CORS_ORIGINS,
        "allow_credentials": True,
        "allow_methods": ["*"],
        "allow_headers": ["*"],
    }
    if settings.APP_ENV.lower() == "development" or settings.DEBUG:
        cors_kwargs["allow_origin_regex"] = (
            r"^https?://(localhost|127\.0\.0\.1|\[::1\]|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[0-1])\.\d+\.\d+)(:\d+)?$"
        )

    app.add_middleware(CORSMiddleware, **cors_kwargs)

    upload_dir = settings.upload_path
    (upload_dir / "images").mkdir(parents=True, exist_ok=True)
    (upload_dir / "pdfs").mkdir(parents=True, exist_ok=True)

    @app.get("/uploads/{subdir}/{filename}", include_in_schema=False)
    def serve_uploaded_file(subdir: str, filename: str):
        """Serve local uploaded media safely with strict path validation."""
        if subdir not in {"images", "pdfs"}:
            raise HTTPException(status_code=404, detail="Media resource not found")
        safe_name = Path(filename).name
        if safe_name != filename or ".." in filename:
            raise HTTPException(status_code=400, detail="Invalid filename")
        target = (upload_dir / subdir / safe_name).resolve()
        if not str(target).startswith(str(upload_dir)) or not target.is_file():
            raise HTTPException(status_code=404, detail="Media file not found")
        disposition_type = "inline"
        return FileResponse(
            path=target,
            filename=safe_name,
            content_disposition_type=disposition_type,
        )

    @app.get("/health", tags=["System Health"])
    def health_check():
        """Verify API process and PostgreSQL database connectivity."""
        db_ok = False
        try:
            db_ok = check_database_connection()
        except Exception:
            db_ok = False
        return {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "disconnected",
            "version": "1.0.0",
        }

    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_application()
