"""Regression tests for audit fixes, media caching, safety guards, and concurrency hardening."""

from datetime import datetime, timedelta, timezone
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limiter import login_rate_limiter
from app.models.gallery import Gallery
from app.models.media import Media, MediaType
from app.models.notice_category import NoticeCategory
from app.models.revoked_token import RevokedToken
from app.services.expiry_scheduler import run_expiry_sweep_once
from app.utils.datetime_utils import get_display_timezone_name
import main as main_module
from tests import conftest as test_conftest


def _png_bytes(w: int = 80, h: int = 60) -> bytes:
    img = Image.new("RGB", (w, h), color=(20, 60, 110))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _cat_id(db: Session, slug: str = "general-announcements") -> str:
    cat = db.scalar(select(NoticeCategory).where(NoticeCategory.slug == slug))
    assert cat is not None
    return str(cat.id)


def test_db_safety_guard_rejects_non_test_db_and_handles_query_params(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://u:p@localhost:5432/appdb?sslmode=require")
    get_settings.cache_clear()

    # Query params preserved when appending _test
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    derived = test_conftest._get_test_database_url()
    assert "/appdb_test?sslmode=require" in derived

    # Non-_test TEST_DATABASE_URL rejected
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+psycopg2://u:p@localhost:5432/appdb")
    with pytest.raises(RuntimeError, match="_test"):
        test_conftest._get_test_database_url()

    # Same DB ending in _test without explicit TEST_DATABASE_URL rejected
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://u:p@localhost:5432/appdb_test")
    get_settings.cache_clear()
    with pytest.raises(RuntimeError, match="TEST_DATABASE_URL"):
        test_conftest._get_test_database_url()
    get_settings.cache_clear()


def test_update_rejects_blank_title_and_clears_video_url(
    client: TestClient, auth_headers: dict, db_session: Session
):
    create = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Valid Initial Title",
            "description": "Valid description text for testing updates.",
            "category_id": _cat_id(db_session),
            "status": "DRAFT",
            "video_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
        },
    )
    assert create.status_code == 201
    nid = create.json()["id"]

    # Whitespace-only title & description rejected
    bad_title = client.put(f"/api/v1/admin/notices/{nid}", headers=auth_headers, data={"title": "   "})
    assert bad_title.status_code == 422
    bad_desc = client.put(f"/api/v1/admin/notices/{nid}", headers=auth_headers, data={"description": "          "})
    assert bad_desc.status_code == 422

    # Clearing video_url via remove_video_url=true
    clear_vid = client.put(
        f"/api/v1/admin/notices/{nid}",
        headers=auth_headers,
        data={"remove_video_url": "true"},
    )
    assert clear_vid.status_code == 200
    assert clear_vid.json()["video_url"] is None


def test_update_blocks_publishing_with_past_expiry(
    client: TestClient, auth_headers: dict, db_session: Session
):
    now = datetime.now(timezone.utc)
    create = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Draft With Past Expiry",
            "description": "Draft notice whose expiry is already in the past.",
            "category_id": _cat_id(db_session),
            "status": "DRAFT",
            "published_at": (now - timedelta(days=5)).isoformat(),
            "expires_at": (now - timedelta(days=1)).isoformat(),
        },
    )
    assert create.status_code == 201
    nid = create.json()["id"]

    bad_pub = client.put(
        f"/api/v1/admin/notices/{nid}",
        headers=auth_headers,
        data={"status": "PUBLISHED"},
    )
    assert bad_pub.status_code == 422

    # Providing future expiry succeeds
    good_pub = client.put(
        f"/api/v1/admin/notices/{nid}",
        headers=auth_headers,
        data={"status": "PUBLISHED", "expires_at": (now + timedelta(days=3)).isoformat()},
    )
    assert good_pub.status_code == 200
    assert good_pub.json()["status"] == "PUBLISHED"


def test_failed_notice_create_or_update_does_not_orphan_media(
    client: TestClient, auth_headers: dict, db_session: Session
):
    now = datetime.now(timezone.utc)
    # Invalid expiry on create must fail BEFORE saving media row or file
    bad_create = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Invalid Dates With Image",
            "description": "Expiry precedes publication date; media must not persist.",
            "category_id": _cat_id(db_session),
            "status": "DRAFT",
            "published_at": now.isoformat(),
            "expires_at": (now - timedelta(hours=1)).isoformat(),
        },
        files={"featured_image": ("orphan.png", _png_bytes(), "image/png")},
    )
    assert bad_create.status_code == 422
    assert db_session.scalar(select(func.count(Media.id))) == 0
    settings = get_settings()
    assert list((settings.upload_path / "images").glob("*")) == []


