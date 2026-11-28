"""Small, dependency-free security controls for the public educational API.

Operator diagnostics use a shared bearer token. Rate limiting is in-process and
keyed by the directly connected TCP client. Forwarding headers are deliberately
ignored: they are client-controlled unless a trusted proxy rewrites them.
Production deployments must enforce equivalent limits at a trusted reverse
proxy, especially with multiple workers.
"""

from __future__ import annotations

import itertools
import os
import secrets
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass
from typing import Deque, Dict, Iterator, Optional

from fastapi import HTTPException, Request


@dataclass(frozen=True)
class RateLimitConfig:
    """Configurable fixed-window limits for expensive endpoints."""

    evaluate_per_minute: int = 30
    synthetic_per_minute: int = 60
    preview_per_minute: int = 60
    assistant_per_minute: int = 15
    diagnostics_per_minute: int = 10

    @classmethod
    def from_env(cls) -> "RateLimitConfig":
        """Read positive integer overrides; invalid values use safe defaults."""

        def positive(name: str, default: int) -> int:
            try:
                return max(1, int(os.getenv(name, str(default))))
            except ValueError:
                return default

        return cls(
            evaluate_per_minute=positive("RATE_LIMIT_EVALUATE_PER_MINUTE", 30),
            synthetic_per_minute=positive("RATE_LIMIT_SYNTHETIC_PER_MINUTE", 60),
            preview_per_minute=positive("RATE_LIMIT_PREVIEW_PER_MINUTE", 60),
            assistant_per_minute=positive("RATE_LIMIT_ASSISTANT_PER_MINUTE", 15),
            diagnostics_per_minute=positive("RATE_LIMIT_DIAGNOSTICS_PER_MINUTE", 10),
        )


class InMemoryRateLimiter:
    """Thread-safe, bounded fixed-window limiter scoped to one API process."""

    def __init__(self, max_keys: int = 4096, cleanup_budget: int = 64) -> None:
        self._lock = threading.Lock()
        self._hits: "OrderedDict[str, Deque[float]]" = OrderedDict()
        self._max_keys = max(1, max_keys)
        self._cleanup_budget = max(1, cleanup_budget)

    def clear(self) -> None:
        """Drop all windows; useful for isolated tests and process restarts."""
        with self._lock:
            self._hits.clear()

    def bucket_count(self) -> int:
        """Return the number of retained client buckets (for observability)."""
        with self._lock:
            return len(self._hits)

    def _expire(self, hits: Deque[float], now: float, window_seconds: int) -> bool:
        """Drop expired hits and report whether the bucket is still active."""
        cutoff = now - window_seconds
        while hits and hits[0] <= cutoff:
            hits.popleft()
        return bool(hits)

    def _sweep_locked(
        self, now: float, window_seconds: int, budget: Optional[int]
    ) -> int:
        """Remove empty/expired buckets under the caller's lock.

        ``budget`` bounds per-request work to the oldest entries. Passing None
        performs a full sweep for explicit maintenance or tests.
        """
        keys: Iterator[str] = (
            iter(self._hits) if budget is None else itertools.islice(self._hits, budget)
        )
        stale = [
            key for key in keys if not self._expire(self._hits[key], now, window_seconds)
        ]
        for key in stale:
            self._hits.pop(key, None)
        return len(stale)

    def prune_expired(self, window_seconds: int = 60) -> int:
        """Explicitly remove all expired/empty windows; returns removed count."""
        with self._lock:
            return self._sweep_locked(time.monotonic(), window_seconds, None)

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        bucket_name = key.partition(":")[0]
        with self._lock:
            # Bounded sweep prevents inactive clients from accumulating forever.
            self._sweep_locked(now, window_seconds, self._cleanup_budget)
            hits = self._hits.get(key)
            if hits is None:
                hits = deque()
                self._hits[key] = hits
            else:
                self._hits.move_to_end(key)
            self._expire(hits, now, window_seconds)
            if len(hits) >= limit:
                retry_after = max(1, int(window_seconds - (now - hits[0]) + 0.999))
                raise HTTPException(
                    status_code=429,
                    detail=(
                        f"Rate limit exceeded for {bucket_name}; "
                        f"retry after {retry_after} seconds."
                    ),
                    headers={"Retry-After": str(retry_after)},
                )
            hits.append(now)
            self._hits.move_to_end(key)
            # Hard cap retains the most recently active bounded set of clients.
            while len(self._hits) > self._max_keys:
                self._hits.popitem(last=False)


def _client_key(request: Request) -> str:
    """Use the directly connected TCP peer; never trust forwarding headers.

    ``X-Forwarded-For``, ``X-Real-IP`` and similar headers are client-supplied
    unless a trusted proxy overwrites them. A deployment behind a proxy must
    strip/overwrite those headers at the trusted hop and enforce the same
    limits at the edge. In-process counters are not shared between workers.
    """
    return request.client.host if request.client else "unknown"


def operator_authorized(request: Request) -> bool:
    """Return true only for a valid bearer token with a configured secret."""
    settings = getattr(request.app.state, "settings", None)
    expected = getattr(settings, "operator_token", None)
    if not expected:
        return False
    scheme, separator, token = request.headers.get("Authorization", "").partition(" ")
    if not separator or scheme.lower() != "bearer":
        return False
    return secrets.compare_digest(token.strip(), expected)


def rate_limit(bucket: str, limit_field: str):
    """Build a FastAPI dependency that applies the named per-minute limit."""

    def dependency(request: Request) -> None:
        settings = getattr(request.app.state, "settings", None)
        limits = getattr(settings, "rate_limits", RateLimitConfig())
        limit = max(1, int(getattr(limits, limit_field)))
        key = f"{bucket}:{_client_key(request)}"
        request.app.state.rate_limiter.check(key, limit)

    return dependency
