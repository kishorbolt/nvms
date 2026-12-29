"""Safe staged load test for the V Nalini Vidyalaya Notice Announcement backend.

Safety guarantees:
- Strictly targets a dedicated PostgreSQL database ending in '_test' (refuses all others).
- Spawns an isolated uvicorn server subprocess on a local port with a temp UPLOAD_DIR.
- Generates an ephemeral random test admin password in memory (never hardcoded or printed).
- Never touches nalinividyalaya_db or any existing backend/uploads/ files.
- Cleans up temp tables and temp upload directory on exit.
"""

import argparse
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import http.client
from io import BytesIO
import json
import os
from pathlib import Path
import random
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from typing import Dict, List, Tuple
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageDraw
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.base import Base
from app.models.admin import Admin
from app.models.media import Media, MediaType
from app.models.notice import Notice, NoticeStatus
from app.models.notice_category import NoticeCategory
from app.utils.slugify import generate_unique_slug


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[idx]


def _resolve_verified_test_url() -> Tuple[str, str]:
    app_url = make_url(get_settings().DATABASE_URL)
    app_db = app_url.database or ""
    env_test = os.getenv("LOAD_TEST_DATABASE_URL") or os.getenv("TEST_DATABASE_URL")
    if env_test:
        test_url = make_url(env_test)
    else:
        if not app_db:
            raise RuntimeError("Cannot derive test DB from DATABASE_URL.")
        test_url = app_url.set(database=app_db if app_db.endswith("_test") else f"{app_db}_test")

    test_db = test_url.database or ""
    if test_db != "nalinividyalaya_db_test" and not os.getenv("ALLOW_CUSTOM_TEST_DB"):
        raise RuntimeError(
            f"SAFETY STOP: Expected 'nalinividyalaya_db_test', got '{test_db}'."
        )
    if not test_db.endswith("_test"):
        raise RuntimeError(f"SAFETY STOP: Refusing load test against non-test DB '{test_db}'.")
    if test_db == app_db and not env_test:
        raise RuntimeError("SAFETY STOP: Refusing to reuse DATABASE_URL implicitly for load test.")
    return test_url.render_as_string(hide_password=False), test_db


def _make_banner_png(idx: int, target_size_kb: int = 800) -> bytes:
    """Create a realistic synthetic JPEG banner (~target_size_kb) or PNG when small."""
    rng = random.Random(5000 + idx)
    if target_size_kb >= 100:
        # Incompressible gradient/texture produces realistic 500 KB - 2 MB JPEGs
        w, h = 1600, 900
        raw = rng.randbytes(w * h * 3)
        img = Image.frombytes("RGB", (w, h), raw)
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, w, 120], fill=(23, 55, 94))
        draw.text((48, 44), f"Synthetic Staging Notice Banner #{idx}", fill=(255, 255, 255))
        buf = BytesIO()
        quality = 95 if target_size_kb >= 1000 else (85 if target_size_kb >= 600 else 72)
        img.save(buf, format="JPEG", quality=quality)
        data = buf.getvalue()
        return data

    img = Image.new("RGB", (1200, 675), color=(20 + (idx * 7) % 100, 50 + (idx * 11) % 100, 100 + (idx * 13) % 100))
    draw = ImageDraw.Draw(img)
    for y in range(0, 675, 45):
        draw.line([(0, y), (1200, y)], fill=(255, 255, 255), width=1)
    draw.rectangle([40, 40, 1160, 635], outline=(255, 255, 255), width=4)
    draw.text((80, 300), f"Load Test Notice Banner #{idx}", fill=(255, 255, 255))
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _make_pdf(idx: int) -> bytes:
    body = f"Synthetic staging circular #{idx} — V Nalini Vidyalaya Digital Notice Board.\n" * 40
    return (
        f"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        f"% {body}\n%%EOF\n"
    ).encode("ascii", errors="ignore")


