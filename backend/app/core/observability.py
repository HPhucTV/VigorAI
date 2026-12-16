# [OWNER: M3] Runtime Observability, Slow-Request Logging & Security Headers (T-M3-12, T-M3-13)
import logging
import threading
from collections import deque
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings

perf_logger = logging.getLogger("vigorai.perf")

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


class RuntimeMetrics:
    """Bo dem metrics hieu nang nhe trong bo nho cho giam sat Production."""

    def __init__(self, max_samples: int = 500) -> None:
        self._lock = threading.Lock()
        self._max_samples = max_samples
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._started_at = datetime.now(timezone.utc)
            self._total_requests = 0
            self._status_4xx = 0
            self._status_5xx = 0
            self._slow_requests = 0
            self._latencies_ms: deque[float] = deque(maxlen=self._max_samples)

    def record(self, status_code: int, duration_ms: float, is_slow: bool) -> None:
        with self._lock:
            self._total_requests += 1
            if 400 <= status_code < 500:
                self._status_4xx += 1
            elif status_code >= 500:
                self._status_5xx += 1
            if is_slow:
                self._slow_requests += 1
            self._latencies_ms.append(round(duration_ms, 2))

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            samples = list(self._latencies_ms)
            uptime_sec = round(
                (datetime.now(timezone.utc) - self._started_at).total_seconds(), 1
            )
            if samples:
                avg_ms = round(sum(samples) / len(samples), 2)
                max_ms = round(max(samples), 2)
            else:
                avg_ms = 0.0
                max_ms = 0.0
            return {
                "uptime_seconds": uptime_sec,
                "total_requests": self._total_requests,
                "status_4xx": self._status_4xx,
                "status_5xx": self._status_5xx,
                "slow_requests": self._slow_requests,
                "recent_avg_ms": avg_ms,
                "recent_max_ms": max_ms,
            }


runtime_metrics = RuntimeMetrics()


def record_request(
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    client_ip: str,
) -> None:
    """Ghi nhan metrics va log canh bao khi request cham hoac phat sinh loi 5xx."""
    is_slow = duration_ms >= settings.SLOW_REQUEST_THRESHOLD_MS
    runtime_metrics.record(status_code=status_code, duration_ms=duration_ms, is_slow=is_slow)

    if status_code >= 500 or is_slow:
        perf_logger.warning(
            "method=%s path=%s status=%d duration_ms=%.2f ip=%s slow=%s",
            method,
            path,
            status_code,
            duration_ms,
            client_ip,
            is_slow,
        )
    elif not (path == "/healthz" and status_code == 200):
        perf_logger.info(
            "method=%s path=%s status=%d duration_ms=%.2f ip=%s",
            method,
            path,
            status_code,
            duration_ms,
            client_ip,
        )
