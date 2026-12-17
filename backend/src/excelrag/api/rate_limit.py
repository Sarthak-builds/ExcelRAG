import time
from collections import defaultdict, deque
from collections.abc import Callable

from excelrag.core.errors import RateLimitedError


class SlidingWindowLimiter:
    """Allows `limit` calls per caller in any `window_seconds`. Kept in memory: one API process."""

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        message: str = "too many requests, try again in a minute",
    ) -> None:
        self._message = message
        self._limit = limit
        self._window = window_seconds
        self._clock = clock  # passed in so tests move time without sleeping
        self._calls: defaultdict[str, deque[float]] = defaultdict(deque)

    def check(self, caller: str) -> None:
        now = self._clock()
        calls = self._calls[caller]
        while calls and now - calls[0] >= self._window:
            calls.popleft()
        if len(calls) >= self._limit:
            raise RateLimitedError(self._message)
        calls.append(now)
