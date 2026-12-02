"""A small in-memory rate limiter (sliding window).

Used in two places:
  * login:  stops someone guessing a password thousands of times;
  * tutor:  stops one account flooding the LLM (which costs money or CPU).

How it works: for each key (for example "login:asha@example.com") we keep the
times of recent requests. A new request is allowed only if fewer than `limit`
of them happened in the last `window_seconds`.

Limitation worth knowing for the viva: the counts live in this process's
memory. That is correct for our single backend container. With several backend
containers you would keep the counts in Redis instead, so they are shared.
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, status

_requests: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(key: str, *, limit: int, window_seconds: int) -> None:
    """Record one request for `key`, or raise 429 if the key is over its limit."""
    now = time.monotonic()
    recent = _requests[key]

    # Forget requests that have left the window.
    while recent and now - recent[0] > window_seconds:
        recent.popleft()

    if len(recent) >= limit:
        retry_after = int(window_seconds - (now - recent[0])) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many attempts. Try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )
    recent.append(now)


def clear_rate_limits(key: str | None = None) -> None:
    """Forget one key (after a successful login) or everything (in tests)."""
    if key is None:
        _requests.clear()
    else:
        _requests.pop(key, None)
