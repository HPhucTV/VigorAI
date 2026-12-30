# [OWNER: M4 phoi hop M3] Trich xuat 12 dac trung & do moi 11 co 72h cho AI Model C (T-M4-08)
from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import (
    BiometricLog,
    DailyHealthLog,
    Exercise,
    MealLog,
    RoutineExercise,
    User,
    WorkoutRoutine,
    WorkoutSession,
    WorkoutSet,
)

# --------------------------------------------------------------------------- #
# Hang so sinh ly Banister & 11 Material co bap chuan khop Mobile 3D (M2)
# --------------------------------------------------------------------------- #
CANONICAL_MUSCLE_MATERIALS: tuple[str, ...] = (
    "Mat_Muscle_Chest",
    "Mat_Muscle_Shoulders",
    "Mat_Muscle_Biceps",
    "Mat_Muscle_Triceps",
    "Mat_Muscle_Back_Lats",
    "Mat_Muscle_Traps",
    "Mat_Muscle_Abs_Core",
    "Mat_Muscle_Glutes",
    "Mat_Muscle_Quads",
    "Mat_Muscle_Hamstrings",
    "Mat_Muscle_Calves",
)
_MUSCLE_LOWER_MAP: dict[str, str] = {}
for _mat in CANONICAL_MUSCLE_MATERIALS:
    _MUSCLE_LOWER_MAP[_mat.lower()] = _mat
    _MUSCLE_LOWER_MAP[_mat.removeprefix("Mat_Muscle_").lower()] = _mat

LARGE_MUSCLE_MATERIALS: frozenset[str] = frozenset(
    {
        "Mat_Muscle_Chest",
        "Mat_Muscle_Back_Lats",
        "Mat_Muscle_Glutes",
        "Mat_Muscle_Quads",
        "Mat_Muscle_Hamstrings",
    }
)
TAU_LARGE_H = 48.0
TAU_SMALL_H = 36.0
FATIGUE_WINDOW_H = 72.0
DEFAULT_TARGET_STEPS = 8000.0
DEFAULT_RPE = 7.5
DEFAULT_WEIGHT_KG = 70.0
DEFAULT_HEIGHT_CM = 170.0
DEFAULT_AGE_YEARS = 25
MIN_HISTORY_DAYS_FOR_ML = 3
MAX_RECOMMENDATION_EXERCISES = 8
SET_FATIGUE_UNIT = 0.11  # ~3 sets @ RPE 8.0 primary -> ~0.26; 9 sets -> ~0.79
PRIMARY_MUSCLE_WEIGHT = 1.0
SECONDARY_MUSCLE_WEIGHT = 0.5
STABILIZER_MUSCLE_WEIGHT = 0.18
DEFAULT_APP_TZ = timezone(timedelta(hours=7))  # Gio Viet Nam (ICT, UTC+7, khong DST)
ISOMETRIC_HOLD_CODES: frozenset[str] = frozenset(
    {
        "PLANK",
        "SIDE_PLANK",
        "WALL_SIT",
        "HOLLOW_BODY_HOLD",
        "L_SIT_HOLD",
    }
)

FEATURE_NAMES: tuple[str, ...] = (
    "sleep_hours_last_night",
    "sleep_avg_3d",
    "hydration_ratio_yesterday",
    "steps_ratio_yesterday",
    "protein_compliance_3d",
    "calorie_balance_ratio_3d",
    "volume_load_72h_normalized",
    "avg_rpe_last_session",
    "hours_since_last_workout",
    "target_muscle_fatigue_raw",
    "acute_chronic_workload_ratio",
    "weight_delta_7d_pct",
)

FEATURE_RANGES: dict[str, tuple[float, float]] = {
    "sleep_hours_last_night": (0.0, 14.0),
    "sleep_avg_3d": (0.0, 14.0),
    "hydration_ratio_yesterday": (0.0, 2.0),
    "steps_ratio_yesterday": (0.0, 2.5),
    "protein_compliance_3d": (0.0, 2.0),
    "calorie_balance_ratio_3d": (0.4, 1.8),
    "volume_load_72h_normalized": (0.0, 3.0),
    "avg_rpe_last_session": (1.0, 10.0),
    "hours_since_last_workout": (0.0, 240.0),
    "target_muscle_fatigue_raw": (0.0, 1.0),
    "acute_chronic_workload_ratio": (0.0, 2.5),
    "weight_delta_7d_pct": (-5.0, 5.0),
}

