"""Bounded, expiry-aware in-memory micro-cache for public read-only Notice APIs.

Design goals:
- Stores pre-serialized UTF-8 JSON bytes + strong ETag to avoid repeated DB queries,
  Pydantic validation, and JSON encoding under concurrent read bursts.
- Bounded entry count (LRU eviction) prevents unbounded memory growth from arbitrary
  search strings.
- Invalidated immediately on any admin notice mutation or expiry sweep that transitions
  rows in the handling worker. Across multiple workers, entries expire after
  PUBLIC_NOTICE_CACHE_TTL_SECONDS (default: 5s).
- Earliest-expiry tracking ensures a cached response is treated as a MISS the moment
  any notice inside it reaches its expires_at timestamp.
"""

from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime
import hashlib
from threading import Lock
import time
from typing import Optional

from app.utils.datetime_utils import ensure_utc, utc_now


@dataclass(frozen=True)
class CachedJsonResponse:
    body: bytes
    etag: str
    expires_monotonic: float
    earliest_notice_expiry: Optional[datetime] = None


class PublicNoticeCache:
    """Thread-safe bounded TTL cache for serialized public notice JSON payloads."""

    def __init__(self, max_entries: int = 256) -> None:
        self.max_entries = max(16, max_entries)
        self._store: OrderedDict[str, CachedJsonResponse] = OrderedDict()
        self._generation = 0
        self._lock = Lock()

    def generation(self) -> int:
        with self._lock:
            return self._generation

    def get(self, key: str) -> Optional[CachedJsonResponse]:
        now_mono = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            if now_mono >= entry.expires_monotonic:
                del self._store[key]
                return None
            if entry.earliest_notice_expiry is not None and utc_now() >= entry.earliest_notice_expiry:
                del self._store[key]
                return None
            self._store.move_to_end(key)
            return entry

    def set(
        self,
        key: str,
        body: bytes,
        ttl_seconds: float,
        earliest_notice_expiry: Optional[datetime] = None,
        expected_generation: Optional[int] = None,
    ) -> CachedJsonResponse:
        etag = f'"{hashlib.blake2b(body, digest_size=12).hexdigest()}"'
        entry = CachedJsonResponse(
            body=body,
            etag=etag,
            expires_monotonic=time.monotonic() + ttl_seconds,
            earliest_notice_expiry=ensure_utc(earliest_notice_expiry),
        )
        if ttl_seconds <= 0:
            return entry

        with self._lock:
            # Skip caching if an invalidation happened while this query was in flight
            if expected_generation is not None and expected_generation != self._generation:
                return entry
            self._store[key] = entry
            self._store.move_to_end(key)
            while len(self._store) > self.max_entries:
                self._store.popitem(last=False)
        return entry

    def invalidate(self) -> None:
        with self._lock:
            self._store.clear()
            self._generation += 1


public_notice_cache = PublicNoticeCache(max_entries=256)
