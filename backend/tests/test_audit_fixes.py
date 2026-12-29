"""Regression tests for atomic notice updates, scheduler lock safety, async non-blocking,
scheduled-notice counts, lifecycle transitions, media cleanup, and security hardening.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from io import BytesIO
import time

from fastapi.testclient import TestClient
import httpx
from PIL import Image
import pytest
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limiter import login_rate_limiter
from app.database.session import get_db
from app.models.media import Media
from app.models.notice import Notice, NoticeStatus
from app.models.notice_category import NoticeCategory
from app.services import expiry_scheduler, media_service, notice_service, storage_service
from app.services.expiry_scheduler import EXPIRY_SWEEP_LOCK_KEY, run_expiry_sweep_once
from app.utils.slugify import generate_unique_slug
from main import create_application
from tests import conftest as test_conftest


def _png_bytes(w: int = 64, h: int = 64) -> bytes:
    img = Image.new("RGB", (w, h), color=(30, 80, 140))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _pdf_bytes() -> bytes:
    return b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n%%EOF\n"


def _cat_id(db: Session, slug: str = "general-announcements") -> str:
    cat = db.scalar(select(NoticeCategory).where(NoticeCategory.slug == slug))
    assert cat is not None
    return str(cat.id)


def _upload_files_on_disk() -> list:
    settings = get_settings()
    imgs = list((settings.upload_path / "images").glob("*"))
    pdfs = list((settings.upload_path / "pdfs").glob("*"))
    return imgs + pdfs


# ---------------------------------------------------------------------------
# 1. Atomic notice update with two attachments
# ---------------------------------------------------------------------------
def test_atomic_notice_update_rolls_back_fields_and_cleans_first_file_on_second_upload_failure(
    client: TestClient, auth_headers: dict, db_session: Session
):
    cid = _cat_id(db_session)
    created = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Original Atomic Title",
            "description": "Original atomic description that must stay unchanged on failure.",
            "category_id": cid,
            "status": "DRAFT",
        },
        files={"featured_image": ("orig.png", _png_bytes(), "image/png")},
    )
    assert created.status_code == 201
    orig = created.json()
    nid = orig["id"]
    orig_img_id = orig["featured_image"]["id"]
    files_before = set(_upload_files_on_disk())
    assert len(files_before) == 1

    # Update title + valid new image + INVALID PDF (fails during second upload validation)
    bad_upd = client.put(
        f"/api/v1/admin/notices/{nid}",
        headers=auth_headers,
        data={"title": "Should Never Persist", "description": "Corrupt description that must roll back."},
        files={
            "featured_image": ("new.png", _png_bytes(), "image/png"),
            "pdf_attachment": ("bad.pdf", b"not-a-real-pdf", "application/pdf"),
        },
    )
    assert bad_upd.status_code == 422

    # Assert notice fields, refs, media count, and disk files are completely unchanged
    after = client.get(f"/api/v1/admin/notices/{nid}", headers=auth_headers).json()
    assert after["title"] == "Original Atomic Title"
    assert after["description"] == "Original atomic description that must stay unchanged on failure."
    assert after["featured_image"]["id"] == orig_img_id
    assert after["pdf_attachment"] is None
    assert db_session.scalar(select(func.count(Media.id))) == 1
    assert set(_upload_files_on_disk()) == files_before


def test_atomic_notice_update_rolls_back_on_commit_error_and_reports_cleanup_failure(
    client: TestClient, auth_headers: dict, db_session: Session, monkeypatch
):
    cid = _cat_id(db_session)
    created = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={"title": "Commit Fail Title", "description": "Original description before commit error.", "category_id": cid, "status": "DRAFT"},
    )
    assert created.status_code == 201
    nid = created.json()["id"]

    # Force final commit in update_notice_sync to fail AFTER both files are saved and flushed
    orig_commit = Session.commit
    fail_armed = {"flag": False}

    def flaky_commit(self):
        if fail_armed["flag"]:
            raise SQLAlchemyError("simulated commit failure")
        return orig_commit(self)

    monkeypatch.setattr(Session, "commit", flaky_commit)
    fail_armed["flag"] = True
    try:
        resp = client.put(
            f"/api/v1/admin/notices/{nid}",
            headers=auth_headers,
            data={"title": "Mutated Title Lost"},
            files={
                "featured_image": ("img.png", _png_bytes(), "image/png"),
                "pdf_attachment": ("doc.pdf", _pdf_bytes(), "application/pdf"),
            },
        )
        # SQLAlchemyError surfaces as 500
    except SQLAlchemyError:
        resp = None
    finally:
        fail_armed["flag"] = False

    assert resp is None or resp.status_code == 500
    # DB fields rolled back, 0 media rows, 0 orphan files left on disk
    db_session.expire_all()
    orm = db_session.get(Notice, nid)
    assert orm.title == "Commit Fail Title"
    assert orm.featured_image_id is None
    assert orm.pdf_attachment_id is None
    assert db_session.scalar(select(func.count(Media.id))) == 0
    assert _upload_files_on_disk() == []

    # Now simulate cleanup failure too -> must explicitly raise MEDIA_ORPHAN_CLEANUP_FAILED (500)
    def broken_delete(self, storage_key: str) -> None:
        raise OSError("disk read-only")

    monkeypatch.setattr(storage_service.LocalStorageProvider, "delete_file", broken_delete)
    fail_armed["flag"] = True
    try:
        resp2 = client.put(
            f"/api/v1/admin/notices/{nid}",
            headers=auth_headers,
            data={"title": "Cleanup Fail Title"},
            files={"featured_image": ("orphan.png", _png_bytes(), "image/png")},
        )
    finally:
        fail_armed["flag"] = False
    assert resp2.status_code == 500
    assert "manual cleanup required" in resp2.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 2. Scheduler transaction-scoped advisory lock safety
# ---------------------------------------------------------------------------
def test_scheduler_lock_released_after_db_error_and_blocks_concurrent_worker(db_session: Session, monkeypatch):
    now = datetime.now(timezone.utc)
    cid = _cat_id(db_session)
    db_session.add(
        Notice(
            title="Aged Overdue Notice",
            slug=generate_unique_slug("aged-overdue"),
            description="Overdue notice waiting for scheduler transition.",
            category_id=cid,
            status=NoticeStatus.PUBLISHED,
            published_at=now - timedelta(days=5),
            expires_at=now - timedelta(minutes=5),
        )
    )
    db_session.commit()

    # 1. Simulate DB error mid-sweep AFTER advisory lock is acquired
    orig_expire = expiry_scheduler.NoticeRepository.expire_overdue_notices

    def boom(self, now=None, commit=True):
        raise SQLAlchemyError("simulated aborted transaction mid-sweep")

    monkeypatch.setattr(expiry_scheduler.NoticeRepository, "expire_overdue_notices", boom)
    with pytest.raises(SQLAlchemyError):
        run_expiry_sweep_once(test_conftest.TestingSessionLocal)

    # Restore and verify the NEXT sweep acquires the lock cleanly and expires the notice!
    monkeypatch.setattr(expiry_scheduler.NoticeRepository, "expire_overdue_notices", orig_expire)
    transitioned = run_expiry_sweep_once(test_conftest.TestingSessionLocal)
    assert transitioned == 1

    # 2. Verify another worker holding the xact lock causes sweep to skip cleanly (returns 0)
    db_session.add(
        Notice(
            title="Second Overdue Notice",
            slug=generate_unique_slug("second-overdue"),
            description="Should wait while sibling worker holds lock.",
            category_id=cid,
            status=NoticeStatus.PUBLISHED,
            published_at=now - timedelta(days=5),
            expires_at=now - timedelta(minutes=5),
        )
    )
    db_session.commit()
    holder = test_conftest.TestingSessionLocal()
    try:
        got = holder.execute(
            text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": EXPIRY_SWEEP_LOCK_KEY}
        ).scalar()
        assert got is True
        assert run_expiry_sweep_once(test_conftest.TestingSessionLocal) == 0
    finally:
        holder.rollback()
        holder.close()
    # Once released, sweep transitions it
    assert run_expiry_sweep_once(test_conftest.TestingSessionLocal) == 1


# ---------------------------------------------------------------------------
# 3. Upload does not block unrelated async requests on the event loop
# ---------------------------------------------------------------------------
def test_upload_does_not_block_concurrent_health_request(auth_headers: dict, monkeypatch):
    orig_persist = media_service.validate_and_persist_prepared

    def slow_persist(prepared):
        time.sleep(0.35)
        return orig_persist(prepared)

    monkeypatch.setattr(media_service, "validate_and_persist_prepared", slow_persist)

    app = create_application()

    def override_db():
        db = test_conftest.TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db

    async def run_concurrent():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            upload_task = asyncio.create_task(
                ac.post(
                    "/api/v1/admin/media/upload",
                    headers=auth_headers,
                    files={"file": ("slow.png", _png_bytes(), "image/png")},
                )
            )
            await asyncio.sleep(0.05)
            t0 = time.perf_counter()
            health = await ac.get("/health")
            health_ms = (time.perf_counter() - t0) * 1000.0
            upload_resp = await upload_task
            return health.status_code, health_ms, upload_resp.status_code

    h_status, h_ms, u_status = asyncio.run(run_concurrent())
    app.dependency_overrides.clear()
    assert h_status == 200
    assert u_status == 201
    # Health must finish well before the 350ms slow upload completes
    assert h_ms < 250.0, f"Event loop blocked by upload: /health took {h_ms:.1f}ms"


# ---------------------------------------------------------------------------
# 4. Scheduled-notice counts consistency across dashboard, breakdown & filter
# ---------------------------------------------------------------------------
def test_scheduled_notice_counts_consistent_and_hidden_publicly(
    client: TestClient, auth_headers: dict, db_session: Session
):
    now = datetime.now(timezone.utc)
    cid = _cat_id(db_session, "events")

    # 1 live visible PUBLISHED notice
    r_live = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={"title": "Live Event Notice", "description": "Visible immediately to the public.", "category_id": cid, "status": "PUBLISHED"},
    )
    assert r_live.status_code == 201

    # 1 future-scheduled PUBLISHED notice
    r_sched = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Future Scheduled Event",
            "description": "Scheduled for two days from now.",
            "category_id": cid,
            "status": "PUBLISHED",
            "published_at": (now + timedelta(days=2)).isoformat(),
        },
    )
    assert r_sched.status_code == 201
    sched_id = r_sched.json()["id"]

    # 1 overdue PUBLISHED notice (aged via ORM)
    db_session.add(
        Notice(
            title="Past Overdue Event",
            slug=generate_unique_slug("past-overdue-event"),
            description="Already past expiry date.",
            category_id=cid,
            status=NoticeStatus.PUBLISHED,
            published_at=now - timedelta(days=5),
            expires_at=now - timedelta(hours=1),
        )
    )
    db_session.commit()

    # Public API hides BOTH future-scheduled and overdue notices
    pub_list = client.get("/api/v1/public/notices").json()
    assert pub_list["meta"]["total_items"] == 1
    assert pub_list["items"][0]["title"] == "Live Event Notice"
    assert client.get(f"/api/v1/public/notices/{sched_id}").status_code == 404

    # Dashboard, category breakdown, and admin status=PUBLISHED filter ALL agree
    dash = client.get("/api/v1/admin/dashboard", headers=auth_headers).json()
    assert dash["total_notices"] == 3
    assert dash["published_notices"] == 2
    assert dash["scheduled_notices"] == 1
    assert dash["expired_notices"] == 1
    assert (
        dash["published_notices"] + dash["draft_notices"] + dash["archived_notices"] + dash["expired_notices"]
        == dash["total_notices"]
    )
    events_row = next(r for r in dash["category_breakdown"] if r["category_slug"] == "events")
    assert events_row["published_count"] == 2
    assert events_row["total_count"] == 3

    admin_pub = client.get("/api/v1/admin/notices?status=PUBLISHED", headers=auth_headers).json()
    admin_exp = client.get("/api/v1/admin/notices?status=EXPIRED", headers=auth_headers).json()
    assert admin_pub["meta"]["total_items"] == 2
    assert admin_exp["meta"]["total_items"] == 1


# ---------------------------------------------------------------------------
# 5. Lifecycle transition enforcement
# ---------------------------------------------------------------------------
def test_notice_lifecycle_transitions_enforced(client: TestClient, auth_headers: dict, db_session: Session):
    now = datetime.now(timezone.utc)
    cid = _cat_id(db_session)

    # Cannot create as EXPIRED or ARCHIVED
    for bad_status in ("EXPIRED", "ARCHIVED"):
        r = client.post(
            "/api/v1/admin/notices",
            headers=auth_headers,
            data={"title": "Bad Create Status", "description": "Should be rejected by lifecycle rules.", "category_id": cid, "status": bad_status},
        )
        assert r.status_code == 422

    # Cannot create PUBLISHED with past expiry
    r_past = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Past Expiry Create",
            "description": "Must be rejected when status is PUBLISHED.",
            "category_id": cid,
            "status": "PUBLISHED",
            "published_at": (now - timedelta(days=2)).isoformat(),
            "expires_at": (now - timedelta(hours=1)).isoformat(),
        },
    )
    assert r_past.status_code == 422

    # Valid DRAFT -> PUBLISHED via PATCH /publish, then archive via PATCH /archive
    draft = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={"title": "Lifecycle Notice", "description": "Valid lifecycle draft notice body.", "category_id": cid, "status": "DRAFT"},
    )
    assert draft.status_code == 201
    nid = draft.json()["id"]

    # PUT cannot manually set EXPIRED or ARCHIVED
    assert client.put(f"/api/v1/admin/notices/{nid}", headers=auth_headers, data={"status": "EXPIRED"}).status_code == 422
    assert client.put(f"/api/v1/admin/notices/{nid}", headers=auth_headers, data={"status": "ARCHIVED"}).status_code == 422

    # Proper publish & archive endpoints succeed
    assert client.patch(f"/api/v1/admin/notices/{nid}/publish", headers=auth_headers).status_code == 200
    assert client.patch(f"/api/v1/admin/notices/{nid}/archive", headers=auth_headers).status_code == 200

    # PUT cannot move ARCHIVED -> PUBLISHED directly (must use PATCH /publish)
    assert client.put(f"/api/v1/admin/notices/{nid}", headers=auth_headers, data={"status": "PUBLISHED"}).status_code == 422
    assert client.patch(f"/api/v1/admin/notices/{nid}/publish", headers=auth_headers).status_code == 200


# ---------------------------------------------------------------------------
# 6. Media failure cleanup (upload DB error & delete storage error)
# ---------------------------------------------------------------------------
def test_media_upload_db_failure_cleans_file_and_delete_storage_failure_returns_500(
    client: TestClient, auth_headers: dict, monkeypatch
):
    # A) Upload DB failure after file written -> file cleaned up from disk
    def fail_create(self, media):
        raise SQLAlchemyError("db insert failed")

    monkeypatch.setattr(media_service.MediaRepository, "create", fail_create)
    try:
        resp = client.post(
            "/api/v1/admin/media/upload",
            headers=auth_headers,
            files={"file": ("rollback.png", _png_bytes(), "image/png")},
        )
    except SQLAlchemyError:
        resp = None
    assert resp is None or resp.status_code == 500
    assert _upload_files_on_disk() == []

    # B) Delete storage failure after DB delete -> returns 500 (never false 200)
    monkeypatch.undo()
    ok_up = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("del_fail.png", _png_bytes(), "image/png")},
    )
    assert ok_up.status_code == 201
    mid = ok_up.json()["id"]

    def fail_unlink(self, storage_key: str) -> None:
        raise OSError("permission denied")

    monkeypatch.setattr(storage_service.LocalStorageProvider, "delete_file", fail_unlink)
    del_resp = client.delete(f"/api/v1/admin/media/{mid}", headers=auth_headers)
    assert del_resp.status_code == 500
    assert "manual cleanup required" in del_resp.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 7. Multi-device JWT invalidation, trusted proxy check & storage provider guard
# ---------------------------------------------------------------------------
def test_password_change_invalidates_all_device_tokens(client: TestClient):
    t1 = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "StrongPass123!"},
    ).json()["access_token"]
    t2 = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "StrongPass123!"},
    ).json()["access_token"]
    h1 = {"Authorization": f"Bearer {t1}"}
    h2 = {"Authorization": f"Bearer {t2}"}

    assert client.get("/api/v1/admin/auth/me", headers=h1).status_code == 200
    assert client.get("/api/v1/admin/auth/me", headers=h2).status_code == 200

    chg = client.post(
        "/api/v1/admin/auth/change-password",
        headers=h1,
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass789!"},
    )
    assert chg.status_code == 200

    # BOTH devices invalidated immediately
    assert client.get("/api/v1/admin/auth/me", headers=h1).status_code == 401
    assert client.get("/api/v1/admin/auth/me", headers=h2).status_code == 401

    # New login works
    t3 = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "NewStrongPass789!"},
    )
    assert t3.status_code == 200


def test_untrusted_x_forwarded_for_ignored_and_unknown_storage_provider_rejected(client: TestClient, monkeypatch):
    # Spoofed X-Forwarded-For must NOT bypass login rate limiting when TRUSTED_PROXY_IPS is empty
    login_rate_limiter.clear_all()
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "[]")
    get_settings.cache_clear()
    for i in range(10):
        r = client.post(
            "/api/v1/admin/auth/login",
            json={"identifier": "testadmin", "password": "WrongPassword!"},
            headers={"X-Forwarded-For": f"203.0.113.{i + 1}"},
        )
        assert r.status_code == 401
    blocked = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "WrongPassword!"},
        headers={"X-Forwarded-For": "203.0.113.99"},
    )
    assert blocked.status_code == 429

    # Unknown STORAGE_PROVIDER fails fast instead of falling back to local
    with pytest.raises(PydanticValidationError):
        Settings(
            DATABASE_URL="postgresql+psycopg2://u:p@localhost:5432/db",
            JWT_SECRET_KEY="x" * 64,
            STORAGE_PROVIDER="s3_typo",
        )
    with pytest.raises(ValueError, match="Unsupported STORAGE_PROVIDER"):
        storage_service.get_storage_provider("s3_typo")
    get_settings.cache_clear()