def _seed_test_db(engine, upload_dir: Path, image_size_kb: int = 800) -> dict:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    (upload_dir / "images").mkdir(parents=True, exist_ok=True)
    (upload_dir / "pdfs").mkdir(parents=True, exist_ok=True)

    SessionLocal = sessionmaker(bind=engine, class_=Session)
    ephemeral_pw = secrets.token_urlsafe(18)
    now = datetime.now(timezone.utc)

    slugs = [
        ("General Announcements", "general-announcements"),
        ("Examination", "examination"),
        ("Holidays", "holidays"),
        ("Events", "events"),
        ("Admissions", "admissions"),
        ("Academic Updates", "academic-updates"),
        ("Circulars", "circulars"),
        ("Important Notices", "important-notices"),
    ]

    image_urls: List[str] = []
    pdf_urls: List[str] = []
    notice_ids: List[str] = []
    with SessionLocal() as db:
        admin = Admin(
            email="loadtest-admin@vnv.local",
            username="loadtest_admin",
            full_name="Load Test Admin",
            password_hash=hash_password(ephemeral_pw),
            role="SUPER_ADMIN",
            is_active=True,
        )
        db.add(admin)
        db.flush()

        cats = []
        for idx, (name, slug) in enumerate(slugs, start=1):
            c = NoticeCategory(name=name, slug=slug, display_order=idx, is_active=True)
            db.add(c)
            cats.append(c)
        db.flush()

        for i in range(38):
            cat = cats[i % len(cats)]
            img_id = None
            pdf_id = None
            if i < 15:
                img_bytes = _make_banner_png(i, target_size_kb=image_size_kb)
                is_jpeg = image_size_kb >= 100
                ext = ".jpg" if is_jpeg else ".png"
                mime = "image/jpeg" if is_jpeg else "image/png"
                fname = f"lt_{i:02d}{ext}"
                (upload_dir / "images" / fname).write_bytes(img_bytes)
                m = Media(
                    original_filename=f"banner-{i}{ext}",
                    stored_filename=fname,
                    mime_type=mime,
                    file_size=len(img_bytes),
                    media_type=MediaType.IMAGE,
                    storage_provider="local",
                    storage_key=f"images/{fname}",
                    public_url=f"/uploads/images/{fname}",
                    width=1600 if is_jpeg else 1200,
                    height=900 if is_jpeg else 675,
                    uploaded_by_id=admin.id,
                )
                db.add(m)
                db.flush()
                img_id = m.id
                image_urls.append(m.public_url)
            if i < 10:
                pdf = _make_pdf(i)
                pfname = f"lt_{i:02d}.pdf"
                (upload_dir / "pdfs" / pfname).write_bytes(pdf)
                pm = Media(
                    original_filename=f"circular-{i}.pdf",
                    stored_filename=pfname,
                    mime_type="application/pdf",
                    file_size=len(pdf),
                    media_type=MediaType.PDF,
                    storage_provider="local",
                    storage_key=f"pdfs/{pfname}",
                    public_url=f"/uploads/pdfs/{pfname}",
                    uploaded_by_id=admin.id,
                )
                db.add(pm)
                db.flush()
                pdf_id = pm.id
                pdf_urls.append(pm.public_url)

            if i < 30:
                st = NoticeStatus.PUBLISHED
                pub_at = now - timedelta(hours=i + 1)
                exp_at = now + timedelta(days=30)
            elif i < 35:
                st = NoticeStatus.DRAFT
                pub_at = None
                exp_at = None
            else:
                st = NoticeStatus.EXPIRED
                pub_at = now - timedelta(days=10)
                exp_at = now - timedelta(days=1)

            n = Notice(
                title=f"School Notice #{i + 1}: {'Holiday' if i % 4 == 0 else 'Academic'} Schedule Update",
                slug=generate_unique_slug(f"load-test-notice-{i + 1}"),
                description="Load test announcement content for V Nalini Vidyalaya Digital Notice Board CMS.",
                category_id=cat.id,
                featured_image_id=img_id,
                pdf_attachment_id=pdf_id,
                published_at=pub_at,
                expires_at=exp_at,
                status=st,
                is_pinned=(i < 3),
                is_featured=(i < 6),
                created_by_id=admin.id,
            )
            db.add(n)
            db.flush()
            if st == NoticeStatus.PUBLISHED:
                notice_ids.append(str(n.id))

        db.commit()
        first_category_id = str(cats[0].id)

    return {
        "username": "loadtest_admin",
        "password": ephemeral_pw,
        "image_urls": image_urls,
        "pdf_urls": pdf_urls,
        "notice_ids": notice_ids,
        "category_slugs": [s for _, s in slugs],
        "category_id": first_category_id,
    }


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def _wait_for_health(base_url: str, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    async with httpx.AsyncClient(timeout=2.0) as client:
        while time.monotonic() < deadline:
            try:
                r = await client.get(f"{base_url}/health")
                if r.status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.25)
    raise RuntimeError("Load-test uvicorn server did not become healthy in time.")


