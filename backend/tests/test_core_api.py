# [OWNER: M3] Pytest cho Sprint 1 Core API (Auth, Export, Cascade Delete 401, Web Delete, Seed Integrity)
import logging
import sys
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

# Dam bao import duoc package `app` khi chay truc tiep `pytest tests/test_core_api.py`
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest
import pytest_asyncio
from fastapi.middleware.cors import CORSMiddleware
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import Settings, settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import reset_rate_limiter
from app.db.base import Base
from app.db.seed_catalog_and_exercises import (
    CANONICAL_MUSCLE_MATERIALS,
    EXERCISES_SEED,
    FOOD_CATALOG_SEED,
)
from app.db.session import get_db
from app.main import app
from app.models.entities import Exercise, User, WorkoutSet
from app.schemas.core_schemas import SyncPushRequest
from app.services.sync_service import SyncService


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    # Dung NullPool tren PostgreSQL 16 de moi test co ket noi async doc lap, khong xung dot event loop
    test_engine = create_async_engine(
        settings.DATABASE_URL,
        poolclass=NullPool,
        future=True,
    )

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    reset_rate_limiter()
    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()
    reset_rate_limiter()
    await test_engine.dispose()


def test_seed_catalog_and_30_exercises_contracts() -> None:
    assert len(FOOD_CATALOG_SEED) >= 35
    assert len(EXERCISES_SEED) == 100
    assert len({ex["code"] for ex in EXERCISES_SEED}) == 100
    assert len(CANONICAL_MUSCLE_MATERIALS) == 11
    eq_types = {ex["equipment_type"] for ex in EXERCISES_SEED}
    assert eq_types == {
        "BAND",
        "BARBELL",
        "BODYWEIGHT",
        "CABLE",
        "CARDIO",
        "DUMBBELL",
        "KETTLEBELL",
        "MACHINE",
    }
    codes = {ex["code"] for ex in EXERCISES_SEED}
    assert {"GLUTE_BRIDGE", "BURPEE", "BAND_PALLOF_PRESS", "CHEST_DIP", "FRONT_SQUAT"} <= codes
    for ex in EXERCISES_SEED:
        all_muscles = (
            ex["primary_muscles"] + ex["secondary_muscles"] + ex["stabilizer_muscles"]
        )
        assert all(m in CANONICAL_MUSCLE_MATERIALS for m in all_muscles)
        assert len(ex["asset_checksum"]) == 64


@pytest.mark.asyncio
async def test_healthz_and_openapi_docs(async_client: AsyncClient) -> None:
    res_health = await async_client.get("/healthz")
    assert res_health.status_code == 200
    assert res_health.json()["status"] == "ok"

    res_openapi = await async_client.get("/openapi.json")
    assert res_openapi.status_code == 200
    paths = res_openapi.json()["paths"]
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/refresh" in paths
    assert "/api/v1/users/me/export" in paths
    assert "/api/v1/users/me" in paths


@pytest.mark.asyncio
async def test_register_requires_medical_disclaimer(async_client: AsyncClient) -> None:
    res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "no_disclaimer@vigorai.app",
            "password": "Password123!",
            "full_name": "Test User",
            "medical_disclaimer_accepted": False,
        },
    )
    assert res.status_code == 400


@pytest.mark.asyncio
async def test_auth_export_and_cascade_delete_returns_401(
    async_client: AsyncClient,
) -> None:
    email = f"m3_{uuid.uuid4().hex[:8]}@vigorai.app"
    password = "StrongPassword123!"

    reg_res = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "M3 Architect",
            "gender": "MALE",
            "height_cm": 175.0,
            "fitness_goal": "BULK",
            "medical_disclaimer_accepted": True,
        },
    )
    assert reg_res.status_code == 201
    tokens = reg_res.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["user"]["email"] == email
    assert tokens["user"]["medical_disclaimer_accepted"] is True
    assert tokens["user"]["disclaimer_accepted_at"] is not None

    # Login
    login_res = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    access_token = login_res.json()["access_token"]
    refresh_token = login_res.json()["refresh_token"]

    # Refresh
    refresh_res = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    new_access = refresh_res.json()["access_token"]

    # Export JSON
    export_res = await async_client.get(
        "/api/v1/users/me/export",
        headers={"Authorization": f"Bearer {new_access}"},
    )
    assert export_res.status_code == 200
    export_data = export_res.json()
    assert export_data["user"]["email"] == email
    assert "biometric_logs" in export_data
    assert "workout_sessions" in export_data

    # Delete Account (Cascade Delete)
    del_res = await async_client.delete(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {new_access}"},
    )
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    # Old token must now return 401 Unauthorized
    after_del_res = await async_client.get(
        "/api/v1/users/me/export",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert after_del_res.status_code == 401


@pytest.mark.asyncio
async def test_public_web_delete_account_flow(async_client: AsyncClient) -> None:
    page_res = await async_client.get("/delete-account")
    assert page_res.status_code == 200
    assert "/api/v1/users/delete-via-web" in page_res.text

    email = f"webdel_{uuid.uuid4().hex[:8]}@vigorai.app"
    password = "WebDelete123!"
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Web Delete User",
            "medical_disclaimer_accepted": True,
        },
    )

    # Wrong password -> 401 HTML
    bad_res = await async_client.post(
        "/api/v1/users/delete-via-web",
        data={"email": email, "password": "wrong-password"},
    )
    assert bad_res.status_code == 401

    # Valid credentials -> 200 HTML and account removed
    ok_res = await async_client.post(
        "/api/v1/users/delete-via-web",
        data={"email": email, "password": password},
    )
    assert ok_res.status_code == 200

    # Subsequent login fails with 401
    login_after = await async_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_after.status_code == 401


def test_settings_database_url_normalization() -> None:
    assert (
        Settings.normalize_database_url("postgres://u:p@host:5432/db")
        == "postgresql+asyncpg://u:p@host:5432/db"
    )
    assert (
        Settings.normalize_database_url("postgresql://u:p@host:5432/db")
        == "postgresql+asyncpg://u:p@host:5432/db"
    )
    assert (
        Settings.normalize_database_url("postgresql+psycopg2://u:p@host:5432/db")
        == "postgresql+asyncpg://u:p@host:5432/db"
    )
    assert (
        Settings.normalize_database_url("postgresql+asyncpg://u:p@host:5432/db")
        == "postgresql+asyncpg://u:p@host:5432/db"
    )
    assert (
        Settings.normalize_database_url(
            "postgresql://u:p@host:5432/db?sslmode=require&application_name=vigorai"
        )
        == "postgresql+asyncpg://u:p@host:5432/db?ssl=require&application_name=vigorai"
    )
    assert (
        Settings.normalize_database_url("postgresql://u:p@host:5432/db?sslmode=disable")
        == "postgresql+asyncpg://u:p@host:5432/db"
    )


def test_settings_cors_origins_parsing() -> None:
    assert Settings.parse_cors_origins("*") == ["*"]
    assert Settings.parse_cors_origins(
        "https://vigorai.app, https://admin.vigorai.app"
    ) == ["https://vigorai.app", "https://admin.vigorai.app"]
    assert Settings.parse_cors_origins(
        '["https://a.com", "https://b.com"]'
    ) == ["https://a.com", "https://b.com"]


