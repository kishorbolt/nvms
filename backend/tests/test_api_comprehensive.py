"""Comprehensive backend verification tests covering auth, CRUD, media, public APIs, and persistence."""

from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.notice_category import NoticeCategory


def _make_png_bytes(width: int = 120, height: int = 80) -> bytes:
    img = Image.new("RGB", (width, height), color=(24, 62, 114))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_pdf_bytes() -> bytes:
    return (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [] /Count 0 >> endobj\n"
        b"xref\n0 3\n0000000000 65535 f \n"
        b"trailer << /Size 3 /Root 1 0 R >>\nstartxref\n109\n%%EOF\n"
    )


def _get_category_id(db: Session, slug: str) -> str:
    cat = db.scalar(select(NoticeCategory).where(NoticeCategory.slug == slug))
    assert cat is not None
    return str(cat.id)


# --- 1. AUTHENTICATION TESTS ---


def test_admin_login_success_and_profile(client: TestClient):
    resp = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "StrongPass123!"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["admin"]["username"] == "testadmin"

    me_resp = client.get(
        "/api/v1/admin/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "admin@vnvambur.example.com"


def test_admin_invalid_password_rejected(client: TestClient):
    resp = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401


def test_unauthorized_admin_endpoints_rejected(client: TestClient):
    assert client.get("/api/v1/admin/dashboard").status_code == 401
    assert client.get("/api/v1/admin/notices").status_code == 401
    assert (
        client.post(
            "/api/v1/admin/notices",
            data={"title": "Test", "description": "Testing unauthorized", "category_id": "invalid"},
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/api/v1/admin/notices",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        ).status_code
        == 401
    )


def test_logout_revokes_token(client: TestClient, auth_headers: dict):
    assert client.get("/api/v1/admin/auth/me", headers=auth_headers).status_code == 200
    logout_resp = client.post("/api/v1/admin/auth/logout", headers=auth_headers)
    assert logout_resp.status_code == 200
    assert client.get("/api/v1/admin/auth/me", headers=auth_headers).status_code == 401


# --- 2. NOTICE MANAGEMENT & MEDIA UPLOAD TESTS ---


def test_notice_crud_publish_archive_and_attachments(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    cat_id = _get_category_id(db_session, "circulars")
    png_bytes = _make_png_bytes()
    pdf_bytes = _make_pdf_bytes()

    # Create notice as DRAFT with image, PDF, and video URL
    create_resp = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Annual Day Circular and Schedule",
            "description": "Parents are invited to review the attached schedule PDF and banner.",
            "category_id": cat_id,
            "status": "DRAFT",
            "video_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
            "is_pinned": "true",
            "is_featured": "true",
        },
        files={
            "featured_image": ("banner.png", png_bytes, "image/png"),
            "pdf_attachment": ("schedule.pdf", pdf_bytes, "application/pdf"),
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    notice = create_resp.json()
    notice_id = notice["id"]
    assert notice["status"] == "DRAFT"
    assert notice["is_pinned"] is True
    assert notice["featured_image"]["mime_type"] == "image/png"
    assert notice["pdf_attachment"]["mime_type"] == "application/pdf"
    assert notice["video_url"] == "https://www.youtube.com/watch?v=aqz-KE-bpKQ"

    # Draft must NOT be visible on public API
    assert client.get(f"/api/v1/public/notices/{notice_id}").status_code == 404
    public_list = client.get("/api/v1/public/notices").json()
    assert public_list["meta"]["total_items"] == 0

    # Verify uploaded media URLs are retrievable
    img_url = notice["featured_image"]["public_url"]
    pdf_url = notice["pdf_attachment"]["public_url"]
    assert client.get(img_url).status_code == 200
    assert client.get(pdf_url).status_code == 200

    # Update notice title
    update_resp = client.put(
        f"/api/v1/admin/notices/{notice_id}",
        headers=auth_headers,
        data={"title": "Updated Annual Day Circular 2026"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["title"] == "Updated Annual Day Circular 2026"

    # Publish notice
    pub_resp = client.patch(
        f"/api/v1/admin/notices/{notice_id}/publish",
        headers=auth_headers,
    )
    assert pub_resp.status_code == 200
    assert pub_resp.json()["status"] == "PUBLISHED"

    # Now public API must return it
    public_get = client.get(f"/api/v1/public/notices/{notice_id}")
    assert public_get.status_code == 200
    assert public_get.json()["title"] == "Updated Annual Day Circular 2026"

    # Archive notice -> hidden from public API again
    arch_resp = client.patch(
        f"/api/v1/admin/notices/{notice_id}/archive",
        headers=auth_headers,
    )
    assert arch_resp.status_code == 200
    assert arch_resp.json()["status"] == "ARCHIVED"
    assert client.get(f"/api/v1/public/notices/{notice_id}").status_code == 404

    # Delete notice
    del_resp = client.delete(f"/api/v1/admin/notices/{notice_id}", headers=auth_headers)
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/admin/notices/{notice_id}", headers=auth_headers).status_code == 404


def test_invalid_file_upload_and_size_validation(
    client: TestClient,
    auth_headers: dict,
    monkeypatch,
):
    # Reject disguised executable / invalid extension
    resp_ext = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert resp_ext.status_code == 422

    # Reject fake PNG (invalid binary content)
    resp_fake_png = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("fake.png", b"not-a-real-image", "image/png")},
    )
    assert resp_fake_png.status_code == 422

    # Reject fake PDF (missing %PDF- signature)
    resp_fake_pdf = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("fake.pdf", b"plain text", "application/pdf")},
    )
    assert resp_fake_pdf.status_code == 422

    # Reject oversized image when limit is 1 MB
    monkeypatch.setenv("MAX_IMAGE_SIZE_MB", "1")
    get_settings.cache_clear()
    oversized = b"\x89PNG\r\n\x1a\n" + (b"0" * (1024 * 1024 + 50))
    resp_size = client.post(
        "/api/v1/admin/media/upload",
        headers=auth_headers,
        files={"file": ("huge.png", oversized, "image/png")},
    )
    assert resp_size.status_code == 422


def test_path_traversal_blocked_on_uploads(client: TestClient):
    resp = client.get("/uploads/images/..%2F..%2Fmain.py")
    assert resp.status_code in (400, 404)


# --- 3. PUBLIC FILTERING, EXPIRY, SEARCH, PAGINATION & DASHBOARD TESTS ---


def test_public_filtering_expiry_search_pagination_and_dashboard(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    exam_cat_id = _get_category_id(db_session, "examination")
    holiday_cat_id = _get_category_id(db_session, "holidays")
    now = datetime.now(timezone.utc)

    # 1. Active published Exam notice
    r1 = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Term 1 Science Exam Timetable",
            "description": "Detailed timetable for Term 1 Science examination.",
            "category_id": exam_cat_id,
            "status": "PUBLISHED",
            "is_featured": "true",
        },
    )
    assert r1.status_code == 201

    # 2. Active published Holiday notice
    r2 = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Pongal Festival Holiday Announcement",
            "description": "School remains closed for Pongal celebrations.",
            "category_id": holiday_cat_id,
            "status": "PUBLISHED",
        },
    )
    assert r2.status_code == 201

    # 3. Expired published notice (published 10 days ago, expired 1 day ago)
    r3 = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Expired Sports Registration",
            "description": "This registration window has already closed.",
            "category_id": holiday_cat_id,
            "status": "PUBLISHED",
            "published_at": (now - timedelta(days=10)).isoformat(),
            "expires_at": (now - timedelta(days=1)).isoformat(),
        },
    )
    assert r3.status_code == 201
    expired_id = r3.json()["id"]

    # Expired notice must not appear in public list or detail
    assert client.get(f"/api/v1/public/notices/{expired_id}").status_code == 404
    all_pub = client.get("/api/v1/public/notices").json()
    assert all_pub["meta"]["total_items"] == 2

    # Category filter
    exam_pub = client.get("/api/v1/public/notices?category_slug=examination").json()
    assert exam_pub["meta"]["total_items"] == 1
    assert exam_pub["items"][0]["title"] == "Term 1 Science Exam Timetable"

    # Search filter
    search_pub = client.get("/api/v1/public/notices?search=Pongal").json()
    assert search_pub["meta"]["total_items"] == 1
    assert search_pub["items"][0]["title"] == "Pongal Festival Holiday Announcement"

    # Pagination
    page_1 = client.get("/api/v1/public/notices?page=1&page_size=1").json()
    assert len(page_1["items"]) == 1
    assert page_1["meta"]["total_items"] == 2
    assert page_1["meta"]["total_pages"] == 2
    assert page_1["meta"]["has_next"] is True

    # Featured endpoint
    featured = client.get("/api/v1/public/notices/featured").json()
    assert len(featured) == 1
    assert featured[0]["title"] == "Term 1 Science Exam Timetable"

    # Dashboard summary
    dash = client.get("/api/v1/admin/dashboard", headers=auth_headers).json()
    assert dash["total_notices"] == 3
    assert dash["published_notices"] == 3
    assert dash["expired_notices"] == 1