def _make_conn(parsed_url, timeout: float = 15.0):
    host = parsed_url.hostname or "127.0.0.1"
    port = parsed_url.port or (443 if parsed_url.scheme == "https" else 80)
    if parsed_url.scheme == "https":
        return http.client.HTTPSConnection(host, port, timeout=timeout, context=ssl.create_default_context())
    return http.client.HTTPConnection(host, port, timeout=timeout)


def _run_stage_threaded(
    base_url: str,
    concurrency: int,
    requests_per_client: int,
    seed_info: dict,
    admin_token: str,
    etags: Dict[str, str],
    think_ms: int = 0,
) -> dict:
    """Drive concurrent keep-alive clients via OS threads to avoid single-loop httpx contention."""
    parsed = urlparse(base_url)
    base_path = parsed.path.rstrip("/")
    think_s = max(0.0, think_ms / 1000.0)

    def virtual_user(uid: int):
        rng = random.Random(1000 * concurrency + uid)
        local_buckets: Dict[str, List[float]] = {
            "notices_api": [],
            "image_200": [],
            "image_304": [],
            "pdf_200": [],
            "admin_api": [],
            "all": [],
        }
        local_statuses: Counter = Counter()
        local_errors: Counter = Counter()
        conn = None
        try:
            conn = _make_conn(parsed, timeout=15.0)
            for req_idx in range(requests_per_client):
                if think_s > 0:
                    delay = rng.uniform(0.0, think_s) if req_idx == 0 else rng.uniform(think_s * 0.5, think_s * 1.5)
                    time.sleep(delay)

                roll = rng.random()
                if roll < 0.32:
                    kind, path, headers, expect = "notices_api", "/api/v1/public/notices?page=1&page_size=12", {}, (200,)
                elif roll < 0.46:
                    kind, path, headers, expect = "notices_api", "/api/v1/public/notices/featured?limit=6", {}, (200,)
                elif roll < 0.56:
                    kind, path, headers, expect = "notices_api", "/api/v1/public/notices/categories", {}, (200,)
                elif roll < 0.66:
                    slug = rng.choice(seed_info["category_slugs"])
                    kind, path, headers, expect = "notices_api", f"/api/v1/public/notices?category_slug={slug}&search=Schedule", {}, (200,)
                elif roll < 0.80:
                    img = rng.choice(seed_info["image_urls"])
                    kind, path, headers, expect = "image_200", img, {}, (200,)
                elif roll < 0.90:
                    img = rng.choice(seed_info["image_urls"])
                    kind, path, headers, expect = "image_304", img, {"If-None-Match": etags[img]}, (304,)
                elif roll < 0.95 and seed_info.get("pdf_urls"):
                    pdf = rng.choice(seed_info["pdf_urls"])
                    kind, path, headers, expect = "pdf_200", pdf, {}, (200,)
                elif roll < 0.98 or not admin_token:
                    nid = rng.choice(seed_info["notice_ids"])
                    kind, path, headers, expect = "notices_api", f"/api/v1/public/notices/{nid}", {}, (200,)
                else:
                    kind, path, headers, expect = "admin_api", "/api/v1/admin/dashboard", {"Authorization": f"Bearer {admin_token}"}, (200,)

                req_path = path if path.startswith("http") else f"{base_path}{path}"
                t0 = time.perf_counter()
                try:
                    conn.request("GET", req_path, headers={"Connection": "keep-alive", **headers})
                    resp = conn.getresponse()
                    _ = resp.read()
                    ms = (time.perf_counter() - t0) * 1000.0
                    local_statuses[resp.status] += 1
                    if resp.status in expect:
                        local_buckets[kind].append(ms)
                        local_buckets["all"].append(ms)
                    else:
                        local_errors[f"HTTP_{resp.status}"] += 1
                except (http.client.HTTPException, OSError) as exc:
                    local_errors[type(exc).__name__] += 1
                    try:
                        conn.close()
                    except Exception:
                        pass
                    conn = _make_conn(parsed, timeout=15.0)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        return local_buckets, local_statuses, local_errors

    t_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        results = list(executor.map(virtual_user, range(concurrency)))
    elapsed = time.perf_counter() - t_start

    buckets: Dict[str, List[float]] = {
        "notices_api": [],
        "image_200": [],
        "image_304": [],
        "pdf_200": [],
        "admin_api": [],
        "all": [],
    }
    statuses: Counter = Counter()
    errors: Counter = Counter()
    for lb, ls, le in results:
        for k, vals in lb.items():
            buckets[k].extend(vals)
        statuses.update(ls)
        errors.update(le)

    total_reqs = concurrency * requests_per_client
    err_total = sum(errors.values())
    return {
        "concurrency": concurrency,
        "total_requests": total_reqs,
        "elapsed_s": round(elapsed, 2),
        "rps": round(total_reqs / elapsed, 1) if elapsed > 0 else 0.0,
        "error_count": err_total,
        "error_pct": round((err_total / total_reqs) * 100.0, 2) if total_reqs else 0.0,
        "errors": dict(errors),
        "statuses": dict(statuses),
        "latency_ms": {
            k: {
                "p50": round(_percentile(v, 50), 1),
                "p95": round(_percentile(v, 95), 1),
                "p99": round(_percentile(v, 99), 1),
                "max": round(max(v), 1) if v else 0.0,
                "count": len(v),
            }
            for k, v in buckets.items()
        },
    }


