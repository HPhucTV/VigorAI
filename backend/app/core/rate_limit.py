# [OWNER: M3] Pure-Python Sliding-Window In-Memory Rate Limiter (Zero External Deps)
import math
import threading
import time
from collections import deque
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, status

from app.core.config import settings

_lock = threading.Lock()
_requests_by_key: dict[tuple[str, str], deque[float]] = {}
_bucket_windows: dict[str, int] = {}
_last_prune_ts: float = 0.0
_PRUNE_INTERVAL_SECONDS = 60.0


def get_client_ip(request: Request) -> str:
    """Lay IP client tu X-Forwarded-For (phan tu dau tien) hoac request.client.host."""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _prune_stale_entries(now: float) -> None:
    global _last_prune_ts
    if now - _last_prune_ts < _PRUNE_INTERVAL_SECONDS:
        return
    _last_prune_ts = now
    stale_keys: list[tuple[str, str]] = []
    for key, timestamps in _requests_by_key.items():
        window = _bucket_windows.get(key[0], 60)
        cutoff = now - window
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()
        if not timestamps:
            stale_keys.append(key)
    for key in stale_keys:
        del _requests_by_key[key]


def check_rate_limit(
    bucket: str,
    client_ip: str,
    max_requests: int,
    window_seconds: int,
) -> tuple[bool, int]:
    """Kiem tra gioi han tan suat sliding-window. Tra ve (allowed, retry_after_seconds)."""
    if not settings.RATE_LIMIT_ENABLED:
        return True, 0

    now = time.monotonic()
    cutoff = now - window_seconds
    key = (bucket, client_ip)

    with _lock:
        _bucket_windows[bucket] = max(_bucket_windows.get(bucket, 0), window_seconds)
        _prune_stale_entries(now)

        timestamps = _requests_by_key.get(key)
        if timestamps is None:
            timestamps = deque()
            _requests_by_key[key] = timestamps

        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        if len(timestamps) >= max_requests:
            oldest = timestamps[0]
            retry_after = max(1, int(math.ceil(window_seconds - (now - oldest))))
            return False, retry_after

        timestamps.append(now)
        return True, 0


def reset_rate_limiter() -> None:
    """Xoa toan bo trang thai rate limiter phuc vu kiem thu tu dong."""
    global _last_prune_ts
    with _lock:
        _requests_by_key.clear()
        _bucket_windows.clear()
        _last_prune_ts = 0.0


def rate_limit_dependency(
    bucket: str,
    max_requests: int,
    window_seconds: int,
) -> Callable[[Request], Awaitable[None]]:
    """Tao FastAPI dependency chan yeu cau vuot nguong voi HTTP 429 + Retry-After."""

    async def _dependency(request: Request) -> None:
        client_ip = get_client_ip(request)
        allowed, retry_after = check_rate_limit(
            bucket=bucket,
            client_ip=client_ip,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Quá nhiều yêu cầu. Vui lòng thử lại sau.",
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency
