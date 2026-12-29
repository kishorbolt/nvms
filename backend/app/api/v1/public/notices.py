"""Public read-only Notice Board API endpoints with micro-caching & ETag/304 support."""

import asyncio
from datetime import datetime
import json
from typing import List, Optional
import uuid

import anyio
from fastapi import APIRouter, Query, Request, Response
from fastapi.encoders import jsonable_encoder

from app.core.config import get_settings
from app.database.session import get_db
from app.schemas.category import NoticeCategoryPublicResponse
from app.schemas.common import PaginatedResponse
from app.schemas.notice import NoticePublicResponse
from app.services.notice_service import NoticeService
from app.utils.public_cache import public_notice_cache

router = APIRouter(prefix="/notices", tags=["Public Notice Board"])

# Bounded semaphore matching the configured DB pool so cache-miss bursts wait in the
# event loop instead of exhausting AnyIO worker threads.
_db_sem_cache: dict[int, asyncio.Semaphore] = {}


def _get_db_semaphore() -> asyncio.Semaphore:
    settings = get_settings()
    limit = max(1, settings.DB_POOL_SIZE + settings.DB_MAX_OVERFLOW)
    loop_id = id(asyncio.get_running_loop())
    sem = _db_sem_cache.get(loop_id)
    if sem is None:
        if len(_db_sem_cache) > 8:
            _db_sem_cache.clear()
        sem = asyncio.Semaphore(limit)
        _db_sem_cache[loop_id] = sem
    return sem


def _run_with_db(request: Request, fn):
    """Execute a sync DB callback using the active get_db dependency (respects test overrides)."""
    db_provider = request.app.dependency_overrides.get(get_db, get_db)
    gen = db_provider()
    db = next(gen)
    try:
        return fn(db)
    finally:
        try:
            next(gen)
        except StopIteration:
            pass


def _etag_matches(request: Request, etag: str) -> bool:
    inm = request.headers.get("if-none-match")
    if not inm:
        return False
    stripped = inm.strip()
    return stripped == "*" or etag in {part.strip() for part in stripped.split(",")}


def _build_json_response(
    request: Request,
    body: bytes,
    etag: str,
    ttl_seconds: int,
) -> Response:
    headers = {
        "ETag": etag,
        "Cache-Control": f"public, max-age={ttl_seconds}" if ttl_seconds > 0 else "no-cache",
    }
    if _etag_matches(request, etag):
        return Response(status_code=304, headers=headers)
    return Response(content=body, media_type="application/json", headers=headers)


def _earliest_expiry_from_items(items: List[NoticePublicResponse]) -> Optional[datetime]:
    expiries = [item.expires_at for item in items if item.expires_at is not None]
    return min(expiries) if expiries else None


async def _serve_cached(
    request: Request,
    cache_key: str,
    loader,
    expiry_extractor,
) -> Response:
    ttl = get_settings().PUBLIC_NOTICE_CACHE_TTL_SECONDS
    if ttl > 0:
        hit = public_notice_cache.get(cache_key)
        if hit is not None:
            return _build_json_response(request, hit.body, hit.etag, ttl)

    gen_before = public_notice_cache.generation()
    async with _get_db_semaphore():
        data = await anyio.to_thread.run_sync(_run_with_db, request, loader)

    body = json.dumps(jsonable_encoder(data), separators=(",", ":")).encode("utf-8")
    earliest_exp = expiry_extractor(data)
    entry = public_notice_cache.set(
        key=cache_key,
        body=body,
        ttl_seconds=ttl,
        earliest_notice_expiry=earliest_exp,
        expected_generation=gen_before,
    )
    return _build_json_response(request, entry.body, entry.etag, ttl)


@router.get(
    "",
    response_model=PaginatedResponse[NoticePublicResponse],
    summary="List published public notices",
)
async def list_public_notices(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    category_slug: Optional[str] = Query(default=None),
    category_id: Optional[uuid.UUID] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=200),
    pinned_only: bool = Query(default=False),
) -> Response:
    """Retrieve paginated active published notices (excluding drafts, archived, and expired)."""
    key = f"list:{page}:{page_size}:{category_slug or ''}:{category_id or ''}:{(search or '').strip().lower()}:{int(pinned_only)}"
    return await _serve_cached(
        request=request,
        cache_key=key,
        loader=lambda db: NoticeService(db).list_public_notices(
            page=page,
            page_size=page_size,
            category_slug=category_slug,
            category_id=category_id,
            search=search,
            pinned_only=pinned_only,
        ),
        expiry_extractor=lambda data: _earliest_expiry_from_items(data.items),
    )


@router.get(
    "/featured",
    response_model=List[NoticePublicResponse],
    summary="List featured and pinned public notices",
)
async def list_featured_notices(
    request: Request,
    limit: int = Query(default=6, ge=1, le=20),
) -> Response:
    """Retrieve featured and pinned active notices for homepage highlights."""
    return await _serve_cached(
        request=request,
        cache_key=f"featured:{limit}",
        loader=lambda db: NoticeService(db).list_featured_public_notices(limit=limit),
        expiry_extractor=_earliest_expiry_from_items,
    )


@router.get(
    "/categories",
    response_model=List[NoticeCategoryPublicResponse],
    summary="List notice categories with active notice counts",
)
async def list_public_categories(request: Request) -> Response:
    """Retrieve all active notice categories and counts of published notices."""
    return await _serve_cached(
        request=request,
        cache_key="categories",
        loader=lambda db: NoticeService(db).list_public_categories(),
        expiry_extractor=lambda _: None,
    )


@router.get(
    "/{notice_id}",
    response_model=NoticePublicResponse,
    summary="Get details of a single published notice",
)
async def get_public_notice(
    request: Request,
    notice_id: uuid.UUID,
) -> Response:
    """Retrieve a single active published notice with image, PDF, and video details."""
    return await _serve_cached(
        request=request,
        cache_key=f"detail:{notice_id}",
        loader=lambda db: NoticeService(db).get_public_notice(notice_id),
        expiry_extractor=lambda data: data.expires_at,
    )