def _print_stage(result: dict) -> None:
    print(f"\n--- STAGE c={result['concurrency']} ---")
    print(
        f"reqs={result['total_requests']} elapsed={result['elapsed_s']}s "
        f"rps={result['rps']} errors={result['error_count']} ({result['error_pct']}%) "
        f"statuses={result['statuses']}"
    )
    if result["errors"]:
        print(f"error_types={result['errors']}")
    for k, v in result["latency_ms"].items():
        if v["count"]:
            print(f"  {k:12s}: n={v['count']:4d} p50={v['p50']:6.1f}ms p95={v['p95']:6.1f}ms p99={v['p99']:6.1f}ms max={v['max']:6.1f}ms")
    if result["concurrency"] >= 500:
        api_p95 = result["latency_ms"]["notices_api"]["p95"]
        img304_p95 = result["latency_ms"]["image_304"]["p95"]
        admin_p95 = result["latency_ms"]["admin_api"]["p95"]
        admin_n = result["latency_ms"]["admin_api"]["count"]
        errs = result["error_count"]
        print("  ACCEPTANCE TARGETS (c>=500):")
        print(f"    Notice API p95 < 500ms  : {api_p95:.1f}ms -> {'PASS' if api_p95 < 500 else 'NOT MET'}")
        print(f"    Cached img p95 < 100ms  : {img304_p95:.1f}ms -> {'PASS' if img304_p95 < 100 else 'NOT MET'}")
        if admin_n > 0:
            print(f"    Admin API p95 < 500ms   : {admin_p95:.1f}ms -> {'PASS' if admin_p95 < 500 else 'NOT MET'}")
        else:
            print("    Admin API p95 < 500ms   : UNVERIFIED (no admin credentials provided)")
        print(f"    Zero errors (0)         : {errs} errors -> {'PASS' if errs == 0 else 'NOT MET'}")


