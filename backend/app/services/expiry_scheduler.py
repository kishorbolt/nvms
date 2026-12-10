"""Background asyncio scheduler for automatic notice expiration."""

import asyncio
import logging
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.repositories.notice_repository import NoticeRepository

logger = logging.getLogger(__name__)


def run_expiry_sweep_once(session_factory: Callable[[], Session] = SessionLocal) -> int:
    """Execute one atomic database sweep transitioning overdue published notices to EXPIRED."""
    db = session_factory()
    try:
        repo = NoticeRepository(db)
        expired_count = repo.expire_overdue_notices()
        if expired_count > 0:
            logger.info("Automatically transitioned %d overdue notice(s) to EXPIRED.", expired_count)
        return expired_count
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