@pytest.mark.asyncio
async def test_sprint2_health_exercises_routines_workouts_sync_analytics(
    async_client: AsyncClient,
) -> None:
    email = f"sprint2_{uuid.uuid4().hex[:8]}@vigorai.app"
    password = "Sprint2Password!"

    reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Sprint 2 Tester",
            "gender": "MALE",
            "height_cm": 175.0,
            "fitness_goal": "BULK",
            "medical_disclaimer_accepted": True,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 1. T-M3-09: Exercises & Alternatives (100/100 bai tap dong bo 1-1 voi Mobile)
    ex_res = await async_client.get("/api/v1/exercises")
    assert ex_res.status_code == 200
    exercises = ex_res.json()["items"]
    assert len(exercises) == 100
    bench = next(e for e in exercises if e["code"] == "BARBELL_BENCH_PRESS")
    assert bench["bundled"] is True
    assert bench["model_3d_glb_url"] == "assets/3d_bundled/barbell_bench_press.glb"

    lat = next(e for e in exercises if e["code"] == "LAT_PULLDOWN")
    assert lat["bundled"] is False
    assert lat["clips"] == ["Anim_GoodForm", "Anim_BadForm"]
    assert lat["model_3d_glb_url"].endswith("/api/v1/exercises/LAT_PULLDOWN/glb")

    glb_res = await async_client.get("/api/v1/exercises/LAT_PULLDOWN/glb")
    assert glb_res.status_code in {200, 307}
    if glb_res.status_code == 200:
        assert len(glb_res.content) > 100_000
        assert glb_res.headers.get("x-asset-sha256") == lat["asset_checksum"]

    glute = next(e for e in exercises if e["code"] == "GLUTE_BRIDGE")
    assert glute["model_3d_glb_url"].endswith("/api/v1/exercises/GLUTE_BRIDGE/glb")
    glute_glb_res = await async_client.get("/api/v1/exercises/GLUTE_BRIDGE/glb")
    assert glute_glb_res.status_code in {200, 307}
    if glute_glb_res.status_code == 200:
        assert len(glute_glb_res.content) > 50_000
        assert glute_glb_res.headers.get("x-asset-sha256") == glute["asset_checksum"]

    band_res = await async_client.get("/api/v1/exercises?equipment_type=BAND")
    assert band_res.status_code == 200
    assert len(band_res.json()["items"]) >= 2

    cardio_res = await async_client.get("/api/v1/exercises?equipment_type=CARDIO")
    assert cardio_res.status_code == 200
    assert len(cardio_res.json()["items"]) >= 10

    alt_res = await async_client.get("/api/v1/exercises/BARBELL_BENCH_PRESS/alternatives")
    assert alt_res.status_code == 200
    alts = alt_res.json()["alternatives"]
    assert 1 <= len(alts) <= 5
    assert all("Mat_Muscle_Chest" in a["primary_muscles"] for a in alts)

    # 2. T-M3-08: Health (daily default 200 OK, biometrics, catalog, meals, supplements)
    daily_empty = await async_client.get("/api/v1/health/daily/2026-11-20", headers=headers)
    assert daily_empty.status_code == 200
    assert daily_empty.json()["steps_count"] == 0

    bio_res = await async_client.post(
        "/api/v1/health/biometrics",
        headers=headers,
        json={"weight_kg": 72.0, "logged_date": "2026-11-20"},
    )
    assert bio_res.status_code == 201
    assert bio_res.json()["bmi_category_asian"] == "OVERWEIGHT"

    cat_res = await async_client.get("/api/v1/health/catalog?q=ga")
    assert cat_res.status_code == 200
    assert len(cat_res.json()["items"]) >= 1

    meal_res = await async_client.post(
        "/api/v1/health/meals",
        headers=headers,
        json={"class_code": "GRILLED_CHICKEN_BREAST", "grams": 200.0, "meal_type": "LUNCH"},
    )
    assert meal_res.status_code == 201
    assert meal_res.json()["protein_g"] == 62.0

    supp_res = await async_client.post(
        "/api/v1/health/supplements",
        headers=headers,
        json={"supplement_name": "Creatine", "dosage_label": "5g", "reminder_time": "08:00"},
    )
    assert supp_res.status_code == 201

    # 3. T-M3-10: Routines & Workout Sessions (Volume + 1RM + PR)
    routine_res = await async_client.post(
        "/api/v1/routines",
        headers=headers,
        json={
            "name": "Test Push Day",
            "split_type": "PUSH_PULL_LEGS",
            "scheduled_weekdays": [1, 4],
            "exercises": [{"exercise_code": "BARBELL_BENCH_PRESS", "target_sets": 3}],
        },
    )
    assert routine_res.status_code == 201
    routine_id = routine_res.json()["id"]
    assert routine_res.json()["exercises"][0]["exercise_code"] == "BARBELL_BENCH_PRESS"

    sess_res = await async_client.post(
        "/api/v1/workouts/sessions",
        headers=headers,
        json={
            "routine_id": routine_id,
            "session_title": "Push Session 1",
            "duration_seconds": 3700,
            "sets": [
                {"exercise_code": "BARBELL_BENCH_PRESS", "set_number": 1, "weight_kg": 80.0, "reps": 8, "rpe": 8.0},
                {"exercise_code": "BARBELL_BENCH_PRESS", "set_number": 2, "weight_kg": 85.0, "reps": 6, "rpe": 8.5},
            ],
        },
    )
    assert sess_res.status_code == 201
    sess_data = sess_res.json()
    assert sess_data["total_volume_kg"] == 1150.0
    assert sess_data["sets"][0]["is_pr"] is True
    assert sess_data["sets"][1]["estimated_1rm"] > sess_data["sets"][0]["estimated_1rm"]

    # 4. T-M3-07: Sync Push (LWW + max(steps_count) + Idempotent) & Pull
    sync_bio_id = str(uuid.uuid4())
    push1 = await async_client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "biometric_logs": [
                {"id": sync_bio_id, "weight_kg": 73.0, "logged_date": "2026-11-19", "updated_at": "2026-11-19T10:00:00Z"}
            ],
            "daily_health_logs": [
                {"log_date": "2026-11-19", "steps_count": 9000, "water_ml": 2200, "updated_at": "2026-11-19T10:00:00Z"}
            ],
        },
    )
    assert push1.status_code == 200

    # Push older timestamp with smaller steps -> must keep 9000 steps and 73.0 kg
    push2 = await async_client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "biometric_logs": [
                {"id": sync_bio_id, "weight_kg": 71.0, "logged_date": "2026-11-19", "updated_at": "2026-11-19T08:00:00Z"}
            ],
            "daily_health_logs": [
                {"log_date": "2026-11-19", "steps_count": 4000, "water_ml": 1500, "updated_at": "2026-11-19T12:00:00Z"}
            ],
        },
    )
    assert push2.status_code == 200

    pull_res = await async_client.get("/api/v1/sync/pull", headers=headers)
    assert pull_res.status_code == 200
    pulled = pull_res.json()["records"]
    pulled_bio = next(b for b in pulled["biometric_logs"] if b["id"] == sync_bio_id)
    assert pulled_bio["weight_kg"] == 73.0
    pulled_daily = next(d for d in pulled["daily_health_logs"] if d["log_date"] == "2026-11-19")
    assert pulled_daily["steps_count"] == 9000

    # 5. T-M3-11: Analytics Summary (Weekly Volume, 6-axis Radar, PR Wall)
    ana_res = await async_client.get("/api/v1/analytics/summary?days=90", headers=headers)
    assert ana_res.status_code == 200
    ana = ana_res.json()
    assert len(ana["weekly_volume"]) >= 1
    assert ana["muscle_radar"]["chest"] == 2
    assert len(ana["personal_records"]) >= 1

    # Sync buoi tap dung cac bai moi mo rong (GLUTE_BRIDGE, BURPEE)
    new_ex_sess_id = str(uuid.uuid4())
    push_new_ex = await async_client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "workout_sessions": [
                {
                    "id": new_ex_sess_id,
                    "session_title": "Glute & Cardio Test",
                    "started_at": "2026-11-21T08:00:00Z",
                    "completed_at": "2026-11-21T08:40:00Z",
                    "duration_seconds": 2400,
                    "status": "COMPLETED",
                    "updated_at": "2026-11-21T08:40:00Z",
                    "sets": [
                        {
                            "id": str(uuid.uuid4()),
                            "exercise_code": "GLUTE_BRIDGE",
                            "set_number": 1,
                            "weight_kg": 40.0,
                            "reps": 12,
                            "rpe": 7.5,
                            "completed_at": "2026-11-21T08:10:00Z",
                            "updated_at": "2026-11-21T08:10:00Z",
                        },
                        {
                            "id": str(uuid.uuid4()),
                            "exercise_code": "BURPEE",
                            "set_number": 1,
                            "weight_kg": 65.0,
                            "reps": 15,
                            "rpe": 8.0,
                            "completed_at": "2026-11-21T08:25:00Z",
                            "updated_at": "2026-11-21T08:25:00Z",
                        },
                    ],
                }
            ],
        },
    )
    assert push_new_ex.status_code == 200
    push_body = push_new_ex.json()
    assert push_body["synced_ids"]["workout_sessions"] == [new_ex_sess_id]
    assert len(push_body["synced_ids"]["workout_sets"]) == 2
    assert push_body["total_applied"] == 3

    # Cleanup user created during test
    del_res = await async_client.delete("/api/v1/users/me", headers=headers)
    assert del_res.status_code == 200


# =====================================================================
# UNIT & ASGI TESTS (PASS EVEN WHEN LOCAL POSTGRESQL IS OFFLINE)
# =====================================================================


class _FakeExecuteResult:
    def __init__(
        self,
        *,
        scalar_value=None,
        scalars_list=None,
        first_row=None,
        all_rows=None,
    ) -> None:
        self._scalar_value = scalar_value
        self._scalars_list = scalars_list if scalars_list is not None else []
        self._first_row = first_row
        self._all_rows = all_rows if all_rows is not None else []

    def scalar_one_or_none(self):
        return self._scalar_value

    def first(self):
        return self._first_row

    def all(self):
        return self._all_rows

    def scalars(self):
        items = self._scalars_list

        class _Scalars:
            def all(self_inner):
                return items

        return _Scalars()


@pytest.mark.asyncio
async def test_sync_workout_set_idor_blocks_insert_and_update() -> None:
    user_a = SimpleNamespace(id=uuid.uuid4())
    user_b = SimpleNamespace(id=uuid.uuid4())
    ex_id = uuid.uuid4()
    own_session_id = uuid.uuid4()
    foreign_session_id = uuid.uuid4()
    foreign_set_id = uuid.uuid4()
    new_idor_set_id = uuid.uuid4()
    own_set_id = uuid.uuid4()

    foreign_set = WorkoutSet(
        id=foreign_set_id,
        session_id=foreign_session_id,
        exercise_id=ex_id,
        set_number=1,
        set_type="NORMAL",
        weight_kg=100.0,
        reps=5,
        rpe=8.0,
        estimated_1rm=116.67,
        is_pr=False,
        completed_at=datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc),
        updated_at=datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc),
    )

    class _IdorFakeDb:
        def __init__(self) -> None:
            self.added: list[object] = []

        def add(self, obj: object) -> None:
            self.added.append(obj)

        async def flush(self) -> None:
            return None

        async def commit(self) -> None:
            return None

        async def execute(self, stmt):
            sql = str(stmt)
            params = stmt.compile().params
            if "FROM exercises" in sql:
                return _FakeExecuteResult(
                    scalars_list=[
                        Exercise(
                            id=ex_id,
                            code="BARBELL_BENCH_PRESS",
                            name_vi="Đẩy ngực tạ đòn",
                            name_en="Barbell Bench Press",
                            equipment_type="BARBELL",
                            model_3d_glb_url="assets/3d_bundled/barbell_bench_press.glb",
                            asset_checksum="0" * 64,
                        )
                    ]
                )
            if "max(" in sql.lower():
                return _FakeExecuteResult(scalar_value=0.0)
            if "FROM workout_sets" in sql and "JOIN workout_sessions" in sql:
                if foreign_set_id in params.values():
                    return _FakeExecuteResult(first_row=(foreign_set, user_b.id))
                return _FakeExecuteResult(first_row=None)
            if "FROM workout_sessions" in sql:
                if own_session_id in params.values() and user_a.id in params.values():
                    return _FakeExecuteResult(scalar_value=own_session_id)
                return _FakeExecuteResult(scalar_value=None)
            return _FakeExecuteResult()

    fake_db = _IdorFakeDb()
    service = SyncService()

    idor_payload = SyncPushRequest(
        workout_sets=[
            {
                "id": str(foreign_set_id),
                "session_id": str(foreign_session_id),
                "exercise_code": "BARBELL_BENCH_PRESS",
                "set_number": 1,
                "weight_kg": 999.0,
                "reps": 99,
                "updated_at": "2026-12-01T12:00:00Z",
            },
            {
                "id": str(new_idor_set_id),
                "session_id": str(foreign_session_id),
                "exercise_code": "BARBELL_BENCH_PRESS",
                "set_number": 2,
                "weight_kg": 120.0,
                "reps": 8,
                "updated_at": "2026-12-01T12:00:00Z",
            },
        ]
    )
    res_idor = await service.apply_push_batch(fake_db, user_a, idor_payload)  # type: ignore[arg-type]
    assert res_idor["total_applied"] == 0
    assert res_idor["synced_ids"]["workout_sets"] == []
    assert fake_db.added == []
    assert foreign_set.weight_kg == 100.0
    assert foreign_set.reps == 5

    valid_payload = SyncPushRequest(
        workout_sets=[
            {
                "id": str(own_set_id),
                "session_id": str(own_session_id),
                "exercise_code": "BARBELL_BENCH_PRESS",
                "set_number": 1,
                "weight_kg": 80.0,
                "reps": 8,
                "updated_at": "2026-12-01T12:00:00Z",
            }
        ]
    )
    res_valid = await service.apply_push_batch(fake_db, user_a, valid_payload)  # type: ignore[arg-type]
    assert res_valid["total_applied"] == 1
    assert res_valid["synced_ids"]["workout_sets"] == [str(own_set_id)]
    assert len(fake_db.added) == 1
    assert isinstance(fake_db.added[0], WorkoutSet)
    assert fake_db.added[0].session_id == own_session_id


@pytest.mark.asyncio
async def test_rate_limiter_burst_returns_429_and_retry_after() -> None:
    class _EmptyDb:
        async def execute(self, _stmt):
            return _FakeExecuteResult(scalar_value=None)

    async def _override_empty_db() -> AsyncGenerator[_EmptyDb, None]:
        yield _EmptyDb()

    prev_overrides = dict(app.dependency_overrides)
    reset_rate_limiter()
    app.dependency_overrides[get_db] = _override_empty_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. POST /api/v1/auth/login (limit: 15 / 60s)
            for _ in range(15):
                r = await client.post(
                    "/api/v1/auth/login",
                    headers={"X-Forwarded-For": "198.51.100.11"},
                    json={"email": "burst@vigorai.app", "password": "wrong"},
                )
                assert r.status_code == 401
            r_login_blocked = await client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-For": "198.51.100.11"},
                json={"email": "burst@vigorai.app", "password": "wrong"},
            )
            assert r_login_blocked.status_code == 429
            assert int(r_login_blocked.headers["Retry-After"]) >= 1

            # 2. POST /api/v1/users/delete-via-web (limit: 5 / 60s)
            for _ in range(5):
                r = await client.post(
                    "/api/v1/users/delete-via-web",
                    headers={"X-Forwarded-For": "198.51.100.12"},
                    data={"email": "burst@vigorai.app", "password": "wrong"},
                )
                assert r.status_code == 401
            r_del_blocked = await client.post(
                "/api/v1/users/delete-via-web",
                headers={"X-Forwarded-For": "198.51.100.12"},
                data={"email": "burst@vigorai.app", "password": "wrong"},
            )
            assert r_del_blocked.status_code == 429
            assert int(r_del_blocked.headers["Retry-After"]) >= 1

            # 3. POST /api/v1/ai/food-analyze (limit: 20 / 60s via middleware)
            for _ in range(20):
                r = await client.post(
                    "/api/v1/ai/food-analyze",
                    headers={"X-Forwarded-For": "198.51.100.13"},
                )
                assert r.status_code != 429
            r_ai_blocked = await client.post(
                "/api/v1/ai/food-analyze",
                headers={"X-Forwarded-For": "198.51.100.13"},
            )
            assert r_ai_blocked.status_code == 429
            assert int(r_ai_blocked.headers["Retry-After"]) >= 1
    finally:
        app.dependency_overrides = prev_overrides
        reset_rate_limiter()


@pytest.mark.asyncio
async def test_cors_wildcard_disables_allow_credentials() -> None:
    cors_mw = next(
        mw for mw in app.user_middleware if mw.cls is CORSMiddleware
    )
    if "*" in settings.CORS_ORIGINS:
        assert cors_mw.kwargs["allow_credentials"] is False

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        res = await client.options(
            "/healthz",
            headers={
                "Origin": "https://example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-credentials") != "true"


@pytest.mark.asyncio
async def test_privacy_policy_renders_without_literal_backticks() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        res = await client.get("/api/v1/users/privacy-policy")
    assert res.status_code == 200
    assert "VigorAI (com.vigorai.app)" in res.text
    assert "ThinhTT" in res.text
    assert "Chính sách Lưu giữ và Xóa Dữ liệu" in res.text
    assert "Data Retention and Deletion Policy" in res.text
    assert "Health Connect" in res.text
    assert "READ_STEPS" in res.text
    assert "READ_SLEEP" in res.text
    assert "READ_ACTIVE_CALORIES_BURNED" in res.text
    assert "/delete-account" in res.text
    assert "`" not in res.text


def test_warn_or_fail_insecure_jwt(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")
    with caplog.at_level(logging.CRITICAL, logger="vigorai.config"):
        Settings(STRICT_PROD_SECRETS=False).warn_or_fail_insecure_jwt()
    assert any("SECURITY CRITICAL" in rec.message for rec in caplog.records)

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        Settings(STRICT_PROD_SECRETS=True).warn_or_fail_insecure_jwt()


@pytest.mark.asyncio
async def test_fk_validation_returns_400_on_missing_catalog_or_routine() -> None:
    fake_user = User(
        id=uuid.uuid4(),
        email="fkcheck@vigorai.app",
        password_hash="hashed",
        full_name="FK Checker",
        medical_disclaimer_accepted=True,
    )

    class _EmptyDb:
        async def execute(self, stmt):
            sql = str(stmt)
            if "FROM exercises" in sql:
                return _FakeExecuteResult(
                    scalars_list=[
                        Exercise(
                            id=uuid.uuid4(),
                            code="BARBELL_BENCH_PRESS",
                            name_vi="Đẩy ngực tạ đòn",
                            name_en="Barbell Bench Press",
                            equipment_type="BARBELL",
                            model_3d_glb_url="assets/3d_bundled/barbell_bench_press.glb",
                            asset_checksum="0" * 64,
                        )
                    ]
                )
            return _FakeExecuteResult(scalar_value=None, scalars_list=[])

        async def commit(self) -> None:
            return None

    async def _override_empty_db() -> AsyncGenerator[_EmptyDb, None]:
        yield _EmptyDb()

    async def _override_user() -> User:
        return fake_user

    prev_overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = _override_empty_db
    app.dependency_overrides[get_current_user] = _override_user
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            meal_res = await client.post(
                "/api/v1/health/meals",
                json={
                    "catalog_food_id": str(uuid.uuid4()),
                    "meal_type": "LUNCH",
                },
            )
            assert meal_res.status_code == 400
            assert "không tồn tại" in meal_res.json()["detail"]

            sess_res = await client.post(
                "/api/v1/workouts/sessions",
                json={
                    "routine_id": str(uuid.uuid4()),
                    "session_title": "Test Missing Routine",
                },
            )
            assert sess_res.status_code == 400
            assert "không tồn tại" in sess_res.json()["detail"]
    finally:
        app.dependency_overrides = prev_overrides


@pytest.mark.asyncio
async def test_cascade_delete_removes_user_media_on_s3_minio(
    async_client: AsyncClient,
) -> None:
    from botocore.exceptions import BotoCoreError, ClientError

    from app.core.rate_limit import reset_rate_limiter
    from app.services.storage_service import StorageService

    storage = StorageService()
    if storage._client is None:
        pytest.skip("S3/MinIO client is not configured")

    try:
        storage._client.list_buckets()
    except (BotoCoreError, ClientError, OSError) as exc:
        pytest.skip(f"MinIO not reachable at {storage._endpoint_url}: {exc}")

    reset_rate_limiter()
    email = f"s3del_{uuid.uuid4().hex[:8]}@vigorai.app"
    reg = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "MinIO Cascade Tester",
            "medical_disclaimer_accepted": True,
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]

    object_key = f"users/{user_id}/meal_cascade_test.jpg"
    storage._upload_bytes_sync(object_key, b"\xff\xd8\xff\xe0MOCKJPEG", "image/jpeg")

    head_before = storage._client.head_object(Bucket=storage._bucket, Key=object_key)
    assert head_before["ResponseMetadata"]["HTTPStatusCode"] == 200

    del_res = await async_client.delete(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleted"

    with pytest.raises(ClientError):
        storage._client.head_object(Bucket=storage._bucket, Key=object_key)


def test_storage_service_resolves_all_100_hybrid_clips() -> None:
    from app.services.storage_service import StorageService

    storage = StorageService()
    for ex in EXERCISES_SEED:
        code = ex["code"]
        glb_path = storage.get_local_glb_path(code)
        assert glb_path is not None, f"Missing local glb for {code}"
        expected_sha = storage.get_manifest_sha256(code)
        assert expected_sha is not None, f"Missing manifest sha256 for {code}"
        assert storage.compute_sha256(glb_path.read_bytes()) == expected_sha


@pytest.mark.asyncio
async def test_auth_refresh_rate_limit_returns_429() -> None:
    class _EmptyDb:
        async def execute(self, _stmt):
            return _FakeExecuteResult(scalar_value=None)

    async def _override_empty_db() -> AsyncGenerator[_EmptyDb, None]:
        yield _EmptyDb()

    prev_overrides = dict(app.dependency_overrides)
    reset_rate_limiter()
    app.dependency_overrides[get_db] = _override_empty_db
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            for _ in range(30):
                r = await client.post(
                    "/api/v1/auth/refresh",
                    headers={"X-Forwarded-For": "198.51.100.77"},
                    json={"refresh_token": "invalid.token.value"},
                )
                assert r.status_code == 401
            r_blocked = await client.post(
                "/api/v1/auth/refresh",
                headers={"X-Forwarded-For": "198.51.100.77"},
                json={"refresh_token": "invalid.token.value"},
            )
            assert r_blocked.status_code == 429
            assert int(r_blocked.headers["Retry-After"]) >= 1
    finally:
        app.dependency_overrides = prev_overrides
        reset_rate_limiter()


@pytest.mark.asyncio
async def test_security_headers_and_observability_metrics() -> None:
    from app.core.observability import runtime_metrics

    runtime_metrics.reset()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        res = await client.get("/healthz")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "no-referrer"
    assert float(res.headers["x-process-time-ms"]) >= 0.0

    snap = runtime_metrics.snapshot()
    assert snap["total_requests"] >= 1
    assert snap["status_5xx"] == 0


def test_sprint3_perf_indexes_declared_in_models_and_migration() -> None:
    expected_indexes = {
        "biometric_logs": "ix_biometric_user_updated",
        "daily_health_logs": "ix_daily_health_user_updated",
        "supplement_schedules": "ix_supplement_user_updated",
        "meal_logs": "ix_meal_user_updated",
        "workout_routines": "ix_routine_user_updated",
        "workout_sessions": "ix_session_user_updated",
        "workout_sets": "ix_set_exercise_pr",
    }
    for table_name, index_name in expected_indexes.items():
        table = Base.metadata.tables[table_name]
        declared = {idx.name for idx in table.indexes}
        assert index_name in declared, f"Missing {index_name} on {table_name}"

    migration_path = (
        PROJECT_ROOT / "alembic" / "versions" / "0002_sprint3_perf_indexes.py"
    )
    assert migration_path.is_file()
    migration_src = migration_path.read_text(encoding="utf-8")
    for index_name in expected_indexes.values():
        assert index_name in migration_src


def test_backup_postgres_verify_valid_and_corrupt_archive(tmp_path: Path) -> None:
    import gzip

    from scripts.backup_postgres import verify_backup_file

    valid_gz = tmp_path / "vigorai_pg_valid.sql.gz"
    with gzip.open(valid_gz, "wb") as fh:
        fh.write(b"-- PostgreSQL database dump\nCREATE TABLE users (id uuid);\n")

    result = verify_backup_file(valid_gz)
    assert result["verified"] is True
    assert result["uncompressed_bytes"] > 0
    assert result["line_count"] == 2

    empty_gz = tmp_path / "vigorai_pg_empty.sql.gz"
    with gzip.open(empty_gz, "wb") as fh:
        fh.write(b"")
    with pytest.raises(RuntimeError, match="empty"):
        verify_backup_file(empty_gz)

    corrupt_gz = tmp_path / "vigorai_pg_corrupt.sql.gz"
    corrupt_gz.write_bytes(b"not-a-gzip-stream")
    with pytest.raises(RuntimeError, match="Corrupt gzip"):
        verify_backup_file(corrupt_gz)