async def _run_stage(
    base_url: str,
    concurrency: int,
    requests_per_client: int,
    seed_info: dict,
    admin_token: str,
    etags: Dict[str, str],
    think_ms: int = 0,
) -> dict:
    limits = httpx.Limits(max_connections=concurrency + 50, max_keepalive_connections=concurrency + 50)
    timeout = httpx.Timeout(connect=10.0, read=15.0, write=10.0, pool=15.0)
    buckets: Dict[str, List[float]] = {
        "notices_api": [],
        "image_200": [],
        "image_304": [],
        "pdf_200": [],
        "admin_api": [],
        "all": [],
    }
    statuses: Counter = Counter()
    errors: Counter = Counter()
    start_sem = asyncio.Semaphore(concurrency)
    think_s = max(0.0, think_ms / 1000.0)

    async def one_request(client: httpx.AsyncClient, rng: random.Random):
        roll = rng.random()
        if roll < 0.35:
            kind, path, headers, expect = "notices_api", "/api/v1/public/notices?page=1&page_size=12", {}, (200,)
        elif roll < 0.50:
            kind, path, headers, expect = "notices_api", "/api/v1/public/notices/featured?limit=6", {}, (200,)
        elif roll < 0.60:
            kind, path, headers, expect = "notices_api", "/api/v1/public/notices/categories", {}, (200,)
        elif roll < 0.70:
            slug = rng.choice(seed_info["category_slugs"])
            kind, path, headers, expect = "notices_api", f"/api/v1/public/notices?category_slug={slug}&search=Schedule", {}, (200,)
        elif roll < 0.85:
            img = rng.choice(seed_info["image_urls"])
            kind, path, headers, expect = "image_200", img, {}, (200,)
        elif roll < 0.95:
            img = rng.choice(seed_info["image_urls"])
            kind, path, headers, expect = "image_304", img, {"If-None-Match": etags[img]}, (304,)
        elif roll < 0.98 or not admin_token:
            nid = rng.choice(seed_info["notice_ids"])
            kind, path, headers, expect = "notices_api", f"/api/v1/public/notices/{nid}", {}, (200,)
        else:
            kind, path, headers, expect = "admin_api", "/api/v1/admin/dashboard", {"Authorization": f"Bearer {admin_token}"}, (200,)

        t0 = time.perf_counter()
        try:
            resp = await client.get(f"{base_url}{path}", headers=headers)
            # Drain body so full image/JSON transfer time is measured
            _ = resp.content
            ms = (time.perf_counter() - t0) * 1000.0
            statuses[resp.status_code] += 1
            if resp.status_code in expect:
                buckets[kind].append(ms)
                buckets["all"].append(ms)
            else:
                errors[f"HTTP_{resp.status_code}"] += 1
        except Exception as exc:
            errors[type(exc).__name__] += 1

    async def virtual_user(uid: int):
        rng = random.Random(1000 * concurrency + uid)
        async with start_sem:
            for req_idx in range(requests_per_client):
                if think_s > 0 and req_idx > 0:
                    await asyncio.sleep(rng.uniform(think_s * 0.5, think_s * 1.5))
                elif think_s > 0:
                    await asyncio.sleep(rng.uniform(0.0, think_s))
                await one_request(client, rng)

    async with httpx.AsyncClient(limits=limits, timeout=timeout) as client:
        t_start = time.perf_counter()
        await asyncio.gather(*(virtual_user(i) for i in range(concurrency)))
        elapsed = time.perf_counter() - t_start

    total_reqs = concurrency * requests_per_client
    err_total = sum(errors.values())
    return {
        "concurrency": concurrency,
        "total_requests": total_reqs,
        "elapsed_s": round(elapsed, 2),
        "rps": round(total_reqs / elapsed, 1) if elapsed > 0 else 0.0,
        "error_count": err_total,
        "error_pct": round((err_total / total_reqs) * 100.0, 2) if total_reqs else 0.0,
        "errors": dict(errors),
        "statuses": dict(statuses),
        "latency_ms": {
            k: {
                "p50": round(_percentile(v, 50), 1),
                "p95": round(_percentile(v, 95), 1),
                "p99": round(_percentile(v, 99), 1),
                "max": round(max(v), 1) if v else 0.0,
                "count": len(v),
            }
            for k, v in buckets.items()
        },
    }


