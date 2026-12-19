# [OWNER: M3] Async 50-CCU Load Test cho Core FastAPI + PostgreSQL 16 (T-M3-14)
"""Chay load test 50 nguoi dung dong thoi (CCU) khong dung thu vien ngoai httpx/asyncio.

Vi du:
    python tests/load_test_50ccu.py --base-url http://127.0.0.1:8000 --ccu 50 --duration 15
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import sys
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx


@dataclass
class EndpointStats:
    latencies_ms: list[float] = field(default_factory=list)
    status_2xx: int = 0
    status_4xx: int = 0
    status_5xx: int = 0
    errors: int = 0


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 2)
    rank = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return round(sorted_vals[lo], 2)
    frac = rank - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def _record(
    stats_by_ep: dict[str, EndpointStats],
    ep: str,
    status_code: int | None,
    elapsed_ms: float,
) -> None:
    bucket = stats_by_ep.setdefault(ep, EndpointStats())
    bucket.latencies_ms.append(elapsed_ms)
    if status_code is None:
        bucket.errors += 1
    elif 200 <= status_code < 300:
        bucket.status_2xx += 1
    elif 400 <= status_code < 500:
        bucket.status_4xx += 1
    else:
        bucket.status_5xx += 1


async def _run_virtual_user(
    vu_idx: int,
    base_url: str,
    stop_at: float,
    stats_by_ep: dict[str, EndpointStats],
) -> None:
    fake_ip = f"10.42.{vu_idx // 250}.{(vu_idx % 250) + 1}"
    email = f"load_{vu_idx}_{uuid.uuid4().hex[:8]}@vigorai.app"
    password = "LoadTestPassword123!"
    bio_id = str(uuid.uuid4())
    today_iso = "2026-12-13"

    limits = httpx.Limits(max_connections=4, max_keepalive_connections=2)
    async with httpx.AsyncClient(
        base_url=base_url.rstrip("/"),
        timeout=15.0,
        limits=limits,
        headers={"X-Forwarded-For": fake_ip},
    ) as client:
        # 1. Setup: Register user -> get JWT Bearer token
        t0 = time.perf_counter()
        try:
            reg_res = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": email,
                    "password": password,
                    "full_name": f"Load User {vu_idx}",
                    "gender": "MALE",
                    "height_cm": 173.0,
                    "fitness_goal": "MAINTAIN",
                    "medical_disclaimer_accepted": True,
                },
            )
            _record(stats_by_ep, "POST /auth/register", reg_res.status_code, (time.perf_counter() - t0) * 1000.0)
        except Exception:
            _record(stats_by_ep, "POST /auth/register", None, (time.perf_counter() - t0) * 1000.0)
            return

        if reg_res.status_code != 201:
            return
        token = reg_res.json()["access_token"]
        auth_headers = {"Authorization": f"Bearer {token}", "X-Forwarded-For": fake_ip}

        # 2. Load loop
        iteration = 0
        while time.perf_counter() < stop_at:
            step = iteration % 5
            iteration += 1
            if step == 0:
                ep = "GET /healthz"
                start = time.perf_counter()
                try:
                    r = await client.get("/healthz")
                    _record(stats_by_ep, ep, r.status_code, (time.perf_counter() - start) * 1000.0)
                except Exception:
                    _record(stats_by_ep, ep, None, (time.perf_counter() - start) * 1000.0)
            elif step == 1:
                ep = "GET /api/v1/exercises"
                start = time.perf_counter()
                try:
                    r = await client.get("/api/v1/exercises", headers=auth_headers)
                    _record(stats_by_ep, ep, r.status_code, (time.perf_counter() - start) * 1000.0)
                except Exception:
                    _record(stats_by_ep, ep, None, (time.perf_counter() - start) * 1000.0)
            elif step == 2:
                ep = "POST /api/v1/sync/push"
                start = time.perf_counter()
                try:
                    r = await client.post(
                        "/api/v1/sync/push",
                        headers=auth_headers,
                        json={
                            "biometric_logs": [
                                {
                                    "id": bio_id,
                                    "weight_kg": 70.0 + (iteration % 5) * 0.1,
                                    "logged_date": today_iso,
                                    "updated_at": "2026-12-13T10:00:00Z",
                                }
                            ],
                            "daily_health_logs": [
                                {
                                    "log_date": today_iso,
                                    "steps_count": 5000 + iteration * 10,
                                    "water_ml": 1500,
                                    "updated_at": "2026-12-13T10:00:00Z",
                                }
                            ],
                        },
                    )
                    _record(stats_by_ep, ep, r.status_code, (time.perf_counter() - start) * 1000.0)
                except Exception:
                    _record(stats_by_ep, ep, None, (time.perf_counter() - start) * 1000.0)
            elif step == 3:
                ep = "GET /api/v1/sync/pull"
                start = time.perf_counter()
                try:
                    r = await client.get("/api/v1/sync/pull", headers=auth_headers)
                    _record(stats_by_ep, ep, r.status_code, (time.perf_counter() - start) * 1000.0)
                except Exception:
                    _record(stats_by_ep, ep, None, (time.perf_counter() - start) * 1000.0)
            else:
                ep = "GET /api/v1/analytics/summary"
                start = time.perf_counter()
                try:
                    r = await client.get("/api/v1/analytics/summary?days=30", headers=auth_headers)
                    _record(stats_by_ep, ep, r.status_code, (time.perf_counter() - start) * 1000.0)
                except Exception:
                    _record(stats_by_ep, ep, None, (time.perf_counter() - start) * 1000.0)
            await asyncio.sleep(0.05)

        # 3. Teardown: Delete virtual user so PostgreSQL stays clean
        td_start = time.perf_counter()
        try:
            del_r = await client.delete("/api/v1/users/me", headers=auth_headers)
            _record(stats_by_ep, "DELETE /users/me", del_r.status_code, (time.perf_counter() - td_start) * 1000.0)
        except Exception:
            _record(stats_by_ep, "DELETE /users/me", None, (time.perf_counter() - td_start) * 1000.0)


async def run_load_test(base_url: str, ccu: int, duration_sec: float) -> dict[str, Any]:
    stats_by_ep: dict[str, EndpointStats] = {}
    wall_start = time.perf_counter()
    stop_at = wall_start + duration_sec

    await asyncio.gather(
        *[_run_virtual_user(i, base_url, stop_at, stats_by_ep) for i in range(ccu)]
    )
    wall_elapsed = max(0.001, time.perf_counter() - wall_start)

    all_latencies: list[float] = []
    total_2xx = 0
    total_4xx = 0
    total_5xx = 0
    total_errors = 0
    endpoints_summary: dict[str, Any] = {}

    for ep, st in sorted(stats_by_ep.items()):
        sorted_lat = sorted(st.latencies_ms)
        all_latencies.extend(sorted_lat)
        total_2xx += st.status_2xx
        total_4xx += st.status_4xx
        total_5xx += st.status_5xx
        total_errors += st.errors
        ep_total = st.status_2xx + st.status_4xx + st.status_5xx + st.errors
        endpoints_summary[ep] = {
            "count": ep_total,
            "2xx": st.status_2xx,
            "4xx": st.status_4xx,
            "5xx": st.status_5xx,
            "errors": st.errors,
            "p50_ms": _percentile(sorted_lat, 50),
            "p95_ms": _percentile(sorted_lat, 95),
            "p99_ms": _percentile(sorted_lat, 99),
            "max_ms": round(max(sorted_lat), 2) if sorted_lat else 0.0,
        }

    total_requests = total_2xx + total_4xx + total_5xx + total_errors
    all_sorted = sorted(all_latencies)
    success_rate = (total_2xx / total_requests * 100.0) if total_requests > 0 else 0.0

    return {
        "base_url": base_url,
        "ccu": ccu,
        "duration_sec": round(wall_elapsed, 2),
        "total_requests": total_requests,
        "rps": round(total_requests / wall_elapsed, 2),
        "status_2xx": total_2xx,
        "status_4xx": total_4xx,
        "status_5xx": total_5xx,
        "network_errors": total_errors,
        "success_rate_pct": round(success_rate, 2),
        "latency_ms": {
            "mean": round(statistics.mean(all_sorted), 2) if all_sorted else 0.0,
            "p50": _percentile(all_sorted, 50),
            "p95": _percentile(all_sorted, 95),
            "p99": _percentile(all_sorted, 99),
            "max": round(max(all_sorted), 2) if all_sorted else 0.0,
        },
        "endpoints": endpoints_summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="VigorAI 50-CCU async load test")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--ccu", type=int, default=50)
    parser.add_argument("--duration", type=float, default=15.0)
    parser.add_argument("--report-json", default="")
    args = parser.parse_args()

    summary = asyncio.run(run_load_test(args.base_url, args.ccu, args.duration))
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    if args.report_json:
        out_path = Path(args.report_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    passed = summary["status_5xx"] == 0 and summary["success_rate_pct"] >= 99.0
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
