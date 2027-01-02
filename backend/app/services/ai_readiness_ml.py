# [OWNER: M4] AI Model C Service — ONNX Readiness, 11-Muscle Banister Fatigue & Progressive Overload (T-M4-07, T-M4-08)
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import threading
import urllib.request
from pathlib import Path
from typing import Any

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore[assignment]

from app.services.feature_extractor import (
    CANONICAL_MUSCLE_MATERIALS,
    FEATURE_NAMES,
    ExtractedReadinessContext,
    ReadinessFeatures12,
    empty_fatigue_map,
)

logger = logging.getLogger(__name__)

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[2] / "ai_models"
DEFAULT_WEIGHTS_DIR = DEFAULT_MODELS_DIR / "weights"
DEFAULT_MANIFEST_PATH = DEFAULT_MODELS_DIR / "model_c_manifest.json"
DEFAULT_WEIGHT_FILE = "readiness_model_c.onnx"

READINESS_DISCLAIMER_VI = (
    "Gợi ý tải trọng do AI phân tích phục vụ mục đích tập luyện thể hình, "
    "hãy dừng tập ngay nếu thấy đau khớp bất thường."
)

NON_WEIGHTED_EQUIPMENT: frozenset[str] = frozenset({"BODYWEIGHT", "BAND", "CARDIO"})

LOWER_BODY_MATERIALS: frozenset[str] = frozenset(
    {
        "Mat_Muscle_Quads",
        "Mat_Muscle_Glutes",
        "Mat_Muscle_Hamstrings",
    }
)

ISOLATION_CODE_TOKENS: tuple[str, ...] = (
    "LATERAL_RAISE",
    "FRONT_RAISE",
    "REAR_DELT",
    "FACE_PULL",
    "CURL",
    "TRICEP",
    "PUSHDOWN",
    "SKULL_CRUSHER",
    "KICKBACK",
    "FLY",
    "PEC_DECK",
    "CALF_RAISE",
    "LEG_EXTENSION",
    "LEG_CURL",
    "SHRUG",
    "WRIST",
    "PULLOVER",
    "ADDUCTOR",
    "ABDUCTOR",
    "STRAIGHT_ARM",
    "CRUNCH",
)

SLOW_UPPER_BARBELL_TOKENS: tuple[str, ...] = (
    "OVERHEAD_PRESS",
    "UPRIGHT_ROW",
)

HEAVY_SLED_MACHINE_CODES: frozenset[str] = frozenset(
    {
        "LEG_PRESS",
        "HACK_SQUAT_MACHINE",
    }
)


def compute_overload_step_kg(
    exercise_code: str,
    equipment_type: str,
    primary_muscles: list[str],
    base_weight_kg: float,
) -> float:
    """Tinh buoc tang ta (kg) sat thiet bi phong gym (he met VN), compound/isolation va muc ta."""
    code_u = str(exercise_code or "").upper()
    eq_u = str(equipment_type or "BARBELL").upper()
    is_lower = any(m in LOWER_BODY_MATERIALS for m in primary_muscles)
    is_iso = any(tok in code_u for tok in ISOLATION_CODE_TOKENS)
    is_slow_upper_bb = any(tok in code_u for tok in SLOW_UPPER_BARBELL_TOKENS)
    w = max(0.0, float(base_weight_kg or 0.0))

    # 1) Ta am (Kettlebell): ke chuan 4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 28, 32 kg
    if eq_u == "KETTLEBELL":
        return 2.0 if w < 20.0 else 4.0

    # 2) Ta don (Dumbbell he met VN): 1..10 kg (+1 kg), 10..40+ kg (+2 kg); co lap < 20 kg giu +1 kg
    if eq_u == "DUMBBELL":
        if w < 10.0 or (is_iso and w < 20.0):
            return 1.0
        return 2.0

    # 3) Cap (Cable): bo buoc ao +1.5 kg; dung +1.0 kg o muc nhe va +2.5 kg theo chot / banh phu
    if eq_u == "CABLE":
        if is_iso:
            return 1.0 if w < 20.0 else 2.5
        return 1.0 if w < 15.0 else 2.5

    # 4) May (Machine): co lap dung +1.0 / +2.5 kg; may dap chan nang (Leg Press / Hack Squat) co nac +5 / +10 kg
    if eq_u == "MACHINE":
        if is_iso:
            return 1.0 if w < 20.0 else 2.5
        if is_lower or code_u in HEAVY_SLED_MACHINE_CODES:
            if w < 20.0:
                return 1.0
            if w < 60.0:
                return 2.5
            if w < 160.0:
                return 5.0
            return 10.0
        return 1.0 if w < 15.0 else 2.5

    # 5) Ta don / EZ-bar (Barbell): banh doi xung 2 ben (0.5x2=1.0 kg, 1.25x2=2.5 kg, 2.5x2=5.0 kg)
    if eq_u == "BARBELL":
        if is_iso:
            return 1.0 if w < 25.0 else 2.5
        if is_lower:
            if w < 20.0:
                return 1.0
            if w < 60.0:
                return 2.5
            return 5.0
        if is_slow_upper_bb:
            return 1.0 if w < 30.0 else 2.5
        return 1.0 if w < 20.0 else 2.5

    # Fallback an toan cho dung cu khac
    if w < 10.0 or (is_iso and w < 20.0):
        return 1.0
    return 2.5