def test_admin_published_filter_excludes_overdue_notices(
    client: TestClient, auth_headers: dict, db_session: Session
):
    now = datetime.now(timezone.utc)
    cid = _cat_id(db_session)
    client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={"title": "Active Notice", "description": "Active published notice body.", "category_id": cid, "status": "PUBLISHED"},
    )
    # Create active notice then age a second notice past expires_at directly in DB
    from app.models.notice import Notice, NoticeStatus
    from app.utils.slugify import generate_unique_slug

    overdue = Notice(
        title="Overdue Notice",
        slug=generate_unique_slug("overdue-notice"),
        description="Overdue published notice body.",
        category_id=cid,
        status=NoticeStatus.PUBLISHED,
        published_at=now - timedelta(days=5),
        expires_at=now - timedelta(minutes=10),
    )
    db_session.add(overdue)
    db_session.commit()
    pub_resp = client.get("/api/v1/admin/notices?status=PUBLISHED", headers=auth_headers).json()
    exp_resp = client.get("/api/v1/admin/notices?status=EXPIRED", headers=auth_headers).json()
    assert pub_resp["meta"]["total_items"] == 1
    assert pub_resp["items"][0]["title"] == "Active Notice"
    assert exp_resp["meta"]["total_items"] == 1
    assert exp_resp["items"][0]["title"] == "Overdue Notice"

    dash = client.get("/api/v1/admin/dashboard", headers=auth_headers).json()
    assert dash["published_notices"] == 1
    assert dash["expired_notices"] == 1
    assert dash["total_notices"] == 2
    assert all(
        row["published_count"] == 1
        for row in dash["category_breakdown"]
        if row["category_slug"] == "general-announcements"
    )


def test_media_delete_blocked_when_referenced_by_gallery(
    client: TestClient, auth_headers: dict, db_session: Session
):
    upload = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("campus.png", _png_bytes(), "image/png")},
    )
    assert upload.status_code == 201
    mid = upload.json()["id"]

    media_obj = db_session.get(Media, mid)
    assert media_obj is not None
    db_session.add(Gallery(title="Campus Photo", category="Campus", media_id=media_obj.id, is_published=True))
    db_session.commit()

    del_resp = client.delete(f"/api/v1/admin/media/{mid}", headers=auth_headers)
    assert del_resp.status_code == 409


def test_image_caching_etag_304_head_and_canonical_extension(client: TestClient, auth_headers: dict):
    # Upload PNG bytes disguised with .jpg extension -> stored as .png matching canonical MIME
    upload = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("renamed.jpg", _png_bytes(), "image/jpeg")},
    )
    assert upload.status_code == 201
    body = upload.json()
    assert body["mime_type"] == "image/png"
    assert body["public_url"].endswith(".png")

    img_url = body["public_url"]
    resp = client.get(img_url)
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"
    assert "immutable" in resp.headers["cache-control"]
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["content-security-policy"] == "default-src 'none'"
    etag = resp.headers["etag"]
    assert etag

    # Conditional request -> 304 Not Modified
    not_mod = client.get(img_url, headers={"If-None-Match": etag})
    assert not_mod.status_code == 304
    assert not_mod.content == b""

    # HEAD request supported
    head_resp = client.head(img_url)
    assert head_resp.status_code == 200
    assert head_resp.headers["etag"] == etag


def test_search_escapes_like_wildcards(client: TestClient, auth_headers: dict, db_session: Session):
    cid = _cat_id(db_session)
    client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={"title": "100% Attendance Award", "description": "Award for full attendance.", "category_id": cid, "status": "PUBLISHED"},
    )
    client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={"title": "General School Notice", "description": "Regular update.", "category_id": cid, "status": "PUBLISHED"},
    )
    # Searching literal '%' must NOT match every row
    res = client.get("/api/v1/public/notices?search=%25").json()
    assert res["meta"]["total_items"] == 1
    assert res["items"][0]["title"] == "100% Attendance Award"


def test_change_password_revokes_active_token_and_login_rate_limit(client: TestClient, auth_headers: dict):
    # Reusing current password rejected
    same_pw = client.post(
        "/api/v1/admin/auth/change-password",
        headers=auth_headers,
        json={"current_password": "StrongPass123!", "new_password": "StrongPass123!"},
    )
    assert same_pw.status_code == 422

    # Changing password succeeds & immediately revokes current JWT
    changed = client.post(
        "/api/v1/admin/auth/change-password",
        headers=auth_headers,
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass456!"},
    )
    assert changed.status_code == 200
    assert client.get("/api/v1/admin/auth/me", headers=auth_headers).status_code == 401

    # Login rate limiter triggers 429
    login_rate_limiter.clear_all()
    for _ in range(10):
        r = client.post("/api/v1/admin/auth/login", json={"identifier": "testadmin", "password": "WrongPassword!"})
        assert r.status_code == 401
    blocked = client.post("/api/v1/admin/auth/login", json={"identifier": "testadmin", "password": "WrongPassword!"})
    assert blocked.status_code == 429
    assert "retry-after" in blocked.headers


