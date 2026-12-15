# [OWNER: M3] Seed du lieu chuan VNFood/USDA (36 mon) + 100 Bai tap 3D + 4 Giao an mau (T-M3-02, T-M3-09)
import asyncio
import json
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.entities import (
    Exercise,
    FoodNutritionCatalog,
    RoutineExercise,
    WorkoutRoutine,
)

CANONICAL_MUSCLE_MATERIALS = {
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
}

# 3 bai tap 3D dong goi san trong APK/AAB (khop 100% assets_3d/exported_glb/assets_manifest.json cua M2)
BUNDLED_MVP_EXERCISES: dict[str, dict[str, str]] = {
    "BARBELL_SQUAT": {
        "model_3d_glb_url": "assets/3d_bundled/barbell_squat.glb",
        "asset_checksum": "6933137d1885fd8a36a31610f461cd05b5387c9b55c196bb99dcd2757abf017f",
    },
    "PUSH_UP": {
        "model_3d_glb_url": "assets/3d_bundled/push_up.glb",
        "asset_checksum": "966052fdbadcced4458068b603d2b3b43d6bf1f0bc4816b1d4d7b296274e9c49",
    },
    "BARBELL_BENCH_PRESS": {
        "model_3d_glb_url": "assets/3d_bundled/barbell_bench_press.glb",
        "asset_checksum": "5faa03e3a10459c6d702c56a0a3f0613bb5e59573730a7b7bd3a5aaf63b308bb",
    },
}

BASE_MANNEQUIN_FALLBACK: dict[str, str] = {
    "model_3d_glb_url": "assets/3d_bundled/base_mannequin.glb",
    "asset_checksum": "f8c76723747aba8167fa734434b9ad4870e3c42be220fa712edadb716480a9ae",
}


def resolve_local_glb_dir() -> Path | None:
    """Tim thu muc chua assets_manifest.json & file .glb o local monorepo hoac container Docker."""
    candidates: list[Path] = []
    if settings.LOCAL_GLB_ASSETS_DIR.strip():
        candidates.append(Path(settings.LOCAL_GLB_ASSETS_DIR.strip()))
    candidates.append(Path("/app/assets_3d_glb"))
    here = Path(__file__).resolve()
    for idx in (2, 3, 4):
        if len(here.parents) > idx:
            candidates.append(here.parents[idx] / "assets_3d" / "exported_glb")
    for candidate in candidates:
        if (candidate / "assets_manifest.json").is_file():
            return candidate
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


def load_manifest_assets() -> dict[str, dict]:
    """Nap metadata & SHA-256 that tu assets_manifest.json."""
    glb_dir = resolve_local_glb_dir()
    if glb_dir is None:
        return {}
    manifest_file = glb_dir / "assets_manifest.json"
    if not manifest_file.is_file():
        return {}
    try:
        payload = json.loads(manifest_file.read_text(encoding="utf-8"))
        return {
            str(item["code"]).upper(): item
            for item in payload.get("assets", [])
            if item.get("code")
        }
    except Exception:
        return {}


MANIFEST_ASSETS: dict[str, dict] = load_manifest_assets()

FOOD_CATALOG_SEED: list[dict] = [
    # Protein sources
    {"class_code": "GRILLED_CHICKEN_BREAST", "name_vi": "Ức gà áp chảo", "name_en": "Grilled Chicken Breast", "kcal_per_100g": 165.0, "protein_per_100g": 31.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.6, "default_serving_g": 180.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "BOILED_CHICKEN_BREAST", "name_vi": "Ức gà luộc", "name_en": "Boiled Chicken Breast", "kcal_per_100g": 151.0, "protein_per_100g": 30.5, "carbs_per_100g": 0.0, "fat_per_100g": 2.8, "default_serving_g": 180.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "BEEF_STEAK", "name_vi": "Thịt bò bít tết", "name_en": "Beef Steak", "kcal_per_100g": 217.0, "protein_per_100g": 26.1, "carbs_per_100g": 0.0, "fat_per_100g": 11.8, "default_serving_g": 180.0, "source_standard": "USDA"},
    {"class_code": "STIR_FRIED_BEEF", "name_vi": "Thịt bò xào", "name_en": "Stir-Fried Lean Beef", "kcal_per_100g": 195.0, "protein_per_100g": 24.5, "carbs_per_100g": 2.5, "fat_per_100g": 9.5, "default_serving_g": 150.0, "source_standard": "NIN_VN"},
    {"class_code": "SALMON_FILLET", "name_vi": "Cá hồi áp chảo", "name_en": "Pan-Seared Salmon", "kcal_per_100g": 208.0, "protein_per_100g": 20.4, "carbs_per_100g": 0.0, "fat_per_100g": 13.4, "default_serving_g": 150.0, "source_standard": "USDA"},
    {"class_code": "BOILED_EGG", "name_vi": "Trứng gà luộc", "name_en": "Boiled Egg", "kcal_per_100g": 155.0, "protein_per_100g": 12.6, "carbs_per_100g": 1.1, "fat_per_100g": 10.6, "default_serving_g": 100.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "FRIED_EGG", "name_vi": "Trứng ốp la", "name_en": "Fried Egg", "kcal_per_100g": 196.0, "protein_per_100g": 13.6, "carbs_per_100g": 0.8, "fat_per_100g": 15.0, "default_serving_g": 100.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "EGG_WHITE", "name_vi": "Lòng trắng trứng", "name_en": "Egg White", "kcal_per_100g": 52.0, "protein_per_100g": 10.9, "carbs_per_100g": 0.7, "fat_per_100g": 0.2, "default_serving_g": 120.0, "source_standard": "USDA"},
    {"class_code": "TOFU", "name_vi": "Đậu hũ trắng", "name_en": "Firm Tofu", "kcal_per_100g": 76.0, "protein_per_100g": 8.1, "carbs_per_100g": 1.9, "fat_per_100g": 4.8, "default_serving_g": 150.0, "source_standard": "NIN_VN"},
    {"class_code": "LEAN_PORK", "name_vi": "Thịt heo nạc luộc", "name_en": "Lean Pork Loin", "kcal_per_100g": 143.0, "protein_per_100g": 26.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.5, "default_serving_g": 150.0, "source_standard": "NIN_VN"},
    {"class_code": "STEAMED_SHRIMP", "name_vi": "Tôm hấp", "name_en": "Steamed Shrimp", "kcal_per_100g": 99.0, "protein_per_100g": 24.0, "carbs_per_100g": 0.2, "fat_per_100g": 0.3, "default_serving_g": 150.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "TUNA_CANNED", "name_vi": "Cá ngừ ngâm nước", "name_en": "Canned Tuna in Water", "kcal_per_100g": 116.0, "protein_per_100g": 25.5, "carbs_per_100g": 0.0, "fat_per_100g": 0.8, "default_serving_g": 120.0, "source_standard": "USDA"},
    {"class_code": "WHEY_SHAKE", "name_vi": "Whey Protein Isolate", "name_en": "Whey Protein Shake", "kcal_per_100g": 370.0, "protein_per_100g": 82.0, "carbs_per_100g": 4.0, "fat_per_100g": 2.0, "default_serving_g": 32.0, "source_standard": "USDA"},
    {"class_code": "GREEK_YOGURT", "name_vi": "Sữa chua Hy Lạp không đường", "name_en": "Plain Greek Yogurt", "kcal_per_100g": 59.0, "protein_per_100g": 10.2, "carbs_per_100g": 3.6, "fat_per_100g": 0.4, "default_serving_g": 150.0, "source_standard": "USDA"},
    # Carb & Vietnamese meals
    {"class_code": "WHITE_RICE", "name_vi": "Cơm trắng", "name_en": "Steamed White Rice", "kcal_per_100g": 130.0, "protein_per_100g": 2.7, "carbs_per_100g": 28.2, "fat_per_100g": 0.3, "default_serving_g": 150.0, "source_standard": "NIN_VN"},
    {"class_code": "BROWN_RICE", "name_vi": "Cơm gạo lứt", "name_en": "Steamed Brown Rice", "kcal_per_100g": 112.0, "protein_per_100g": 2.6, "carbs_per_100g": 23.5, "fat_per_100g": 0.9, "default_serving_g": 150.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "SWEET_POTATO", "name_vi": "Khoai lang luộc", "name_en": "Boiled Sweet Potato", "kcal_per_100g": 86.0, "protein_per_100g": 1.6, "carbs_per_100g": 20.1, "fat_per_100g": 0.1, "default_serving_g": 200.0, "source_standard": "NIN_VN"},
    {"class_code": "WHOLE_WHEAT_BREAD", "name_vi": "Bánh mì nguyên cám", "name_en": "Whole Wheat Bread", "kcal_per_100g": 247.0, "protein_per_100g": 13.0, "carbs_per_100g": 41.0, "fat_per_100g": 3.4, "default_serving_g": 80.0, "source_standard": "USDA"},
    {"class_code": "OATMEAL", "name_vi": "Yến mạch cán dẹt", "name_en": "Rolled Oats", "kcal_per_100g": 389.0, "protein_per_100g": 16.9, "carbs_per_100g": 66.3, "fat_per_100g": 6.9, "default_serving_g": 60.0, "source_standard": "USDA"},
    {"class_code": "BEEF_PHO", "name_vi": "Phở bò tái", "name_en": "Vietnamese Beef Pho", "kcal_per_100g": 95.0, "protein_per_100g": 6.2, "carbs_per_100g": 12.5, "fat_per_100g": 2.1, "default_serving_g": 450.0, "source_standard": "NIN_VN"},
    {"class_code": "CHICKEN_PHO", "name_vi": "Phở gà", "name_en": "Vietnamese Chicken Pho", "kcal_per_100g": 88.0, "protein_per_100g": 6.5, "carbs_per_100g": 12.0, "fat_per_100g": 1.5, "default_serving_g": 450.0, "source_standard": "NIN_VN"},
    {"class_code": "BUN_CHA", "name_vi": "Bún chả Hà Nội", "name_en": "Vietnamese Bun Cha", "kcal_per_100g": 142.0, "protein_per_100g": 7.8, "carbs_per_100g": 16.4, "fat_per_100g": 5.1, "default_serving_g": 380.0, "source_standard": "NIN_VN"},
    {"class_code": "COM_TAM_SUON", "name_vi": "Cơm tấm sườn nướng", "name_en": "Broken Rice with Grilled Pork", "kcal_per_100g": 168.0, "protein_per_100g": 8.4, "carbs_per_100g": 22.0, "fat_per_100g": 5.2, "default_serving_g": 350.0, "source_standard": "NIN_VN"},
    {"class_code": "BANH_MI_THIT", "name_vi": "Bánh mì thịt nguội", "name_en": "Vietnamese Pork Banh Mi", "kcal_per_100g": 235.0, "protein_per_100g": 10.2, "carbs_per_100g": 32.0, "fat_per_100g": 7.2, "default_serving_g": 180.0, "source_standard": "NIN_VN"},
    {"class_code": "MIEN_GA", "name_vi": "Miến gà", "name_en": "Chicken Glass Noodle Soup", "kcal_per_100g": 76.0, "protein_per_100g": 5.8, "carbs_per_100g": 11.2, "fat_per_100g": 0.9, "default_serving_g": 400.0, "source_standard": "NIN_VN"},
    # Vegetables, Fruits & Healthy Fats
    {"class_code": "BROCCOLI", "name_vi": "Bông cải xanh luộc", "name_en": "Steamed Broccoli", "kcal_per_100g": 35.0, "protein_per_100g": 2.4, "carbs_per_100g": 7.2, "fat_per_100g": 0.4, "default_serving_g": 120.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "GREEN_SALAD", "name_vi": "Xà lách trộn", "name_en": "Fresh Green Salad", "kcal_per_100g": 20.0, "protein_per_100g": 1.4, "carbs_per_100g": 3.5, "fat_per_100g": 0.2, "default_serving_g": 100.0, "source_standard": "USDA"},
    {"class_code": "CHERRY_TOMATO", "name_vi": "Cà chua bi", "name_en": "Cherry Tomatoes", "kcal_per_100g": 18.0, "protein_per_100g": 0.9, "carbs_per_100g": 3.9, "fat_per_100g": 0.2, "default_serving_g": 80.0, "source_standard": "USDA"},
    {"class_code": "CUCUMBER", "name_vi": "Dưa leo", "name_en": "Cucumber", "kcal_per_100g": 15.0, "protein_per_100g": 0.7, "carbs_per_100g": 3.6, "fat_per_100g": 0.1, "default_serving_g": 100.0, "source_standard": "NIN_VN"},
    {"class_code": "RAU_MUONG_XAO", "name_vi": "Rau muống xào tỏi", "name_en": "Stir-Fried Morning Glory", "kcal_per_100g": 68.0, "protein_per_100g": 2.5, "carbs_per_100g": 5.0, "fat_per_100g": 4.2, "default_serving_g": 150.0, "source_standard": "NIN_VN"},
    {"class_code": "CANH_CHUA_CA", "name_vi": "Canh chua cá lóc", "name_en": "Vietnamese Sour Fish Soup", "kcal_per_100g": 48.0, "protein_per_100g": 4.6, "carbs_per_100g": 4.2, "fat_per_100g": 1.4, "default_serving_g": 250.0, "source_standard": "NIN_VN"},
    {"class_code": "BANANA", "name_vi": "Chuối tiêu chín", "name_en": "Ripe Banana", "kcal_per_100g": 89.0, "protein_per_100g": 1.1, "carbs_per_100g": 22.8, "fat_per_100g": 0.3, "default_serving_g": 120.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "APPLE", "name_vi": "Táo tươi", "name_en": "Fresh Apple", "kcal_per_100g": 52.0, "protein_per_100g": 0.3, "carbs_per_100g": 13.8, "fat_per_100g": 0.2, "default_serving_g": 150.0, "source_standard": "USDA"},
    {"class_code": "AVOCADO", "name_vi": "Quả bơ", "name_en": "Avocado", "kcal_per_100g": 160.0, "protein_per_100g": 2.0, "carbs_per_100g": 8.5, "fat_per_100g": 14.7, "default_serving_g": 80.0, "source_standard": "USDA_NIN_VN"},
    {"class_code": "PEANUT_BUTTER", "name_vi": "Bơ đậu phộng", "name_en": "Peanut Butter", "kcal_per_100g": 588.0, "protein_per_100g": 25.1, "carbs_per_100g": 20.0, "fat_per_100g": 50.0, "default_serving_g": 20.0, "source_standard": "USDA"},
    {"class_code": "ALMONDS", "name_vi": "Hạnh nhân rang", "name_en": "Roasted Almonds", "kcal_per_100g": 579.0, "protein_per_100g": 21.2, "carbs_per_100g": 21.6, "fat_per_100g": 49.9, "default_serving_g": 28.0, "source_standard": "USDA"},
]