def round_deload_weight_kg(
    base_weight_kg: float,
    ratio: float,
    equipment_type: str,
) -> float:
    """Lam tron muc ta Deload khop ke ta thuc te VN (Dumbbell chan 2 kg, Kettlebell 2/4 kg, Barbell/Cable/Machine 0.5 kg)."""
    base = max(0.0, float(base_weight_kg or 0.0))
    if base <= 0.0:
        return 0.0
    raw = max(0.0, base * float(ratio))
    eq_u = str(equipment_type or "BARBELL").upper()
    if eq_u == "KETTLEBELL":
        if raw >= 20.0:
            rounded = round(raw / 4.0) * 4.0
            if rounded >= base and base >= 24.0:
                rounded = base - 4.0
            return max(4.0, float(rounded))
        if raw >= 4.0:
            rounded = round(raw / 2.0) * 2.0
            if rounded >= base and base >= 6.0:
                rounded = base - 2.0
            return max(4.0, float(rounded))
        return float(max(2.0, round(raw))) if base >= 4.0 else _round_half_kg(raw)
    if eq_u == "DUMBBELL":
        if raw >= 10.0:
            rounded = round(raw / 2.0) * 2.0
            if rounded >= base and base >= 12.0:
                rounded = base - 2.0
            return max(10.0, float(rounded))
        rounded = float(round(raw))
        if rounded >= base and base >= 2.0:
            rounded = max(1.0, base - 1.0)
        return max(1.0, rounded) if base >= 2.0 else _round_half_kg(raw)
    return _round_half_kg(raw)

MUSCLE_LABEL_VI: dict[str, str] = {
    "Mat_Muscle_Chest": "Ngực",
    "Mat_Muscle_Shoulders": "Vai",
    "Mat_Muscle_Biceps": "Tay trước",
    "Mat_Muscle_Triceps": "Tay sau",
    "Mat_Muscle_Back_Lats": "Lưng xô",
    "Mat_Muscle_Traps": "Cầu vai",
    "Mat_Muscle_Abs_Core": "Bụng & Lõi",
    "Mat_Muscle_Glutes": "Mông",
    "Mat_Muscle_Quads": "Đùi trước",
    "Mat_Muscle_Hamstrings": "Đùi sau",
    "Mat_Muscle_Calves": "Bắp chân",
}


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_model_c_manifest(manifest_path: Path = DEFAULT_MANIFEST_PATH) -> dict[str, Any]:
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        logger.warning("Khong doc duoc manifest Model C (%s): %s", manifest_path, exc)
        return {}