ACTIVITY_MULTIPLIERS: dict[str, float] = {
    "SEDENTARY": 1.2,
    "LIGHT": 1.375,
    "MODERATE": 1.55,
    "ACTIVE": 1.725,
    "VERY_ACTIVE": 1.9,
}
GOAL_CALORIE_ADJUSTMENTS: dict[str, float] = {
    "CUT": -400.0,
    "LOSE_WEIGHT": -400.0,
    "BULK": 300.0,
    "GAIN_MUSCLE": 300.0,
    "MAINTAIN": 0.0,
    "RECOMP": 0.0,
}


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value)))


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_muscle_material(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = str(raw).strip()
    if not cleaned:
        return None
    return _MUSCLE_LOWER_MAP.get(cleaned.lower())


def tau_for_material(material: str) -> float:
    return TAU_LARGE_H if material in LARGE_MUSCLE_MATERIALS else TAU_SMALL_H


def compute_recovery_factor(sleep_avg_3d: float, protein_compliance_3d: float) -> float:
    """RecoveryFactor = clip(0.6 + 0.25*sleep/8 + 0.15*min(protein, 1.0), 0.65, 1.15)."""
    protein = _clamp(protein_compliance_3d, 0.0, 1.0)
    raw = 0.6 + 0.25 * (max(0.0, sleep_avg_3d) / 8.0) + 0.15 * protein
    return _clamp(raw, 0.65, 1.15)


def compute_muscle_fatigue_decay(
    impulses: list[tuple[float, float]],
    tau_hours: float,
    recovery_factor: float,
    window_h: float = FATIGUE_WINDOW_H,
) -> float:
    """Fatigue = clamp(sum I_s * exp(-dt_s / (tau / RF)), 0, 1) tren cua so 72h.

    RF < 1 (thieu ngu / thieu dam) -> tau hieu dung dai hon -> phuc hoi cham hon.
    """
    effective_tau = max(tau_hours / max(recovery_factor, 1e-6), 1e-6)
    total = 0.0
    for intensity, dt_h in impulses:
        if intensity <= 0.0 or dt_h < 0.0 or dt_h > window_h:
            continue
        total += intensity * math.exp(-dt_h / effective_tau)
    return _clamp(total, 0.0, 1.0)


def compute_target_calories_mifflin(
    user: User | None, weight_kg: float, target_date: date
) -> float:
    """Tinh muc tieu Calo theo cong thuc Mifflin-St Jeor."""
    height_cm = float(user.height_cm) if user and user.height_cm else DEFAULT_HEIGHT_CM
    gender = str(user.gender).upper() if user and user.gender else "MALE"
    if user and user.birth_date:
        age = max(14, min(90, (target_date - user.birth_date).days // 365))
    else:
        age = DEFAULT_AGE_YEARS
    bmr = 10.0 * weight_kg + 6.25 * height_cm - 5.0 * age
    bmr += -161.0 if gender == "FEMALE" else 5.0
    act_key = str(user.activity_level).upper() if user and user.activity_level else "MODERATE"
    goal_key = str(user.fitness_goal).upper() if user and user.fitness_goal else "MAINTAIN"
    tdee = bmr * ACTIVITY_MULTIPLIERS.get(act_key, 1.55)
    target = tdee + GOAL_CALORIE_ADJUSTMENTS.get(goal_key, 0.0)
    return max(1200.0, round(target, 1))


def empty_fatigue_map() -> dict[str, float]:
    return {mat: 0.0 for mat in CANONICAL_MUSCLE_MATERIALS}


# --------------------------------------------------------------------------- #
# Dataclasses dau ra
# --------------------------------------------------------------------------- #
@dataclass
class ReadinessFeatures12:
    sleep_hours_last_night: float = 7.5
    sleep_avg_3d: float = 7.2
    hydration_ratio_yesterday: float = 0.9
    steps_ratio_yesterday: float = 0.95
    protein_compliance_3d: float = 0.95
    calorie_balance_ratio_3d: float = 1.0
    volume_load_72h_normalized: float = 1.0
    avg_rpe_last_session: float = 7.5
    hours_since_last_workout: float = 36.0
    target_muscle_fatigue_raw: float = 0.25
    acute_chronic_workload_ratio: float = 1.05
    weight_delta_7d_pct: float = 0.0

    def to_dict(self) -> dict[str, float]:
        return {name: round(float(getattr(self, name)), 4) for name in FEATURE_NAMES}

    def to_vector(self, feature_order: tuple[str, ...] | list[str] = FEATURE_NAMES) -> list[float]:
        return [float(getattr(self, name)) for name in feature_order]


@dataclass
class ExerciseHistoryContext:
    exercise_code: str
    exercise_name_vi: str
    primary_muscles: list[str] = field(default_factory=list)
    secondary_muscles: list[str] = field(default_factory=list)
    equipment_type: str = "BARBELL"
    target_rep_min: int = 8
    target_rep_max: int = 12
    last_weight_kg: float | None = None
    last_avg_reps: float | None = None
    last_avg_rpe: float | None = None
    last_session_hit_target_reps: bool = False
    is_time_based: bool = False
    last_duration_seconds: int | None = None
    consecutive_struggle_sessions: int = 0
    recent_sessions_count: int = 0


@dataclass
class ExtractedReadinessContext:
    user_id: str
    target_date: date
    is_new_user: bool
    history_days_count: int
    completed_workouts_28d: int
    features: ReadinessFeatures12
    muscle_fatigue_map: dict[str, float]
    recovery_factor: float = 1.0
    last_session_primary_muscle: str | None = None
    last_session_title: str | None = None
    exercise_contexts: list[ExerciseHistoryContext] = field(default_factory=list)
    target_calories: float = 2200.0
    target_protein_g: float = 140.0
    current_weight_kg: float = DEFAULT_WEIGHT_KG


def _session_duration_seconds(session: WorkoutSession) -> int:
    """Lay thoi luong buoi tap (giay), uu tien duration_seconds, fallback tu completed_at - started_at."""
    dur = int(getattr(session, "duration_seconds", 0) or 0)
    if dur > 0:
        return dur
    st = _ensure_utc(getattr(session, "started_at", None))
    en = _ensure_utc(getattr(session, "completed_at", None))
    if st is not None and en is not None and en > st:
        return int((en - st).total_seconds())
    return 0


def _session_load(
    session: WorkoutSession,
    working_sets: list[WorkoutSet],
    exercises_by_id: dict[uuid.UUID, Exercise] | None = None,
) -> float:
    """Tinh tai buoi tap theo volume_kg (fallback reps / thoi gian cho bodyweight, isometric, cardio)."""
    vol = float(session.total_volume_kg or 0.0)
    if vol <= 0.0 and working_sets:
        vol = sum(
            float(s.weight_kg or 0.0) * int(s.reps or 0)
            for s in working_sets
        )
    if vol <= 0.0 and working_sets:
        # Buoi bodyweight / isometric / cardio khong co kg
        rep_or_dur_load = 0.0
        zero_rep_sets = 0
        for s in working_sets:
            s_dur = int(getattr(s, "duration_seconds", 0) or 0)
            s_reps = int(s.reps or 0)
            if s_dur > 0:
                rep_or_dur_load += s_dur * 12.0
            elif s_reps > 0:
                ex = (
                    exercises_by_id.get(s.exercise_id)
                    if exercises_by_id and getattr(s, "exercise_id", None) is not None
                    else None
                )
                ex_code = str(ex.code).upper() if ex is not None and getattr(ex, "code", None) else ""
                if ex_code in ISOMETRIC_HOLD_CODES and s_reps >= 15:
                    rep_or_dur_load += s_reps * 12.0
                else:
                    rep_or_dur_load += s_reps * 25.0
            else:
                zero_rep_sets += 1
        if zero_rep_sets == len(working_sets):
            dur_sec = _session_duration_seconds(session)
            if dur_sec > 0:
                vol = min(dur_sec, 7200) * 1.5
            else:
                vol = len(working_sets) * 250.0
        else:
            vol = rep_or_dur_load
    if vol <= 0.0 and not working_sets:
        dur_sec = _session_duration_seconds(session)
        if dur_sec > 0:
            vol = min(dur_sec, 7200) * 1.5
    if vol <= 0.0:
        return 0.0
    rpes = [float(s.rpe) if s.rpe is not None else DEFAULT_RPE for s in working_sets]
    avg_rpe = (sum(rpes) / len(rpes)) if rpes else DEFAULT_RPE
    return vol * (avg_rpe / 10.0)


def _muscle_involvement_from_exercise(exercise: Exercise | None) -> dict[str, float]:
    """Lay ty trong tham gia 11 co dong tu bang `exercises` (primary=1.0, secondary=0.5, stabilizer=0.18)."""
    if exercise is None:
        return {}
    inv: dict[str, float] = {}
    for raw in (exercise.primary_muscles or []):
        mat = normalize_muscle_material(raw)
        if mat:
            inv[mat] = max(inv.get(mat, 0.0), PRIMARY_MUSCLE_WEIGHT)
    for raw in (exercise.secondary_muscles or []):
        mat = normalize_muscle_material(raw)
        if mat:
            inv[mat] = max(inv.get(mat, 0.0), SECONDARY_MUSCLE_WEIGHT)
    for raw in (getattr(exercise, "stabilizer_muscles", None) or []):
        mat = normalize_muscle_material(raw)
        if mat:
            inv[mat] = max(inv.get(mat, 0.0), STABILIZER_MUSCLE_WEIGHT)
    return inv


def _core_working_sets(ex_sets: list[WorkoutSet]) -> list[WorkoutSet]:
    """Tach hiep chinh khoi DROP_SET cho tinh toan Double Progression / muc ta (van giu DROP_SET khi tinh moi co)."""
    non_drop = [
        ws
        for ws in ex_sets
        if str(ws.set_type or "NORMAL").upper() != "DROP_SET"
    ]
    return non_drop if non_drop else ex_sets


# --------------------------------------------------------------------------- #
# PostgreSQL Async Feature Extractor
# --------------------------------------------------------------------------- #
class FeatureExtractor:
    async def extract_for_user(
        self,
        user_id: str | uuid.UUID,
        db: AsyncSession | None = None,
    ) -> ReadinessFeatures12:
        if db is None:
            return ReadinessFeatures12()
        ctx = await self.extract_context(user_id, db)
        return ctx.features

    async def extract_context(
        self,
        user_id: str | uuid.UUID,
        db: AsyncSession,
        *,
        user: User | None = None,
        target_date: date | None = None,
        now_utc: datetime | None = None,
        app_tz: timezone = DEFAULT_APP_TZ,
    ) -> ExtractedReadinessContext:
        user_uuid = user_id if isinstance(user_id, uuid.UUID) else uuid.UUID(str(user_id))
        now = _ensure_utc(now_utc) or datetime.now(timezone.utc)
        t_date = target_date or now.astimezone(app_tz).date()

        # 1. User profile (neu caller chua truyen tu get_current_user)
        if user is None:
            user = (
                await db.execute(select(User).where(User.id == user_uuid))
            ).scalar_one_or_none()

        # 2. Daily health logs (cot log_date, KHONG co deleted_at!)
        daily_rows = (
            await db.execute(
                select(DailyHealthLog)
                .where(
                    DailyHealthLog.user_id == user_uuid,
                    DailyHealthLog.log_date >= t_date - timedelta(days=14),
                    DailyHealthLog.log_date <= t_date,
                )
                .order_by(DailyHealthLog.log_date.desc())
            )
        ).scalars().all()

        # 3. Biometric logs (loc deleted_at IS NULL)
        bio_rows = (
            await db.execute(
                select(BiometricLog)
                .where(
                    BiometricLog.user_id == user_uuid,
                    BiometricLog.deleted_at.is_(None),
                    BiometricLog.logged_date >= t_date - timedelta(days=30),
                    BiometricLog.logged_date <= t_date,
                )
                .order_by(BiometricLog.logged_date.desc())
            )
        ).scalars().all()

        # 4. Meal logs 72h gan nhat (loc deleted_at IS NULL)
        meal_rows = (
            await db.execute(
                select(MealLog)
                .where(
                    MealLog.user_id == user_uuid,
                    MealLog.deleted_at.is_(None),
                    MealLog.logged_at >= now - timedelta(hours=72),
                    MealLog.logged_at <= now,
                )
                .order_by(MealLog.logged_at.desc())
            )
        ).scalars().all()

        # 5. Workout sessions COMPLETED 28 ngay gan nhat (loc deleted_at IS NULL)
        session_rows = (
            await db.execute(
                select(WorkoutSession)
                .where(
                    WorkoutSession.user_id == user_uuid,
                    WorkoutSession.status == "COMPLETED",
                    WorkoutSession.deleted_at.is_(None),
                    WorkoutSession.started_at >= now - timedelta(days=28),
                    WorkoutSession.started_at <= now,
                )
                .order_by(WorkoutSession.started_at.desc())
            )
        ).scalars().all()

        # 6. Workout sets cua cac session COMPLETED
        session_ids = [s.id for s in session_rows]
        sets_by_session: dict[uuid.UUID, list[WorkoutSet]] = {}
        exercise_ids: set[uuid.UUID] = set()
        if session_ids:
            set_rows = (
                await db.execute(
                    select(WorkoutSet)
                    .where(WorkoutSet.session_id.in_(session_ids))
                    .order_by(WorkoutSet.set_number.asc())
                )
            ).scalars().all()
            for ws in set_rows:
                sets_by_session.setdefault(ws.session_id, []).append(ws)
                if ws.exercise_id is not None:
                    exercise_ids.add(ws.exercise_id)

        # 7. User routines (loc deleted_at IS NULL, is_template == False)
        routine_rows = (
            await db.execute(
                select(WorkoutRoutine)
                .where(
                    WorkoutRoutine.user_id == user_uuid,
                    WorkoutRoutine.deleted_at.is_(None),
                    WorkoutRoutine.is_template.is_(False),
                )
                .order_by(WorkoutRoutine.updated_at.desc())
            )
        ).scalars().all()
        routine_ids = [r.id for r in routine_rows]
        routine_exercises_by_routine: dict[uuid.UUID, list[RoutineExercise]] = {}
        if routine_ids:
            re_rows = (
                await db.execute(
                    select(RoutineExercise)
                    .where(RoutineExercise.routine_id.in_(routine_ids))
                    .order_by(RoutineExercise.order_index.asc())
                )
            ).scalars().all()
            for re_item in re_rows:
                routine_exercises_by_routine.setdefault(re_item.routine_id, []).append(re_item)
                if re_item.exercise_id is not None:
                    exercise_ids.add(re_item.exercise_id)

        # 8. Doc dong bang exercises (co fallback an toan neu bai chua seed / thieu)
        exercises_by_id: dict[uuid.UUID, Exercise] = {}
        if exercise_ids:
            ex_rows = (
                await db.execute(
                    select(Exercise).where(Exercise.id.in_(list(exercise_ids)))
                )
            ).scalars().all()
            exercises_by_id = {ex.id: ex for ex in ex_rows}

        # Dem so ngay lich su thuc te
        distinct_dates: set[date] = set()
        for r in daily_rows:
            if r.log_date:
                distinct_dates.add(r.log_date)
        for r in bio_rows:
            if r.logged_date:
                distinct_dates.add(r.logged_date)
        for r in meal_rows:
            logged = _ensure_utc(r.logged_at)
            if logged:
                distinct_dates.add(logged.astimezone(app_tz).date())
        for r in session_rows:
            st = _ensure_utc(r.started_at)
            if st:
                distinct_dates.add(st.astimezone(app_tz).date())

        history_days = len(distinct_dates)
        completed_count = len(session_rows)
        is_new_user = (history_days < MIN_HISTORY_DAYS_FOR_ML) or (completed_count == 0)

        # --- Biometrics & weight delta 7d ---
        current_weight = (
            float(bio_rows[0].weight_kg)
            if bio_rows and bio_rows[0].weight_kg and bio_rows[0].weight_kg > 0
            else DEFAULT_WEIGHT_KG
        )
        weight_7d_ago = current_weight
        if len(bio_rows) >= 2:
            anchor_date = t_date - timedelta(days=7)
            older = [b for b in bio_rows if b.logged_date and b.logged_date <= anchor_date]
            ref = older[0] if older else bio_rows[-1]
            if ref.weight_kg and ref.weight_kg > 0:
                weight_7d_ago = float(ref.weight_kg)
        weight_delta_pct = _clamp(
            ((current_weight - weight_7d_ago) / max(weight_7d_ago, 1e-6)) * 100.0,
            *FEATURE_RANGES["weight_delta_7d_pct"],
        )

        # --- Daily health: sleep, hydration, steps ---
        # Bo qua sleep_hours <= 0.0 vi DailyHealthLog.sleep_hours mac dinh 0.0 khi chua log giac ngu
        sleep_vals = [
            float(d.sleep_hours)
            for d in daily_rows
            if d.sleep_hours is not None and float(d.sleep_hours) > 0.0
        ]
        sleep_last = _clamp(
            sleep_vals[0] if sleep_vals else 7.5,
            *FEATURE_RANGES["sleep_hours_last_night"],
        )
        sleep_avg_3d = _clamp(
            (sum(sleep_vals[:3]) / len(sleep_vals[:3])) if sleep_vals else sleep_last,
            *FEATURE_RANGES["sleep_avg_3d"],
        )

        yesterday = t_date - timedelta(days=1)
        y_log = next((d for d in daily_rows if d.log_date == yesterday), None)
        if y_log is None:
            past_logs = [
                d
                for d in daily_rows
                if d.log_date is not None and d.log_date < t_date
            ]
            y_log = next(
                (d for d in past_logs if (d.water_ml or 0) > 0 or (d.steps_count or 0) > 0),
                past_logs[0] if past_logs else None,
            )
        if y_log is not None and ((y_log.water_ml or 0) > 0 or (y_log.steps_count or 0) > 0):
            target_water = float(y_log.target_water_ml or 0) or (35.0 * current_weight)
            hydration_ratio = (
                _clamp(
                    float(y_log.water_ml or 0) / max(target_water, 1.0),
                    *FEATURE_RANGES["hydration_ratio_yesterday"],
                )
                if (y_log.water_ml or 0) > 0
                else 0.9
            )
            steps_ratio = (
                _clamp(
                    float(y_log.steps_count or 0) / DEFAULT_TARGET_STEPS,
                    *FEATURE_RANGES["steps_ratio_yesterday"],
                )
                if (y_log.steps_count or 0) > 0
                else 0.95
            )
        else:
            hydration_ratio = 0.9
            steps_ratio = 0.95

        # --- Nutrition 3d: protein compliance & calorie balance ---
        target_protein_g = max(40.0, 2.0 * current_weight)
        target_calories = compute_target_calories_mifflin(user, current_weight, t_date)
        if meal_rows:
            by_day_prot: dict[date, float] = {}
            by_day_kcal: dict[date, float] = {}
            for m in meal_rows:
                m_dt = _ensure_utc(m.logged_at)
                if m_dt is None:
                    continue
                md = m_dt.astimezone(app_tz).date()
                by_day_prot[md] = by_day_prot.get(md, 0.0) + float(m.protein_g or 0.0)
                by_day_kcal[md] = by_day_kcal.get(md, 0.0) + float(m.total_calories or 0.0)
            if by_day_prot:
                avg_prot_day = sum(by_day_prot.values()) / len(by_day_prot)
                protein_compliance_3d = _clamp(
                    avg_prot_day / target_protein_g,
                    *FEATURE_RANGES["protein_compliance_3d"],
                )
            else:
                protein_compliance_3d = 0.95
            if by_day_kcal:
                avg_kcal_day = sum(by_day_kcal.values()) / len(by_day_kcal)
                calorie_balance_3d = _clamp(
                    avg_kcal_day / target_calories,
                    *FEATURE_RANGES["calorie_balance_ratio_3d"],
                )
            else:
                calorie_balance_3d = 1.0
        else:
            protein_compliance_3d = 0.95
            calorie_balance_3d = 1.0

        recovery_factor = compute_recovery_factor(sleep_avg_3d, protein_compliance_3d)

        # User moi < 3 ngay hoac 0 buoi tap hoan thanh -> fallback nhanh, sach se
        if is_new_user:
            return ExtractedReadinessContext(
                user_id=str(user_uuid),
                target_date=t_date,
                is_new_user=True,
                history_days_count=history_days,
                completed_workouts_28d=completed_count,
                features=ReadinessFeatures12(
                    sleep_hours_last_night=round(sleep_last, 4),
                    sleep_avg_3d=round(sleep_avg_3d, 4),
                    hydration_ratio_yesterday=round(hydration_ratio, 4),
                    steps_ratio_yesterday=round(steps_ratio, 4),
                    protein_compliance_3d=round(protein_compliance_3d, 4),
                    calorie_balance_ratio_3d=round(calorie_balance_3d, 4),
                    volume_load_72h_normalized=0.0,
                    avg_rpe_last_session=DEFAULT_RPE,
                    hours_since_last_workout=240.0,
                    target_muscle_fatigue_raw=0.0,
                    acute_chronic_workload_ratio=0.0,
                    weight_delta_7d_pct=round(weight_delta_pct, 4),
                ),
                muscle_fatigue_map=empty_fatigue_map(),
                recovery_factor=round(recovery_factor, 4),
                last_session_primary_muscle=None,
                last_session_title=None,
                exercise_contexts=[],
                target_calories=target_calories,
                target_protein_g=round(target_protein_g, 1),
                current_weight_kg=round(current_weight, 1),
            )

        # --- Workout load, ACWR, RPE, hours since last & 11-muscle Banister fatigue ---
        working_sets_by_session: dict[uuid.UUID, list[WorkoutSet]] = {}
        for s in session_rows:
            raw_sets = sets_by_session.get(s.id, [])
            working = [
                ws
                for ws in raw_sets
                if str(ws.set_type or "NORMAL").upper() != "WARMUP"
            ]
            working_sets_by_session[s.id] = working

        last_session = max(
            session_rows,
            key=lambda s: _ensure_utc(s.completed_at or s.started_at) or now,
        )
        last_end_dt = _ensure_utc(last_session.completed_at or last_session.started_at) or now
        hours_since_last = _clamp(
            (now - last_end_dt).total_seconds() / 3600.0,
            *FEATURE_RANGES["hours_since_last_workout"],
        )

        last_working = working_sets_by_session.get(last_session.id, [])
        last_rpes = [
            float(ws.rpe) if ws.rpe is not None else DEFAULT_RPE for ws in last_working
        ]
        avg_rpe_last = _clamp(
            (sum(last_rpes) / len(last_rpes)) if last_rpes else DEFAULT_RPE,
            *FEATURE_RANGES["avg_rpe_last_session"],
        )

        acute_load = 0.0
        chronic_total_load = 0.0
        load_72h = 0.0
        impulses_by_muscle: dict[str, list[tuple[float, float]]] = {
            mat: [] for mat in CANONICAL_MUSCLE_MATERIALS
        }
        last_session_muscle_totals: dict[str, float] = {}

        for s in session_rows:
            s_start = _ensure_utc(s.started_at) or now
            s_end = _ensure_utc(s.completed_at or s.started_at) or s_start
            dt_start_h = (now - s_start).total_seconds() / 3600.0
            dt_end_h = (now - s_end).total_seconds() / 3600.0
            w_sets = working_sets_by_session.get(s.id, [])
            s_load = _session_load(s, w_sets, exercises_by_id=exercises_by_id)

            if 0.0 <= dt_start_h <= 672.0:
                chronic_total_load += s_load
            if 0.0 <= dt_start_h <= 168.0:
                acute_load += s_load
            if 0.0 <= dt_start_h <= FATIGUE_WINDOW_H:
                load_72h += s_load

            # Gom xung luc tung nhom co trong buoi (khong KeyError neu bai chua seed)
            if 0.0 <= dt_end_h <= FATIGUE_WINDOW_H:
                sess_muscle_raw: dict[str, float] = {}
                for ws in w_sets:
                    ex = exercises_by_id.get(ws.exercise_id) if ws.exercise_id else None
                    inv = _muscle_involvement_from_exercise(ex)
                    if not inv:
                        continue
                    rpe_val = float(ws.rpe) if ws.rpe is not None else DEFAULT_RPE
                    rpe_factor = _clamp(rpe_val / 10.0, 0.3, 1.0)
                    for mat, weight in inv.items():
                        sess_muscle_raw[mat] = sess_muscle_raw.get(mat, 0.0) + (
                            weight * rpe_factor * SET_FATIGUE_UNIT
                        )
                for mat, raw_imp in sess_muscle_raw.items():
                    impulses_by_muscle[mat].append((min(1.0, raw_imp), dt_end_h))
                    if s.id == last_session.id:
                        last_session_muscle_totals[mat] = raw_imp
            elif s.id == last_session.id:
                for ws in w_sets:
                    ex = exercises_by_id.get(ws.exercise_id) if ws.exercise_id else None
                    inv = _muscle_involvement_from_exercise(ex)
                    for mat, weight in inv.items():
                        last_session_muscle_totals[mat] = (
                            last_session_muscle_totals.get(mat, 0.0) + weight
                        )

        chronic_weekly = chronic_total_load / 4.0
        if chronic_weekly > 0.0:
            acwr = _clamp(
                acute_load / chronic_weekly,
                *FEATURE_RANGES["acute_chronic_workload_ratio"],
            )
            vol_72h_norm = _clamp(
                load_72h / (chronic_weekly * 3.0 / 7.0),
                *FEATURE_RANGES["volume_load_72h_normalized"],
            )
        else:
            acwr = 0.0
            vol_72h_norm = 0.0

        muscle_fatigue_map = {
            mat: round(
                compute_muscle_fatigue_decay(
                    impulses_by_muscle[mat],
                    tau_for_material(mat),
                    recovery_factor,
                ),
                4,
            )
            for mat in CANONICAL_MUSCLE_MATERIALS
        }

        if last_session_muscle_totals:
            last_primary = max(
                last_session_muscle_totals,
                key=lambda m: last_session_muscle_totals[m],
            )
            target_fatigue_raw = muscle_fatigue_map[last_primary]
        else:
            last_primary = max(muscle_fatigue_map, key=lambda m: muscle_fatigue_map[m])
            target_fatigue_raw = muscle_fatigue_map[last_primary]

        # --- Lich su tung bai tap & giao an de sinh weight_recommendations ---
        latest_sets_by_ex: dict[uuid.UUID, list[WorkoutSet]] = {}
        latest_session_by_ex: dict[uuid.UUID, WorkoutSession] = {}
        recent_sessions_by_ex: dict[uuid.UUID, list[tuple[WorkoutSession, list[WorkoutSet]]]] = {}
        sorted_sessions = sorted(
            session_rows,
            key=lambda s: _ensure_utc(s.completed_at or s.started_at) or now,
            reverse=True,
        )
        for s in sorted_sessions:
            seen_in_session: dict[uuid.UUID, list[WorkoutSet]] = {}
            for ws in working_sets_by_session.get(s.id, []):
                if ws.exercise_id is not None:
                    seen_in_session.setdefault(ws.exercise_id, []).append(ws)
            for ex_id, ex_sets in seen_in_session.items():
                if ex_id not in latest_sets_by_ex:
                    latest_sets_by_ex[ex_id] = ex_sets
                    latest_session_by_ex[ex_id] = s
                hist = recent_sessions_by_ex.setdefault(ex_id, [])
                if len(hist) < 3:
                    hist.append((s, ex_sets))

        exercise_contexts = self._build_exercise_contexts(
            target_date=t_date,
            routine_rows=routine_rows,
            routine_exercises_by_routine=routine_exercises_by_routine,
            exercises_by_id=exercises_by_id,
            latest_sets_by_ex=latest_sets_by_ex,
            muscle_fatigue_map=muscle_fatigue_map,
            latest_session_by_ex=latest_session_by_ex,
            recent_sessions_by_ex=recent_sessions_by_ex,
        )

        features = ReadinessFeatures12(
            sleep_hours_last_night=round(sleep_last, 4),
            sleep_avg_3d=round(sleep_avg_3d, 4),
            hydration_ratio_yesterday=round(hydration_ratio, 4),
            steps_ratio_yesterday=round(steps_ratio, 4),
            protein_compliance_3d=round(protein_compliance_3d, 4),
            calorie_balance_ratio_3d=round(calorie_balance_3d, 4),
            volume_load_72h_normalized=round(vol_72h_norm, 4),
            avg_rpe_last_session=round(avg_rpe_last, 4),
            hours_since_last_workout=round(hours_since_last, 4),
            target_muscle_fatigue_raw=round(target_fatigue_raw, 4),
            acute_chronic_workload_ratio=round(acwr, 4),
            weight_delta_7d_pct=round(weight_delta_pct, 4),
        )

        return ExtractedReadinessContext(
            user_id=str(user_uuid),
            target_date=t_date,
            is_new_user=False,
            history_days_count=history_days,
            completed_workouts_28d=completed_count,
            features=features,
            muscle_fatigue_map=muscle_fatigue_map,
            recovery_factor=round(recovery_factor, 4),
            last_session_primary_muscle=last_primary,
            last_session_title=last_session.session_title,
            exercise_contexts=exercise_contexts,
            target_calories=target_calories,
            target_protein_g=round(target_protein_g, 1),
            current_weight_kg=round(current_weight, 1),
        )

    def _build_exercise_contexts(
        self,
        *,
        target_date: date,
        routine_rows: list[WorkoutRoutine],
        routine_exercises_by_routine: dict[uuid.UUID, list[RoutineExercise]],
        exercises_by_id: dict[uuid.UUID, Exercise],
        latest_sets_by_ex: dict[uuid.UUID, list[WorkoutSet]],
        muscle_fatigue_map: dict[str, float],
        latest_session_by_ex: dict[uuid.UUID, WorkoutSession] | None = None,
        recent_sessions_by_ex: dict[uuid.UUID, list[tuple[WorkoutSession, list[WorkoutSet]]]] | None = None,
    ) -> list[ExerciseHistoryContext]:
        iso_wd = target_date.isoweekday()  # 1=Mon .. 7=Sun (seed_demo_history convention)
        py_wd = target_date.weekday()  # 0=Mon .. 6=Sun fallback

        scheduled_today: list[WorkoutRoutine] = []
        other_routines: list[WorkoutRoutine] = []
        for r in routine_rows:
            days = r.scheduled_weekdays or []
            if not isinstance(days, list):
                other_routines.append(r)
                continue
            day_ints = {int(d) for d in days if isinstance(d, (int, float)) or str(d).isdigit()}
            if iso_wd in day_ints or (0 in day_ints and py_wd in day_ints):
                scheduled_today.append(r)
            else:
                other_routines.append(r)

        def _routine_avg_fatigue(routine: WorkoutRoutine) -> float:
            vals = []
            for re_item in routine_exercises_by_routine.get(routine.id, []):
                ex = exercises_by_id.get(re_item.exercise_id)
                if ex is None:
                    continue
                for m in (ex.primary_muscles or []):
                    mat = normalize_muscle_material(m)
                    if mat:
                        vals.append(muscle_fatigue_map.get(mat, 0.0))
            return (sum(vals) / len(vals)) if vals else 0.5

        ordered_routines = scheduled_today + sorted(other_routines, key=_routine_avg_fatigue)

        picked_ids: set[uuid.UUID] = set()
        contexts: list[ExerciseHistoryContext] = []

        def _append_exercise(
            ex_id: uuid.UUID,
            rep_min: int = 8,
            rep_max: int = 12,
        ) -> None:
            if ex_id in picked_ids or len(contexts) >= MAX_RECOMMENDATION_EXERCISES:
                return
            ex = exercises_by_id.get(ex_id)
            if ex is None:
                return  # Bai chua duoc seed -> bo qua an toan, khong bao 500
            picked_ids.add(ex_id)

            primary_mats = [
                mat
                for m in (ex.primary_muscles or [])
                if (mat := normalize_muscle_material(m)) is not None
            ]
            primary_set = set(primary_mats)
            secondary_mats = [
                mat
                for m in (ex.secondary_muscles or [])
                if (mat := normalize_muscle_material(m)) is not None and mat not in primary_set
            ]
            ex_code_upper = str(ex.code).upper()
            eq_upper = str(ex.equipment_type or "BARBELL").upper()
            is_isometric = ex_code_upper in ISOMETRIC_HOLD_CODES

            last_sets = latest_sets_by_ex.get(ex_id, [])
            core_last_sets = _core_working_sets(last_sets) if last_sets else []
            last_w: float | None = None
            last_reps: float | None = None
            last_rpe: float | None = None
            last_dur_sec: int | None = None
            hit_target = False
            positive_reps: list[int] = []
            set_durs: list[int] = []
            if core_last_sets:
                weights = [float(ws.weight_kg) for ws in core_last_sets if ws.weight_kg is not None]
                reps_list = [int(ws.reps) for ws in core_last_sets if ws.reps is not None]
                positive_reps = [r for r in reps_list if r > 0]
                set_durs = [
                    int(getattr(ws, "duration_seconds", 0) or 0)
                    for ws in core_last_sets
                    if int(getattr(ws, "duration_seconds", 0) or 0) > 0
                ]
                rpes = [float(ws.rpe) for ws in core_last_sets if ws.rpe is not None]
                last_w = max(weights) if weights else None
                if positive_reps:
                    last_reps = sum(positive_reps) / len(positive_reps)
                elif reps_list:
                    last_reps = sum(reps_list) / len(reps_list)
                last_rpe = (sum(rpes) / len(rpes)) if rpes else None

            all_zero_reps = bool(core_last_sets) and not positive_reps
            if set_durs:
                last_dur_sec = max(set_durs)
            elif all_zero_reps and (is_isometric or eq_upper == "CARDIO"):
                sess = (latest_session_by_ex or {}).get(ex_id)
                sess_dur = _session_duration_seconds(sess) if sess is not None else 0
                if sess_dur > 0:
                    if is_isometric:
                        last_dur_sec = max(15, min(180, int(round(sess_dur / max(1, len(core_last_sets))))))
                    else:
                        last_dur_sec = sess_dur
            elif is_isometric and positive_reps and max(positive_reps) >= 15:
                last_dur_sec = max(positive_reps)

            is_time_based = is_isometric or (eq_upper == "CARDIO" and (all_zero_reps or bool(set_durs)))
            if positive_reps:
                hit_target = min(positive_reps) >= rep_min
            elif all_zero_reps and (is_time_based or eq_upper in {"BODYWEIGHT", "BAND", "CARDIO"}):
                hit_target = (last_dur_sec is None or last_dur_sec >= 20) and (
                    last_rpe is None or last_rpe <= 8.5
                )

            # Consecutive struggle / 3-session plateau stall detection
            recent_list = (recent_sessions_by_ex or {}).get(ex_id, [])
            sess_summaries: list[tuple[float, float, float | None, bool]] = []
            for _s, s_sets in recent_list:
                core_s_sets = _core_working_sets(s_sets) if s_sets else []
                s_weights = [float(ws.weight_kg) for ws in core_s_sets if ws.weight_kg is not None]
                s_reps = [int(ws.reps) for ws in core_s_sets if ws.reps is not None]
                s_pos_reps = [r for r in s_reps if r > 0]
                s_rpes = [float(ws.rpe) for ws in core_s_sets if ws.rpe is not None]
                s_avg_rpe = (sum(s_rpes) / len(s_rpes)) if s_rpes else None
                s_avg_reps = (sum(s_pos_reps) / len(s_pos_reps)) if s_pos_reps else 0.0
                s_max_w = max(s_weights) if s_weights else 0.0
                s_failed_reps = bool(s_pos_reps) and (min(s_pos_reps) < rep_min)
                s_overexert = s_avg_rpe is not None and s_avg_rpe >= 9.0
                sess_summaries.append((s_max_w, s_avg_reps, s_avg_rpe, s_failed_reps or s_overexert))

            consecutive_struggle = 0
            for _w, _r, _rpe, s_struggled in sess_summaries:
                if s_struggled:
                    consecutive_struggle += 1
                else:
                    break

            if len(sess_summaries) >= 3 and consecutive_struggle < 2:
                w0, r0, rpe0, _ = sess_summaries[0]
                w1, r1, rpe1, _ = sess_summaries[1]
                w2, r2, _rpe2, _ = sess_summaries[2]
                if (
                    w0 > 0.0
                    and abs(w0 - w1) < 1e-6
                    and abs(w1 - w2) < 1e-6
                    and r0 <= r1 <= r2
                    and (rpe0 is not None and rpe0 >= 8.5)
                    and (rpe1 is not None and rpe1 >= 8.5)
                ):
                    consecutive_struggle = 2

            contexts.append(
                ExerciseHistoryContext(
                    exercise_code=str(ex.code),
                    exercise_name_vi=str(ex.name_vi or ex.code),
                    primary_muscles=primary_mats,
                    secondary_muscles=secondary_mats,
                    equipment_type=eq_upper,
                    target_rep_min=max(1, int(rep_min or 8)),
                    target_rep_max=max(max(1, int(rep_min or 8)), int(rep_max or 12)),
                    last_weight_kg=last_w,
                    last_avg_reps=last_reps,
                    last_avg_rpe=last_rpe,
                    last_session_hit_target_reps=hit_target,
                    is_time_based=is_time_based,
                    last_duration_seconds=last_dur_sec,
                    consecutive_struggle_sessions=consecutive_struggle,
                    recent_sessions_count=len(recent_list),
                )
            )

        for r in ordered_routines:
            for re_item in routine_exercises_by_routine.get(r.id, []):
                _append_exercise(
                    re_item.exercise_id,
                    rep_min=int(re_item.target_rep_min or 8),
                    rep_max=int(re_item.target_rep_max or 12),
                )

        for ex_id in latest_sets_by_ex:
            _append_exercise(ex_id)

        return contexts
