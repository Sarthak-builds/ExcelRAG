import pytest

from excelrag.api.rate_limit import SlidingWindowLimiter
from excelrag.core.errors import RateLimitedError


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_limiter_refuses_the_call_over_the_limit_when_inside_the_window() -> None:
    limiter = SlidingWindowLimiter(limit=2, window_seconds=60, clock=_Clock())

    limiter.check("1.2.3.4")
    limiter.check("1.2.3.4")

    with pytest.raises(RateLimitedError):
        limiter.check("1.2.3.4")


def test_limiter_allows_the_call_again_when_the_window_has_passed() -> None:
    clock = _Clock()
    limiter = SlidingWindowLimiter(limit=1, window_seconds=60, clock=clock)
    limiter.check("1.2.3.4")

    clock.now += 61

    limiter.check("1.2.3.4")


def test_limiter_counts_each_caller_apart_when_two_callers_share_the_limiter() -> None:
    limiter = SlidingWindowLimiter(limit=1, window_seconds=60, clock=_Clock())
    limiter.check("1.2.3.4")

    limiter.check("5.6.7.8")