# --- 4. DATABASE PERSISTENCE ACROSS APP RESTART ---


def test_database_persistence_across_app_restart(auth_headers: dict, db_session: Session):
    cat_id = _get_category_id(db_session, "general-announcements")
    from app.database.session import get_db
    from main import create_application
    from tests.conftest import TestingSessionLocal

    png_bytes = _make_png_bytes()
    pdf_bytes = _make_pdf_bytes()

    # Simulate first application lifecycle creating a notice with media attachments
    app_one = create_application()

    def override_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app_one.dependency_overrides[get_db] = override_db
    with TestClient(app_one) as client_one:
        res = client_one.post(
            "/api/v1/admin/notices",
            headers=auth_headers,
            data={
                "title": "Persisted Notice Across Restart",
                "description": "Verifying PostgreSQL persistence after FastAPI app re-instantiation.",
                "category_id": cat_id,
                "status": "PUBLISHED",
            },
            files={
                "featured_image": ("persist-img.png", png_bytes, "image/png"),
                "pdf_attachment": ("persist-doc.pdf", pdf_bytes, "application/pdf"),
            },
        )
        assert res.status_code == 201
        created = res.json()
        created_id = created["id"]
        img_url = created["featured_image"]["public_url"]
        pdf_url = created["pdf_attachment"]["public_url"]

    # Simulate second application lifecycle reading the notice and its uploaded files back
    app_two = create_application()
    app_two.dependency_overrides[get_db] = override_db
    with TestClient(app_two) as client_two:
        fetch = client_two.get(f"/api/v1/public/notices/{created_id}")
        assert fetch.status_code == 200
        body = fetch.json()
        assert body["title"] == "Persisted Notice Across Restart"
        assert body["featured_image"]["public_url"] == img_url
        assert body["pdf_attachment"]["public_url"] == pdf_url
        assert client_two.get(img_url).status_code == 200
        assert client_two.get(pdf_url).status_code == 200


