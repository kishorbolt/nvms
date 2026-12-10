"""Pytest fixtures for real PostgreSQL integration tests."""

import os
from pathlib import Path
import shutil
import sys
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.models.admin import Admin
from app.models.notice_category import NoticeCategory
from main import create_application


def _get_test_database_url() -> str:
    env_test_url = os.getenv("TEST_DATABASE_URL")
    if env_test_url:
        return env_test_url
    settings = get_settings()
    base_url = settings.DATABASE_URL
    if "/" in base_url:
        prefix, db_name = base_url.rsplit("/", 1)
        if not db_name.endswith("_test"):
            return f"{prefix}/{db_name}_test"
    return base_url


TEST_DATABASE_URL = _get_test_database_url()
test_engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True, future=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, class_=Session)


@pytest.fixture(scope="session", autouse=True)
def prepare_test_database() -> Generator[None, None, None]:
    """Create all PostgreSQL tables in the test database once per session."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables_and_uploads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """Isolate every test with empty tables, a seeded admin + categories, and isolated upload dir."""
    upload_dir = tmp_path / "uploads"
    (upload_dir / "images").mkdir(parents=True, exist_ok=True)
    (upload_dir / "pdfs").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("ENABLE_EXPIRY_SCHEDULER", "false")
    get_settings.cache_clear()

    with test_engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE notices, gallery, media, notice_categories, "
                "school_profiles, revoked_tokens, admins RESTART IDENTITY CASCADE"
            )
        )

    db = TestingSessionLocal()
    try:
        admin = Admin(
            email="admin@vnvambur.example.com",
            username="testadmin",
            full_name="Test Administrator",
            password_hash=hash_password("StrongPass123!"),
            role="SUPER_ADMIN",
            is_active=True,
        )
        db.add(admin)

        categories = [
            NoticeCategory(name="General Announcements", slug="general-announcements", display_order=1),
            NoticeCategory(name="Examination", slug="examination", display_order=2),
            NoticeCategory(name="Holidays", slug="holidays", display_order=3),
            NoticeCategory(name="Events", slug="events", display_order=4),
            NoticeCategory(name="Circulars", slug="circulars", display_order=5),
        ]
        db.add_all(categories)
        db.commit()
    finally:
        db.close()

    yield

    shutil.rmtree(upload_dir, ignore_errors=True)
    get_settings.cache_clear()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    app = create_application()

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_token(client: TestClient) -> str:
    resp = client.post(
        "/api/v1/admin/auth/login",
        json={"identifier": "testadmin", "password": "StrongPass123!"},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture()
def auth_headers(admin_token: str) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}