def _download_s3_uri(s3_uri: str, dest_tmp: Path) -> None:
    """Tai trong so Model C tu private S3 / Railway Storage Bucket (`s3://bucket/key`)."""
    import boto3
    from botocore.client import Config as BotoConfig

    raw_path = s3_uri[5:] if s3_uri.lower().startswith("s3://") else s3_uri
    bucket_part, _, key_part = raw_path.partition("/")
    bucket = bucket_part.strip() or (
        os.environ.get("S3_BUCKET_NAME") or os.environ.get("AWS_S3_BUCKET_NAME") or ""
    ).strip()
    key = key_part.lstrip("/")
    if not bucket or not key:
        raise ValueError(f"S3 URI khong hop le: {s3_uri}")

    endpoint_url = (
        os.environ.get("S3_ENDPOINT_URL") or os.environ.get("AWS_ENDPOINT_URL") or ""
    ).strip() or None
    access_key = (
        os.environ.get("S3_ACCESS_KEY") or os.environ.get("AWS_ACCESS_KEY_ID") or ""
    ).strip()
    secret_key = (
        os.environ.get("S3_SECRET_KEY") or os.environ.get("AWS_SECRET_ACCESS_KEY") or ""
    ).strip()
    region = (os.environ.get("S3_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "auto").strip()
    addr_style = (os.environ.get("S3_ADDRESSING_STYLE") or "").strip()
    if not addr_style and endpoint_url and "railway.app" in endpoint_url.lower():
        addr_style = "virtual"

    cfg_kwargs: dict[str, Any] = {
        "signature_version": "s3v4",
        "connect_timeout": 5,
        "read_timeout": 15,
        "retries": {"max_attempts": 1},
    }
    if addr_style:
        cfg_kwargs["s3"] = {"addressing_style": addr_style}

    client = boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=access_key or None,
        aws_secret_access_key=secret_key or None,
        region_name=region,
        config=BotoConfig(**cfg_kwargs),
    )
    client.download_file(bucket, key, str(dest_tmp))


def _round_half_kg(weight_kg: float) -> float:
    return round(max(0.0, weight_kg) * 2.0) / 2.0


def _deterministic_banister_score(
    features: ReadinessFeatures12, muscle_fatigue_map: dict[str, float]
) -> float:
    """Fallback cong thuc Banister khi khong co file .onnx (khong bao gio 500)."""
    vals = [float(muscle_fatigue_map.get(m, 0.0)) for m in CANONICAL_MUSCLE_MATERIALS]
    mean_f = sum(vals) / len(vals)
    max_f = max(vals) if vals else 0.0
    penalty = 65.0 * (0.6 * mean_f + 0.4 * max_f)
    penalty += 8.0 * max(0.0, 7.5 - features.sleep_hours_last_night)
    penalty += 4.0 * max(0.0, 7.5 - features.sleep_avg_3d)
    penalty += 40.0 * max(0.0, features.acute_chronic_workload_ratio - 1.3)
    penalty += (
        2.0
        * max(0.0, features.avg_rpe_last_session - 8.0)
        * math.exp(-features.hours_since_last_workout / 48.0)
    )
    penalty += 10.0 * max(0.0, 0.8 - features.hydration_ratio_yesterday)
    penalty += 12.0 * max(0.0, 0.85 - features.calorie_balance_ratio_3d)
    penalty += 6.0 * max(0.0, features.calorie_balance_ratio_3d - 1.3)
    penalty += 8.0 * max(0.0, 0.8 - features.protein_compliance_3d)
    penalty += 3.0 * max(0.0, features.steps_ratio_yesterday - 1.8)
    penalty += 2.0 * max(0.0, abs(features.weight_delta_7d_pct) - 2.0)
    return max(0.0, min(100.0, 100.0 - penalty))


class ReadinessMlService:
    """Suy luan diem San sang (0-100) bang ONNX Runtime, ban do moi 11 co & goi y tai trong."""

    DEFAULT_NEW_USER_READINESS = 85.0

    def __init__(
        self,
        model_path: str | Path | None = None,
        manifest_path: Path = DEFAULT_MANIFEST_PATH,
    ) -> None:
        self._explicit_path = str(model_path) if model_path is not None else None
        self._manifest_path = manifest_path
        self._manifest = load_model_c_manifest(manifest_path)
        self._lock = threading.Lock()
        self._onnx_session: Any = None
        self._input_name: str = str(self._manifest.get("input_name") or "features")
        self._download_attempted = False
        self._load_failed = False

    @property
    def feature_names(self) -> tuple[str, ...]:
        names = self._manifest.get("feature_names")
        if isinstance(names, list) and len(names) == len(FEATURE_NAMES):
            return tuple(str(n) for n in names)
        return FEATURE_NAMES

    def classify_readiness_level(self, score: float) -> str:
        if score >= 75.0:
            return "READY"
        if score >= 45.0:
            return "MODERATE"
        return "REST_RECOMMENDED"

    def _remote_download_spec(self) -> tuple[str, str | None, str]:
        url = (
            os.environ.get("VIGOR_READINESS_MODEL_URL")
            or str(self._manifest.get("download_url") or "")
        ).strip()
        sha = (
            os.environ.get("VIGOR_READINESS_MODEL_SHA256")
            or str(self._manifest.get("sha256") or "")
        ).strip() or None
        filename = str(self._manifest.get("active_file") or DEFAULT_WEIGHT_FILE).strip()
        if url:
            tail = url.split("?")[0].rstrip("/").rsplit("/", 1)[-1]
            if tail.endswith(".onnx"):
                filename = tail
        return url, sha, filename

    def _maybe_download_weights(self) -> Path | None:
        if (
            self._explicit_path
            or os.environ.get("VIGOR_READINESS_MODEL_PATH")
            or self._download_attempted
        ):
            return None
        url, expected_sha, filename = self._remote_download_spec()
        if not url:
            return None
        with self._lock:
            if self._download_attempted:
                candidate = DEFAULT_WEIGHTS_DIR / filename
                return candidate if candidate.is_file() else None
            self._download_attempted = True
            dest = DEFAULT_WEIGHTS_DIR / filename
            if dest.is_file():
                return dest
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(dest.suffix + ".part")
            try:
                logger.info("Dang tai trong so Model C tu %s -> %s", url, dest)
                if url.lower().startswith("s3://"):
                    _download_s3_uri(url, tmp)
                else:
                    req = urllib.request.Request(
                        url, headers={"User-Agent": "VigorAI-Backend/1.0"}
                    )
                    with urllib.request.urlopen(req, timeout=20) as resp, tmp.open("wb") as fh:
                        while True:
                            chunk = resp.read(1024 * 1024)
                            if not chunk:
                                break
                            fh.write(chunk)
                if expected_sha:
                    actual = compute_file_sha256(tmp)
                    if actual.lower() != expected_sha.lower():
                        tmp.unlink(missing_ok=True)
                        logger.error(
                            "SHA-256 khong khop cho %s: ky vong %s, thuc te %s",
                            filename,
                            expected_sha,
                            actual,
                        )
                        return None
                tmp.replace(dest)
                logger.info("Da tai xong trong so Model C (%d bytes).", dest.stat().st_size)
                return dest
            except Exception as exc:
                tmp.unlink(missing_ok=True)
                logger.warning("Khong tai duoc trong so Model C tu %s: %s", url, exc)
                return None

    @property
    def model_path(self) -> Path | None:
        explicit = self._explicit_path or os.environ.get("VIGOR_READINESS_MODEL_PATH")
        if explicit:
            p = Path(explicit)
            return p if p.is_file() else None
        active = str(self._manifest.get("active_file") or DEFAULT_WEIGHT_FILE).strip()
        candidate = DEFAULT_WEIGHTS_DIR / active
        if candidate.is_file():
            return candidate
        return self._maybe_download_weights()

    @property
    def configured_model_version(self) -> str:
        override = os.environ.get("VIGOR_READINESS_MODEL_VERSION")
        if override:
            return override
        manifest_ver = str(self._manifest.get("model_version") or "").strip()
        if manifest_ver:
            return manifest_ver
        return "model-c-readiness-v1.0-onnx"

    def _ensure_loaded(self) -> bool:
        if self._onnx_session is not None:
            return True
        if self._load_failed or np is None:
            return False
        with self._lock:
            if self._onnx_session is not None:
                return True
            if self._load_failed:
                return False
            path = self.model_path
            if path is None:
                self._load_failed = True
                return False
            try:
                import onnxruntime as ort

                opts = ort.SessionOptions()
                opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
                threads_raw = os.environ.get("VIGOR_READINESS_ORT_THREADS", "").strip()
                opts.intra_op_num_threads = int(threads_raw) if threads_raw.isdigit() else 1
                opts.inter_op_num_threads = 1
                sess = ort.InferenceSession(
                    str(path),
                    sess_options=opts,
                    providers=["CPUExecutionProvider"],
                )
                self._input_name = sess.get_inputs()[0].name
                self._onnx_session = sess
                return True
            except Exception as exc:
                self._load_failed = True
                logger.warning("Khong nap duoc ONNX Model C (%s): %s", path, exc)
                return False

    def predict_score(
        self,
        features: ReadinessFeatures12,
        muscle_fatigue_map: dict[str, float],
    ) -> tuple[float, str]:
        if self._ensure_loaded() and np is not None:
            vec = features.to_vector(self.feature_names)
            arr = np.asarray([vec], dtype=np.float32)
            scaler = self._manifest.get("scaler")
            if isinstance(scaler, dict) and scaler.get("type") == "external_standard_scaler":
                mean = np.asarray(scaler["mean"], dtype=np.float32)
                std = np.asarray(scaler["std"], dtype=np.float32)
                arr = (arr - mean) / np.where(std == 0.0, 1.0, std)
            with self._lock:
                raw = self._onnx_session.run(None, {self._input_name: arr})[0]
            score = float(np.asarray(raw).reshape(-1)[0])
            score = max(0.0, min(100.0, score))
            return round(score, 1), self.configured_model_version

        score = _deterministic_banister_score(features, muscle_fatigue_map)
        return round(score, 1), "banister-fallback-v1.0"

    def build_insights(
        self,
        ctx: ExtractedReadinessContext,
        readiness_score: float,
        readiness_level: str,
    ) -> list[str]:
        f = ctx.features
        insights: list[str] = []

        prot_pct = int(round(f.protein_compliance_3d * 100))
        if f.sleep_hours_last_night >= 7.0 and f.protein_compliance_3d >= 0.85:
            insights.append(
                f"Ngủ đủ {f.sleep_hours_last_night:.1f} giờ đêm qua và lượng đạm 3 ngày qua đạt {prot_pct}% mục tiêu."
            )
        elif f.sleep_hours_last_night < 6.0:
            insights.append(
                f"Giấc ngủ đêm qua thấp ({f.sleep_hours_last_night:.1f} giờ) và lượng đạm 3 ngày đạt {prot_pct}% — ưu tiên ngủ bù tối nay."
            )
        else:
            insights.append(
                f"Ngủ {f.sleep_hours_last_night:.1f} giờ (TB 3 ngày {f.sleep_avg_3d:.1f} giờ), lượng đạm 3 ngày đạt {prot_pct}% mục tiêu."
            )

        ranked_muscles = sorted(
            ctx.muscle_fatigue_map.items(), key=lambda kv: kv[1], reverse=True
        )
        top_fatigued = [(m, v) for m, v in ranked_muscles if v >= 0.25][:2]
        if top_fatigued:
            parts = [
                f"{MUSCLE_LABEL_VI.get(m, m)} ({int(round(v * 100))}% mỏi)"
                for m, v in top_fatigued
            ]
            insights.append(
                f"Nhóm cơ đang chịu dư âm mỏi rõ nhất: {', '.join(parts)}."
            )
        else:
            insights.append(
                "Toàn bộ 11 nhóm cơ đã hồi phục tốt (đều dưới 25% độ mỏi)."
            )

        if f.hydration_ratio_yesterday < 0.75:
            hyd_pct = int(round(f.hydration_ratio_yesterday * 100))
            insights.append(
                f"Lượng nước hôm qua chỉ đạt {hyd_pct}% mục tiêu — uống bù đủ nước giúp giảm mỏi cơ và giữ sức mạnh."
            )

        if f.calorie_balance_ratio_3d < 0.80:
            kcal_pct = int(round(f.calorie_balance_ratio_3d * 100))
            insights.append(
                f"Mức nạp năng lượng 3 ngày qua khá thấp ({kcal_pct}% mục tiêu) — dễ ảnh hưởng phục hồi và lực đẩy."
            )
        elif f.calorie_balance_ratio_3d > 1.30:
            kcal_pct = int(round(f.calorie_balance_ratio_3d * 100))
            insights.append(
                f"Mức nạp năng lượng 3 ngày qua cao ({kcal_pct}% mục tiêu) — chú ý cân đối calo theo mục tiêu hiện tại."
            )

        stalled_exercises = [
            ex.exercise_name_vi or ex.exercise_code
            for ex in ctx.exercise_contexts
            if int(getattr(ex, "consecutive_struggle_sessions", 0) or 0) >= 2
        ]
        if stalled_exercises:
            shown = ", ".join(stalled_exercises[:2])
            extra = (
                f" (+{len(stalled_exercises) - 2} bài khác)"
                if len(stalled_exercises) > 2
                else ""
            )
            insights.append(
                f"Phát hiện chững tạ / quá sức liên tiếp ở: {shown}{extra} — đã ưu tiên gợi ý Deload cục bộ."
            )

        if f.acute_chronic_workload_ratio > 1.5:
            insights.append(
                f"Cảnh báo quá tải cấp tính: ACWR đạt {f.acute_chronic_workload_ratio:.2f} (> 1.50), khuyến nghị giảm tải (Deload) hôm nay."
            )
        elif readiness_level == "REST_RECOMMENDED" or readiness_score < 45.0:
            insights.append(
                "Điểm sẵn sàng thấp — nên nghỉ chủ động, giãn cơ nhẹ và bổ sung nước/đạm đầy đủ."
            )
        elif readiness_level == "READY":
            insights.append(
                "Thể trạng sẵn sàng tốt cho các bài compound nặng hoặc tăng nhẹ mức tạ."
            )
        return insights

    def build_weight_recommendations(
        self,
        ctx: ExtractedReadinessContext,
        readiness_score: float,
    ) -> list[dict[str, Any]]:
        thresholds = self._manifest.get("thresholds") or {}
        deload_readiness = float(thresholds.get("deload_readiness", 45.0))
        deload_fatigue = float(thresholds.get("deload_fatigue", 0.65))
        deload_acwr = float(thresholds.get("deload_acwr", 1.5))
        inc_readiness = float(thresholds.get("increase_readiness", 75.0))
        inc_fatigue = float(thresholds.get("increase_fatigue", 0.25))
        inc_max_rpe = float(thresholds.get("increase_max_rpe", 8.0))

        acwr = ctx.features.acute_chronic_workload_ratio
        recs: list[dict[str, Any]] = []

        for ex in ctx.exercise_contexts:
            ex_fatigue = max(
                (ctx.muscle_fatigue_map.get(m, 0.0) for m in ex.primary_muscles),
                default=ctx.features.target_muscle_fatigue_raw,
            )
            sec_muscles = list(getattr(ex, "secondary_muscles", None) or [])
            sec_pairs = [(m, ctx.muscle_fatigue_map.get(m, 0.0)) for m in sec_muscles]
            max_sec_mat, max_sec_fatigue = (
                max(sec_pairs, key=lambda kv: kv[1]) if sec_pairs else (None, 0.0)
            )
            secondary_blocked = max_sec_fatigue > deload_fatigue
            primary_label = (
                MUSCLE_LABEL_VI.get(ex.primary_muscles[0], ex.primary_muscles[0])
                if ex.primary_muscles
                else "nhóm cơ chính"
            )
            recovery_pct = int(round((1.0 - ex_fatigue) * 100))
            is_non_weighted = (ex.equipment_type in NON_WEIGHTED_EQUIPMENT) or (
                ex.last_weight_kg is not None and ex.last_weight_kg <= 0.0
            )
            has_no_weight_history = (not is_non_weighted) and (ex.last_weight_kg is None)
            base_w = 0.0 if is_non_weighted else float(ex.last_weight_kg or 0.0)
            step_kg = compute_overload_step_kg(
                ex.exercise_code, ex.equipment_type, ex.primary_muscles, base_w
            )
            struggle_n = int(getattr(ex, "consecutive_struggle_sessions", 0) or 0)
            global_deload = (
                readiness_score < deload_readiness
                or ex_fatigue > deload_fatigue
                or acwr > deload_acwr
            )
            local_plateau_deload = (not global_deload) and (struggle_n >= 2)
            is_time_based = bool(getattr(ex, "is_time_based", False))
            last_dur = getattr(ex, "last_duration_seconds", None)
            eq_upper = str(ex.equipment_type or "").upper()
            if is_time_based and eq_upper == "CARDIO":
                non_weighted_cue = "thời gian / nhịp độ cardio"
            elif is_time_based:
                non_weighted_cue = "thời gian giữ (giây)"
            elif eq_upper == "BAND":
                non_weighted_cue = "cường độ dây kháng lực / số lần lặp"
            elif eq_upper == "CARDIO":
                non_weighted_cue = "nhịp độ cardio / số lần lặp"
            else:
                non_weighted_cue = "số reps"

            rep_range = f"{ex.target_rep_min}-{ex.target_rep_max}"
            if is_time_based and last_dur is not None and last_dur > 0:
                if last_dur <= 180:
                    dur_maintain = f"{last_dur}s"
                    dur_deload = f"{max(10, int(round(last_dur * 0.8)))}s"
                    dur_increase = f"{last_dur + 5}-{last_dur + 10}s"
                else:
                    base_min = max(3, int(round(last_dur / 60.0)))
                    dur_maintain = f"{base_min} phút"
                    dur_deload = f"{max(3, int(round(base_min * 0.8)))} phút"
                    dur_increase = f"{base_min + 2}-{base_min + 5} phút"
                rep_range = dur_maintain
            else:
                dur_deload = None
                dur_increase = None

            base_inc_eligible = (
                readiness_score >= inc_readiness
                and ex_fatigue <= inc_fatigue
                and acwr <= deload_acwr
                and ex.last_session_hit_target_reps
                and (ex.last_avg_rpe is None or ex.last_avg_rpe <= inc_max_rpe)
                and (ex.last_weight_kg is not None)
            )
            double_prog_push_reps = False
            if (
                base_inc_eligible
                and not is_non_weighted
                and ex.last_avg_reps is not None
                and ex.target_rep_max > ex.target_rep_min
            ):
                ready_by_reps = ex.last_avg_reps >= ex.target_rep_max
                ready_by_rpe = ex.last_avg_rpe is not None and ex.last_avg_rpe <= 7.5
                if not (ready_by_reps or ready_by_rpe):
                    double_prog_push_reps = True

            if global_deload or local_plateau_deload:
                action = "DELOAD"
                if has_no_weight_history:
                    rec_w = 0.0
                    reason = (
                        f"Chưa có lịch sử mức tạ cho bài này và cơ {primary_label} / thể trạng "
                        f"đang cần giảm tải — hãy tập rất nhẹ (RPE 5–6) hoặc tập kỹ thuật không tạ hôm nay."
                    )
                elif local_plateau_deload:
                    if is_non_weighted:
                        rec_w = 0.0
                        if dur_deload is not None:
                            rep_range = dur_deload
                        else:
                            low_r = max(1, int(round(ex.target_rep_min * 0.8)))
                            high_r = max(low_r, int(round(ex.target_rep_max * 0.8)))
                            rep_range = f"{low_r}-{high_r}"
                        reason = (
                            f"Bạn đã quá sức hoặc chưa đạt đủ mục tiêu ở bài này {struggle_n} buổi liên tiếp — "
                            f"gợi ý giảm nhẹ ~20% {non_weighted_cue} để phá ngưỡng chững và phục hồi kỹ thuật."
                        )
                    else:
                        rec_w = (
                            max(2.0, round_deload_weight_kg(base_w, 0.90, ex.equipment_type))
                            if base_w >= 2.0
                            else round_deload_weight_kg(base_w, 0.90, ex.equipment_type)
                        )
                        reason = (
                            f"Bạn đã quá sức hoặc chưa đạt đủ mục tiêu ở bài này {struggle_n} buổi liên tiếp — "
                            f"gợi ý giảm nhẹ ~10% mức tạ để phá ngưỡng chững tạ và phục hồi kỹ thuật."
                        )
                else:
                    if is_non_weighted:
                        rec_w = 0.0
                        if dur_deload is not None:
                            rep_range = dur_deload
                        else:
                            low_r = max(1, int(round(ex.target_rep_min * 0.8)))
                            high_r = max(low_r, int(round(ex.target_rep_max * 0.8)))
                            rep_range = f"{low_r}-{high_r}"
                    else:
                        rec_w = (
                            round_deload_weight_kg(base_w, 0.875, ex.equipment_type)
                            if base_w > 0.0
                            else 0.0
                        )
                    if acwr > deload_acwr:
                        if is_non_weighted:
                            reason = (
                                f"ACWR đạt {acwr:.2f} (> {deload_acwr:.1f}), giảm ~20% "
                                f"{non_weighted_cue} để bảo vệ khớp và hệ thần kinh."
                            )
                        else:
                            reason = (
                                f"ACWR đạt {acwr:.2f} (> {deload_acwr:.1f}), giảm 12.5% tải trọng "
                                f"để bảo vệ khớp và hệ thần kinh."
                            )
                    elif ex_fatigue > deload_fatigue:
                        if is_non_weighted:
                            reason = (
                                f"Cơ {primary_label} còn mỏi cao ({int(round(ex_fatigue * 100))}%), "
                                f"nên giảm ~20% {non_weighted_cue} để hồi phục an toàn."
                            )
                        else:
                            reason = (
                                f"Cơ {primary_label} còn mỏi cao ({int(round(ex_fatigue * 100))}%), "
                                f"nên giảm 12.5% mức tạ để hồi phục an toàn."
                            )
                    else:
                        reason = (
                            f"Điểm sẵn sàng thấp ({readiness_score:.1f}/100), tạm Deload "
                            f"để tránh quá tải tích lũy."
                        )
            elif base_inc_eligible and not double_prog_push_reps and not secondary_blocked:
                action = "INCREASE"
                if is_non_weighted:
                    rec_w = 0.0
                    if dur_increase is not None:
                        rep_range = dur_increase
                    else:
                        rep_range = f"{ex.target_rep_min + 1}-{ex.target_rep_max + 2}"
                    if ex.last_avg_rpe is not None:
                        reason = (
                            f"Cơ {primary_label} đã hồi phục {recovery_pct}% và buổi trước "
                            f"đạt RPE {ex.last_avg_rpe:.1f}, thử tăng nhẹ {non_weighted_cue}."
                        )
                    else:
                        reason = (
                            f"Cơ {primary_label} đã hồi phục {recovery_pct}% và buổi trước "
                            f"đạt mục tiêu, thử tăng nhẹ {non_weighted_cue}."
                        )
                else:
                    rec_w = _round_half_kg(base_w + step_kg)
                    if ex.last_avg_rpe is not None:
                        reason = (
                            f"Cơ {primary_label} đã hồi phục {recovery_pct}% và buổi trước "
                            f"đạt đủ rep ở RPE {ex.last_avg_rpe:.1f}, gợi ý +{step_kg:g} kg."
                        )
                    else:
                        reason = (
                            f"Cơ {primary_label} đã hồi phục {recovery_pct}% và buổi trước "
                            f"đạt đủ mục tiêu reps, gợi ý +{step_kg:g} kg."
                        )
            else:
                action = "MAINTAIN"
                rec_w = 0.0 if is_non_weighted else _round_half_kg(base_w)
                if has_no_weight_history:
                    rec_w = 0.0
                    reason = (
                        f"Chưa có lịch sử mức tạ cho bài này — hãy chọn mức tạ khởi điểm vừa sức "
                        f"(RPE 6–7) trong khoảng {rep_range} reps để làm chuẩn kỹ thuật."
                    )
                elif secondary_blocked and max_sec_mat is not None:
                    sec_label = MUSCLE_LABEL_VI.get(max_sec_mat, max_sec_mat)
                    if is_non_weighted:
                        reason = (
                            f"Cơ phụ {sec_label} còn mỏi cao ({int(round(max_sec_fatigue * 100))}%), "
                            f"giữ nguyên {non_weighted_cue} trong khoảng {rep_range} thay vì tăng tải."
                        )
                    else:
                        reason = (
                            f"Cơ phụ {sec_label} còn mỏi cao ({int(round(max_sec_fatigue * 100))}%), "
                            f"tạm giữ nguyên {rec_w:g} kg để tránh hụt lực và bảo vệ khớp."
                        )
                elif double_prog_push_reps and ex.last_avg_reps is not None:
                    next_low = min(ex.target_rep_max, int(round(ex.last_avg_reps)) + 1)
                    rep_range = (
                        f"{next_low}-{ex.target_rep_max}"
                        if next_low < ex.target_rep_max
                        else f"{ex.target_rep_max}"
                    )
                    if ex.last_avg_rpe is not None:
                        reason = (
                            f"Bạn mới đạt trung bình {ex.last_avg_reps:.0f}/{ex.target_rep_max} reps "
                            f"ở RPE {ex.last_avg_rpe:.1f} — ưu tiên giữ nguyên {rec_w:g} kg và đẩy lên "
                            f"{rep_range} reps trước khi tăng tạ (Double Progression)."
                        )
                    else:
                        reason = (
                            f"Bạn mới đạt trung bình {ex.last_avg_reps:.0f}/{ex.target_rep_max} reps "
                            f"— ưu tiên giữ nguyên {rec_w:g} kg và đẩy lên "
                            f"{rep_range} reps trước khi tăng tạ (Double Progression)."
                        )
                elif ex_fatigue > inc_fatigue:
                    reason = (
                        f"Cơ {primary_label} còn {int(round(ex_fatigue * 100))}% độ mỏi, "
                        f"giữ nguyên mức tải để tập chắc kỹ thuật."
                    )
                elif is_non_weighted:
                    reason = (
                        f"Duy trì {non_weighted_cue} ổn định trong khoảng {rep_range} "
                        f"với kỹ thuật chuẩn trước khi tăng khối lượng."
                    )
                else:
                    reason = (
                        f"Duy trì mức tạ ổn định và ưu tiên hoàn thành đủ {rep_range} reps "
                        f"với kỹ thuật chuẩn trước khi tăng tải."
                    )

            recs.append(
                {
                    "exercise_code": ex.exercise_code,
                    "exercise_name_vi": ex.exercise_name_vi,
                    "action": action,
                    "recommended_weight_kg": round(rec_w, 1),
                    "recommended_reps": rep_range,
                    "reason": reason,
                }
            )
        return recs

    def predict_and_recommend(self, ctx: ExtractedReadinessContext) -> dict[str, Any]:
        if ctx.is_new_user:
            score = self.DEFAULT_NEW_USER_READINESS
            return {
                "target_date": ctx.target_date.isoformat(),
                "model_version": "banister-fallback-new-user",
                "readiness_score": score,
                "readiness_level": self.classify_readiness_level(score),
                "insights": [
                    "Tài khoản mới chưa đủ tối thiểu 3 ngày lịch sử hoặc buổi tập hoàn thành — tạm dùng mức sẵn sàng khởi tạo 85/100.",
                    "Hãy ghi nhận thêm giấc ngủ, bữa ăn và các buổi tập để AI cá nhân hóa bản đồ phục hồi 3D và gợi ý mức tạ.",
                ],
                "muscle_fatigue_map": empty_fatigue_map(),
                "weight_recommendations": [],
                "disclaimer": READINESS_DISCLAIMER_VI,
            }

        fatigue_rounded = {
            mat: round(max(0.0, min(1.0, float(ctx.muscle_fatigue_map.get(mat, 0.0)))), 2)
            for mat in CANONICAL_MUSCLE_MATERIALS
        }
        score, model_ver = self.predict_score(ctx.features, fatigue_rounded)
        level = self.classify_readiness_level(score)
        insights = self.build_insights(ctx, score, level)
        recs = self.build_weight_recommendations(ctx, score)

        return {
            "target_date": ctx.target_date.isoformat(),
            "model_version": model_ver,
            "readiness_score": score,
            "readiness_level": level,
            "insights": insights,
            "muscle_fatigue_map": fatigue_rounded,
            "weight_recommendations": recs,
            "disclaimer": READINESS_DISCLAIMER_VI,
        }


_service_singleton: ReadinessMlService | None = None
_service_lock = threading.Lock()


def get_readiness_service() -> ReadinessMlService:
    global _service_singleton
    if _service_singleton is None:
        with _service_lock:
            if _service_singleton is None:
                _service_singleton = ReadinessMlService()
    return _service_singleton


def reset_readiness_service() -> None:
    global _service_singleton
    with _service_lock:
        _service_singleton = None