def test_create_admin_cli_and_login(
    client: TestClient,
    monkeypatch,
):
    import sys
    from scripts import create_admin
    from tests.conftest import TEST_DATABASE_URL, TestingSessionLocal

    monkeypatch.setattr(create_admin, "SessionLocal", TestingSessionLocal)
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "create_admin.py",
            "--email",
            "principal.cli@vnvambur.example.com",
            "--username",
            "cli_principal",
            "--full-name",
            "CLI Principal",
            "--role",
            "ADMIN",
            "--password",
            "CliSecurePass#2026",
        ],
    )
    exit_code = create_admin.main()
    assert exit_code == 0

    login_resp = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "cli_principal", "password": "CliSecurePass#2026"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["admin"]["username"] == "cli_principal"


def test_public_endpoints_and_dev_cors_origins(client: TestClient):
    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/public/notices").status_code == 200
    assert client.get("/api/v1/public/notices/featured").status_code == 200
    assert client.get("/api/v1/public/notices/categories").status_code == 200

    for origin in (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://192.168.1.8:5173",
        "http://localhost:4173",
    ):
        preflight = client.options(
            "/api/v1/admin/auth/login",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert preflight.status_code == 200, f"Preflight failed for {origin}"
        assert preflight.headers.get("access-control-allow-origin") == origin

        public_get = client.get(
            "/api/v1/public/notices",
            headers={"Origin": origin},
        )
        assert public_get.status_code == 200
        assert public_get.headers.get("access-control-allow-origin") == origin


def test_holiday_leave_announcement_publish_update_and_clear_fields(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    holiday_cat_id = _get_category_id(db_session, "holidays")

    create_resp = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "School Holiday Announcement – Test",
            "description": "This is a temporary test announcement for holiday leave.",
            "category_id": holiday_cat_id,
            "status": "PUBLISHED",
            "video_url": "https://www.youtube.com/watch?v=aqz-KE-bpKQ",
            "visibility_duration_days": "7",
            "is_pinned": "true",
            "is_featured": "false",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    assert created["status"] == "PUBLISHED"
    assert created["visibility_duration_days"] == 7
    assert created["expires_at"] is not None

    # Public notices API returns it immediately
    public_resp = client.get("/api/v1/public/notices", params={"category_slug": "holidays"})
    assert public_resp.status_code == 200
    assert any(item["id"] == created["id"] for item in public_resp.json()["items"])

    # Editing with no_expiry=true and clear_video_url=true clears both expiry and video_url
    update_resp = client.put(
        f"/api/v1/admin/notices/{created['id']}",
        headers=auth_headers,
        data={
            "clear_video_url": "true",
            "no_expiry": "true",
        },
    )
    assert update_resp.status_code == 200, update_resp.text
    updated = update_resp.json()
    assert updated["video_url"] is None
    assert updated["expires_at"] is None
    assert updated["visibility_duration_days"] is None


def test_published_holiday_notice_with_future_announcement_dates_is_public(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    holiday_cat_id = _get_category_id(db_session, "holidays")
    now = datetime.now(timezone.utc)
    start_dt = now + timedelta(days=10)
    end_dt = now + timedelta(days=13)

    create_resp = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Upcoming Festival Holiday Announcement",
            "description": "School will remain closed for upcoming festival holidays.",
            "category_id": holiday_cat_id,
            "status": "PUBLISHED",
            "published_at": start_dt.isoformat(),
            "expires_at": end_dt.isoformat(),
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()

    public_resp = client.get("/api/v1/public/notices", params={"category_slug": "holidays"})
    assert public_resp.status_code == 200
    assert any(item["id"] == created["id"] for item in public_resp.json()["items"])

    cats_resp = client.get("/api/v1/public/notices/categories")
    assert cats_resp.status_code == 200
    holiday_cat = next(c for c in cats_resp.json() if c["slug"] == "holidays")
    assert holiday_cat["published_notice_count"] >= 1


