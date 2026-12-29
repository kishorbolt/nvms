"""Tests for Automatic Notice Expiry, Visibility Duration, Timezone, and Scheduler."""

import asyncio
from datetime import datetime, timedelta, timezone
from io import BytesIO
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.notice import Notice, NoticeStatus
from app.models.notice_category import NoticeCategory
from app.services.expiry_scheduler import NoticeExpiryScheduler, run_expiry_sweep_once
from app.utils.datetime_utils import ensure_utc, format_ist_iso


def _get_category_id(db: Session, slug: str = "general-announcements") -> str:
    cat = db.scalar(select(NoticeCategory).where(NoticeCategory.slug == slug))
    assert cat is not None
    return str(cat.id)


def _make_png_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color=(15, 45, 90))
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


def test_visibility_options_endpoint(client: TestClient, auth_headers: dict):
    resp = client.get("/api/v1/admin/notices/visibility-options", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["display_timezone"] == "Asia/Kolkata"
    preset_days = [item["days"] for item in data["presets"] if item["mode"] == "preset"]
    assert preset_days == [1, 3, 7, 15, 30, 60]


def test_one_day_and_seven_day_expiry_duration(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    cat_id = _get_category_id(db_session)

    # 1. Published notice with 1-day duration
    resp_1d = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "1-Day Flash Announcement",
            "description": "This announcement remains publicly visible for exactly 1 day.",
            "category_id": cat_id,
            "status": "PUBLISHED",
            "visibility_duration_days": "1",
        },
    )
    assert resp_1d.status_code == 201, resp_1d.text
    n1 = resp_1d.json()
    assert n1["visibility_duration_days"] == 1
    assert n1["display_timezone"] == "Asia/Kolkata"
    assert n1["published_at_ist"].endswith("+05:30")
    assert n1["expires_at_ist"].endswith("+05:30")
    assert n1["is_expired"] is False

    pub_dt = datetime.fromisoformat(n1["published_at"].replace("Z", "+00:00"))
    exp_dt = datetime.fromisoformat(n1["expires_at"].replace("Z", "+00:00"))
    assert abs((exp_dt - pub_dt) - timedelta(days=1)) < timedelta(seconds=2)

    # 2. Draft notice with 7-day duration -> expires_at calculated when published
    resp_draft = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "7-Day Draft Announcement",
            "description": "Saved as draft with 7-day duration until published.",
            "category_id": cat_id,
            "status": "DRAFT",
            "visibility_duration_days": "7",
        },
    )
    assert resp_draft.status_code == 201
    draft = resp_draft.json()
    assert draft["visibility_duration_days"] == 7
    assert draft["expires_at"] is None

    pub_7d = client.patch(
        f"/api/v1/admin/notices/{draft['id']}/publish",
        headers=auth_headers,
    )
    assert pub_7d.status_code == 200
    n7 = pub_7d.json()
    assert n7["status"] == "PUBLISHED"
    assert n7["visibility_duration_days"] == 7
    p7_pub = datetime.fromisoformat(n7["published_at"].replace("Z", "+00:00"))
    p7_exp = datetime.fromisoformat(n7["expires_at"].replace("Z", "+00:00"))
    assert abs((p7_exp - p7_pub) - timedelta(days=7)) < timedelta(seconds=2)


def test_custom_expiry_date_with_ist_timezone_and_no_expiry(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    cat_id = _get_category_id(db_session)
    ist = ZoneInfo("Asia/Kolkata")
    custom_ist_expiry = (datetime.now(ist) + timedelta(days=12)).replace(microsecond=0)

    # Notice with custom Asia/Kolkata expiry timestamp
    resp_custom = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Custom IST Expiry Notice",
            "description": "Configured with an explicit Asia/Kolkata expiry timestamp.",
            "category_id": cat_id,
            "status": "PUBLISHED",
            "expires_at": custom_ist_expiry.isoformat(),
        },
    )
    assert resp_custom.status_code == 201, resp_custom.text
    custom_data = resp_custom.json()
    assert custom_data["visibility_duration_days"] is None
    stored_exp = datetime.fromisoformat(custom_data["expires_at"].replace("Z", "+00:00"))
    assert stored_exp == custom_ist_expiry.astimezone(timezone.utc)
    assert custom_data["expires_at_ist"] == format_ist_iso(stored_exp)

    # Notice without expiry
    resp_no_exp = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Permanent School Guidelines",
            "description": "This notice has no expiry date and stays visible indefinitely.",
            "category_id": cat_id,
            "status": "PUBLISHED",
            "no_expiry": "true",
        },
    )
    assert resp_no_exp.status_code == 201
    no_exp_data = resp_no_exp.json()
    assert no_exp_data["expires_at"] is None
    assert no_exp_data["visibility_duration_days"] is None
    assert no_exp_data["is_expired"] is False

    # Update custom notice to remove expiry via no_expiry=true
    upd_resp = client.put(
        f"/api/v1/admin/notices/{custom_data['id']}",
        headers=auth_headers,
        data={"no_expiry": "true"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["expires_at"] is None

    # Update to 30-day duration
    upd_30 = client.put(
        f"/api/v1/admin/notices/{custom_data['id']}",
        headers=auth_headers,
        data={"visibility_duration_days": "30"},
    )
    assert upd_30.status_code == 200
    assert upd_30.json()["visibility_duration_days"] == 30
    assert upd_30.json()["expires_at"] is not None


def test_automatic_expiry_transition_public_exclusion_and_admin_visibility(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    from tests.conftest import TestingSessionLocal

    cat_id = _get_category_id(db_session, "circulars")
    now = datetime.now(timezone.utc)

    # Create a published notice with image + PDF, then age it past expires_at in DB
    create_resp = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Overdue Circular With Media",
            "description": "Should be excluded publicly, transition to EXPIRED, and retain media.",
            "category_id": cat_id,
            "status": "PUBLISHED",
            "published_at": (now - timedelta(days=5)).isoformat(),
            "expires_at": (now + timedelta(days=1)).isoformat(),
        },
        files={
            "featured_image": ("notice-img.png", _make_png_bytes(), "image/png"),
            "pdf_attachment": ("notice-doc.pdf", _make_pdf_bytes(), "application/pdf"),
        },
    )
    assert create_resp.status_code == 201
    notice = create_resp.json()
    notice_id = notice["id"]
    img_id = notice["featured_image"]["id"]
    pdf_id = notice["pdf_attachment"]["id"]

    # Simulate passage of time so notice is now overdue
    orm_age = db_session.get(Notice, notice_id)
    assert orm_age is not None
    orm_age.expires_at = now - timedelta(minutes=5)
    db_session.commit()

    # 1. Even BEFORE scheduler runs, public API excludes notices with expires_at <= now
    assert client.get(f"/api/v1/public/notices/{notice_id}").status_code == 404
    pub_list = client.get("/api/v1/public/notices").json()
    assert pub_list["meta"]["total_items"] == 0

    # 2. Run automatic expiry sweep (simulating scheduler tick)
    transitioned = run_expiry_sweep_once(TestingSessionLocal)
    assert transitioned == 1

    # Running again is idempotent (0 more transitions)
    assert run_expiry_sweep_once(TestingSessionLocal) == 0

    # 3. Verify DB status transitioned to EXPIRED and media + content preserved
    db_session.expire_all()
    orm_notice = db_session.get(Notice, notice_id)
    assert orm_notice is not None
    assert orm_notice.status == NoticeStatus.EXPIRED
    assert str(orm_notice.featured_image_id) == img_id
    assert str(orm_notice.pdf_attachment_id) == pdf_id

    # 4. Still excluded from public APIs
    assert client.get(f"/api/v1/public/notices/{notice_id}").status_code == 404

    # 5. Visible in admin list (including status=EXPIRED filter) and dashboard
    admin_expired = client.get(
        "/api/v1/admin/notices?status=EXPIRED",
        headers=auth_headers,
    ).json()
    assert admin_expired["meta"]["total_items"] == 1
    assert admin_expired["items"][0]["status"] == "EXPIRED"
    assert admin_expired["items"][0]["is_expired"] is True
    assert admin_expired["items"][0]["featured_image"]["id"] == img_id
    assert admin_expired["items"][0]["pdf_attachment"]["id"] == pdf_id

    dash = client.get("/api/v1/admin/dashboard", headers=auth_headers).json()
    assert dash["expired_notices"] == 1
    assert dash["published_notices"] == 0


def test_republish_expired_notice_and_scheduler_loop(
    client: TestClient,
    auth_headers: dict,
    db_session: Session,
):
    from tests.conftest import TestingSessionLocal

    cat_id = _get_category_id(db_session)
    now = datetime.now(timezone.utc)

    # Create notice then age it past expires_at in DB
    resp = client.post(
        "/api/v1/admin/notices",
        headers=auth_headers,
        data={
            "title": "Expired Notice Ready To Extend",
            "description": "Will be expired by scheduler and then republished for 15 days.",
            "category_id": cat_id,
            "status": "PUBLISHED",
            "published_at": (now - timedelta(days=10)).isoformat(),
            "expires_at": (now + timedelta(days=1)).isoformat(),
        },
    )
    assert resp.status_code == 201
    notice_id = resp.json()["id"]
    orm_age = db_session.get(Notice, notice_id)
    assert orm_age is not None
    orm_age.expires_at = now - timedelta(hours=1)
    db_session.commit()

    # Verify NoticeExpiryScheduler async loop executes sweep cleanly
    async def run_scheduler_briefly():
        scheduler = NoticeExpiryScheduler(interval_seconds=60, session_factory=TestingSessionLocal)
        scheduler.start()
        await asyncio.sleep(0.2)
        await scheduler.stop()

    asyncio.run(run_scheduler_briefly())

    admin_view = client.get(f"/api/v1/admin/notices/{notice_id}", headers=auth_headers).json()
    assert admin_view["status"] == "EXPIRED"

    # Attempting to republish without providing new expiry fails validation
    bad_repub = client.patch(
        f"/api/v1/admin/notices/{notice_id}/publish",
        headers=auth_headers,
    )
    assert bad_repub.status_code == 422

    # Republishing with a 15-day visibility duration restores PUBLISHED status and public visibility
    repub = client.patch(
        f"/api/v1/admin/notices/{notice_id}/publish",
        headers=auth_headers,
        json={"visibility_duration_days": 15},
    )
    assert repub.status_code == 200, repub.text
    repub_data = repub.json()
    assert repub_data["status"] == "PUBLISHED"
    assert repub_data["visibility_duration_days"] == 15
    assert repub_data["is_expired"] is False
    assert ensure_utc(datetime.fromisoformat(repub_data["expires_at"].replace("Z", "+00:00"))) > now

    # Now publicly accessible again
    assert client.get(f"/api/v1/public/notices/{notice_id}").status_code == 200

    # Manual admin sweep endpoint works cleanly
    sweep_resp = client.post("/api/v1/admin/notices/process-expired", headers=auth_headers)
    assert sweep_resp.status_code == 200
    assert sweep_resp.json()["expired_count"] == 0
    assert sweep_resp.json()["processed_at_ist"].endswith("+05:30")
