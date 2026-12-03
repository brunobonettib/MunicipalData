"""Bounded process-local login limiter for a single application instance."""

from collections import OrderedDict, deque
from threading import Lock
from time import monotonic

from municipaldata.core.exceptions import RateLimitError


class LoginRateLimiter:
    """Limit both source IPs and normalized identities with bounded memory."""

    def __init__(
        self,
        *,
        max_attempts: int,
        window_seconds: int,
        max_tracked_keys: int = 10_000,
    ) -> None:
        if max_attempts < 1 or window_seconds < 1 or max_tracked_keys < 2:
            raise ValueError("Rate-limit settings must be positive and bounded.")
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._max_tracked_keys = max_tracked_keys
        self._attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = Lock()

    @property
    def tracked_key_count(self) -> int:
        with self._lock:
            return len(self._attempts)

    def check(self, client_ip: str, identity: str | None = None) -> None:
        """Record an attempt and reject when either dimension is exhausted."""
        normalized_identity = (identity or client_ip).strip().casefold()
        keys = (f"ip:{client_ip}", f"identity:{normalized_identity}")
        now = monotonic()
        with self._lock:
            self._remove_expired(now)
            attempts = []
            for key in keys:
                entry = self._entry(key)
                # Pin dimensions used by this decision before a new dimension
                # can trigger LRU eviction.
                self._attempts.move_to_end(key)
                attempts.append(entry)
            if any(len(entry) >= self._max_attempts for entry in attempts):
                raise RateLimitError()
            for key, entry in zip(keys, attempts, strict=True):
                entry.append(now)
                self._attempts.move_to_end(key)

    def reset_identity(self, identity: str) -> None:
        """Reset only the successful identity; retain source-IP pressure."""
        with self._lock:
            self._attempts.pop(f"identity:{identity.strip().casefold()}", None)

    def reset_after_success(self, client_ip: str, identity: str) -> None:
        """Remove the successful attempt while retaining prior IP failures."""
        with self._lock:
            self._attempts.pop(f"identity:{identity.strip().casefold()}", None)
            ip_key = f"ip:{client_ip}"
            attempts = self._attempts.get(ip_key)
            if attempts:
                attempts.pop()
                if not attempts:
                    self._attempts.pop(ip_key, None)

    def reset(self, key: str) -> None:
        """Backward-compatible identity reset used by older callers."""
        self.reset_identity(key)

    def _entry(self, key: str) -> deque[float]:
        entry = self._attempts.get(key)
        if entry is not None:
            return entry
        while len(self._attempts) >= self._max_tracked_keys:
            self._attempts.popitem(last=False)
        entry = deque()
        self._attempts[key] = entry
        return entry

    def _remove_expired(self, now: float) -> None:
        expired_keys: list[str] = []
        for key, attempts in self._attempts.items():
            while attempts and now - attempts[0] >= self._window_seconds:
                attempts.popleft()
            if not attempts:
                expired_keys.append(key)
        for key in expired_keys:
            self._attempts.pop(key, None)
