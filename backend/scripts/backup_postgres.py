# [OWNER: M3] Backup PostgreSQL & Uptime Verification Script (T-M3-13, T-M3-15)
"""Cong cu sao luu PostgreSQL va kiem tra uptime cac endpoint bat buoc Production.

Vi du:
    python scripts/backup_postgres.py --check-uptime --base-url https://vigorai-production.up.railway.app
    python scripts/backup_postgres.py --backup-pg --output-dir ./backups --keep-days 7
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx


def check_uptime(
    base_url: str,
    timeout_sec: float = 15.0,
    deep_health: bool = False,
) -> dict[str, Any]:
    root = base_url.rstrip("/")
    targets = [
        "/healthz",
        "/delete-account",
        "/api/v1/users/privacy-policy",
    ]
    if deep_health:
        targets.append("/healthz?deep=true")
    results: list[dict[str, Any]] = []
    all_ok = True

    with httpx.Client(timeout=timeout_sec, follow_redirects=True) as client:
        for path in targets:
            url = f"{root}{path}"
            t0 = time.perf_counter()
            try:
                resp = client.get(url)
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                ok = resp.status_code == 200
                if not ok:
                    all_ok = False
                results.append(
                    {
                        "url": url,
                        "status_code": resp.status_code,
                        "latency_ms": elapsed_ms,
                        "ok": ok,
                    }
                )
            except Exception as exc:
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                all_ok = False
                results.append(
                    {
                        "url": url,
                        "status_code": None,
                        "latency_ms": elapsed_ms,
                        "ok": False,
                        "error": str(exc),
                    }
                )

    return {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": root,
        "all_ok": all_ok,
        "endpoints": results,
    }


def _normalize_pg_dsn(raw_url: str) -> str:
    val = raw_url.strip()
    if val.startswith("postgresql+asyncpg://"):
        return "postgresql://" + val[len("postgresql+asyncpg://") :]
    if val.startswith("postgres://"):
        return "postgresql://" + val[len("postgres://") :]
    return val


def verify_backup_file(gz_path: Path) -> dict[str, Any]:
    """Kiem tra tinh toan ven cua file sao luu .sql.gz (giai nen doc stream & kiem tra SQL)."""
    if not gz_path.is_file():
        raise RuntimeError(f"Backup file not found: {gz_path}")

    uncompressed_bytes = 0
    line_count = 0
    has_sql_marker = False
    markers = (b"PostgreSQL", b"CREATE ", b"SET ", b"--")
    tail = b""

    try:
        with gzip.open(gz_path, "rb") as fh:
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                uncompressed_bytes += len(chunk)
                line_count += chunk.count(b"\n")
                window = tail + chunk
                if not has_sql_marker and any(marker in window for marker in markers):
                    has_sql_marker = True
                tail = chunk[-32:]
    except (OSError, EOFError, gzip.BadGzipFile) as exc:
        raise RuntimeError(f"Corrupt gzip backup {gz_path}: {exc}") from exc

    if uncompressed_bytes == 0 or not has_sql_marker:
        raise RuntimeError(
            f"Backup archive {gz_path} is empty or missing SQL dump markers"
        )

    return {
        "file": str(gz_path.resolve()),
        "verified": True,
        "compressed_bytes": gz_path.stat().st_size,
        "uncompressed_bytes": uncompressed_bytes,
        "line_count": line_count,
    }


def backup_postgres(output_dir: Path, keep_days: int, database_url: str) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    sql_path = output_dir / f"vigorai_pg_{stamp}.sql"
    gz_path = output_dir / f"vigorai_pg_{stamp}.sql.gz"

    pg_dump_bin = shutil.which("pg_dump")
    if pg_dump_bin and database_url:
        dsn = _normalize_pg_dsn(database_url)
        with sql_path.open("wb") as fh:
            proc = subprocess.run([pg_dump_bin, dsn], stdout=fh, stderr=subprocess.PIPE, check=False)
        if proc.returncode != 0:
            sql_path.unlink(missing_ok=True)
            raise RuntimeError(f"pg_dump failed: {proc.stderr.decode(errors='replace')}")
    else:
        with sql_path.open("wb") as fh:
            proc = subprocess.run(
                [
                    "docker",
                    "exec",
                    "gym3d_postgres",
                    "pg_dump",
                    "-U",
                    "gym3d_user",
                    "-d",
                    "gym3d_db",
                ],
                stdout=fh,
                stderr=subprocess.PIPE,
                check=False,
            )
        if proc.returncode != 0:
            sql_path.unlink(missing_ok=True)
            raise RuntimeError(f"docker exec pg_dump failed: {proc.stderr.decode(errors='replace')}")

    with sql_path.open("rb") as src, gzip.open(gz_path, "wb") as dst:
        shutil.copyfileobj(src, dst)
    sql_path.unlink(missing_ok=True)

    verification = verify_backup_file(gz_path)

    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, keep_days))
    pruned = 0
    for old_file in output_dir.glob("vigorai_pg_*.sql.gz"):
        mtime = datetime.fromtimestamp(old_file.stat().st_mtime, tz=timezone.utc)
        if mtime < cutoff and old_file != gz_path:
            old_file.unlink(missing_ok=True)
            pruned += 1

    return {
        "backup_file": str(gz_path.resolve()),
        "size_bytes": gz_path.stat().st_size,
        "uncompressed_bytes": verification["uncompressed_bytes"],
        "verified": verification["verified"],
        "pruned_old_backups": pruned,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="VigorAI PostgreSQL backup & uptime tool")
    parser.add_argument("--check-uptime", action="store_true")
    parser.add_argument("--deep-health", action="store_true")
    parser.add_argument("--base-url", default="https://vigorai-production.up.railway.app")
    parser.add_argument("--backup-pg", action="store_true")
    parser.add_argument("--verify-backup", default="")
    parser.add_argument("--output-dir", default="backups")
    parser.add_argument("--keep-days", type=int, default=7)
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL", ""),
    )
    args = parser.parse_args()

    if not args.check_uptime and not args.backup_pg and not args.verify_backup:
        parser.print_help()
        return 2

    report: dict[str, Any] = {}
    exit_code = 0

    if args.check_uptime:
        up = check_uptime(args.base_url, deep_health=args.deep_health)
        report["uptime"] = up
        if not up["all_ok"]:
            exit_code = 1

    if args.backup_pg:
        report["backup"] = backup_postgres(
            Path(args.output_dir), args.keep_days, args.database_url
        )

    if args.verify_backup:
        report["verify_backup"] = verify_backup_file(Path(args.verify_backup))

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