def _make_exercise(
    code: str,
    name_vi: str,
    name_en: str,
    equipment_type: str,
    primary: list[str],
    secondary: list[str],
    stabilizer: list[str],
    bad_form_warnings: list[str],
    setup_guide: dict,
) -> dict:
    for m in primary + secondary + stabilizer:
        if m not in CANONICAL_MUSCLE_MATERIALS:
            raise ValueError(f"Ten material co bap khong hop le: {m}")
    upper_code = code.upper()
    slug = upper_code.lower()
    if upper_code in BUNDLED_MVP_EXERCISES:
        glb_url = BUNDLED_MVP_EXERCISES[upper_code]["model_3d_glb_url"]
        checksum = BUNDLED_MVP_EXERCISES[upper_code]["asset_checksum"]
    elif upper_code in MANIFEST_ASSETS:
        checksum = MANIFEST_ASSETS[upper_code]["sha256"]
        api_base = settings.resolved_api_public_base_url
        glb_url = (
            f"{api_base}/api/v1/exercises/{upper_code}/glb"
            if api_base
            else f"{settings.S3_PUBLIC_BASE_URL}/exercises/{slug}.glb"
        )
    else:
        glb_url = BASE_MANNEQUIN_FALLBACK["model_3d_glb_url"]
        checksum = BASE_MANNEQUIN_FALLBACK["asset_checksum"]
    return {
        "code": upper_code,
        "name_vi": name_vi,
        "name_en": name_en,
        "equipment_type": equipment_type,
        "model_3d_glb_url": glb_url,
        "asset_checksum": checksum,
        "primary_muscles": primary,
        "secondary_muscles": secondary,
        "stabilizer_muscles": stabilizer,
        "phase_keyframes": {
            "eccentric": {"start": 0.0, "end": 0.45, "breath": "Hít vào"},
            "isometric": {"start": 0.45, "end": 0.55, "breath": "Giữ lõi"},
            "concentric": {"start": 0.55, "end": 1.0, "breath": "Thở ra"},
        },
        "bad_form_warnings": bad_form_warnings,
        "setup_guide": setup_guide,
    }


