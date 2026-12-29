"""Background asyncio scheduler for automatic notice expiration & token cleanup."""

import asyncio
import logging
from typing import Callable, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.repositories.admin_repository import AdminRepository
from app.repositories.notice_repository import NoticeRepository
from app.utils.public_cache import public_notice_cache

logger = logging.getLogger(__name__)

# Stable 64-bit key for PostgreSQL session-level advisory lock across workers
EXPIRY_SWEEP_LOCK_KEY = 731849201


def run_expiry_sweep_once(session_factory: Callable[[], Session] = SessionLocal) -> int:
    """Execute one atomic sweep transitioning overdue published notices to EXPIRED.

    Also purges expired entries from revoked_tokens. Uses a PostgreSQL
    transaction-scoped advisory lock (pg_try_advisory_xact_lock) so the lock is
    always released automatically on commit, rollback, error, or disconnect —
    it can never leak onto a pooled connection.
    """
    db = session_factory()
    try:
        bind = db.get_bind()
        is_postgres = bind is not None and bind.dialect.name == "postgresql"
        if is_postgres:
            lock_acquired = bool(
                db.execute(
                    text("SELECT pg_try_advisory_xact_lock(:key)"),
                    {"key": EXPIRY_SWEEP_LOCK_KEY},
                ).scalar()
            )
            if not lock_acquired:
                db.rollback()
                return 0

        repo = NoticeRepository(db)
        expired_count = repo.expire_overdue_notices(commit=False)
        purged_tokens = AdminRepository(db).purge_expired_revoked_tokens(commit=False)
        db.commit()

        if expired_count > 0:
            public_notice_cache.invalidate()
            logger.info("Automatically transitioned %d overdue notice(s) to EXPIRED.", expired_count)
        if purged_tokens > 0:
            logger.info("Purged %d expired revoked JWT token(s).", purged_tokens)

        return expired_count
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class NoticeExpiryScheduler:
    """Periodic background task running inside FastAPI lifespan."""

    def __init__(
        self,
        interval_seconds: int = 60,
        session_factory: Callable[[], Session] = SessionLocal,
    ) -> None:
        self.interval_seconds = max(1, interval_seconds)
        self.session_factory = session_factory
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

    async def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                await asyncio.to_thread(run_expiry_sweep_once, self.session_factory)
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                logger.exception("Error during automatic notice expiry sweep: %s", exc)

            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=self.interval_seconds)
            except asyncio.TimeoutError:
                continue

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._stop_event.clear()
            self._task = asyncio.create_task(self._loop(), name="notice-expiry-scheduler")

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
