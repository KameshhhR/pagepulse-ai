"""
Lightweight in-memory sliding-window rate limiter.

For a single-process deployment this is sufficient and adds zero external
dependencies. For a multi-process/horizontally-scaled deployment, swap the
`_buckets` dict for a Redis INCR+EXPIRE pattern (documented inline below) --
the public `check` interface would not need to change.
"""
import time
from collections import defaultdict, deque

from fastapi import Request, HTTPException, status

from app.config import get_settings

settings = get_settings()

# key -> deque of request timestamps within the current window
_buckets: dict[str, deque] = defaultdict(deque)


def _client_key(request: Request) -> str:
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return f"key:{api_key}"
    return f"ip:{request.client.host if request.client else 'unknown'}"


async def rate_limit_dependency(request: Request):
    key = _client_key(request)
    now = time.time()
    window = settings.RATE_LIMIT_WINDOW_SECONDS
    bucket = _buckets[key]

    # drop timestamps outside the window
    while bucket and bucket[0] <= now - window:
        bucket.popleft()

    if len(bucket) >= settings.RATE_LIMIT_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: {settings.RATE_LIMIT_REQUESTS} requests "
                   f"per {window}s. Try again shortly.",
        )
    bucket.append(now)

# --- Production upgrade path (Redis, documented not implemented) ---
# async def rate_limit_dependency(request: Request, redis=Depends(get_redis)):
#     key = f"ratelimit:{_client_key(request)}"
#     count = await redis.incr(key)
#     if count == 1:
#         await redis.expire(key, settings.RATE_LIMIT_WINDOW_SECONDS)
#     if count > settings.RATE_LIMIT_REQUESTS:
#         raise HTTPException(429, "Rate limit exceeded")
