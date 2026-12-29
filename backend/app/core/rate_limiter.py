"""Lightweight thread-safe in-memory sliding-window rate limiter for auth endpoints.

Note: Suitable for single-worker deployments or as a local burst guard. For
multi-worker or multi-instance production deployments, enforce login rate limits
at the reverse proxy (e.g., Nginx limit_req) or with a shared Redis store.
"""

from collections import deque
from threading import Lock
import time
from typing import Deque, Dict, Tuple


class SlidingWindowRateLimiter:
    """Tracks per-key request timestamps inside a rolling time window."""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 300) -> None:
        self.max_attempts = max(1, max_attempts)
        self.window_seconds = max(1, window_seconds)
        self._hits: Dict[str, Deque[float]] = {}
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> Deque[float]:
        cutoff = now - self.window_seconds
        bucket = self._hits.get(key)
        if bucket is None:
            bucket = deque()
            self._hits[key] = bucket
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        return bucket

    def check_and_record(self, key: str) -> Tuple[bool, int]:
        """Return (allowed, retry_after_seconds) and record the attempt if allowed."""
        now = time.monotonic()
        with self._lock:
            bucket = self._prune(key, now)
            if len(bucket) >= self.max_attempts:
                retry_after = max(1, int(self.window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            # Opportunistic cleanup to keep memory bounded under many unique keys
            if len(self._hits) > 5000:
                cutoff = now - self.window_seconds
                stale = [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]
                for k in stale:
                    del self._hits[k]
            return True, 0

    def reset(self, key: str) -> None:
        """Clear failed attempts for a key (e.g., after successful login)."""
        with self._lock:
            self._hits.pop(key, None)

    def clear_all(self) -> None:
        """Clear all tracked keys (useful in isolated tests)."""
        with self._lock:
            self._hits.clear()


login_rate_limiter = SlidingWindowRateLimiter()