async def _run_admin_write_under_load(base_url: str, admin_token: str, seed_info: dict) -> dict:
    """Verify admin create -> publish -> delete with image upload succeeds under 200 concurrent readers."""
    stop = asyncio.Event()
    reader_errors = 0
    reader_ok = 0

    async def background_reader(client: httpx.AsyncClient):
        nonlocal reader_errors, reader_ok
        while not stop.is_set():
            try:
                r = await client.get(f"{base_url}/api/v1/public/notices?page=1&page_size=12")
                if r.status_code == 200:
                    reader_ok += 1
                else:
                    reader_errors += 1
            except Exception:
                reader_errors += 1

    limits = httpx.Limits(max_connections=220, max_keepalive_connections=220)
    async with httpx.AsyncClient(limits=limits, timeout=15.0) as client:
        readers = [asyncio.create_task(background_reader(client)) for _ in range(100)]
        await asyncio.sleep(0.3)

        img_bytes = _make_banner_png(99, target_size_kb=600)
        t0 = time.perf_counter()
        create = await client.post(
            f"{base_url}/api/v1/admin/notices",
            headers={"Authorization": f"Bearer {admin_token}"},
            data={
                "title": "[STAGING-LOADTEST] Concurrent Write Verification Notice",
                "description": "Created while 100 public clients browse continuously.",
                "category_id": seed_info["category_id"],
                "status": "DRAFT",
            },
            files={"featured_image": ("concurrent.jpg", img_bytes, "image/jpeg")},
        )
        create_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        assert create.status_code == 201, create.text
        nid = create.json()["id"]

        pub = await client.patch(
            f"{base_url}/api/v1/admin/notices/{nid}/publish",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert pub.status_code == 200, pub.text

        dele = await client.delete(
            f"{base_url}/api/v1/admin/notices/{nid}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert dele.status_code == 200, dele.text

        stop.set()
        await asyncio.gather(*readers, return_exceptions=True)

    return {
        "create_with_image_ms": create_ms,
        "publish_status": pub.status_code,
        "delete_status": dele.status_code,
        "concurrent_reader_ok": reader_ok,
        "concurrent_reader_errors": reader_errors,
    }


async def _main():
    parser = argparse.ArgumentParser(description="Safe staged load test against *_test database.")
    parser.add_argument("--workers", type=int, default=1, help="Number of uvicorn worker processes.")
    parser.add_argument("--pool-size", type=int, default=20, help="SQLAlchemy pool_size per worker.")
    parser.add_argument("--max-overflow", type=int, default=30, help="SQLAlchemy max_overflow per worker.")
    parser.add_argument("--stages", default="50,150,300,500", help="Comma-separated concurrency levels.")
    parser.add_argument("--reqs-per-client", type=int, default=4, help="Requests per virtual client per stage.")
    parser.add_argument("--think-ms", type=int, default=0, help="Mean per-user think time in ms (0 = pure stress).")
    parser.add_argument("--image-size-kb", type=int, default=800, help="Synthetic image size in KB for local mode (default ~800 KB).")
    parser.add_argument("--export-json", default="", help="Optional path to write machine-readable JSON results.")
    parser.add_argument(
        "--base-url",
        default="",
        help="Optional remote staging base URL. Reads STAGING_ADMIN_IDENTIFIER / STAGING_ADMIN_PASSWORD from env if set.",
    )
    parser.add_argument(
        "--run-admin-write",
        action="store_true",
        help="Also run synthetic admin create/publish/delete under 100 readers (requires --confirm-staging in remote mode).",
    )
    parser.add_argument(
        "--confirm-staging",
        action="store_true",
        help="Explicit acknowledgement that --base-url is an isolated staging environment (never production).",
    )
    args = parser.parse_args()

    all_stage_results: List[dict] = []

    if args.base_url:
        base_url = args.base_url.rstrip("/")
        print(f"REMOTE STAGING TARGET: {base_url}")
        if args.run_admin_write and not args.confirm_staging:
            raise RuntimeError("SAFETY STOP: Pass --confirm-staging to allow synthetic admin writes on --base-url.")

        staging_id = os.getenv("STAGING_ADMIN_IDENTIFIER", "").strip()
        staging_pw = os.getenv("STAGING_ADMIN_PASSWORD", "")
        admin_token = ""

        async with httpx.AsyncClient(timeout=15.0) as client:
            health = await client.get(f"{base_url}/health")
            assert health.status_code == 200, f"Staging /health failed: {health.status_code}"
            cats = (await client.get(f"{base_url}/api/v1/public/notices/categories")).json()
            notices = (await client.get(f"{base_url}/api/v1/public/notices?page=1&page_size=50")).json()["items"]
            img_urls = [n["featured_image"]["public_url"] for n in notices if n.get("featured_image")]
            pdf_urls = [n["pdf_attachment"]["public_url"] for n in notices if n.get("pdf_attachment")]
            assert img_urls, "Staging target must have at least one published notice with an image."
            etags = {}
            for img in img_urls:
                full = img if img.startswith("http") else f"{base_url}{img}"
                rr = await client.get(full)
                if rr.status_code == 200 and rr.headers.get("etag"):
                    etags[img] = rr.headers["etag"]
            img_urls = [u for u in img_urls if u in etags]
            assert img_urls, "Staging image responses must include ETag headers for conditional 304 tests."

            if staging_id and staging_pw:
                login_resp = await client.post(
                    f"{base_url}/api/v1/admin/auth/login",
                    json={"identifier": staging_id, "password": staging_pw},
                )
                assert login_resp.status_code == 200, f"Staging admin login failed: HTTP {login_resp.status_code}"
                admin_token = login_resp.json()["access_token"]
                print("STAGING ADMIN AUTH: enabled (token acquired from env credentials; secrets not printed)")
            else:
                print("STAGING ADMIN AUTH: skipped (set STAGING_ADMIN_IDENTIFIER & STAGING_ADMIN_PASSWORD in env)")

        seed_info = {
            "image_urls": img_urls,
            "pdf_urls": pdf_urls,
            "notice_ids": [n["id"] for n in notices],
            "category_slugs": [c["slug"] for c in cats] or ["general-announcements"],
            "category_id": str(cats[0]["id"]) if cats else "",
        }
        stages = [int(x.strip()) for x in args.stages.split(",") if x.strip()]
        for c in stages:
            result = await asyncio.to_thread(
                _run_stage_threaded, base_url, c, args.reqs_per_client, seed_info, admin_token, etags, args.think_ms
            )
            all_stage_results.append(result)
            _print_stage(result)

        write_res = None
        if args.run_admin_write:
            if not admin_token or not seed_info["category_id"]:
                raise RuntimeError("Admin write test requires STAGING_ADMIN_IDENTIFIER/PASSWORD and at least one category.")
            write_res = await _run_admin_write_under_load(base_url, admin_token, seed_info)
            print("\n--- CONCURRENT ADMIN WRITE UNDER 100 READERS ---")
            print(write_res)

        if args.export_json:
            Path(args.export_json).write_text(
                json.dumps({"target": base_url, "think_ms": args.think_ms, "stages": all_stage_results, "admin_write": write_res}, indent=2),
                encoding="utf-8",
            )
        return

    test_db_url, test_db_name = _resolve_verified_test_url()
    print(f"VERIFIED TEST TARGET DATABASE: {test_db_name}")
    print(f"UVICORN WORKERS: {args.workers}")

    engine = create_engine(test_db_url, pool_pre_ping=True, future=True)
    temp_upload_dir = Path(tempfile.mkdtemp(prefix="vnv_loadtest_uploads_"))
    server_proc = None
    try:
        seed_info = _seed_test_db(engine, temp_upload_dir, image_size_kb=args.image_size_kb)
        port = _find_free_port()
        base_url = f"http://127.0.0.1:{port}"

        env = os.environ.copy()
        env.update(
            {
                "DATABASE_URL": test_db_url,
                "UPLOAD_DIR": str(temp_upload_dir),
                "ENABLE_EXPIRY_SCHEDULER": "true",
                "EXPIRY_CHECK_INTERVAL_SECONDS": "30",
                "DEBUG": "false",
                "LOGIN_RATE_LIMIT_MAX_ATTEMPTS": "100",
                "DB_POOL_SIZE": str(args.pool_size),
                "DB_MAX_OVERFLOW": str(args.max_overflow),
            }
        )
        # On Windows uvicorn --workers > 1 spawns child processes cleanly on Python 3.12
        uvicorn_exe = str(BACKEND_DIR / ".venv" / "Scripts" / "uvicorn.exe")
        cmd = [
            uvicorn_exe,
            "main:app",
            "--host", "127.0.0.1",
            "--port", str(port),
            "--workers", str(args.workers),
            "--no-access-log",
        ]
        stderr_log = temp_upload_dir / "uvicorn_stderr.log"
        stderr_fh = open(stderr_log, "w", encoding="utf-8", errors="replace")
        server_proc = subprocess.Popen(
            cmd,
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=stderr_fh,
        )
        await _wait_for_health(base_url, timeout=25.0)
        print(f"ISOLATED TEST SERVER READY: {base_url}")

        # Acquire ephemeral admin token and pre-fetch ETags for warm 304 tests
        async with httpx.AsyncClient(timeout=10.0) as client:
            login_resp = await client.post(
                f"{base_url}/api/v1/admin/auth/login",
                json={"identifier": seed_info["username"], "password": seed_info["password"]},
            )
            assert login_resp.status_code == 200, login_resp.text
            admin_token = login_resp.json()["access_token"]

            etags = {}
            for img in seed_info["image_urls"]:
                r = await client.get(f"{base_url}{img}")
                etags[img] = r.headers["etag"]

        stages = [int(x.strip()) for x in args.stages.split(",") if x.strip()]
        for c in stages:
            result = await asyncio.to_thread(
                _run_stage_threaded, base_url, c, args.reqs_per_client, seed_info, admin_token, etags, args.think_ms
            )
            _print_stage(result)

        write_res = await _run_admin_write_under_load(base_url, admin_token, seed_info)
        print(f"\n--- CONCURRENT ADMIN WRITE UNDER 100 READERS ---")
        print(write_res)
    finally:
        if server_proc is not None:
            exit_code = server_proc.poll()
            if exit_code is not None:
                print(f"\nWARNING: uvicorn exited early with code {exit_code}")
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_proc.kill()
        if "stderr_fh" in locals():
            stderr_fh.close()
        if "stderr_log" in locals() and stderr_log.exists():
            txt = stderr_log.read_text(encoding="utf-8", errors="replace").strip()
            if txt:
                print("\n--- UVICORN STDERR (tail 2500 chars) ---")
                print(txt[-2500:])
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        shutil.rmtree(temp_upload_dir, ignore_errors=True)
        print("\nCLEANUP COMPLETE (test DB dropped & temp uploads removed).")


if __name__ == "__main__":
    asyncio.run(_main())