def test_health_returns_503_when_db_disconnected(client: TestClient, monkeypatch):
    monkeypatch.setattr(main_module, "check_database_connection", lambda: False)
    resp = client.get("/health")
    assert resp.status_code == 503
    assert resp.json()["status"] == "degraded"
    assert resp.json()["database"] == "disconnected"


def test_scheduler_purges_expired_revoked_tokens(db_session: Session):
    now = datetime.now(timezone.utc)
    db_session.add(RevokedToken(jti="old-expired-jti", expires_at=now - timedelta(hours=1)))
    db_session.add(RevokedToken(jti="active-revoked-jti", expires_at=now + timedelta(hours=1)))
    db_session.commit()

    run_expiry_sweep_once(test_conftest.TestingSessionLocal)
    db_session.expire_all()
    remaining = list(db_session.scalars(select(RevokedToken.jti)).all())
    assert remaining == ["active-revoked-jti"]


def test_production_config_guardrails_and_display_timezone(monkeypatch):
    with pytest.raises(PydanticValidationError):
        Settings(
            APP_ENV="production",
            DEBUG=True,
            DATABASE_URL="postgresql+psycopg2://u:p@localhost:5432/db",
            JWT_SECRET_KEY="x" * 64,
        )
    with pytest.raises(PydanticValidationError):
        Settings(
            APP_ENV="production",
            DEBUG=False,
            DATABASE_URL="postgresql+psycopg2://u:p@localhost:5432/db",
            JWT_SECRET_KEY="change-this-short",
        )
    with pytest.raises(PydanticValidationError):
        Settings(
            APP_ENV="production",
            DEBUG=False,
            DATABASE_URL="postgresql+psycopg2://u:p@localhost:5432/db",
            JWT_SECRET_KEY="a" * 64,
            CORS_ORIGINS=["*"],
        )

    monkeypatch.setenv("DISPLAY_TIMEZONE", "UTC")
    get_settings.cache_clear()
    assert get_display_timezone_name() == "UTC"
    get_settings.cache_clear()


def test_public_notice_cache_etag_304_invalidation_and_x_accel(
    client: TestClient, auth_headers: dict, db_session: Session, monkeypatch
):
    from app.utils.public_cache import public_notice_cache

    cid = _cat_id(db_session)
    created = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Cached Public Notice",
            "description": "Testing public ETag, 304, and invalidation on update.",
            "category_id": cid,
            "status": "PUBLISHED",
        },
        files={"featured_image": ("cache.png", _png_bytes(), "image/png")},
    )
    assert created.status_code == 201
    nid = created.json()["id"]
    img_url = created.json()["featured_image"]["public_url"]

    # First GET populates cache and returns ETag + Cache-Control
    r1 = client.get("/api/v1/public/notices?page=1&page_size=12")
    assert r1.status_code == 200
    assert r1.json()["meta"]["total_items"] == 1
    etag = r1.headers["etag"]
    assert "max-age=" in r1.headers["cache-control"]

    # Conditional GET returns 304 Not Modified
    r_304 = client.get("/api/v1/public/notices?page=1&page_size=12", headers={"If-None-Match": etag})
    assert r_304.status_code == 304
    assert r_304.content == b""

    # Updating title immediately invalidates cache
    upd = client.put(
        f"/api/v1/admin/notices/{nid}",
        headers=auth_headers,
        data={"title": "Updated Cached Notice"},
    )
    assert upd.status_code == 200
    r2 = client.get("/api/v1/public/notices?page=1&page_size=12")
    assert r2.status_code == 200
    assert r2.json()["items"][0]["title"] == "Updated Cached Notice"
    assert r2.headers["etag"] != etag

    # Earliest-expiry auto-eviction ensures expired notices never serve stale from cache
    past_exp = datetime.now(timezone.utc) - timedelta(seconds=1)
    public_notice_cache.set("exp_key", b'{"ok":true}', ttl_seconds=60, earliest_notice_expiry=past_exp)
    assert public_notice_cache.get("exp_key") is None

    # Optional X-Accel-Redirect offload emits safe internal redirect header
    monkeypatch.setenv("MEDIA_PROXY_ACCEL_PREFIX", "/_protected_uploads")
    get_settings.cache_clear()
    accel = client.get(img_url)
    assert accel.status_code == 200
    assert accel.headers["x-accel-redirect"].startswith("/_protected_uploads/images/")
    assert accel.headers["x-accel-redirect"].endswith(".png")
    assert accel.content == b""
    assert "immutable" in accel.headers["cache-control"]
    get_settings.cache_clear()