EXERCISES_SEED: list[dict] = [
    # Chest (5)
    _make_exercise("BARBELL_BENCH_PRESS", "Đẩy ngực ngang đòn tạ", "Barbell Bench Press", "BARBELL", ["Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Khuỷu tay xòe quá 75 độ gây áp lực khớp vai", "Nhấc mông khỏi ghế khi đẩy tạ nặng"], {"bench_angle_deg": 0, "grip_width": "1.5x vai"}),
    _make_exercise("INCLINE_DUMBBELL_PRESS", "Đẩy ngực trên tạ đơn", "Incline Dumbbell Press", "DUMBBELL", ["Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Góc ghế quá dốc (>45 độ) làm vai trước gánh thay ngực"], {"bench_angle_deg": 30, "grip": "Trung tính / xoay nhẹ"}),
    _make_exercise("PUSH_UP", "Hít đất chuẩn", "Push-Up", "BODYWEIGHT", ["Mat_Muscle_Chest"], ["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Võng lưng dưới do không gồng cơ bụng", "Ngẩng cổ nhìn lên làm căng đốt sống cổ"], {"hand_width": "Rộng hơn vai nhẹ"}),
    _make_exercise("CABLE_CHEST_FLY", "Ép ngực cáp đứng", "Cable Chest Fly", "CABLE", ["Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Biceps"], ["Gập khuỷu tay quá sâu biến thành động tác đẩy", "Dùng đà lưng kéo cáp"], {"pulley_height": "Ngang vai"}),
    _make_exercise("MACHINE_CHEST_PRESS", "Đẩy ngực máy ngồi", "Machine Chest Press", "MACHINE", ["Mat_Muscle_Chest"], ["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"], [], ["Nhô vai về trước mất khóa xương bả vai"], {"seat_height": "Tay cầm ngang giữa ngực"}),

    # Back (7)
    _make_exercise("BARBELL_DEADLIFT", "Deadlift đòn tạ", "Barbell Deadlift", "BARBELL", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Hamstrings", "Mat_Muscle_Glutes"], ["Mat_Muscle_Traps", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Quads"], ["Cong lưng dưới khi kéo thanh đòn rời sàn", "Thanh đòn trôi xa ống đồng"], {"bar_position": "Giữa bàn chân", "grip": "Double overhand / Mixed"}),
    _make_exercise("BARBELL_BENT_OVER_ROW", "Kéo lưng đòn tạ", "Barbell Bent-Over Row", "BARBELL", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"], ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Hamstrings"], ["Giật thân người quá mức để lấy đà", "Gù lưng trên"], {"torso_angle_deg": 45}),
    _make_exercise("WIDE_GRIP_PULLUP", "Hít xà đơn rộng tay", "Wide-Grip Pull-up", "BODYWEIGHT", ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Biceps", "Mat_Muscle_Traps"], ["Mat_Muscle_Abs_Core"], ["Đạp chân vung người lấy đà (Kipping) làm giảm lực vào cơ Xô"], {"grip_width": "Rộng hơn vai 1.5x"}),
    _make_exercise("LAT_PULLDOWN", "Kéo xô cáp rộng tay", "Lat Pulldown", "CABLE", ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Biceps", "Mat_Muscle_Traps"], ["Mat_Muscle_Abs_Core"], ["Ngả người ra sau quá sâu (>30 độ)", "Kéo thanh đòn ra sau gáy gây hại khớp vai"], {"thigh_pad": "Khóa chặt đùi"}),
    _make_exercise("STRAIGHT_ARM_CABLE_PULLDOWN", "Kéo xô tay thẳng với dây cáp", "Straight-Arm Cable Pulldown", "CABLE", ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Gập khuỷu tay biến thành đẩy tay sau thay vì cô lập cơ Xô"], {"pulley_height": "Cao nhất"}),
    _make_exercise("SEATED_CABLE_ROW", "Ngồi kéo cáp ngang", "Seated Cable Row", "CABLE", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"], ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Gập tròn lưng dưới khi duỗi tay về trước"], {"foot_plate": "Gối hơi chùng 10 độ"}),
    _make_exercise("ONE_ARM_DUMBBELL_ROW", "Kéo lưng một tay tạ đơn", "One-Arm Dumbbell Row", "DUMBBELL", ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Traps", "Mat_Muscle_Biceps"], ["Mat_Muscle_Abs_Core"], ["Xoay vặn cột sống quá mức ở đỉnh động tác"], {"bench_angle_deg": 0}),

    # Shoulders (4)
    _make_exercise("BARBELL_OVERHEAD_PRESS", "Đẩy vai đứng đòn tạ", "Barbell Overhead Press", "BARBELL", ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Triceps", "Mat_Muscle_Traps"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Glutes"], ["Ngả lưng dưới quá mức bù lực vai"], {"grip_width": "Rộng hơn vai một chút"}),
    _make_exercise("DUMBBELL_LATERAL_RAISE", "Dang vai ngang tạ đơn", "Dumbbell Lateral Raise", "DUMBBELL", ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Traps"], ["Mat_Muscle_Abs_Core"], ["Nhún cầu vai lên quá cao", "Vung người dùng đà hông"], {"arm_angle": "Hơi gập khuỷu 15 độ"}),
    _make_exercise("CABLE_FACE_PULL", "Kéo dây thừng về mặt", "Cable Face Pull", "CABLE", ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"], ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Abs_Core"], ["Kéo khuỷu tay thấp hơn cổ tay"], {"pulley_height": "Ngang trán"}),
    _make_exercise("DUMBBELL_SHOULDER_PRESS", "Ngồi đẩy vai tạ đơn", "Seated Dumbbell Shoulder Press", "DUMBBELL", ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Hạ tạ quá sâu làm đau khớp vai trước"], {"bench_angle_deg": 80}),

    # Biceps & Triceps (8)
    _make_exercise("BARBELL_BICEP_CURL", "Cuốn tay trước đòn tạ", "Barbell Bicep Curl", "BARBELL", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Shoulders"], ["Đưa khuỷu tay ra trước quá sớm hoặc lắc lưng"], {"grip_width": "Ngang vai"}),
    _make_exercise("DUMBBELL_HAMMER_CURL", "Cuốn búa tạ đơn", "Dumbbell Hammer Curl", "DUMBBELL", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Abs_Core"], ["Thả rơi tạ tự do ở pha hạ tạ"], {"grip": "Trung tính (lòng bàn tay hướng vào nhau)"}),
    _make_exercise("INCLINE_DUMBBELL_CURL", "Cuốn tạ đơn trên ghế nghiêng", "Incline Dumbbell Curl", "DUMBBELL", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Shoulders"], ["Đưa khuỷu tay lao về phía trước làm mất độ căng đầu dài tay trước"], {"bench_angle_deg": 45}),
    _make_exercise("CABLE_BICEP_CURL", "Cuốn tay trước dây cáp", "Cable Bicep Curl", "CABLE", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Abs_Core"], ["Nhấc vai theo nhịp kéo cáp"], {"pulley_height": "Thấp nhất"}),
    _make_exercise("CABLE_TRICEP_PUSHDOWN", "Đẩy tay sau cáp", "Cable Tricep Pushdown", "CABLE", ["Mat_Muscle_Triceps"], [], ["Mat_Muscle_Abs_Core"], ["Mở khuỷu tay rời khỏi sườn"], {"pulley_height": "Cao nhất"}),
    _make_exercise("SKULL_CRUSHER", "Nằm hạ tạ đòn qua trán", "Skull Crusher", "BARBELL", ["Mat_Muscle_Triceps"], [], ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"], ["Xòe hai khuỷu tay sang ngang quá rộng gây áp lực khớp khuỷu"], {"bench_angle_deg": 0}),
    _make_exercise("OVERHEAD_DUMBBELL_TRICEP_EXT", "Duỗi tay sau qua đầu tạ đơn", "Overhead Dumbbell Tricep Extension", "DUMBBELL", ["Mat_Muscle_Triceps"], [], ["Mat_Muscle_Abs_Core"], ["Xòe hai khuỷu tay sang ngang quá rộng"], {"elbow_position": "Khép sát đầu"}),
    _make_exercise("CLOSE_GRIP_BENCH_PRESS", "Đẩy tạ hẹp tay", "Close-Grip Bench Press", "BARBELL", ["Mat_Muscle_Triceps", "Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Nắm tay quá sát nhau gây xoắn cổ tay"], {"grip_width": "Ngang vai"}),

    # Legs & Glutes (11)
    _make_exercise("BARBELL_SQUAT", "Squat gánh đòn tạ", "Barbell Back Squat", "BARBELL", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Back_Lats"], ["Đầu gối chụm vào trong (Knee Valgus) khi đứng lên", "Nhấc gót chân khỏi sàn"], {"rack_height": "Ngang giữa ngực"}),
    _make_exercise("GOBLET_SQUAT", "Squat ôm tạ đơn", "Goblet Squat", "DUMBBELL", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Back_Lats"], ["Gù lưng trên khi giữ tạ trước ngực"], {"stance": "Rộng hơn vai nhẹ"}),
    _make_exercise("ROMANIAN_DEADLIFT", "Deadlift kiểu Romania (RDL)", "Romanian Deadlift", "BARBELL", ["Mat_Muscle_Hamstrings", "Mat_Muscle_Glutes"], ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Abs_Core"], ["Gập gối quá sâu biến thành Squat", "Cong lưng dưới khi hạ tạ"], {"knee_bend": "Chùng nhẹ 15 độ"}),
    _make_exercise("LEG_PRESS", "Đạp đùi máy", "Machine Leg Press", "MACHINE", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], [], ["Khóa cứng khớp gối ở đỉnh động tác", "Nhấc xương cụt khỏi đệm ghế khi hạ sâu"], {"foot_placement": "Giữa bàn đạp, rộng bằng vai"}),
    _make_exercise("LEG_EXTENSION", "Ngồi đá đùi trước với máy", "Leg Extension", "MACHINE", ["Mat_Muscle_Quads"], [], ["Mat_Muscle_Abs_Core"], ["Giật người nhấc mông khỏi ghế khi đá tạ nặng"], {"pad_position": "Ngay trên mu cổ chân"}),
    _make_exercise("WALKING_LUNGE", "Chùng chân bước tới tạ đơn", "Dumbbell Walking Lunge", "DUMBBELL", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"], ["Đầu gối trước lao quá mũi chân mất thăng bằng"], {"step_length": "Góc gối 90-90 độ"}),
    _make_exercise("LEG_CURL_MACHINE", "Cuốn đùi sau máy", "Seated/Lying Leg Curl", "MACHINE", ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Calves"], [], ["Nhấc hông khỏi đệm khi co đùi"], {"pad_position": "Ngay trên gót Achilles"}),
    _make_exercise("SEATED_LEG_CURL", "Ngồi móc đùi sau với máy", "Seated Leg Curl", "MACHINE", ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Calves"], [], ["Nhổm lưng khỏi đệm ghế dùng đà"], {"thigh_pad": "Khóa chặt trên đầu gối"}),
    _make_exercise("BARBELL_HIP_THRUST", "Đẩy hông với tạ đòn", "Barbell Hip Thrust", "BARBELL", ["Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings", "Mat_Muscle_Quads"], ["Mat_Muscle_Abs_Core"], ["Ưỡn quá mức thắt lưng khi đẩy đỉnh hông"], {"bench_position": "Ngay dưới xương bả vai"}),
    _make_exercise("CABLE_GLUTE_KICKBACK", "Đá chân ra sau với dây cáp", "Cable Glute Kickback", "CABLE", ["Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core"], ["Võng lưng dưới để vung chân cao quá mức"], {"pulley_height": "Thấp nhất"}),
    _make_exercise("STANDING_CALF_RAISE", "Nhón bắp chân đứng", "Standing Calf Raise", "MACHINE", ["Mat_Muscle_Calves"], [], ["Mat_Muscle_Abs_Core"], ["Nhún quá nhanh không giữ 1 giây ở điểm căng nhất"], {"range_of_motion": "Duỗi hết biên độ gót chân"}),

    # Core & Kettlebell (4)
    _make_exercise("PLANK", "Plank giữ lõi", "Forearm Plank", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Glutes"], [], ["Võng thắt lưng hoặc đẩy mông lên quá cao"], {"elbow_position": "Thẳng dưới vai"}),
    _make_exercise("CABLE_CRUNCH", "Quỳ gối gập bụng với dây cáp", "Cable Crunch", "CABLE", ["Mat_Muscle_Abs_Core"], [], ["Mat_Muscle_Shoulders"], ["Gập hông hạ mông thay vì cuộn đốt sống ngực bằng cơ bụng"], {"pulley_height": "Cao nhất (dây thừng)"}),
    _make_exercise("HANGING_LEG_RAISE", "Treo người nâng chân", "Hanging Leg Raise", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Quads"], ["Đung đưa thân người dùng đà thay vì cuộn xương chậu"], {"grip": "Nắm chắc xà ngang vai"}),
    _make_exercise("KETTLEBELL_SWING", "Vung tạ ấm Kettlebell", "Kettlebell Swing", "KETTLEBELL", ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Back_Lats"], ["Dùng tay nâng tạ thay vì phát lực từ khớp hông (Hip Hinge)"], {"stance": "Rộng hơn vai"}),

    # 61 Bai tap mo rong dong bo 1-1 voi Mobile (Gym, Calisthenics, Core, Band & Cardio)
    _make_exercise("INCLINE_BARBELL_BENCH_PRESS", "Đẩy ngực trên với tạ đòn", "Incline Barbell Bench Press", "BARBELL", ["Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Hạ thanh đòn trôi quá cao lên cổ/xương đòn thay vì ngực trên", "Xòe rộng khuỷu tay 90 độ ngang vai gây chèn ép khớp vai"], {"bench_angle_deg": "30–35°", "grip": "Rộng hơn vai 1.3–1.5x", "arm_angle": "Khuỷu khép 45–60°"}),
    _make_exercise("DECLINE_BARBELL_BENCH_PRESS", "Đẩy ngực dưới với tạ đòn", "Decline Barbell Bench Press", "BARBELL", ["Mat_Muscle_Chest"], ["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Xòe rộng khuỷu tay quá 75 độ khi hạ tạ", "Bật nảy thanh đòn khỏi lồng ngực dưới và nhổm mông khỏi ghế"], {"bench_angle_deg": "-15° đến -20°", "grip": "Rộng hơn vai 1.3x", "foot_placement": "Móc chặt đệm chân"}),
    _make_exercise("DUMBBELL_CHEST_FLY", "Ép ngực ngang với tạ đơn", "Dumbbell Chest Fly", "DUMBBELL", ["Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Biceps", "Mat_Muscle_Abs_Core"], ["Hạ hai cánh tay quá sâu ra sau mặt phẳng vai gây rách bao khớp vai trước", "Khóa thẳng cứng khuỷu tay tạo lực xoắn lớn lên khớp khuỷu"], {"bench_angle_deg": "0° (Ghế phẳng)", "elbow_position": "Hơi cong cố định 15–20°", "range_of_motion": "Ngừng ngang mặt phẳng vai"}),
    _make_exercise("PEC_DECK_FLY", "Ép ngực máy Pec Deck", "Pec Deck Machine Fly", "MACHINE", ["Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Đẩy nhô vai về phía trước mất khóa xương bả vai", "Để tay cầm giật kéo quá sâu ra sau lưng khi hết hiệp"], {"seat_height": "Tay cầm ngang giữa ngực", "bench_position": "Lưng dán sát đệm", "elbow_position": "Chùng nhẹ ~15–20°"}),
    _make_exercise("DUMBBELL_PULLOVER", "Kéo tạ đơn qua đầu trên ghế", "Dumbbell Pullover", "DUMBBELL", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Chest"], ["Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Ưỡn võng thắt lưng lên quá cao khỏi mặt ghế khi vươn tạ ra sau", "Gập sâu khớp khuỷu quá 90 độ biến động tác thành bài tay sau"], {"bench_angle_deg": "0° (Ghế phẳng)", "elbow_position": "Hơi cong cố định ~15°", "grip": "Đan hai tay đỡ mặt đĩa tạ trên"}),
    _make_exercise("T_BAR_ROW", "Kéo lưng chữ T trên máy", "T-Bar Row", "BARBELL", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"], ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Hamstrings"], ["Gù tròn lưng dưới khi nghiêng người kéo tạ nặng", "Giật đứng thẳng thân người lên quá cao để lấy đà"], {"torso_angle_deg": "Gập thân 35–45°", "stance": "Rộng bằng vai, gối hơi chùng", "grip": "Tay cầm V-grip dưới đòn"}),
    _make_exercise("CHEST_SUPPORTED_DUMBBELL_ROW", "Kéo lưng sấp trên ghế dốc tạ đơn", "Chest-Supported Dumbbell Row", "DUMBBELL", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"], ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Nhổm ngực rời khỏi mặt đệm ghế dốc để giật vai lấy đà", "Nhún vai lên cao sát tai thay vì kéo bả vai về sau"], {"bench_angle_deg": "30–40° dốc lên", "grip": "Lòng bàn tay hướng vào nhau", "range_of_motion": "Ép bả vai ở đỉnh"}),
    _make_exercise("BARBELL_SHRUG", "Nhún cầu vai với tạ đòn", "Barbell Shrug", "BARBELL", ["Mat_Muscle_Traps"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Xoay tròn khớp vai về trước rồi ra sau (Shoulder Rolling)", "Ngả lưng ra sau hoặc gập khuỷu tay kéo tạ bằng bắp tay trước"], {"grip_width": "Rộng bằng hoặc nhỉnh hơn vai", "torso_angle_deg": "Đứng thẳng tự nhiên", "range_of_motion": "Nhún thẳng lên hướng tai"}),
    _make_exercise("DUMBBELL_SHRUG", "Nhún cầu vai với tạ đơn", "Dumbbell Shrug", "DUMBBELL", ["Mat_Muscle_Traps"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Gập khuỷu tay dùng cơ tay trước kéo tạ lên", "Xoay tròn vai về phía trước làm gù lưng trên"], {"grip": "Giữ tạ ở hai bên hông", "elbow_position": "Thẳng tự nhiên", "torso_angle_deg": "Thẳng hoặc hơi chúi 5°"}),
    _make_exercise("ARNOLD_PRESS", "Đẩy vai xoay tay kiểu Arnold", "Arnold Dumbbell Press", "DUMBBELL", ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Triceps", "Mat_Muscle_Traps"], ["Mat_Muscle_Abs_Core"], ["Ngả võng thắt lưng quá mức về sau khi đẩy tạ qua đầu", "Xoay cổ tay qua nhanh hoặc không xoay đủ nửa vòng phía trước"], {"bench_angle_deg": "80–85° (Ngồi tựa thẳng)", "grip": "Lòng bàn tay hướng vào mặt ở đáy", "range_of_motion": "Xoay mở 180° khi đẩy lên"}),
    _make_exercise("DUMBBELL_REAR_DELT_FLY", "Dang tạ đơn gập người cho vai sau", "Dumbbell Rear Delt Fly", "DUMBBELL", ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"], ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Hamstrings"], ["Giật bật thân người đứng dậy lấy đà để vung tạ lên cao", "Kéo khép hai bả vai quá sớm làm cơ lưng giữa gánh thay vai sau"], {"torso_angle_deg": "Gập thân gần song song sàn (~70°)", "elbow_position": "Hơi cong 15–20°", "grip": "Lòng bàn tay hướng vào nhau"}),
    _make_exercise("DUMBBELL_FRONT_RAISE", "Nâng tạ đơn ra trước cho vai trước", "Dumbbell Front Raise", "DUMBBELL", ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Chest"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Traps"], ["Đung đưa hông ngả lưng ra sau vung tạ lên quá cao vượt tầm mắt", "Nhún cầu vai lên sát tai theo nhịp nâng"], {"stance": "Rộng bằng hông", "elbow_position": "Chùng nhẹ ~10–15°", "range_of_motion": "Nâng ngang tầm vai"}),
    _make_exercise("BARBELL_UPRIGHT_ROW", "Kéo thanh đòn thẳng đứng cho vai", "Barbell Upright Row", "BARBELL", ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"], ["Mat_Muscle_Biceps"], ["Mat_Muscle_Abs_Core"], ["Nắm hai tay quá hẹp sát nhau và kéo thanh đòn quá cao tới cằm gây kẹt gân vai", "Lắc hông ngả người ra sau giật thanh đòn"], {"grip_width": "Rộng bằng hoặc hơn vai (tránh nắm quá hẹp)", "range_of_motion": "Kéo tối đa ngang ngực trên", "torso_angle_deg": "Đứng thẳng vững"}),
    _make_exercise("PREACHER_CURL", "Cuốn tạ trên ghế Preacher", "Preacher Curl", "BARBELL", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Shoulders"], ["Nhổm mông/ngực rời khỏi mặt đệm dốc để giật tạ lên", "Duỗi khóa giật đột ngột khớp khuỷu tay ở điểm thấp nhất dưới đáy"], {"seat_height": "Nách tựa vừa đỉnh đệm dốc", "arm_angle": "Bắp tay ép sát đệm", "range_of_motion": "Không khóa giật khớp khuỷu ở đáy"}),
    _make_exercise("CONCENTRATION_CURL", "Ngồi cuốn tạ đơn cô lập một tay", "Dumbbell Concentration Curl", "DUMBBELL", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"], ["Giật ngả thân người ra sau để kéo tạ lên khi mỏi", "Để bắp tay sau trượt rời khỏi mặt trong đùi mất điểm tỳ"], {"seat_height": "Ngồi mép ghế, chân mở rộng", "elbow_position": "Tỳ mặt sau bắp tay vào mặt trong đùi", "torso_angle_deg": "Hơi nghiêng giữ cố định"}),
    _make_exercise("EZ_BAR_REVERSE_CURL", "Cuốn tạ ngược tay cho cẳng tay", "EZ-Bar Reverse Curl", "BARBELL", ["Mat_Muscle_Biceps"], [], ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"], ["Đưa khuỷu tay lao ra trước và vung thân người lấy đà", "Gập gãy cổ tay xuống dưới thay vì giữ thẳng cổ tay"], {"grip": "Nắm úp lòng bàn tay (Pronated Grip)", "elbow_position": "Khóa sát hai bên sườn", "stance": "Rộng bằng vai"}),
    _make_exercise("DUMBBELL_TRICEP_KICKBACK", "Đá tạ đơn ra sau cho tay sau", "Dumbbell Tricep Kickback", "DUMBBELL", ["Mat_Muscle_Triceps"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Back_Lats"], ["Hạ thấp khuỷu tay buông thõng xuống và vung cả cánh tay như con lắc", "Gù lưng trên hoặc nhấp nhô thân người lấy đà"], {"torso_angle_deg": "Gập thân ~60° lưng phẳng", "elbow_position": "Nâng cao ngang lưng cố định", "range_of_motion": "Duỗi thẳng cẳng tay ra sau"}),
    _make_exercise("CABLE_OVERHEAD_TRICEP_EXT", "Duỗi cáp qua đầu cho tay sau", "Cable Overhead Tricep Extension", "CABLE", ["Mat_Muscle_Triceps"], [], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Shoulders"], ["Xòe rộng hai khuỷu tay sang ngang làm mất căng đầu dài tay sau", "Ưỡn võng quá mức thắt lưng khi rướn tay đẩy dây cáp"], {"pulley_height": "Thấp dưới hông hoặc ngang hông", "stance": "Chân trước chân sau (Split Stance)", "elbow_position": "Khép hướng lên trước trán"}),
    _make_exercise("FRONT_SQUAT", "Gánh tạ đòn phía trước vai", "Barbell Front Squat", "BARBELL", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Traps"], ["Mat_Muscle_Hamstrings"], ["Sụp hạ hai khuỷu tay xuống thấp khiến lưng trên gù và thanh đòn lăn về trước", "Chụm hai đầu gối vào trong (Knee Valgus) khi đứng lên"], {"bar_position": "Kê trên rãnh vai trước (Front Rack)", "elbow_position": "Giơ cao song song mặt sàn", "stance": "Rộng bằng vai"}),
    _make_exercise("SUMO_DEADLIFT", "Kéo tạ đòn chân rộng kiểu Sumo", "Sumo Deadlift", "BARBELL", ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings", "Mat_Muscle_Quads"], ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"], ["Mat_Muscle_Abs_Core"], ["Để hai đầu gối đổ sụp vào trong thay vì mở theo hướng mũi chân", "Giật nâng hông lên cao sớm (Stripper Pull) khiến lưng dưới cong gù"], {"stance": "Mở rộng 1.5–1.8x vai, mũi chân chếch 35–45°", "grip": "Nắm đòn hẹp trong khoảng hai chân", "torso_angle_deg": "Ngực dựng thẳng hơn Conventional"}),
    _make_exercise("BULGARIAN_SPLIT_SQUAT", "Squat một chân với ghế sau", "Dumbbell Bulgarian Split Squat", "DUMBBELL", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"], ["Đầu gối chân trước đổ chụm vào trong (Knee Valgus) và nhón gót chân trước", "Đặt chân quá hẹp hoặc quá xa gây mất thăng bằng nghiêng hông"], {"foot_placement": "Mu bàn chân sau đặt nhẹ trên mặt ghế", "stance": "Bước chân trước cách ghế 2–2.5 bàn chân", "torso_angle_deg": "Thẳng (vào đùi) hoặc hơi chúi 15° (vào mông)"}),
    _make_exercise("HACK_SQUAT_MACHINE", "Đạp Squat trượt nghiêng trên máy", "Hack Squat Machine", "MACHINE", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Calves", "Mat_Muscle_Abs_Core"], ["Nhấc gót chân trượt khỏi bàn đạp khi hạ xuống điểm sâu", "Khóa cứng đầu gối đột ngột ở đỉnh động tác hoặc chụm gối vào trong"], {"foot_plate": "Đặt hai bàn chân ở phần giữa – thấp bàn đạp", "stance": "Rộng bằng vai, mũi chân mở nhẹ", "bench_position": "Lưng & mông dán sát đệm tựa"}),
    _make_exercise("DUMBBELL_STEP_UP", "Bước lên bục với tạ đơn", "Dumbbell Step-Up", "DUMBBELL", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"], ["Dùng chân dưới bật nhảy đẩy người lên thay vì kéo bằng chân trên bục", "Đầu gối chân trụ đổ chụm vào trong (Knee Valgus) khi lên bục"], {"foot_placement": "Đặt trọn cả bàn chân trụ lên mặt bục", "range_of_motion": "Chiều cao bục ngang hoặc dưới gối", "torso_angle_deg": "Hơi nghiêng ~10° về trước"}),
    _make_exercise("SEATED_CALF_RAISE", "Ngồi nhón bắp chân trên máy", "Seated Calf Raise", "MACHINE", ["Mat_Muscle_Calves"], [], [], ["Nhún bật nảy liên tục ở nửa biên độ trên mà không hạ hết gót chân", "Lắc thân người dùng đà nâng đệm gối"], {"pad_position": "Đệm tỳ đặt ngay trên đầu gối trước", "foot_placement": "Đặt ụ mũi chân trên thanh kê", "range_of_motion": "Hạ sâu gót chân & dừng 1s ở đáy"}),
    _make_exercise("FARMERS_WALK", "Xách tạ đi bộ bước nông dân", "Farmer's Walk", "DUMBBELL", ["Mat_Muscle_Traps", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Glutes", "Mat_Muscle_Quads", "Mat_Muscle_Calves"], ["Mat_Muscle_Shoulders"], ["Gù vai đổ thân người về phía trước khi tạ nặng", "Lắc hông sang hai bên mất ổn định mỗi bước chân (Trendelenburg gait)"], {"grip": "Nắm chặt giữa tay cầm tạ nặng", "torso_angle_deg": "Thẳng đứng tự nhiên, ngực mở", "stance": "Bước chân ngắn nhanh, đều nhịp"}),
    _make_exercise("CHEST_DIP", "Xà kép nghiêng người cho ngực – tay sau", "Chest Dip", "BODYWEIGHT", ["Mat_Muscle_Chest", "Mat_Muscle_Triceps"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Rụt vai sát mang tai và xòe rộng khuỷu tay sang ngang", "Hạ thân quá sâu vượt quá ngưỡng linh hoạt của khớp vai trước"], {"torso_angle_deg": "Nghiêng người về trước 20–30°", "arm_angle": "Khuỷu khép ~35–45°", "range_of_motion": "Hạ sâu tới khi vai ngang hoặc hơi thấp hơn khuỷu"}),
    _make_exercise("TRICEP_BENCH_DIP", "Chống đẩy ngược trên ghế cho tay sau", "Tricep Bench Dip", "BODYWEIGHT", ["Mat_Muscle_Triceps"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Chest"], ["Mat_Muscle_Abs_Core"], ["Đẩy hông trôi ra xa khỏi mép ghế khiến vai xoay trong cực độ", "Sụp vai lên cổ và xòe khuỷu sang hai bên"], {"hand_width": "Rộng bằng vai trên mép ghế", "torso_angle_deg": "Lưng lướt sát mép ghế thẳng đứng", "range_of_motion": "Gập khuỷu tối đa ~90°"}),
    _make_exercise("DIAMOND_PUSH_UP", "Hít đất hẹp tay hình kim cương", "Diamond Push-Up", "BODYWEIGHT", ["Mat_Muscle_Triceps", "Mat_Muscle_Chest"], ["Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Võng sụp thắt lưng xuống sàn do mất gồng cơ bụng", "Xòe hai khuỷu tay bè ngang 90 độ tạo áp lực lớn lên cổ tay"], {"hand_width": "Hai ngón trỏ & cái tạo hình kim cương hẹp", "arm_angle": "Khuỷu khép gần sườn (~30–45°)", "torso_angle_deg": "Thân thẳng như tấm ván"}),
    _make_exercise("DECLINE_PUSH_UP", "Hít đất kê chân trên cao cho ngực trên", "Decline Push-Up", "BODYWEIGHT", ["Mat_Muscle_Chest", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Triceps"], ["Mat_Muscle_Abs_Core"], ["Võng hông sụp thắt lưng khi chân đang kê trên bục cao", "Xòe rộng khuỷu tay 90 độ ngang vai và rụt vai"], {"foot_placement": "Mũi chân đặt vững trên bục cao ~40 cm", "hand_width": "Rộng hơn vai 1.3x", "arm_angle": "Khuỷu khép ~45°"}),
    _make_exercise("PIKE_PUSH_UP", "Hít đất chữ V ngược cho vai", "Pike Push-Up", "BODYWEIGHT", ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"], ["Mat_Muscle_Traps", "Mat_Muscle_Chest"], ["Mat_Muscle_Abs_Core"], ["Hạ đầu thẳng xuống giữa hai bàn tay thay vì chúi ra trước tạo đỉnh tam giác", "Xòe rộng khuỷu tay sang ngang biến thành động tác chống đẩy ngực"], {"torso_angle_deg": "Gập hông cao thành chữ V ngược (Pike)", "hand_width": "Rộng bằng vai", "range_of_motion": "Trán hướng về trước mũi tay 15–20 cm"}),
    _make_exercise("ARCHER_PUSH_UP", "Hít đất một bên tay kiểu cung thủ", "Archer Push-Up", "BODYWEIGHT", ["Mat_Muscle_Chest", "Mat_Muscle_Triceps"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Back_Lats"], ["Xoay vặn lệch hông sang bên khi dồn tải lên một tay", "Võng sụp thắt lưng hoặc chùng hẳn cánh tay duỗi trợ lực"], {"hand_width": "Rộng gấp 1.8–2x vai, mũi tay hơi xoay ngoài", "torso_angle_deg": "Thân thẳng song song sàn, không xoay hông", "range_of_motion": "Hạ ngực hướng sát tay trụ"}),
    _make_exercise("CHIN_UP", "Hít xà đơn nắm ngửa lòng bàn tay", "Chin-Up", "BODYWEIGHT", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Biceps"], ["Mat_Muscle_Traps", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Shoulders"], ["Đạp chân vung người lấy đà (Kipping) thay vì kéo bằng cơ lưng – tay", "Chỉ kéo nửa biên độ (chưa đưa cằm vượt qua thanh xà)"], {"grip": "Nắm ngửa lòng bàn tay hướng vào mặt (Supinated)", "hand_width": "Rộng bằng vai", "range_of_motion": "Kéo cằm vượt thanh xà, hạ duỗi thẳng tay"}),
    _make_exercise("INVERTED_ROW", "Kéo xà thấp nằm ngửa cho lưng giữa", "Inverted Row", "BODYWEIGHT", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Traps"], ["Mat_Muscle_Biceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core", "Mat_Muscle_Glutes"], ["Sụp võng hông xuống thấp khiến thân người gãy khúc khi kéo", "Không kéo hết biên độ tới gần chạm thanh xà mà gập cổ rướn cằm"], {"rack_height": "Thanh xà đặt ngang hông (~90 cm)", "grip": "Rộng hơn vai, lòng bàn tay úp", "torso_angle_deg": "Gót chân tỳ sàn, thân thẳng tắp"}),
    _make_exercise("MUSCLE_UP", "Vượt xà đơn toàn thân", "Bar Muscle-Up", "BODYWEIGHT", ["Mat_Muscle_Back_Lats", "Mat_Muscle_Chest", "Mat_Muscle_Triceps"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core", "Mat_Muscle_Biceps"], ["Mat_Muscle_Traps"], ["Kéo lệch từng tay lên trước ('Chicken Wing') tạo lực xoắn khớp vai cực lớn", "Vung đạp chân mất kiểm soát gây đập ngực vào xà"], {"grip": "Nắm ngón cái bọc kín (hoặc False Grip nhẹ)", "hand_width": "Rộng hơn vai chút", "range_of_motion": "Kéo ngực bùng nổ + chuyển cổ tay (Transition) + Dip"}),
    _make_exercise("BODYWEIGHT_SQUAT", "Squat không tạ đúng chuẩn", "Bodyweight Squat", "BODYWEIGHT", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core"], ["Chụm hai đầu gối vào trong (Knee Valgus) khi hạ hoặc đứng lên", "Nhón gót chân lên khỏi sàn và gù tròn lưng trên"], {"stance": "Rộng bằng vai, mũi chân mở 15–20°", "arm_angle": "Hai tay đưa thẳng trước ngực giữ thăng bằng", "range_of_motion": "Đùi song song hoặc sâu hơn sàn"}),
    _make_exercise("PISTOL_SQUAT", "Squat một chân thăng bằng", "Pistol Squat", "BODYWEIGHT", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Calves"], ["Nhón gót chân trụ lên khỏi sàn do cứng cổ chân", "Đầu gối chân trụ đổ sụp vào trong và thả rơi chân duỗi chạm sàn"], {"stance": "Một chân trụ phẳng sàn, chân kia duỗi thẳng ra trước", "arm_angle": "Hai tay duỗi thẳng về trước làm đối trọng", "range_of_motion": "Ngồi sâu hết tầm chạm bắp chân trụ"}),
    _make_exercise("GLUTE_BRIDGE", "Nằm ngửa nâng hông siết mông", "Glute Bridge", "BODYWEIGHT", ["Mat_Muscle_Glutes"], ["Mat_Muscle_Hamstrings", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Quads"], ["Ưỡn võng quá mức thắt lưng ở đỉnh cao nhất (Lumbar Hyperextension)", "Đặt bàn chân quá xa hoặc quá gần làm chuột rút đùi sau / gân gối"], {"foot_placement": "Đặt gót chân cách mông ~1 bàn chân, ống đồng thẳng đứng ở đỉnh", "stance": "Rộng bằng hông", "torso_angle_deg": "Vai và đầu dán chặt thảm"}),
    _make_exercise("NORDIC_HAMSTRING_CURL", "Gập người hạ chậm cho đùi sau kiểu Nordic", "Nordic Hamstring Curl", "BODYWEIGHT", ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Glutes", "Mat_Muscle_Calves"], ["Mat_Muscle_Abs_Core"], ["Gập gãy tại khớp hông (Hip Flexion Piking) đưa mông lùi ra sau", "Thả rơi tự do quá nhanh mất kiểm soát pha ly tâm"], {"foot_placement": "Cổ chân chèn cố định chắc sau đệm/thanh giữ", "knee_bend": "Quỳ trên đệm êm, gập gối 90° lúc đầu", "torso_angle_deg": "Giữ thẳng từ gối đến vai suốt đường hạ"}),
    _make_exercise("WALL_SIT", "Dựa tường giữ tấn vuông góc", "Wall Sit", "BODYWEIGHT", ["Mat_Muscle_Quads"], ["Mat_Muscle_Glutes", "Mat_Muscle_Calves"], ["Mat_Muscle_Abs_Core"], ["Ngồi trượt quá cao không đạt góc gối 90 độ làm mất tải", "Để đầu gối chụm vào trong và tỳ hai tay ấn mạnh lên đùi trợ lực"], {"torso_angle_deg": "Toàn bộ lưng & sau đầu dán sát tường", "knee_bend": "Góc gối 90° (đùi song song sàn)", "arm_angle": "Thả lỏng tay bên hông hoặc khoanh trước ngực"}),
    _make_exercise("SIDE_PLANK", "Chống khuỷu tay nghiêng một bên giữ thẳng người", "Forearm Side Plank", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Glutes"], ["Mat_Muscle_Back_Lats"], ["Sụp hông xệ thấp xuống gần sàn mất đường thẳng cột sống", "Xoay đổ vai trên sấp về phía trước mặt thảm"], {"elbow_position": "Khuỷu tay đặt thẳng ngay dưới khớp vai", "foot_placement": "Hai chân xếp chồng hoặc so le giữ thăng bằng", "torso_angle_deg": "Thân nằm trên một mặt phẳng nghiêng"}),
    _make_exercise("HOLLOW_BODY_HOLD", "Nằm ngửa giữ thân cong hình thuyền", "Hollow Body Hold", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Quads"], ["Mat_Muscle_Shoulders"], ["Võng hở vùng thắt lưng khỏi mặt thảm (Lumbar Hyperlordosis)", "Hạ vai rơi xuống thảm làm gãy độ căng của cơ bụng thẳng"], {"torso_angle_deg": "Thắt lưng dán chặt hoàn toàn xuống thảm", "arm_angle": "Hai tay vươn dài sát tai về sau", "range_of_motion": "Vai & chân nhấc nhẹ ~15–25 cm khỏi sàn"}),
    _make_exercise("L_SIT_HOLD", "Chống tay nâng chân vuông góc chữ L", "L-Sit Hold", "BODYWEIGHT", ["Mat_Muscle_Abs_Core", "Mat_Muscle_Quads"], ["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Back_Lats"], ["Rụt vai sát mang tai khi chống lực nâng toàn thân", "Chùng gập gối hoặc để gót chân rơi thõng xuống dưới phương ngang"], {"hand_width": "Chống hai tay trên xà mini (Parallettes) rộng bằng vai", "arm_angle": "Khóa thẳng khuỷu, nhấn vai hạ xuống", "range_of_motion": "Hai chân duỗi thẳng song song sàn 90°"}),
    _make_exercise("SUPERMAN_BACK_EXTENSION", "Nằm sấp nâng ngực và chân kiểu Siêu nhân", "Superman Back Extension", "BODYWEIGHT", ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings", "Mat_Muscle_Back_Lats"], ["Mat_Muscle_Traps", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Abs_Core"], ["Giật ngửa mạnh quá mức cột sống cổ và thắt lưng lên quá cao", "Ngẩng gập gáy nhìn lên trần gây chèn ép đốt sống cổ"], {"torso_angle_deg": "Nằm sấp, mắt nhìn thẳng xuống mặt thảm", "arm_angle": "Hai tay vươn thẳng về phía trước chữ Y", "range_of_motion": "Nâng nhẹ êm ~15–20° vừa tầm siết mông"}),
    _make_exercise("AB_WHEEL_ROLLOUT", "Lăn bánh xe cơ bụng", "Ab Wheel Rollout", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Back_Lats", "Mat_Muscle_Shoulders", "Mat_Muscle_Triceps"], ["Mat_Muscle_Glutes"], ["Sụp võng thắt lưng xuống sàn ở điểm lăn xa nhất", "Chổng mông lùi ra sau quá nhiều trước khi lăn khiến bụng mất căng"], {"knee_bend": "Quỳ trên đệm êm, giữ đùi hơi nghiêng tới", "arm_angle": "Cánh tay duỗi thẳng khóa nhẹ bả vai", "range_of_motion": "Chỉ lăn xa tới điểm lưng vẫn phẳng/cuộn nhẹ"}),
    _make_exercise("DEAD_BUG", "Nằm ngửa duỗi chéo tay chân kiểu Con Bọ", "Dead Bug", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], [], ["Mat_Muscle_Shoulders", "Mat_Muscle_Quads"], ["Để thắt lưng cong hở khỏi mặt thảm khi hạ tay và chân đối xứng", "Duỗi vội quá nhanh bỏ qua kiểm soát hít thở siết lõi"], {"torso_angle_deg": "Thắt lưng ép chặt dính xuống mặt thảm", "knee_bend": "Hông & gối gập 90° (Tabletop)", "arm_angle": "Hai tay giơ thẳng đứng hướng trần"}),
    _make_exercise("BIRD_DOG", "Quỳ chống tay duỗi chéo tay chân", "Bird Dog", "BODYWEIGHT", ["Mat_Muscle_Abs_Core", "Mat_Muscle_Glutes"], ["Mat_Muscle_Back_Lats", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Hamstrings"], ["Đá chân lên quá cao quá thân người làm võng sụp thắt lưng", "Xoay lệch mở hông sang một bên làm mất trục thăng bằng cột sống"], {"hand_width": "Tay đặt thẳng dưới vai, gối thẳng dưới hông", "torso_angle_deg": "Lưng phẳng tự nhiên song song mặt sàn", "range_of_motion": "Tay & chân duỗi ngang thân (không đá cao quá hông)"}),
    _make_exercise("RUSSIAN_TWIST", "Ngồi vặn mình chéo cơ liên sườn", "Russian Twist", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], [], ["Mat_Muscle_Quads", "Mat_Muscle_Shoulders"], ["Gù tròn cong hẳn thắt lưng thay vì giữ ngực mở thẳng nghiêng 45°", "Chỉ vung hai bàn tay qua lại nhanh mà không xoay phần lồng ngực – vai"], {"torso_angle_deg": "Ngả lưng thẳng ~45° khỏi sàn", "knee_bend": "Gập gối, gót đặt sàn hoặc nhấc nhẹ", "range_of_motion": "Xoay trọn hai vai & lồng ngực sang hai bên"}),
    _make_exercise("BICYCLE_CRUNCH", "Nằm gập bụng đạp xe xoay vai", "Bicycle Crunch", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], [], ["Mat_Muscle_Quads"], ["Dùng hai tay kéo gập giật mạnh cổ về trước gây đau đốt sống cổ", "Khép hai khuỷu tay sát mặt thay vì xoay trọn vai hướng về gối chéo"], {"torso_angle_deg": "Thắt lưng dán chặt xuống thảm", "arm_angle": "Ngón tay chạm hờ thái dương, khuỷu mở rộng", "range_of_motion": "Xoay vai hướng về phía gối đối diện"}),
    _make_exercise("DRAGON_FLAG", "Nâng toàn thân hạ chậm Dragon Flag", "Dragon Flag", "BODYWEIGHT", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Back_Lats", "Mat_Muscle_Glutes"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Quads"], ["Gập gãy thành hình chữ V ở khớp hông (Hip Flexion Piking)", "Võng sụp thắt lưng chạm đệm ghế khi hạ thân người xuống thấp"], {"bench_position": "Nằm ngửa phần vai trên trên ghế, tay bám mép ghế sau đầu", "torso_angle_deg": "Giữ thân thẳng tăm tắp từ vai xuống mũi chân", "range_of_motion": "Hạ thân thẳng tới sát mặt ghế mà không chạm mông"}),
    _make_exercise("BAND_PULL_APART", "Kéo giãn dây kháng lực ngang ngực", "Resistance Band Pull-Apart", "BAND", ["Mat_Muscle_Shoulders", "Mat_Muscle_Traps"], ["Mat_Muscle_Back_Lats"], ["Mat_Muscle_Abs_Core"], ["Nhún cầu vai lên sát tai khi kéo căng dây kháng lực", "Ưỡn võng thắt lưng ra sau để ép hai tay chạm ngực"], {"grip": "Nắm dây rộng bằng vai trước ngực (lòng bàn tay úp)", "arm_angle": "Cánh tay thẳng nhẹ ngang vai", "torso_angle_deg": "Đứng thẳng giữ bụng gồng"}),
    _make_exercise("BAND_PALLOF_PRESS", "Đẩy dây kháng lực chống xoay thân", "Band Pallof Press", "BAND", ["Mat_Muscle_Abs_Core"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Glutes"], ["Mat_Muscle_Back_Lats"], ["Để lực kéo của dây làm xoay vặn thân người hoặc hông về phía trụ neo", "Nhún cao vai lên tai khi duỗi tay ra trước"], {"pulley_height": "Buộc dây ngang độ cao xương ức", "stance": "Đứng ngang trụ neo, chùng nhẹ gối (Athletic Stance)", "range_of_motion": "Đẩy thẳng tay ra trước dọc trục giữa thân"}),
    _make_exercise("BURPEE", "Chống đẩy bật nhảy toàn thân", "Burpee", "CARDIO", ["Mat_Muscle_Quads", "Mat_Muscle_Chest", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Triceps", "Mat_Muscle_Glutes"], ["Mat_Muscle_Calves"], ["Sụp võng thắt lưng xuống sàn khi đá hai chân ra sau vào tư thế Plank", "Tiếp đất cứng khớp gối và chụm hai đầu gối vào trong khi nhảy bật"], {"stance": "Rộng bằng vai", "hand_width": "Chống chắc toàn bộ lòng bàn tay xuống sàn", "range_of_motion": "Plank chắc chắn -> thu chân -> bật nhảy mềm gối"}),
    _make_exercise("MOUNTAIN_CLIMBER", "Chống tay kéo gối leo núi tại chỗ", "Mountain Climber", "CARDIO", ["Mat_Muscle_Abs_Core", "Mat_Muscle_Quads"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Calves"], ["Mat_Muscle_Chest", "Mat_Muscle_Glutes"], ["Nhỏng cao mông lên trần hoặc sụp võng thắt lưng xuống thảm", "Trượt lùi vai ra sau đường cổ tay khiến hông nhảy tưng lên xuống"], {"hand_width": "Hai tay đặt thẳng dưới hai khớp vai", "torso_angle_deg": "Thân thẳng dốc như High Plank", "range_of_motion": "Kéo luân phiên gối hướng về ngực sát sàn"}),
    _make_exercise("JUMPING_JACK", "Bật nhảy dang tay chân", "Jumping Jack", "CARDIO", ["Mat_Muscle_Calves", "Mat_Muscle_Shoulders"], ["Mat_Muscle_Quads", "Mat_Muscle_Glutes"], ["Mat_Muscle_Abs_Core"], ["Tiếp đất bằng gót chân hoặc đầu gối khóa thẳng cứng gây sốc khớp", "Để hai đầu gối chụm vào trong (Knee Valgus) khi tiếp đất"], {"foot_placement": "Tiếp đất êm trên ụ mũi bàn chân", "knee_bend": "Luôn giữ đầu gối chùng mềm ~15°", "arm_angle": "Vung tròn tay nhẹ nhàng qua đầu"}),
    _make_exercise("HIGH_KNEES", "Chạy nâng cao đùi tại chỗ", "High Knees", "CARDIO", ["Mat_Muscle_Quads", "Mat_Muscle_Abs_Core", "Mat_Muscle_Calves"], ["Mat_Muscle_Glutes", "Mat_Muscle_Hamstrings"], ["Mat_Muscle_Shoulders"], ["Ngả lưng ra phía sau thay vì giữ thân thẳng hơi chúi nhẹ về trước", "Nâng gối thấp dưới hông và nện nặng cả gót chân xuống sàn"], {"torso_angle_deg": "Thân thẳng hơi ngả tới 5°, bụng gồng", "arm_angle": "Đánh tay chéo nhịp 90° như chạy nước rút", "range_of_motion": "Nâng gối chạm độ cao ngang hông"}),
    _make_exercise("JUMP_SQUAT", "Squat bật nhảy bùng nổ", "Jump Squat", "CARDIO", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes", "Mat_Muscle_Calves"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core"], ["Tiếp đất cứng khớp gối làm tiếng nện lớn (không hạ hông hấp thụ lực)", "Hai đầu gối chụm vào trong (Knee Valgus) khi chuẩn bị bật và lúc tiếp đất"], {"stance": "Rộng bằng vai, mũi chân mở nhẹ 15°", "range_of_motion": "Hạ Quarter/Half Squat -> Bật tối đa -> Tiếp đất mềm", "arm_angle": "Đánh tay ra sau lấy đà rồi vung lên khi bật"}),
    _make_exercise("BOX_JUMP", "Nhảy bục tập sức bật Plyometric", "Box Jump", "CARDIO", ["Mat_Muscle_Quads", "Mat_Muscle_Glutes", "Mat_Muscle_Calves"], ["Mat_Muscle_Hamstrings"], ["Mat_Muscle_Abs_Core"], ["Tiếp đất trên bục trong tư thế chụm gối (Knee Valgus) và gù lưng", "Nhảy bật ngược từ trên bục xuống thẳng mặt sàn gây quá tải gân gót"], {"stance": "Đứng cách bục ~1 bàn chân, rộng bằng vai", "range_of_motion": "Tiếp đất mềm bằng cả bàn chân trên mặt bục -> Đứng thẳng hông", "foot_placement": "Bước xuống từng chân (Step down) để bảo vệ khớp"}),
    _make_exercise("SKATER_JUMP", "Nhảy trượt băng ngang một chân", "Skater Jump", "CARDIO", ["Mat_Muscle_Glutes", "Mat_Muscle_Quads", "Mat_Muscle_Calves"], ["Mat_Muscle_Hamstrings", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Shoulders"], ["Đầu gối chân trụ đổ chụm vào trong (Knee Valgus) khi phanh dừng người", "Gù tròn gập sụp lưng khi với tay chéo xuống sàn"], {"stance": "Nhảy ngang luân phiên L/R trên một chân trụ", "knee_bend": "Chùng hông đẩy ra sau hấp thụ lực ngang", "arm_angle": "Đánh tay tự nhiên như vận động viên trượt băng"}),
    _make_exercise("JUMP_ROPE", "Nhảy dây nhịp điệu đốt mỡ", "Jump Rope", "CARDIO", ["Mat_Muscle_Calves"], ["Mat_Muscle_Shoulders", "Mat_Muscle_Quads"], ["Mat_Muscle_Abs_Core"], ["Bật nhảy quá cao trên không với đầu gối khóa cứng làm xóc khớp", "Quay cả cánh tay rộng ngang thân thay vì xoay gọn bằng cổ tay"], {"elbow_position": "Khép nhẹ hai khuỷu tay gần sườn, quay cổ tay", "foot_placement": "Bật thấp chỉ vừa đủ dây lọt qua (~2–3 cm)", "knee_bend": "Giữ gối đàn hồi rất nhẹ"}),
    _make_exercise("BATTLE_ROPE_WAVE", "Vung sóng dây thừng chiến đấu", "Battle Rope Alternating Wave", "CARDIO", ["Mat_Muscle_Shoulders", "Mat_Muscle_Abs_Core"], ["Mat_Muscle_Traps", "Mat_Muscle_Quads", "Mat_Muscle_Back_Lats"], ["Mat_Muscle_Glutes"], ["Đứng thẳng gù tròn lưng dưới thay vì giữ thế tấn Quarter Squat phẳng lưng", "Nhún hai cầu vai lên sát tai khi vung dây nhanh"], {"stance": "Rộng hơn vai, tấn Quarter Squat vững chắc", "torso_angle_deg": "Lưng phẳng nghiêng ~25–30°", "grip": "Cầm đầu dây bằng lòng bàn tay hướng vào nhau"}),
    _make_exercise("BEAR_CRAWL", "Bò thấp kiểu gấu ổn định lõi", "Bear Crawl", "CARDIO", ["Mat_Muscle_Abs_Core", "Mat_Muscle_Shoulders", "Mat_Muscle_Quads"], ["Mat_Muscle_Chest", "Mat_Muscle_Triceps", "Mat_Muscle_Glutes"], ["Mat_Muscle_Calves"], ["Nhỏng cao mông lên trời mất tư thế mặt bàn song song sàn", "Lắc hông nghiêng mạnh sang hai bên mỗi khi nhấc tay – chân bước đi"], {"hand_width": "Tay đặt dưới vai, gối gập 90° nhấc cách sàn 5 cm", "torso_angle_deg": "Lưng phẳng song song mặt sàn", "range_of_motion": "Bước chéo tay – chân đồng bộ (Tay P + Chân T)"}),
]


TEMPLATE_ROUTINES: list[dict] = [
    {
        "name": "PPL — Ngày Đẩy (Ngực, Vai, Tay sau)",
        "split_type": "PUSH_PULL_LEGS",
        "scheduled_weekdays": [1, 4],
        "exercises": [
            ("BARBELL_BENCH_PRESS", 4, 6, 8, 150),
            ("INCLINE_DUMBBELL_PRESS", 3, 8, 12, 120),
            ("DUMBBELL_SHOULDER_PRESS", 3, 8, 12, 120),
            ("DUMBBELL_LATERAL_RAISE", 3, 12, 15, 75),
            ("CABLE_TRICEP_PUSHDOWN", 3, 10, 14, 75),
        ],
    },
    {
        "name": "PPL — Ngày Kéo (Lưng, Cầu vai, Tay trước)",
        "split_type": "PUSH_PULL_LEGS",
        "scheduled_weekdays": [2, 5],
        "exercises": [
            ("BARBELL_BENT_OVER_ROW", 4, 6, 10, 150),
            ("LAT_PULLDOWN", 3, 8, 12, 120),
            ("SEATED_CABLE_ROW", 3, 10, 12, 90),
            ("CABLE_FACE_PULL", 3, 12, 15, 75),
            ("BARBELL_BICEP_CURL", 3, 10, 12, 75),
        ],
    },
    {
        "name": "PPL — Ngày Chân & Bụng (Đùi, Mông, Bắp chân)",
        "split_type": "PUSH_PULL_LEGS",
        "scheduled_weekdays": [3, 6],
        "exercises": [
            ("BARBELL_SQUAT", 4, 6, 8, 180),
            ("ROMANIAN_DEADLIFT", 3, 8, 10, 150),
            ("LEG_PRESS", 3, 10, 12, 120),
            ("LEG_CURL_MACHINE", 3, 10, 14, 90),
            ("STANDING_CALF_RAISE", 4, 12, 15, 60),
            ("PLANK", 3, 45, 60, 60),
        ],
    },
    {
        "name": "Full Body Nền tảng (3 Buổi/Tuần)",
        "split_type": "FULL_BODY",
        "scheduled_weekdays": [1, 3, 5],
        "exercises": [
            ("BARBELL_SQUAT", 3, 8, 10, 150),
            ("BARBELL_BENCH_PRESS", 3, 8, 10, 120),
            ("LAT_PULLDOWN", 3, 10, 12, 90),
            ("BARBELL_OVERHEAD_PRESS", 3, 8, 10, 120),
            ("PLANK", 3, 45, 60, 60),
        ],
    },
]


async def seed_catalog_and_exercises(db: AsyncSession) -> dict[str, int]:
    """Idempotent seed cho food_nutrition_catalog, exercises va 4 giao an mau."""
    foods_inserted = 0
    for item in FOOD_CATALOG_SEED:
        res = await db.execute(
            select(FoodNutritionCatalog).where(
                FoodNutritionCatalog.class_code == item["class_code"]
            )
        )
        if res.scalar_one_or_none() is None:
            db.add(FoodNutritionCatalog(id=uuid.uuid4(), **item))
            foods_inserted += 1

    exercises_inserted = 0
    exercise_id_by_code: dict[str, uuid.UUID] = {}
    for ex_data in EXERCISES_SEED:
        res = await db.execute(
            select(Exercise).where(Exercise.code == ex_data["code"])
        )
        existing_ex = res.scalar_one_or_none()
        if existing_ex is None:
            new_ex = Exercise(id=uuid.uuid4(), **ex_data)
            db.add(new_ex)
            exercise_id_by_code[ex_data["code"]] = new_ex.id
            exercises_inserted += 1
        else:
            for field in (
                "name_vi",
                "name_en",
                "equipment_type",
                "model_3d_glb_url",
                "asset_checksum",
                "primary_muscles",
                "secondary_muscles",
                "stabilizer_muscles",
                "bad_form_warnings",
                "setup_guide",
            ):
                if getattr(existing_ex, field) != ex_data[field]:
                    setattr(existing_ex, field, ex_data[field])
            exercise_id_by_code[ex_data["code"]] = existing_ex.id

    await db.flush()

    routines_inserted = 0
    for tpl in TEMPLATE_ROUTINES:
        res = await db.execute(
            select(WorkoutRoutine).where(
                WorkoutRoutine.user_id.is_(None),
                WorkoutRoutine.is_template.is_(True),
                WorkoutRoutine.name == tpl["name"],
            )
        )
        if res.scalar_one_or_none() is None:
            routine = WorkoutRoutine(
                id=uuid.uuid4(),
                user_id=None,
                name=tpl["name"],
                split_type=tpl["split_type"],
                scheduled_weekdays=tpl["scheduled_weekdays"],
                is_template=True,
            )
            db.add(routine)
            await db.flush()
            for idx, (ex_code, sets, r_min, r_max, rest_s) in enumerate(
                tpl["exercises"]
            ):
                db.add(
                    RoutineExercise(
                        id=uuid.uuid4(),
                        routine_id=routine.id,
                        exercise_id=exercise_id_by_code[ex_code],
                        order_index=idx,
                        target_sets=sets,
                        target_rep_min=r_min,
                        target_rep_max=r_max,
                        default_rest_seconds=rest_s,
                    )
                )
            routines_inserted += 1

    await db.commit()
    return {
        "foods_inserted": foods_inserted,
        "exercises_inserted": exercises_inserted,
        "template_routines_inserted": routines_inserted,
        "total_foods": len(FOOD_CATALOG_SEED),
        "total_exercises": len(EXERCISES_SEED),
    }


async def main() -> None:
    async with AsyncSessionLocal() as db:
        stats = await seed_catalog_and_exercises(db)
        print("Seed catalog & exercises hoan tat:", stats)


if __name__ == "__main__":
    asyncio.run(main())
