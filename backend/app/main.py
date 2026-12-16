# [LOCKED STUB] Khoi tao FastAPI & Mount san toan bo routers cua M3 va M4
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text

from app.core.config import settings
from app.core.observability import SECURITY_HEADERS, record_request, runtime_metrics
from app.core.rate_limit import check_rate_limit, get_client_ip
from app.db.session import AsyncSessionLocal
from app.routers import (
    ai,
    analytics,
    auth,
    exercises,
    health,
    routines,
    sync,
    users,
    workouts,
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

settings.warn_or_fail_insecure_jwt()

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="VigorAI: 3D Gym & Health Log RESTful API (CH Play Compliant)",
)


@app.middleware("http")
async def observability_and_security_headers_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000.0
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"
    if settings.SECURITY_HEADERS_ENABLED:
        for header_name, header_value in SECURITY_HEADERS.items():
            response.headers.setdefault(header_name, header_value)
    record_request(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
        client_ip=get_client_ip(request),
    )
    return response


@app.middleware("http")
async def ai_food_analyze_rate_limit_middleware(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/api/v1/ai/food-analyze":
        client_ip = get_client_ip(request)
        allowed, retry_after = check_rate_limit(
            bucket="ai_food_analyze",
            client_ip=client_ip,
            max_requests=20,
            window_seconds=60,
        )
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Quá nhiều yêu cầu. Vui lòng thử lại sau."},
                headers={"Retry-After": str(retry_after)},
            )
    return await call_next(request)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=("*" not in settings.CORS_ORIGINS),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers thuoc quyen so huu M3
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(users.router, prefix="/api/v1/users", tags=["Users & Privacy"])
app.include_router(sync.router, prefix="/api/v1/sync", tags=["Offline-First Sync"])
app.include_router(health.router, prefix="/api/v1/health", tags=["Health & Biometrics"])
app.include_router(exercises.router, prefix="/api/v1/exercises", tags=["Exercises & 3D"])
app.include_router(routines.router, prefix="/api/v1/routines", tags=["Routines"])
app.include_router(workouts.router, prefix="/api/v1/workouts", tags=["Workouts"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["Analytics"])

# Router thuoc quyen so huu M4 (AI Models B & C)
app.include_router(ai.router, prefix="/api/v1/ai", tags=["AI Engine (Model B & C)"])


@app.get("/healthz", tags=["System"])
async def health_check(deep: bool = False) -> Any:
    if not deep:
        return {"status": "ok", "service": settings.APP_NAME}

    db_status = "ok"
    http_status = 200
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
        http_status = 503

    payload = {
        "status": "ok" if http_status == 200 else "degraded",
        "service": settings.APP_NAME,
        "db": db_status,
        "metrics": runtime_metrics.snapshot(),
    }
    if http_status != 200:
        return JSONResponse(status_code=http_status, content=payload)
    return payload


@app.get("/delete-account", response_class=HTMLResponse, tags=["CH Play Compliance"])
async def public_delete_account_page(request: Request) -> HTMLResponse:
    """Trang web cong khai bat buoc cho bieu mau Data Safety tren Google Play Console."""
    return templates.TemplateResponse(request=request, name="delete_account.html")
