# [OWNER: M4] Pytest cho AI Model B (ONNX/Ultralytics, quy doi gram/dinh duong, API) & Model C stub (T-M4-03, T-M4-04, T-M4-06, T-M4-13)
import importlib.util
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pytest

from app.services import ai_food_yolo as food
from app.services.ai_food_yolo import (
    Detection,
    FoodModelUnavailable,
    FoodYoloService,
    InvalidImageError,
    bbox_iou,
    build_items,
    build_response_payload,
    clamp_bbox,
    compute_file_sha256,
    compute_item_nutrition,
    decode_image,
    decode_yolov8_output,
    estimate_portion_grams,
    letterbox_image,
    normalize_class_code,
    parse_onnx_names,
    summarize,
    suppress_cross_class_duplicates,
)

# Gia tri lay dung tu FOOD_CATALOG_SEED (M3), de test khong can DB
CATALOG = {
    "WHITE_RICE": {
        "class_code": "WHITE_RICE", "name_vi": "Cơm trắng", "kcal_per_100g": 130.0,
        "protein_per_100g": 2.7, "carbs_per_100g": 28.2, "fat_per_100g": 0.3, "default_serving_g": 150.0,
    },
    "GRILLED_CHICKEN_BREAST": {
        "class_code": "GRILLED_CHICKEN_BREAST", "name_vi": "Ức gà áp chảo", "kcal_per_100g": 165.0,
        "protein_per_100g": 31.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.6, "default_serving_g": 180.0,
    },
    "BOILED_EGG": {
        "class_code": "BOILED_EGG", "name_vi": "Trứng gà luộc", "kcal_per_100g": 155.0,
        "protein_per_100g": 12.6, "carbs_per_100g": 1.1, "fat_per_100g": 10.6, "default_serving_g": 100.0,
    },
    "FRIED_EGG": {
        "class_code": "FRIED_EGG", "name_vi": "Trứng ốp la", "kcal_per_100g": 196.0,
        "protein_per_100g": 13.6, "carbs_per_100g": 0.8, "fat_per_100g": 15.0, "default_serving_g": 100.0,
    },
}
TOL = 0.06  # sai so lam tron 1 chu so thap phan


def _load_by_path(name: str, path: Path):
    if not path.is_file():
        pytest.skip(f"khong co {path} (vi du khi chay trong Docker)")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------- #
# Quy doi gram (clamp 0.4 - 2.5)
# --------------------------------------------------------------------------- #
def test_portion_at_reference_area_returns_default_serving():
    assert estimate_portion_grams(150.0, 0.25) == 150.0


def test_portion_is_clamped_to_min_and_max_scale():
    assert estimate_portion_grams(150.0, 0.0) == 60.0  # 0.4x
    assert estimate_portion_grams(150.0, 0.01) == 60.0
    assert estimate_portion_grams(150.0, 1.0) == 375.0  # 2.5x
    assert estimate_portion_grams(150.0, 5.0) == 375.0


def test_portion_scales_linearly_between_clamps():
    assert estimate_portion_grams(100.0, 0.125) == 50.0
    assert estimate_portion_grams(100.0, 0.5) == 200.0


def test_clamp_bbox_clips_swaps_and_rejects_tiny():
    assert clamp_bbox([-0.2, 0.1, 1.4, 0.9]) == (0.0, 0.1, 1.0, 0.9)
    assert clamp_bbox([0.6, 0.7, 0.2, 0.3]) == (0.2, 0.3, 0.6, 0.7)
    assert clamp_bbox([0.5, 0.5, 0.505, 0.9]) is None  # canh < 1% anh
    assert clamp_bbox([0.3, 0.3, 0.3, 0.3]) is None


# --------------------------------------------------------------------------- #
# Dinh duong theo bbox mau & khu trung cheo lop
# --------------------------------------------------------------------------- #
def test_item_nutrition_from_catalog_per_100g():
    out = compute_item_nutrition(CATALOG["WHITE_RICE"], 150.0)
    assert out["calories"] == pytest.approx(195.0, abs=TOL)
    assert out["protein_g"] == pytest.approx(4.05, abs=TOL)
    assert out["carbs_g"] == pytest.approx(42.3, abs=TOL)
    assert out["fat_g"] == pytest.approx(0.45, abs=TOL)


def test_sample_bboxes_give_expected_grams_and_macros():
    detections = [
        Detection("GRILLED_CHICKEN_BREAST", 0.93, (0.18, 0.25, 0.52, 0.61)),  # dien tich 0.1224
        Detection("WHITE_RICE", 0.91, (0.54, 0.30, 0.88, 0.72)),  # dien tich 0.1428
    ]
    items = build_items(detections, CATALOG)
    chicken, rice = items  # da sap xep theo do tin cay giam dan

    assert chicken["class_code"] == "GRILLED_CHICKEN_BREAST"
    assert chicken["estimated_grams"] == pytest.approx(88.1, abs=TOL)  # 180 * 0.1224/0.25
    assert chicken["calories"] == pytest.approx(145.4, abs=0.1)
    assert chicken["protein_g"] == pytest.approx(27.3, abs=0.1)
    assert chicken["carbs_g"] == 0.0
    assert chicken["fat_g"] == pytest.approx(3.2, abs=0.1)

    assert rice["estimated_grams"] == pytest.approx(85.7, abs=TOL)  # 150 * 0.1428/0.25
    assert rice["calories"] == pytest.approx(111.4, abs=0.1)
    assert rice["carbs_g"] == pytest.approx(24.2, abs=0.1)
    assert rice["name_vi"] == "Cơm trắng"


def test_totals_equal_sum_of_rounded_items():
    detections = [
        Detection("WHITE_RICE", 0.9, (0.1, 0.1, 0.6, 0.6)),
        Detection("BOILED_EGG", 0.8, (0.6, 0.6, 0.8, 0.8)),
        Detection("BOILED_EGG", 0.7, (0.0, 0.7, 0.2, 0.9)),
    ]
    items = build_items(detections, CATALOG)
    total = summarize(items)
    for key in ("calories", "protein_g", "carbs_g", "fat_g"):
        assert total[key] == pytest.approx(sum(i[key] for i in items), abs=1e-6)
    assert len(items) == 3  # hai qua trung la hai muc rieng


def test_cross_class_suppression_prevents_double_counting_same_food():
    detections = [
        Detection("FRIED_EGG", 0.88, (0.20, 0.20, 0.50, 0.50)),
        Detection("BOILED_EGG", 0.62, (0.21, 0.21, 0.49, 0.49)),  # chong lap > 85%
        Detection("WHITE_RICE", 0.91, (0.55, 0.20, 0.90, 0.60)),  # tach biet
    ]
    kept = suppress_cross_class_duplicates(detections, cross_iou_threshold=0.75)
    assert [d.class_code for d in kept] == ["WHITE_RICE", "FRIED_EGG"]
    items = build_items(detections, CATALOG)
    assert [i["class_code"] for i in items] == ["WHITE_RICE", "FRIED_EGG"]


def test_unknown_class_and_degenerate_box_are_skipped():
    detections = [
        Detection("PIZZA", 0.99, (0.1, 0.1, 0.9, 0.9)),  # khong co trong catalog
        Detection("WHITE_RICE", 0.9, (0.5, 0.5, 0.5, 0.9)),  # bbox suy bien
        Detection("white-rice", 0.8, (0.1, 0.1, 0.6, 0.6)),  # tu chuan hoa class_code
    ]
    items = build_items(detections, CATALOG)
    assert [i["class_code"] for i in items] == ["WHITE_RICE"]
    assert items[0]["confidence"] == 0.8


def test_no_detections_returns_zero_totals_and_notice():
    payload = build_response_payload([], CATALOG, 15, "v-test")
    assert payload["detected_items"] == []
    assert payload["total_nutrition"] == {
        "calories": 0.0,
        "calories_min": 0,
        "calories_max": 0,
        "calories_range_label": "0 kcal",
        "protein_g": 0.0,
        "carbs_g": 0.0,
        "fat_g": 0.0,
    }
    assert payload["disclaimer"] == food.EMPTY_DISCLAIMER
    assert payload["inference_time_ms"] == 15 and payload["model_version"] == "v-test"


def test_items_are_capped():
    detections = [Detection("WHITE_RICE", 0.9 - i * 0.001, (0.1, 0.1, 0.5, 0.5)) for i in range(40)]
    assert len(build_items(detections, CATALOG)) == food.MAX_ITEMS


def test_payload_matches_response_schema_fields():
    payload = build_response_payload(
        [Detection("WHITE_RICE", 0.9, (0.1, 0.1, 0.6, 0.6))], CATALOG, 20, "v1"
    )
    assert set(payload) == {"inference_time_ms", "model_version", "detected_items", "total_nutrition", "disclaimer"}
    assert set(payload["detected_items"][0]) == {
        "class_code", "name_vi", "confidence", "bbox_norm", "estimated_grams",
        "calories", "calories_min", "calories_max", "calories_range_label",
        "protein_g", "carbs_g", "fat_g",
    }
    assert set(payload["total_nutrition"]) == {
        "calories", "calories_min", "calories_max", "calories_range_label",
        "protein_g", "carbs_g", "fat_g",
    }
    item = payload["detected_items"][0]
    assert 0 < item["calories_min"] <= item["calories"] <= item["calories_max"]
    assert item["calories_range_label"].startswith("~") and item["calories_range_label"].endswith("kcal")


def test_calorie_range_is_tight_50_to_100_kcal_single_and_multi_item():
    try:
        from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED

        seeded = {e["class_code"]: e for e in FOOD_CATALOG_SEED}
    except ImportError:
        seeded = dict(CATALOG)
        seeded["GREEN_SALAD"] = {
            "class_code": "GREEN_SALAD",
            "name_vi": "Xà lách trộn",
            "kcal_per_100g": 20.0,
            "protein_per_100g": 1.4,
            "carbs_per_100g": 3.5,
            "fat_per_100g": 0.2,
            "default_serving_g": 100.0,
        }
    for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG:
        seeded.setdefault(e["class_code"], e)

    for kcal in (120.0, 250.0, 500.0, 750.0):
        c_min, c_max, _ = food.compute_calorie_range(kcal)
        assert 0 < c_min <= kcal <= c_max
        assert 50 <= (c_max - c_min) <= 100, f"Unexpected single spread for {kcal}: {c_min}..{c_max}"

    # Hai mon/chai dung canh nhau khong bi gop khung va tong khoang calo van trong [50, 100]
    p2 = build_response_payload(
        [
            Detection("DRINK_ENERGY", 0.91, (0.12, 0.25, 0.36, 0.78)),
            Detection("DRINK_BOTTLED_COFFEE", 0.87, (0.58, 0.35, 0.82, 0.78)),
        ],
        seeded,
        18,
        "v1.8",
    )
    assert [i["class_code"] for i in p2["detected_items"]] == ["DRINK_ENERGY", "DRINK_BOTTLED_COFFEE"]
    assert 50 <= (p2["total_nutrition"]["calories_max"] - p2["total_nutrition"]["calories_min"]) <= 100
    assert 50 <= sum(i["calories_max"] - i["calories_min"] for i in p2["detected_items"]) <= 100

    # Ba mon (com + ga + cola) van giu tong khoang <= 100 kcal
    p3 = build_response_payload(
        [
            Detection("WHITE_RICE", 0.92, (0.05, 0.35, 0.45, 0.85)),
            Detection("GRILLED_CHICKEN_BREAST", 0.89, (0.48, 0.35, 0.82, 0.80)),
            Detection("DRINK_COLA", 0.85, (0.76, 0.15, 0.94, 0.75)),
        ],
        seeded,
        22,
        "v1.8",
    )
    assert len(p3["detected_items"]) == 3
    assert 50 <= (p3["total_nutrition"]["calories_max"] - p3["total_nutrition"]["calories_min"]) <= 100
    assert 50 <= sum(i["calories_max"] - i["calories_min"] for i in p3["detected_items"]) <= 100

    # Mon phu it calo (<60 kcal) + nuoc ngot van giu tong khoang APK trong [50, 100]
    p_low = build_response_payload(
        [
            Detection("DRINK_COLA", 0.93, (0.10, 0.20, 0.42, 0.85)),
            Detection("GREEN_SALAD", 0.89, (0.55, 0.40, 0.85, 0.78)),
        ],
        seeded,
        15,
        "v1.8",
    )
    assert len(p_low["detected_items"]) == 2
    assert 50 <= sum(i["calories_max"] - i["calories_min"] for i in p_low["detected_items"]) <= 100

    # Cung lop: box lon trum toan khung (>0.70) bao boc box chat hon (<0.60) bi loai de giu box chat
    kept_nested = food.suppress_cross_class_duplicates(
        [
            Detection("DRINK_BOTTLED_COFFEE", 0.82, (0.02, 0.01, 0.98, 0.99)),
            Detection("DRINK_BOTTLED_COFFEE", 0.65, (0.25, 0.12, 0.66, 0.84)),
        ]
    )
    assert len(kept_nested) == 1
    assert kept_nested[0].bbox_norm == pytest.approx((0.25, 0.12, 0.66, 0.84))


# --------------------------------------------------------------------------- #
# ONNX letterbox & decode YOLOv8 output
# --------------------------------------------------------------------------- #
def test_letterbox_preserves_aspect_ratio_and_pads_114():
    Image = pytest.importorskip("PIL.Image")
    img = Image.new("RGB", (800, 400), (255, 0, 0))  # ty le 2:1 -> resize thanh 640x320, pad top/bot 160px
    blob, scale, left, top, orig_w, orig_h = letterbox_image(img, target_size=640)
    assert blob.shape == (1, 3, 640, 640)
    assert blob.dtype == np.float32
    assert scale == pytest.approx(0.8)
    assert left == 0 and top == 160
    assert (orig_w, orig_h) == (800, 400)
    # Vung dem tren/duoi = 114/255, vung giua = do (1.0, 0.0, 0.0)
    assert blob[0, 0, 10, 10] == pytest.approx(114 / 255.0, abs=1e-3)
    assert blob[0, 0, 320, 320] == pytest.approx(1.0, abs=1e-3)
    assert blob[0, 1, 320, 320] == pytest.approx(0.0, abs=1e-3)


def test_decode_yolov8_output_unletterboxes_and_runs_nms():
    # Gia lap anh 800x400 letterbox ve 640x640 (scale=0.8, left=0, top=160)
    # Box 1 & 2 trung nhau cung lop WHITE_RICE (cls=0): NMS giu box tin cay hon (0.92)
    # Box 3 lop BOILED_EGG (cls=1) tach biet, conf=0.80
    # Box 4 duoi nguong conf=0.15 -> bi loai
    raw = np.zeros((1, 4 + 2, 4), dtype=np.float32)
    raw[0, :, 0] = [320.0, 320.0, 320.0, 160.0, 0.92, 0.02]  # -> x=[0.25, 0.75], y=[0.25, 0.75]
    raw[0, :, 1] = [324.0, 322.0, 318.0, 158.0, 0.71, 0.05]  # trung box 0 -> NMS loai
    raw[0, :, 2] = [80.0, 240.0, 160.0, 160.0, 0.01, 0.80]   # -> x=[0.0, 0.25], y=[0.0, 0.5]
    raw[0, :, 3] = [500.0, 320.0, 80.0, 80.0, 0.15, 0.10]    # < conf 0.30 -> loai

    dets = decode_yolov8_output(
        raw_output=raw,
        names={0: "WHITE_RICE", 1: "BOILED_EGG"},
        scale=0.8,
        pad_left=0,
        pad_top=160,
        orig_w=800,
        orig_h=400,
        conf_threshold=0.30,
        iou_threshold=0.45,
    )
    assert len(dets) == 2
    by_cls = {d.class_code: d for d in dets}
    assert by_cls["WHITE_RICE"].confidence == pytest.approx(0.92, abs=1e-4)
    assert by_cls["WHITE_RICE"].bbox_norm == pytest.approx((0.25, 0.25, 0.75, 0.75), abs=1e-3)
    assert by_cls["BOILED_EGG"].bbox_norm == pytest.approx((0.0, 0.0, 0.25, 0.5), abs=1e-3)


def test_parse_onnx_names_supports_python_dict_json_and_fallback():
    assert parse_onnx_names("{0: 'WHITE_RICE', 1: 'BEEF_PHO'}", []) == {0: "WHITE_RICE", 1: "BEEF_PHO"}
    assert parse_onnx_names('{"0": "TOFU"}', []) == {0: "TOFU"}
    assert parse_onnx_names(None, ["APPLE", "BANANA"]) == {0: "APPLE", 1: "BANANA"}
    assert normalize_class_code("grilled-chicken breast") == "GRILLED_CHICKEN_BREAST"
    assert bbox_iou((0.0, 0.0, 0.5, 0.5), (0.0, 0.0, 0.5, 0.5)) == pytest.approx(1.0)


# --------------------------------------------------------------------------- #
# Doi chieu voi ban nghien cuu & catalog
# --------------------------------------------------------------------------- #
def test_matches_research_portion_estimator():
    research = _load_by_path(
        "portion_estimator", REPO_ROOT / "ai_research" / "model_b_food_yolo" / "portion_estimator.py"
    )
    for bbox in ([0, 0, 1, 1], [0.1, 0.1, 0.5, 0.5], [0.2, 0.2, 0.25, 0.25], [0.0, 0.0, 0.5, 0.5]):
        for serving in (60.0, 150.0, 350.0):
            area = research.bbox_area_ratio(bbox)
            assert research.estimate_grams_from_bbox(bbox, serving) == estimate_portion_grams(serving, area)
    assert research.macros_for_grams(150.0, 130.0, 2.7, 28.2, 0.3) == compute_item_nutrition(
        CATALOG["WHITE_RICE"], 150.0
    )


def test_seed_catalog_covers_all_core_classes():
    try:
        from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED
    except ImportError:
        pytest.skip("khong nap duoc seed (thieu thu vien backend)")
    classes = _load_by_path(
        "food_classes", REPO_ROOT / "ai_research" / "model_b_food_yolo" / "food_classes.py"
    )
    seeded = {e["class_code"]: e for e in FOOD_CATALOG_SEED}
    for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG:
        seeded.setdefault(e["class_code"], e)
    assert len(classes.CLASS_CODES) == 136
    for code in classes.CLASS_CODES:
        assert code in seeded, f"{code} thieu trong catalog"
        for key in ("name_vi", "kcal_per_100g", "protein_per_100g", "carbs_per_100g", "fat_per_100g", "default_serving_g"):
            assert key in seeded[code]


def test_branded_beverages_and_zero_calorie_mineral_water():
    seeded = {e["class_code"]: e for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}
    water_items = build_items([Detection("DRINK_MINERAL_WATER", 0.92, (0.3, 0.1, 0.7, 0.9))], seeded)
    assert len(water_items) == 1
    assert water_items[0]["calories"] == 0.0
    assert water_items[0]["calories_min"] == 0
    assert water_items[0]["calories_max"] == 0
    assert water_items[0]["calories_range_label"] == "0 kcal"

    for code in ("DRINK_COLA", "DRINK_CITRUS_SODA", "DRINK_ENERGY", "DRINK_SPORTS_ISOTONIC", "DRINK_BOTTLED_TEA", "DRINK_BOTTLED_COFFEE", "DRINK_MILK_CARTON", "DRINK_COCONUT_WATER", "DRINK_YOGURT_PROBIOTIC", "DRINK_BEER", "DRINK_SOY_NUT_MILK", "DRINK_KOMBUCHA_HERBAL", "DRINK_WINE_CIDER"):
        items = build_items([Detection(code, 0.9, (0.3, 0.1, 0.7, 0.9))], seeded)
        assert len(items) == 1
        item = items[0]
        assert 0 < item["calories_min"] <= item["calories"] <= item["calories_max"]
        assert item["calories_range_label"].startswith("~")
    coffee_items = build_items([Detection("DRINK_BOTTLED_COFFEE", 0.9, (0.25, 0.1, 0.75, 0.9))], seeded)
    assert coffee_items[0]["protein_g"] > 0 and coffee_items[0]["fat_g"] > 0
    milk_items = build_items([Detection("DRINK_MILK_CARTON", 0.9, (0.25, 0.1, 0.75, 0.9))], seeded)
    assert milk_items[0]["protein_g"] > 0 and milk_items[0]["carbs_g"] > 0


def test_packaged_drinks_use_fixed_packaging_ml_and_label_calibrated_kcal():
    seeded = {e["class_code"]: e for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}

    # Sting / Warrior (330 ml) khong bi phong thanh ~402 ml du chup xa hay chup can canh
    for box in ((0.10, 0.35, 0.32, 0.80), (0.15, 0.05, 0.85, 0.95)):
        energy = build_items([Detection("DRINK_ENERGY", 0.91, box)], seeded)[0]
        assert energy["estimated_grams"] == 330.0
        assert 210 <= energy["calories_min"] <= 258 <= energy["calories_max"] <= 275
        assert 50 <= (energy["calories_max"] - energy["calories_min"]) <= 60

    # Tea+ 450 ml (90 kcal, 22.5g C)
    tea = build_items([Detection("DRINK_BOTTLED_TEA", 0.89, (0.20, 0.10, 0.80, 0.95))], seeded)[0]
    assert tea["estimated_grams"] == 450.0
    assert 65 <= tea["calories_min"] <= 90 <= tea["calories_max"] <= 125
    assert 50 <= (tea["calories_max"] - tea["calories_min"]) <= 60

    # Wonderfarm Bi Dao 310-360 ml (76-77.5 kcal)
    herbal = build_items([Detection("DRINK_KOMBUCHA_HERBAL", 0.88, (0.25, 0.15, 0.75, 0.85))], seeded)[0]
    assert herbal["estimated_grams"] == 330.0
    assert 50 <= herbal["calories_min"] <= 76 <= herbal["calories_max"] <= 110

    # Highlands Ca Phe Sua 235 ml
    coffee = build_items([Detection("DRINK_BOTTLED_COFFEE", 0.90, (0.25, 0.15, 0.75, 0.85))], seeded)[0]
    assert coffee["estimated_grams"] == 235.0


def test_v20_fruits_and_packaged_sweets_catalog_and_portion_bounds():
    seeded = {e["class_code"]: e for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}
    new_v20_codes = (
        "GUAVA",
        "PAPAYA",
        "POMELO_GRAPEFRUIT",
        "PEAR_FRUIT",
        "PEACH_PLUM_APRICOT",
        "KIWI_MELON",
        "LYCHEE_LONGAN_RAMBUTAN",
        "JACKFRUIT_DURIAN",
        "WAFER_RICE_CRACKER",
        "GUMMY_HARD_CANDY",
        "DRIED_FRUIT_NUT_SNACK",
        "PROTEIN_ENERGY_BAR",
    )
    for code in new_v20_codes:
        items = build_items([Detection(code, 0.90, (0.20, 0.15, 0.80, 0.85))], seeded)
        assert len(items) == 1
        item = items[0]
        assert item["class_code"] == code
        assert 0 < item["calories_min"] <= item["calories"] <= item["calories_max"]
        assert item["estimated_grams"] > 0

    # Banh keo dong goi giu trong dai [0.75x, 1.30x] khau phan chuan goi/thanh VN (khau phan don le < 9% giu o muc 5..14g)
    for snack_code in food.PACKAGED_SNACK_CODES:
        default_g = float(seeded[snack_code]["default_serving_g"])
        for box in ((0.30, 0.30, 0.65, 0.65), (0.05, 0.05, 0.95, 0.95)):
            item = build_items([Detection(snack_code, 0.91, box)], seeded)[0]
            assert round(default_g * 0.75, 1) <= item["estimated_grams"] <= round(default_g * 1.30, 1)


def test_manifest_json_is_valid_and_matches_core_classes():
    manifest_path = PROJECT_ROOT / "ai_models" / "model_b_manifest.json"
    assert manifest_path.is_file()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert data["model_version"]
    assert data["active_file"].endswith(".onnx")
    assert len(data["classes"]) in (18, 30, 40, 50, 58, 69, 100, 112, 129, 136)
    assert data["imgsz"] == 640


def test_v26_new_classes_and_drink_hierarchy_override():
    seeded = {e["class_code"]: e for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}
    new_v26_codes = (
        "SKEWER_STREET_SNACK",
        "DIMSUM_DUMPLING",
        "FLAN_PUDDING",
        "HOTPOT_LAU",
        "SANDWICH_TOAST",
        "BBQ_GRILLED_MEAT",
        "PIZZA_SLICE",
    )
    for code in new_v26_codes:
        items = build_items([Detection(code, 0.88, (0.20, 0.20, 0.70, 0.70))], seeded)
        assert len(items) == 1
        item = items[0]
        assert item["class_code"] == code
        assert 0 < item["calories_min"] <= item["calories"] <= item["calories_max"]
        assert item["estimated_grams"] > 0

    # Nhan hang do uong cu the (DRINK_*) thang BOTTLED_DRINK khi chong lan (IoU>=0.50, chenh conf<=0.15)
    kept_overlap = suppress_cross_class_duplicates(
        [
            Detection("BOTTLED_DRINK", 0.80, (0.20, 0.15, 0.60, 0.85)),
            Detection("DRINK_MINERAL_WATER", 0.72, (0.22, 0.17, 0.59, 0.83)),
        ]
    )
    assert [d.class_code for d in kept_overlap] == ["DRINK_MINERAL_WATER"]

    # Khi hai chai tach biet (IoU < 0.50), giu nguyen ca hai
    kept_sep = suppress_cross_class_duplicates(
        [
            Detection("BOTTLED_DRINK", 0.80, (0.05, 0.15, 0.35, 0.85)),
            Detection("DRINK_MINERAL_WATER", 0.72, (0.60, 0.15, 0.90, 0.85)),
        ]
    )
    assert {d.class_code for d in kept_sep} == {"BOTTLED_DRINK", "DRINK_MINERAL_WATER"}


# --------------------------------------------------------------------------- #
# Service (khong can ultralytics: dung model gia)
# --------------------------------------------------------------------------- #
def _png_bytes(size=(64, 48), color=(200, 30, 30)) -> bytes:
    Image = pytest.importorskip("PIL.Image")
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


class _FakeModel:
    """Gia lap ket qua ultralytics: result.names, result.boxes[*].cls/conf/xyxyn."""

    def __init__(self, boxes):
        self._boxes = boxes

    def predict(self, **kwargs):
        self.kwargs = kwargs
        names = {0: "WHITE_RICE", 1: "BOILED_EGG"}
        boxes = [
            SimpleNamespace(cls=[cls], conf=[conf], xyxyn=[np.array(xyxy, dtype=float)])
            for cls, conf, xyxy in self._boxes
        ]
        return [SimpleNamespace(names=names, boxes=boxes)]


def test_service_reports_unavailable_without_weights(tmp_path):
    service = FoodYoloService(model_path=tmp_path / "missing.pt")
    assert service.available is False
    assert service.backend_name == "stub"
    assert service.model_version == "unavailable"
    with pytest.raises(FoodModelUnavailable):
        service.analyze(_png_bytes(), CATALOG)


def test_decode_image_rejects_garbage():
    pytest.importorskip("PIL")
    with pytest.raises(InvalidImageError):
        decode_image(b"this is not an image")


def test_decode_image_returns_rgb_and_applies_exif_rotation():
    Image = pytest.importorskip("PIL.Image")
    assert decode_image(_png_bytes()).mode == "RGB"

    # Tao JPEG 80x40 co EXIF Orientation=6 (xoay 90 do CW -> sau transpose phai thanh 40x80)
    img = Image.new("RGB", (80, 40), (10, 120, 200))
    exif = img.getexif()
    exif[274] = 6  # Orientation = Rotate 90 CW
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    rotated = decode_image(buf.getvalue())
    assert rotated.size == (40, 80)


def test_service_analyze_parses_model_output(tmp_path):
    weights = tmp_path / "food_yolo_test.pt"
    weights.write_bytes(b"x")
    service = FoodYoloService(model_path=weights)
    service._model = _FakeModel([(0, 0.91, [0.1, 0.1, 0.6, 0.6]), (1, 0.55, [0.6, 0.6, 0.8, 0.8])])

    payload = service.analyze(_png_bytes(), CATALOG)

    assert service.available and payload["model_version"] == "food_yolo_test"
    assert [i["class_code"] for i in payload["detected_items"]] == ["WHITE_RICE", "BOILED_EGG"]
    assert payload["detected_items"][0]["estimated_grams"] == pytest.approx(150.0, abs=TOL)  # dien tich 0.25
    assert payload["inference_time_ms"] >= 0
    assert service._model.kwargs["conf"] == service.conf and service._model.kwargs["verbose"] is False


def test_service_remote_download_verifies_sha256(tmp_path, monkeypatch):
    payload_bytes = b"dummy-onnx-model-bytes"
    expected_sha = compute_file_sha256_bytes(payload_bytes)
    weights_dir = tmp_path / "weights"
    monkeypatch.setattr(food, "DEFAULT_WEIGHTS_DIR", weights_dir)
    monkeypatch.setenv("VIGOR_FOOD_MODEL_URL", "https://example.invalid/food_yolo_v1.onnx")
    monkeypatch.setenv("VIGOR_FOOD_MODEL_SHA256", expected_sha)

    class _FakeResp(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    monkeypatch.setattr(food.urllib.request, "urlopen", lambda req, timeout=120: _FakeResp(payload_bytes))
    svc = FoodYoloService(manifest_path=tmp_path / "no_manifest.json")
    resolved = svc.model_path
    assert resolved is not None and resolved.is_file()
    assert compute_file_sha256(resolved) == expected_sha

    # SHA-256 sai -> tu choi va xoa file tam
    weights_dir_bad = tmp_path / "weights_bad"
    monkeypatch.setattr(food, "DEFAULT_WEIGHTS_DIR", weights_dir_bad)
    monkeypatch.setenv("VIGOR_FOOD_MODEL_SHA256", "0" * 64)
    svc_bad = FoodYoloService(manifest_path=tmp_path / "no_manifest.json")
    assert svc_bad.model_path is None
    assert not list(weights_dir_bad.glob("*.onnx"))


def test_service_s3_download_verifies_sha256(tmp_path, monkeypatch):
    payload_bytes = b"dummy-s3-onnx-model-bytes"
    expected_sha = compute_file_sha256_bytes(payload_bytes)
    weights_dir = tmp_path / "weights_s3"
    monkeypatch.setattr(food, "DEFAULT_WEIGHTS_DIR", weights_dir)
    monkeypatch.setenv("VIGOR_FOOD_MODEL_URL", "s3://gym3d-assets/ai_models/food_yolo_v1.onnx")
    monkeypatch.setenv("VIGOR_FOOD_MODEL_SHA256", expected_sha)
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://t3.storage.dev")
    monkeypatch.setenv("S3_ACCESS_KEY", "ak")
    monkeypatch.setenv("S3_SECRET_KEY", "sk")

    seen_uris = []

    def _fake_s3_download(uri, dest_tmp):
        seen_uris.append(uri)
        dest_tmp.write_bytes(payload_bytes)

    monkeypatch.setattr(food, "_download_s3_uri", _fake_s3_download)
    svc = FoodYoloService(manifest_path=tmp_path / "no_manifest.json")
    resolved = svc.model_path
    assert resolved is not None and resolved.is_file()
    assert seen_uris == ["s3://gym3d-assets/ai_models/food_yolo_v1.onnx"]
    assert compute_file_sha256(resolved) == expected_sha

    # SHA-256 sai -> tu choi va xoa file tam
    weights_dir_bad = tmp_path / "weights_s3_bad"
    monkeypatch.setattr(food, "DEFAULT_WEIGHTS_DIR", weights_dir_bad)
    monkeypatch.setenv("VIGOR_FOOD_MODEL_SHA256", "0" * 64)
    svc_bad = FoodYoloService(manifest_path=tmp_path / "no_manifest.json")
    assert svc_bad.model_path is None
    assert not list(weights_dir_bad.glob("*.onnx"))


def compute_file_sha256_bytes(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- #
# API (can fastapi + httpx; dung dich vu gia, khong can DB hay trong so)
# --------------------------------------------------------------------------- #
@pytest.fixture
def client(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    try:
        from fastapi.testclient import TestClient

        from app.db.session import get_db
        from app.main import app
        from app.routers import ai as ai_router
    except ImportError as exc:
        pytest.skip(f"khong nap duoc ung dung: {exc}")

    async def fake_db():
        yield None  # load_catalog_map se roi ve catalog seed

    app.dependency_overrides[get_db] = fake_db
    monkeypatch.delenv("VIGOR_FOOD_ALLOW_STUB", raising=False)
    test_client = TestClient(app)
    test_client.ai_router = ai_router
    yield test_client
    app.dependency_overrides.pop(get_db, None)


class _FakeService:
    available = True
    backend_name = "onnxruntime"

    def __init__(self, error=None):
        self.error = error

    def analyze(self, data, catalog):
        if self.error:
            raise self.error
        return build_response_payload(
            [Detection("WHITE_RICE", 0.9, (0.1, 0.1, 0.6, 0.6))], catalog, 12, "fake-v1"
        )

    def info(self, catalog_size, stub_allowed):
        return {
            "available": True,
            "backend": "onnxruntime",
            "model_version": "fake-v1",
            "model_file": "food_yolo_v1.onnx",
            "imgsz": 640,
            "conf_threshold": 0.30,
            "iou_threshold": 0.45,
            "cross_class_iou_threshold": 0.75,
            "supported_classes": ["WHITE_RICE"],
            "catalog_size": catalog_size,
            "stub_fallback_enabled": stub_allowed,
        }


def _post(client, content=b"fake-image-bytes", meal_type="LUNCH"):
    return client.post(
        "/api/v1/ai/food-analyze",
        files={"image": ("meal.jpg", content, "image/jpeg")},
        data={"meal_type": meal_type},
    )


def test_api_food_model_info(client, monkeypatch):
    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: _FakeService())
    resp = client.get("/api/v1/ai/food-model/info")
    assert resp.status_code == 200
    body = resp.json()
    assert body["available"] is True
    assert body["backend"] == "onnxruntime"
    assert body["catalog_size"] >= 18


def test_api_returns_real_payload_when_model_available(client, monkeypatch):
    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: _FakeService())
    response = _post(client)
    assert response.status_code == 200
    body = response.json()
    assert body["model_version"] == "fake-v1"
    assert body["detected_items"][0]["class_code"] == "WHITE_RICE"
    assert body["total_nutrition"]["calories"] == pytest.approx(body["detected_items"][0]["calories"])
    assert body["disclaimer"]


def test_api_no_food_returns_empty_list(client, monkeypatch):
    class NoFood(_FakeService):
        def analyze(self, data, catalog):
            return build_response_payload([], catalog, 9, "fake-v1")

    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: NoFood())
    body = _post(client).json()
    assert body["detected_items"] == [] and body["total_nutrition"]["calories"] == 0.0
    assert body["disclaimer"] == food.EMPTY_DISCLAIMER


def test_api_rejects_empty_upload(client, monkeypatch):
    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: _FakeService())
    assert _post(client, b"").status_code == 400


def test_api_rejects_oversized_upload(client, monkeypatch):
    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: _FakeService())
    too_big = b"0" * (client.ai_router.MAX_UPLOAD_BYTES + 10)
    assert _post(client, too_big).status_code == 413


def test_api_maps_invalid_image_to_400(client, monkeypatch):
    monkeypatch.setattr(
        client.ai_router, "get_food_service", lambda: _FakeService(error=InvalidImageError("bad"))
    )
    assert _post(client).status_code == 400


def test_api_falls_back_to_stub_without_weights(client, monkeypatch):
    class NoWeights:
        available = False

    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: NoWeights())
    response = _post(client)
    assert response.status_code == 200
    body = response.json()
    assert body["model_version"].endswith("-stub")
    assert body["disclaimer"]


def test_api_returns_503_without_weights_when_stub_disabled(client, monkeypatch):
    class NoWeights:
        available = False

    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: NoWeights())
    monkeypatch.setenv("VIGOR_FOOD_ALLOW_STUB", "0")
    assert _post(client).status_code == 503


def test_api_bridges_to_upstream_when_local_weights_missing(client, monkeypatch):
    class NoWeights:
        available = False

    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: NoWeights())
    monkeypatch.setenv("VIGOR_AI_UPSTREAM_URL", "https://vigorai-api-production.up.railway.app")
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "vigorai-production.up.railway.app")

    captured = {}

    class _FakeUpstreamClient:
        def __init__(self, timeout=10.0):
            captured["timeout"] = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, headers=None):
            captured["get_url"] = url
            captured["get_headers"] = headers
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "available": True,
                    "backend": "onnxruntime",
                    "model_version": "yolov8s-gymfood-v1.6",
                    "model_file": "food_yolo_v1.onnx",
                    "imgsz": 640,
                    "conf_threshold": 0.30,
                    "iou_threshold": 0.45,
                    "cross_class_iou_threshold": 0.75,
                    "supported_classes": ["WHITE_RICE", "AVOCADO"],
                    "catalog_size": 77,
                    "stub_fallback_enabled": False,
                },
            )

        async def post(self, url, headers=None, files=None, data=None):
            captured["post_url"] = url
            captured["post_headers"] = headers
            captured["meal_type"] = data["meal_type"]
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "inference_time_ms": 91,
                    "model_version": "yolov8s-gymfood-v1.6",
                    "detected_items": [
                        {
                            "class_code": "BEEF_PHO",
                            "name_vi": "Phở bò tái",
                            "confidence": 0.91,
                            "bbox_norm": [0.1, 0.1, 0.9, 0.9],
                            "estimated_grams": 450.0,
                            "calories": 427.5,
                            "calories_min": 340,
                            "calories_max": 520,
                            "calories_range_label": "~340 – 520 kcal",
                            "protein_g": 24.8,
                            "carbs_g": 58.5,
                            "fat_g": 10.4,
                        }
                    ],
                    "total_nutrition": {
                        "calories": 427.5,
                        "calories_min": 340,
                        "calories_max": 520,
                        "calories_range_label": "~340 – 520 kcal",
                        "protein_g": 24.8,
                        "carbs_g": 58.5,
                        "fat_g": 10.4,
                    },
                    "disclaimer": "AI ước tính dựa trên ảnh.",
                },
            )

    monkeypatch.setattr(client.ai_router.httpx, "AsyncClient", _FakeUpstreamClient)

    info_resp = client.get("/api/v1/ai/food-model/info")
    assert info_resp.status_code == 200
    assert info_resp.json()["model_version"] == "yolov8s-gymfood-v1.6"
    assert captured["get_headers"] == {"X-Vigor-AI-Forwarded": "1"}

    analyze_resp = _post(client, b"fake-jpeg-bytes", meal_type="dinner")
    assert analyze_resp.status_code == 200
    body = analyze_resp.json()
    assert body["model_version"] == "yolov8s-gymfood-v1.6"
    assert body["detected_items"][0]["class_code"] == "BEEF_PHO"
    assert captured["meal_type"] == "DINNER"
    assert captured["post_headers"] == {"X-Vigor-AI-Forwarded": "1"}


def test_api_production_blocks_self_loop_and_disables_default_stub(client, monkeypatch):
    class NoWeights:
        available = False
        backend_name = "stub"

        def info(self, catalog_size, stub_allowed):
            return {
                "available": False,
                "backend": "stub",
                "model_version": "unavailable",
                "model_file": None,
                "imgsz": 640,
                "conf_threshold": 0.30,
                "iou_threshold": 0.45,
                "cross_class_iou_threshold": 0.75,
                "supported_classes": [],
                "catalog_size": catalog_size,
                "stub_fallback_enabled": stub_allowed,
            }

    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: NoWeights())
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "vigorai-api-production.up.railway.app")
    monkeypatch.delenv("VIGOR_AI_UPSTREAM_URL", raising=False)
    monkeypatch.delenv("VIGOR_FOOD_ALLOW_STUB", raising=False)

    # Khong tu goi lai chinh minh va khong tra du lieu gia tren Production -> 503 sach se
    assert _post(client).status_code == 503
    info_resp = client.get("/api/v1/ai/food-model/info")
    assert info_resp.status_code == 200
    assert info_resp.json()["stub_fallback_enabled"] is False


# --------------------------------------------------------------------------- #
# Helper gia lap PostgreSQL AsyncSession cho AI Model C (T-M4-08 / T-M4-13)
# --------------------------------------------------------------------------- #
class _FakeResult:
    def __init__(self, rows):
        self._rows = list(rows)

    def scalars(self):
        return self

    def all(self):
        return list(self._rows)

    def scalar_one_or_none(self):
        return self._rows[0] if self._rows else None


class _FakeReadinessAsyncSession:
    """Gia lap AsyncSession compile dung dialect PostgreSQL + kiem tra UNIQUE/UPSERT."""

    def __init__(self, *, user, daily=(), bio=(), meals=(), sessions=(), sets=(), routines=(), routine_exercises=(), exercises=()):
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

        self._tables = {
            User.__tablename__: [user] if user is not None else [],
            DailyHealthLog.__tablename__: list(daily),
            BiometricLog.__tablename__: list(bio),
            MealLog.__tablename__: list(meals),
            WorkoutSession.__tablename__: list(sessions),
            WorkoutSet.__tablename__: list(sets),
            WorkoutRoutine.__tablename__: list(routines),
            RoutineExercise.__tablename__: list(routine_exercises),
            Exercise.__tablename__: list(exercises),
        }
        self.executed_sql: list[str] = []
        self.readiness_rows: dict[tuple[str, str], dict] = {}
        self.commits = 0

    async def execute(self, stmt):
        from sqlalchemy.dialects import postgresql

        compiled = stmt.compile(dialect=postgresql.dialect())
        sql = str(compiled)
        self.executed_sql.append(sql)
        sql_up = sql.upper()

        if sql_up.startswith("INSERT INTO AI_READINESS_LOGS"):
            params = compiled.params
            key = (str(params.get("user_id")), str(params.get("target_date")))
            if "ON CONFLICT" not in sql_up and key in self.readiness_rows:
                raise RuntimeError(f"UniqueConstraint violation uq_ai_readiness_user_date: {key}")
            self.readiness_rows[key] = dict(params)
            return _FakeResult([])

        # Doc table dich tu FROM clause
        for tbl_name, rows in self._tables.items():
            if f"FROM {tbl_name}" in sql:
                # Loc soft-delete giong PostgreSQL that
                if tbl_name in {"biometric_logs", "meal_logs", "workout_routines", "workout_sessions"}:
                    rows = [r for r in rows if getattr(r, "deleted_at", None) is None]
                if tbl_name == "workout_sessions" and "status" in sql:
                    rows = [r for r in rows if getattr(r, "status", None) == "COMPLETED"]
                if tbl_name == "workout_routines" and "is_template" in sql:
                    rows = [r for r in rows if not getattr(r, "is_template", False)]
                return _FakeResult(rows)
        return _FakeResult([])

    async def commit(self):
        self.commits += 1


def _make_demo_user():
    import uuid
    from datetime import date
    from app.models.entities import User

    return User(
        id=uuid.UUID("22222222-2222-4222-8222-222222222222"),
        email="modelc@vigorai.app",
        password_hash="hashed",
        full_name="Test Model C",
        gender="MALE",
        birth_date=date(2000, 1, 15),
        height_cm=175.0,
        activity_level="MODERATE",
        fitness_goal="MAINTAIN",
        avatar_preset="MALE_FIT",
        medical_disclaimer_accepted=True,
    )


def _make_jwt_headers(user):
    from app.core.security import create_access_token

    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}


def _build_readiness_fixture(
    user,
    *,
    days: int = 7,
    sleep_hours: float = 7.8,
    protein_per_day: float = 145.0,
    kcal_per_day: float = 2400.0,
    last_hours_ago: float = 40.0,
    last_rpe: float = 7.0,
    include_heavy_recent: bool = False,
    missing_exercise_id=None,
    extra_unknown_muscle: bool = False,
):
    import uuid
    from datetime import datetime, timedelta, timezone
    from app.models.entities import (
        BiometricLog,
        DailyHealthLog,
        Exercise,
        MealLog,
        RoutineExercise,
        WorkoutRoutine,
        WorkoutSession,
        WorkoutSet,
    )

    now = datetime.now(timezone.utc)
    today = now.date()

    ex_bench = Exercise(
        id=uuid.uuid4(),
        code="BARBELL_BENCH_PRESS",
        name_vi="Đẩy ngực thanh đòn",
        name_en="Barbell Bench Press",
        primary_muscles=["Mat_Muscle_Chest"] + (["UNKNOWN_MUSCLE_XYZ"] if extra_unknown_muscle else []),
        secondary_muscles=["Mat_Muscle_Triceps", "Mat_Muscle_Shoulders"],
        equipment_type="BARBELL",
        model_3d_glb_url="clips/barbell_bench_press.glb",
        asset_checksum="abc123",
    )
    ex_squat = Exercise(
        id=uuid.uuid4(),
        code="BARBELL_SQUAT",
        name_vi="Gánh tạ đùi",
        name_en="Barbell Squat",
        primary_muscles=["Mat_Muscle_Quads", "Mat_Muscle_Glutes"],
        secondary_muscles=["Mat_Muscle_Hamstrings"],
        equipment_type="BARBELL",
        model_3d_glb_url="clips/barbell_squat.glb",
        asset_checksum="def456",
    )

    daily = [
        DailyHealthLog(
            id=uuid.uuid4(),
            user_id=user.id,
            log_date=today - timedelta(days=i),
            steps_count=8500,
            water_ml=2500,
            target_water_ml=2500,
            sleep_hours=sleep_hours,
        )
        for i in range(days)
    ]
    bio = [
        BiometricLog(
            id=uuid.uuid4(),
            user_id=user.id,
            weight_kg=70.0,
            bmi=22.9,
            logged_date=today - timedelta(days=i),
        )
        for i in range(days)
    ]
    # Add 1 soft-deleted biometric log that must be ignored
    bio.append(
        BiometricLog(
            id=uuid.uuid4(),
            user_id=user.id,
            weight_kg=120.0,
            bmi=39.2,
            logged_date=today,
            deleted_at=now,
        )
    )
    meals = [
        MealLog(
            id=uuid.uuid4(),
            user_id=user.id,
            meal_type="LUNCH",
            total_calories=kcal_per_day,
            protein_g=protein_per_day,
            carbs_g=240.0,
            fat_g=70.0,
            logged_at=now - timedelta(hours=12 + 24 * i),
        )
        for i in range(min(3, days))
    ]
    # Soft-deleted meal log with insane calories must be ignored
    meals.append(
        MealLog(
            id=uuid.uuid4(),
            user_id=user.id,
            meal_type="DINNER",
            total_calories=9999.0,
            protein_g=500.0,
            carbs_g=900.0,
            fat_g=400.0,
            logged_at=now - timedelta(hours=6),
            deleted_at=now,
        )
    )

    sessions = []
    sets = []

    def _add_session(started_at, ex, weight_kg, reps, rpe, n_sets=3, include_warmup=True):
        sid = uuid.uuid4()
        sessions.append(
            WorkoutSession(
                id=sid,
                user_id=user.id,
                session_title=f"Buoi {ex.code}",
                started_at=started_at,
                completed_at=started_at + timedelta(minutes=50),
                total_volume_kg=weight_kg * reps * n_sets,
                status="COMPLETED",
            )
        )
        if include_warmup:
            sets.append(
                WorkoutSet(
                    id=uuid.uuid4(),
                    session_id=sid,
                    exercise_id=ex.id,
                    set_number=0,
                    set_type="WARMUP",
                    weight_kg=weight_kg * 0.5,
                    reps=10,
                    rpe=3.0,
                    completed_at=started_at + timedelta(minutes=5),
                )
            )
        for s_idx in range(1, n_sets + 1):
            sets.append(
                WorkoutSet(
                    id=uuid.uuid4(),
                    session_id=sid,
                    exercise_id=ex.id,
                    set_number=s_idx,
                    set_type="NORMAL",
                    weight_kg=weight_kg,
                    reps=reps,
                    rpe=rpe,
                    completed_at=started_at + timedelta(minutes=10 * s_idx),
                )
            )
        return sid

    # Historical sessions across last 28 days
    for d_ago in (22, 16, 10):
        _add_session(now - timedelta(days=d_ago), ex_bench, 65.0, 8, 7.5, n_sets=3)
        _add_session(now - timedelta(days=d_ago - 1), ex_squat, 95.0, 8, 7.5, n_sets=3)

    # Most recent session
    last_sid = _add_session(
        now - timedelta(hours=last_hours_ago + 1),
        ex_bench,
        70.0,
        10,
        last_rpe,
        n_sets=8 if include_heavy_recent else 3,
    )
    if include_heavy_recent:
        _add_session(now - timedelta(hours=6), ex_squat, 120.0, 10, 9.8, n_sets=9)
        _add_session(now - timedelta(hours=24), ex_squat, 120.0, 10, 9.5, n_sets=8)
        _add_session(now - timedelta(hours=42), ex_bench, 85.0, 10, 9.5, n_sets=8)

    if missing_exercise_id is not None:
        sets.append(
            WorkoutSet(
                id=uuid.uuid4(),
                session_id=last_sid,
                exercise_id=missing_exercise_id,
                set_number=9,
                set_type="NORMAL",
                weight_kg=20.0,
                reps=12,
                rpe=8.0,
                completed_at=now - timedelta(hours=last_hours_ago),
            )
        )

    routine = WorkoutRoutine(
        id=uuid.uuid4(),
        user_id=user.id,
        name="Push + Squat",
        split_type="CUSTOM",
        scheduled_weekdays=[today.isoweekday()],
        is_template=False,
    )
    re_list = [
        RoutineExercise(
            id=uuid.uuid4(),
            routine_id=routine.id,
            exercise_id=ex_bench.id,
            order_index=0,
            target_sets=3,
            target_rep_min=8,
            target_rep_max=10,
        ),
        RoutineExercise(
            id=uuid.uuid4(),
            routine_id=routine.id,
            exercise_id=ex_squat.id,
            order_index=1,
            target_sets=3,
            target_rep_min=6,
            target_rep_max=8,
        ),
    ]
    return _FakeReadinessAsyncSession(
        user=user,
        daily=daily,
        bio=bio,
        meals=meals,
        sessions=sessions,
        sets=sets,
        routines=[routine],
        routine_exercises=re_list,
        exercises=[ex_bench, ex_squat],
    )


def _override_db(fake_db):
    from app.db.session import get_db
    from app.main import app

    async def _gen():
        yield fake_db

    app.dependency_overrides[get_db] = _gen


def test_api_readiness_requires_jwt_401(client):
    resp = client.get("/api/v1/ai/readiness-and-overload")
    assert resp.status_code == 401


def test_api_readiness_and_overload_contract(client):
    user = _make_demo_user()
    fake_db = _build_readiness_fixture(user, days=7, sleep_hours=7.5, last_hours_ago=36.0)
    _override_db(fake_db)

    resp = client.get("/api/v1/ai/readiness-and-overload", headers=_make_jwt_headers(user))
    assert resp.status_code == 200
    body = resp.json()
    assert 0.0 <= body["readiness_score"] <= 100.0
    assert body["readiness_level"] in {"READY", "MODERATE", "REST_RECOMMENDED"}
    assert len(body["muscle_fatigue_map"]) == 11
    assert all(k.startswith("Mat_Muscle_") for k in body["muscle_fatigue_map"])
    assert all(0.0 <= v <= 1.0 for v in body["muscle_fatigue_map"].values())
    assert "dừng tập" in body["disclaimer"]


def test_api_readiness_new_user_under_3_days_fallback(client):
    user = _make_demo_user()
    fake_db = _FakeReadinessAsyncSession(user=user)
    _override_db(fake_db)

    resp = client.get("/api/v1/ai/readiness-and-overload", headers=_make_jwt_headers(user))
    assert resp.status_code == 200
    body = resp.json()
    assert body["readiness_score"] == 85.0
    assert body["readiness_level"] == "READY"
    assert body["model_version"] == "banister-fallback-new-user"
    assert len(body["muscle_fatigue_map"]) == 11
    assert all(v == 0.0 for v in body["muscle_fatigue_map"].values())
    assert body["weight_recommendations"] == []
    assert len(body["insights"]) >= 1
    assert "Tài khoản mới" in body["insights"][0]
    assert "dừng tập" in body["disclaimer"]


def test_api_readiness_sufficient_history_real_onnx(client):
    onnx_file = PROJECT_ROOT / "ai_models" / "weights" / "readiness_model_c.onnx"
    if not onnx_file.is_file():
        pytest.skip("Chua co readiness_model_c.onnx")
    from app.services.ai_readiness_ml import reset_readiness_service

    reset_readiness_service()
    user = _make_demo_user()
    fake_db = _build_readiness_fixture(user, days=10, sleep_hours=7.8, last_hours_ago=36.0)
    _override_db(fake_db)

    resp = client.get("/api/v1/ai/readiness-and-overload", headers=_make_jwt_headers(user))
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_version"].endswith("-onnx")
    assert 0.0 <= body["readiness_score"] <= 100.0
    assert len(body["muscle_fatigue_map"]) == 11
    assert len(body["weight_recommendations"]) >= 1
    assert len(body["insights"]) >= 2
    assert "dừng tập" in body["disclaimer"]


def test_api_readiness_same_day_repeat_upsert_no_unique_error(client):
    user = _make_demo_user()
    fake_db = _build_readiness_fixture(user, days=7)
    _override_db(fake_db)
    headers = _make_jwt_headers(user)

    r1 = client.get("/api/v1/ai/readiness-and-overload", headers=headers)
    r2 = client.get("/api/v1/ai/readiness-and-overload", headers=headers)
    assert r1.status_code == 200
    assert r2.status_code == 200

    upsert_sqls = [s for s in fake_db.executed_sql if s.upper().startswith("INSERT INTO AI_READINESS_LOGS")]
    assert len(upsert_sqls) == 2
    for sql in upsert_sqls:
        assert "ON CONFLICT ON CONSTRAINT uq_ai_readiness_user_date DO UPDATE" in sql
        assert "insights" not in sql.lower()
    assert len(fake_db.readiness_rows) == 1
    assert fake_db.commits == 2


def test_api_readiness_deload_scenario(client):
    user = _make_demo_user()
    fake_db = _build_readiness_fixture(
        user,
        days=10,
        sleep_hours=4.5,
        protein_per_day=60.0,
        kcal_per_day=1400.0,
        last_hours_ago=8.0,
        last_rpe=9.5,
        include_heavy_recent=True,
    )
    _override_db(fake_db)

    resp = client.get("/api/v1/ai/readiness-and-overload", headers=_make_jwt_headers(user))
    assert resp.status_code == 200
    body = resp.json()
    assert body["readiness_score"] < 55.0
    recs = body["weight_recommendations"]
    assert recs and all(r["action"] == "DELOAD" for r in recs)
    bench = next(r for r in recs if r["exercise_code"] == "BARBELL_BENCH_PRESS")
    assert 59.5 <= bench["recommended_weight_kg"] <= 63.0  # -10% to -15% of 70 kg


def test_api_readiness_increase_scenario(client):
    user = _make_demo_user()
    fake_db = _build_readiness_fixture(
        user,
        days=10,
        sleep_hours=8.2,
        protein_per_day=160.0,
        kcal_per_day=2450.0,
        last_hours_ago=96.0,
        last_rpe=7.0,
    )
    _override_db(fake_db)

    resp = client.get("/api/v1/ai/readiness-and-overload", headers=_make_jwt_headers(user))
    assert resp.status_code == 200
    body = resp.json()
    assert body["readiness_score"] >= 80.0
    recs = {r["exercise_code"]: r for r in body["weight_recommendations"]}
    assert recs["BARBELL_BENCH_PRESS"]["action"] == "INCREASE"
    assert recs["BARBELL_BENCH_PRESS"]["recommended_weight_kg"] == 72.5  # +2.5 kg upper
    assert recs["BARBELL_SQUAT"]["action"] == "INCREASE"
    assert recs["BARBELL_SQUAT"]["recommended_weight_kg"] == 100.0  # +5.0 kg lower


def test_api_readiness_unseeded_exercise_fallback_no_500(client):
    import uuid

    user = _make_demo_user()
    fake_db = _build_readiness_fixture(
        user,
        days=7,
        missing_exercise_id=uuid.uuid4(),
        extra_unknown_muscle=True,
    )
    _override_db(fake_db)

    resp = client.get("/api/v1/ai/readiness-and-overload", headers=_make_jwt_headers(user))
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["muscle_fatigue_map"]) == 11
    assert set(body["muscle_fatigue_map"].keys()).isdisjoint({"UNKNOWN_MUSCLE_XYZ"})


def test_feature_extractor_sql_soft_delete_and_banister_direction():
    import asyncio
    from app.services.feature_extractor import (
        FeatureExtractor,
        compute_muscle_fatigue_decay,
        compute_recovery_factor,
    )

    user = _make_demo_user()
    fake_db = _build_readiness_fixture(user, days=7, sleep_hours=7.5, last_hours_ago=24.0)
    ctx = asyncio.run(FeatureExtractor().extract_context(user.id, fake_db, user=user))

    sql_by_tbl = "\n".join(fake_db.executed_sql)
    for tbl in ("biometric_logs", "meal_logs", "workout_routines", "workout_sessions"):
        assert any(f"FROM {tbl}" in s and "deleted_at IS NULL" in s for s in fake_db.executed_sql), tbl
    daily_sqls = [s for s in fake_db.executed_sql if "FROM daily_health_logs" in s]
    assert daily_sqls and "log_date" in daily_sqls[0] and "deleted_at" not in daily_sqls[0]
    assert ctx.current_weight_kg == 70.0  # soft-deleted 120 kg ignored
    assert ctx.features.avg_rpe_last_session == pytest.approx(7.0, abs=0.05)  # WARMUP RPE 3.0 ignored
    assert "protein_compliance_3d" in ctx.features.to_dict()
    assert sql_by_tbl

    # Banister recovery direction: poor sleep & low protein -> strictly higher fatigue
    impulses = [(0.8, 24.0)]
    f_good = compute_muscle_fatigue_decay(impulses, 48.0, compute_recovery_factor(8.0, 1.0))
    f_low_sleep = compute_muscle_fatigue_decay(impulses, 48.0, compute_recovery_factor(4.5, 1.0))
    f_low_prot = compute_muscle_fatigue_decay(impulses, 48.0, compute_recovery_factor(8.0, 0.4))
    assert f_low_sleep > f_good
    assert f_low_prot > f_good


def test_model_c_manifest_onnx_ir_version_and_latency():
    import time
    onnx = pytest.importorskip("onnx")
    ort = pytest.importorskip("onnxruntime")

    manifest_path = PROJECT_ROOT / "ai_models" / "model_c_manifest.json"
    onnx_path = PROJECT_ROOT / "ai_models" / "weights" / "readiness_model_c.onnx"
    assert manifest_path.is_file()
    if not onnx_path.is_file():
        pytest.skip("Chua co readiness_model_c.onnx")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["active_file"] == "readiness_model_c.onnx"
    assert manifest["sha256"] == compute_file_sha256(onnx_path)
    assert len(manifest["feature_names"]) == 12
    assert manifest["metrics"]["test_MAE"] <= 4.5
    assert manifest["metrics"]["test_RMSE"] <= 6.2
    assert manifest["metrics"]["test_R2"] >= 0.88

    model = onnx.load(str(onnx_path))
    assert model.ir_version <= 9

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    sample = np.array([[7.5, 7.2, 0.9, 0.95, 0.95, 1.0, 1.0, 7.5, 36.0, 0.25, 1.05, 0.0]], dtype=np.float32)
    sess.run(None, {manifest["input_name"]: sample})
    t0 = time.perf_counter()
    for _ in range(50):
        out = sess.run(None, {manifest["input_name"]: sample})[0]
    avg_ms = ((time.perf_counter() - t0) * 1000.0) / 50.0
    assert avg_ms < 10.0
    assert 0.0 <= float(out.reshape(-1)[0]) <= 100.0


def test_model_c_s3_auto_download_and_sha_verification(tmp_path, monkeypatch):
    from app.services import ai_readiness_ml as rml

    payload = b"fake-onnx-model-c-bytes"
    expected_sha = compute_file_sha256_bytes(payload)

    def _fake_dl(uri, dest_tmp):
        assert uri == "s3://test-bucket/ai_models/readiness_model_c.onnx"
        dest_tmp.write_bytes(payload)

    monkeypatch.setattr(rml, "_download_s3_uri", _fake_dl)
    monkeypatch.delenv("VIGOR_READINESS_MODEL_PATH", raising=False)

    good_dir = tmp_path / "weights_ok"
    monkeypatch.setattr(rml, "DEFAULT_WEIGHTS_DIR", good_dir)
    monkeypatch.setenv("VIGOR_READINESS_MODEL_URL", "s3://test-bucket/ai_models/readiness_model_c.onnx")
    monkeypatch.setenv("VIGOR_READINESS_MODEL_SHA256", expected_sha)
    svc_ok = rml.ReadinessMlService(manifest_path=tmp_path / "missing_manifest.json")
    resolved = svc_ok.model_path
    assert resolved is not None and resolved.is_file()
    assert compute_file_sha256(resolved) == expected_sha

    bad_dir = tmp_path / "weights_bad"
    monkeypatch.setattr(rml, "DEFAULT_WEIGHTS_DIR", bad_dir)
    monkeypatch.setenv("VIGOR_READINESS_MODEL_SHA256", "0" * 64)
    svc_bad = rml.ReadinessMlService(manifest_path=tmp_path / "missing_manifest.json")
    assert svc_bad.model_path is None
    assert not list(bad_dir.glob("*.onnx"))


def test_model_c_covers_all_100_seeded_exercises_including_band_and_cardio():
    from datetime import date
    from app.db.seed_catalog_and_exercises import EXERCISES_SEED
    from app.services.ai_readiness_ml import (
        NON_WEIGHTED_EQUIPMENT,
        ReadinessMlService,
        compute_overload_step_kg,
        round_deload_weight_kg,
    )
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        ReadinessFeatures12,
        empty_fatigue_map,
        normalize_muscle_material,
    )

    assert len(EXERCISES_SEED) == 100
    ex_contexts = []
    for item in EXERCISES_SEED:
        primaries = item.get("primary_muscles") or []
        assert primaries, f"{item['code']} thieu primary_muscles"
        norm_p = []
        for m in primaries:
            nm = normalize_muscle_material(m)
            assert nm is not None, f"{item['code']} co primary_muscle la: {m}"
            norm_p.append(nm)
        for m in (item.get("secondary_muscles") or []):
            assert normalize_muscle_material(m) is not None, f"{item['code']} co secondary_muscle la: {m}"
        eq = str(item.get("equipment_type") or "BARBELL").upper()
        # Co y truyen weight > 0 cho BAND/CARDIO/BODYWEIGHT de xac nhan luon khoa ve 0.0 kg
        last_w = 15.0 if eq in NON_WEIGHTED_EQUIPMENT else 60.0
        ex_contexts.append(
            ExerciseHistoryContext(
                exercise_code=item["code"],
                exercise_name_vi=item["name_vi"],
                primary_muscles=norm_p,
                equipment_type=eq,
                target_rep_min=8,
                target_rep_max=12,
                last_weight_kg=last_w,
                last_avg_reps=10.0,
                last_avg_rpe=7.0,
                last_session_hit_target_reps=True,
            )
        )

    svc = ReadinessMlService()
    for score, acwr, f_val, expected_action in (
        (88.0, 1.0, 0.10, "INCREASE"),
        (68.0, 1.1, 0.35, "MAINTAIN"),
        (40.0, 1.7, 0.75, "DELOAD"),
    ):
        f_map = {k: f_val for k in empty_fatigue_map()}
        ctx = ExtractedReadinessContext(
            user_id="test-100-ex",
            target_date=date(2026, 12, 19),
            is_new_user=False,
            history_days_count=14,
            completed_workouts_28d=10,
            features=ReadinessFeatures12(
                acute_chronic_workload_ratio=acwr,
                target_muscle_fatigue_raw=f_val,
            ),
            muscle_fatigue_map=f_map,
            exercise_contexts=ex_contexts,
        )
        recs = svc.build_weight_recommendations(ctx, score)
        assert len(recs) == 100
        for rec, ex_ctx in zip(recs, ex_contexts):
            assert rec["action"] == expected_action
            if ex_ctx.equipment_type in NON_WEIGHTED_EQUIPMENT:
                assert rec["recommended_weight_kg"] == 0.0, rec
                assert "mức tạ" not in rec["reason"].lower(), rec
            else:
                if expected_action == "INCREASE":
                    expected_step = compute_overload_step_kg(
                        ex_ctx.exercise_code,
                        ex_ctx.equipment_type,
                        ex_ctx.primary_muscles,
                        60.0,
                    )
                    assert expected_step in (2.0, 2.5, 4.0, 5.0), (ex_ctx.exercise_code, expected_step)
                    assert rec["recommended_weight_kg"] == round(60.0 + expected_step, 1), rec
                elif expected_action == "MAINTAIN":
                    assert rec["recommended_weight_kg"] == 60.0, rec
                else:
                    expected_deload = round_deload_weight_kg(60.0, 0.875, ex_ctx.equipment_type)
                    assert rec["recommended_weight_kg"] == expected_deload, rec


def test_model_c_stabilizer_muscles_light_fatigue_and_all_100_seed_coverage():
    import asyncio
    import uuid
    from datetime import datetime, timedelta, timezone
    from app.db.seed_catalog_and_exercises import EXERCISES_SEED
    from app.models.entities import DailyHealthLog, Exercise, WorkoutRoutine, WorkoutSession, WorkoutSet
    from app.services.feature_extractor import (
        PRIMARY_MUSCLE_WEIGHT,
        SECONDARY_MUSCLE_WEIGHT,
        STABILIZER_MUSCLE_WEIGHT,
        FeatureExtractor,
        _muscle_involvement_from_exercise,
        normalize_muscle_material,
    )

    # 1) All 100 seeded exercises have clean stabilizer_muscles mapping
    for item in EXERCISES_SEED:
        for m in (item.get("stabilizer_muscles") or []):
            assert normalize_muscle_material(m) is not None, f"{item['code']} stabilizer la: {m}"

    # 2) Direct involvement weights & overlap never downgrades primary/secondary
    ex_overlap = Exercise(
        id=uuid.uuid4(),
        code="BARBELL_SQUAT",
        name_vi="Squat tạ đòn",
        name_en="Barbell Squat",
        equipment_type="BARBELL",
        primary_muscles=["Mat_Muscle_Quads"],
        secondary_muscles=["Mat_Muscle_Hamstrings"],
        stabilizer_muscles=["Mat_Muscle_Abs_Core", "Mat_Muscle_Quads", "Mat_Muscle_Hamstrings"],
        model_3d_glb_url="clips/squat.glb",
        asset_checksum="abc",
    )
    inv = _muscle_involvement_from_exercise(ex_overlap)
    assert inv["Mat_Muscle_Quads"] == PRIMARY_MUSCLE_WEIGHT
    assert inv["Mat_Muscle_Hamstrings"] == SECONDARY_MUSCLE_WEIGHT
    assert inv["Mat_Muscle_Abs_Core"] == STABILIZER_MUSCLE_WEIGHT == pytest.approx(0.18)

    # 3) End-to-end fatigue ordering in FeatureExtractor
    user = _make_demo_user()
    now = datetime.now(timezone.utc)
    today = now.date()
    sid = uuid.uuid4()
    daily = [
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=today - timedelta(days=i),
            steps_count=8000, water_ml=2500, target_water_ml=2500, sleep_hours=7.5,
        )
        for i in range(5)
    ]
    sess = WorkoutSession(
        id=sid, user_id=user.id, session_title="Leg Day",
        started_at=now - timedelta(hours=13), completed_at=now - timedelta(hours=12),
        duration_seconds=3600, total_volume_kg=3000.0, status="COMPLETED",
    )
    w_sets = [
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid, exercise_id=ex_overlap.id,
            set_number=i + 1, set_type="NORMAL", weight_kg=100.0, reps=10, rpe=8.0,
            completed_at=now - timedelta(hours=12),
        )
        for i in range(3)
    ]
    fake_db = _FakeReadinessAsyncSession(
        user=user, daily=daily, bio=[], meals=[],
        sessions=[sess], sets=w_sets, routines=[], routine_exercises=[],
        exercises=[ex_overlap],
    )
    ctx = asyncio.run(FeatureExtractor().extract_context(user.id, fake_db, user=user, now_utc=now))
    fmap = ctx.muscle_fatigue_map
    assert 0.0 < fmap["Mat_Muscle_Abs_Core"] < fmap["Mat_Muscle_Hamstrings"] < fmap["Mat_Muscle_Quads"]


def test_model_c_cardio_and_isometric_zero_rep_time_based_recommendations():
    import asyncio
    import uuid
    from datetime import date, datetime, timedelta, timezone
    from app.models.entities import DailyHealthLog, Exercise, RoutineExercise, WorkoutRoutine, WorkoutSession, WorkoutSet
    from app.services.ai_readiness_ml import ReadinessMlService
    from app.services.feature_extractor import (
        ExtractedReadinessContext,
        FeatureExtractor,
        ReadinessFeatures12,
        _session_load,
        empty_fatigue_map,
    )

    user = _make_demo_user()
    now = datetime.now(timezone.utc)
    today = now.date()

    ex_plank = Exercise(
        id=uuid.uuid4(), code="PLANK", name_vi="Plank", name_en="Plank",
        equipment_type="BODYWEIGHT", primary_muscles=["Mat_Muscle_Abs_Core"],
        secondary_muscles=["Mat_Muscle_Shoulders"], stabilizer_muscles=[],
        model_3d_glb_url="clips/plank.glb", asset_checksum="p1",
    )
    ex_cardio = Exercise(
        id=uuid.uuid4(), code="JUMP_ROPE", name_vi="Nhảy dây", name_en="Jump Rope",
        equipment_type="CARDIO", primary_muscles=["Mat_Muscle_Calves"],
        secondary_muscles=["Mat_Muscle_Shoulders"], stabilizer_muscles=["Mat_Muscle_Abs_Core"],
        model_3d_glb_url="clips/jump_rope.glb", asset_checksum="c1",
    )
    ex_plank_hard = Exercise(
        id=uuid.uuid4(), code="SIDE_PLANK", name_vi="Side Plank", name_en="Side Plank",
        equipment_type="BODYWEIGHT", primary_muscles=["Mat_Muscle_Abs_Core"],
        secondary_muscles=[], stabilizer_muscles=[],
        model_3d_glb_url="clips/side_plank.glb", asset_checksum="p2",
    )

    sid_plank = uuid.uuid4()
    sid_cardio = uuid.uuid4()
    sid_hard = uuid.uuid4()
    s_plank = WorkoutSession(
        id=sid_plank, user_id=user.id, session_title="Core Hold",
        started_at=now - timedelta(hours=72), completed_at=now - timedelta(hours=72) + timedelta(seconds=135),
        duration_seconds=135, total_volume_kg=0.0, status="COMPLETED",
    )
    s_cardio = WorkoutSession(
        id=sid_cardio, user_id=user.id, session_title="Cardio 20m",
        started_at=now - timedelta(hours=48), completed_at=now - timedelta(hours=48) + timedelta(seconds=1200),
        duration_seconds=1200, total_volume_kg=0.0, status="COMPLETED",
    )
    s_hard = WorkoutSession(
        id=sid_hard, user_id=user.id, session_title="Hard Side Plank",
        started_at=now - timedelta(hours=24), completed_at=now - timedelta(hours=24) + timedelta(seconds=120),
        duration_seconds=120, total_volume_kg=0.0, status="COMPLETED",
    )
    sets_plank = [
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid_plank, exercise_id=ex_plank.id,
            set_number=i + 1, set_type="NORMAL", weight_kg=0.0, reps=0, rpe=7.0,
            completed_at=now - timedelta(hours=72),
        )
        for i in range(3)
    ]
    sets_cardio = [
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid_cardio, exercise_id=ex_cardio.id,
            set_number=1, set_type="NORMAL", weight_kg=0.0, reps=0, rpe=7.0,
            completed_at=now - timedelta(hours=48),
        )
    ]
    sets_hard = [
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid_hard, exercise_id=ex_plank_hard.id,
            set_number=1, set_type="NORMAL", weight_kg=0.0, reps=0, rpe=9.5,
            completed_at=now - timedelta(hours=24),
        )
    ]

    # _session_load uses session duration cleanly for zero-rep cardio
    assert _session_load(s_cardio, sets_cardio, {ex_cardio.id: ex_cardio}) > 1000.0
    assert _session_load(s_plank, sets_plank, {ex_plank.id: ex_plank}) > 100.0

    daily = [
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=today - timedelta(days=i),
            steps_count=8500, water_ml=2500, target_water_ml=2500, sleep_hours=8.0,
        )
        for i in range(5)
    ]
    routine = WorkoutRoutine(
        id=uuid.uuid4(), user_id=user.id, name="Core & Cardio",
        split_type="CUSTOM", scheduled_weekdays=[today.isoweekday()], is_template=False,
    )
    re_list = [
        RoutineExercise(id=uuid.uuid4(), routine_id=routine.id, exercise_id=ex_plank.id, order_index=0, target_sets=3, target_rep_min=30, target_rep_max=60),
        RoutineExercise(id=uuid.uuid4(), routine_id=routine.id, exercise_id=ex_cardio.id, order_index=1, target_sets=1, target_rep_min=1, target_rep_max=1),
        RoutineExercise(id=uuid.uuid4(), routine_id=routine.id, exercise_id=ex_plank_hard.id, order_index=2, target_sets=1, target_rep_min=30, target_rep_max=60),
    ]
    fake_db = _FakeReadinessAsyncSession(
        user=user, daily=daily, bio=[], meals=[],
        sessions=[s_plank, s_cardio, s_hard], sets=sets_plank + sets_cardio + sets_hard,
        routines=[routine], routine_exercises=re_list,
        exercises=[ex_plank, ex_cardio, ex_plank_hard],
    )
    ctx = asyncio.run(FeatureExtractor().extract_context(user.id, fake_db, user=user, now_utc=now))
    by_code = {ec.exercise_code: ec for ec in ctx.exercise_contexts}

    assert by_code["PLANK"].is_time_based is True
    assert by_code["PLANK"].last_duration_seconds == 45  # 135s / 3 sets
    assert by_code["PLANK"].last_session_hit_target_reps is True

    assert by_code["JUMP_ROPE"].is_time_based is True
    assert by_code["JUMP_ROPE"].last_duration_seconds == 1200  # 20 min
    assert by_code["JUMP_ROPE"].last_session_hit_target_reps is True

    assert by_code["SIDE_PLANK"].is_time_based is True
    assert by_code["SIDE_PLANK"].last_session_hit_target_reps is False  # RPE 9.5 > 8.5

    svc = ReadinessMlService()
    # High readiness -> INCREASE with time units (no kg wording!)
    hi_ctx = ExtractedReadinessContext(
        user_id=str(user.id), target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=10, completed_workouts_28d=5,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=ctx.exercise_contexts,
    )
    hi_recs = {r["exercise_code"]: r for r in svc.build_weight_recommendations(hi_ctx, 88.0)}
    assert hi_recs["PLANK"]["action"] == "INCREASE"
    assert hi_recs["PLANK"]["recommended_weight_kg"] == 0.0
    assert hi_recs["PLANK"]["recommended_reps"] == "50-55s"
    assert "thời gian giữ" in hi_recs["PLANK"]["reason"].lower()
    assert "mức tạ" not in hi_recs["PLANK"]["reason"].lower()

    assert hi_recs["JUMP_ROPE"]["action"] == "INCREASE"
    assert hi_recs["JUMP_ROPE"]["recommended_weight_kg"] == 0.0
    assert hi_recs["JUMP_ROPE"]["recommended_reps"] == "22-25 phút"
    assert "mức tạ" not in hi_recs["JUMP_ROPE"]["reason"].lower()

    assert hi_recs["SIDE_PLANK"]["action"] == "MAINTAIN"

    # Low readiness -> DELOAD with time units
    lo_ctx = ExtractedReadinessContext(
        user_id=str(user.id), target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=10, completed_workouts_28d=5,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.7, target_muscle_fatigue_raw=0.75),
        muscle_fatigue_map={k: 0.75 for k in empty_fatigue_map()},
        exercise_contexts=ctx.exercise_contexts,
    )
    lo_recs = {r["exercise_code"]: r for r in svc.build_weight_recommendations(lo_ctx, 40.0)}
    assert lo_recs["PLANK"]["action"] == "DELOAD"
    assert lo_recs["PLANK"]["recommended_weight_kg"] == 0.0
    assert lo_recs["PLANK"]["recommended_reps"] == "36s"
    assert lo_recs["JUMP_ROPE"]["action"] == "DELOAD"
    assert lo_recs["JUMP_ROPE"]["recommended_weight_kg"] == 0.0
    assert lo_recs["JUMP_ROPE"]["recommended_reps"] == "16 phút"


def test_model_c_smart_overload_increments_by_equipment_and_isolation():
    from datetime import date
    from app.db.seed_catalog_and_exercises import EXERCISES_SEED
    from app.services.ai_readiness_ml import (
        NON_WEIGHTED_EQUIPMENT,
        ReadinessMlService,
        compute_overload_step_kg,
        round_deload_weight_kg,
    )
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        ReadinessFeatures12,
        empty_fatigue_map,
    )

    # Missed isolations fixed: STRAIGHT_ARM_CABLE_PULLDOWN & CABLE_CRUNCH
    assert compute_overload_step_kg("STRAIGHT_ARM_CABLE_PULLDOWN", "CABLE", ["Mat_Muscle_Back_Lats"], 15.0) == 1.0
    assert compute_overload_step_kg("STRAIGHT_ARM_CABLE_PULLDOWN", "CABLE", ["Mat_Muscle_Back_Lats"], 20.0) == 2.5
    assert compute_overload_step_kg("CABLE_CRUNCH", "CABLE", ["Mat_Muscle_Abs_Core"], 15.0) == 1.0
    assert compute_overload_step_kg("CABLE_CRUNCH", "CABLE", ["Mat_Muscle_Abs_Core"], 25.0) == 2.5

    # Zero phantom +1.5 kg across all 60 weighted seeded exercises and zero .5 steps for Dumbbell
    checked_weighted = 0
    for ex in EXERCISES_SEED:
        eq = str(ex.get("equipment_type") or "").upper()
        if eq in NON_WEIGHTED_EQUIPMENT:
            continue
        checked_weighted += 1
        pm = list(ex.get("primary_muscles") or [])
        for w in (6.0, 10.0, 15.0, 16.0, 20.0, 25.0, 30.0, 40.0, 50.0, 60.0, 100.0, 160.0):
            step = compute_overload_step_kg(ex["code"], eq, pm, w)
            assert step != 1.5, (ex["code"], eq, w, step)
            if eq == "DUMBBELL":
                assert step in (1.0, 2.0), (ex["code"], eq, w, step)
    assert checked_weighted == 60

    # Dumbbell metric rack
    assert compute_overload_step_kg("DUMBBELL_LATERAL_RAISE", "DUMBBELL", ["Mat_Muscle_Shoulders"], 6.0) == 1.0
    assert compute_overload_step_kg("DUMBBELL_LATERAL_RAISE", "DUMBBELL", ["Mat_Muscle_Shoulders"], 12.0) == 1.0
    assert compute_overload_step_kg("INCLINE_DUMBBELL_PRESS", "DUMBBELL", ["Mat_Muscle_Chest"], 20.0) == 2.0
    assert compute_overload_step_kg("INCLINE_DUMBBELL_PRESS", "DUMBBELL", ["Mat_Muscle_Chest"], 30.0) == 2.0
    assert compute_overload_step_kg("GOBLET_SQUAT", "DUMBBELL", ["Mat_Muscle_Quads"], 20.0) == 2.0
    assert compute_overload_step_kg("BULGARIAN_SPLIT_SQUAT", "DUMBBELL", ["Mat_Muscle_Quads"], 16.0) == 2.0
    assert compute_overload_step_kg("DUMBBELL_HAMMER_CURL", "DUMBBELL", ["Mat_Muscle_Biceps"], 24.0) == 2.0

    # Kettlebell rack
    assert compute_overload_step_kg("KETTLEBELL_SWING", "KETTLEBELL", ["Mat_Muscle_Glutes"], 16.0) == 2.0
    assert compute_overload_step_kg("KETTLEBELL_SWING", "KETTLEBELL", ["Mat_Muscle_Glutes"], 20.0) == 4.0

    # Barbell symmetric plates & safe thresholds
    assert compute_overload_step_kg("BARBELL_BICEP_CURL", "BARBELL", ["Mat_Muscle_Biceps"], 20.0) == 1.0
    assert compute_overload_step_kg("BARBELL_BICEP_CURL", "BARBELL", ["Mat_Muscle_Biceps"], 25.0) == 2.5
    assert compute_overload_step_kg("BARBELL_OVERHEAD_PRESS", "BARBELL", ["Mat_Muscle_Shoulders"], 20.0) == 1.0
    assert compute_overload_step_kg("BARBELL_OVERHEAD_PRESS", "BARBELL", ["Mat_Muscle_Shoulders"], 30.0) == 2.5
    assert compute_overload_step_kg("BARBELL_SQUAT", "BARBELL", ["Mat_Muscle_Quads"], 40.0) == 2.5
    assert compute_overload_step_kg("BARBELL_SQUAT", "BARBELL", ["Mat_Muscle_Quads"], 50.0) == 2.5
    assert compute_overload_step_kg("BARBELL_SQUAT", "BARBELL", ["Mat_Muscle_Quads"], 60.0) == 5.0
    assert compute_overload_step_kg("BARBELL_SQUAT", "BARBELL", ["Mat_Muscle_Quads"], 95.0) == 5.0
    assert compute_overload_step_kg("BARBELL_BENCH_PRESS", "BARBELL", ["Mat_Muscle_Chest"], 70.0) == 2.5

    # Cable / Machine
    assert compute_overload_step_kg("CABLE_GLUTE_KICKBACK", "CABLE", ["Mat_Muscle_Glutes"], 10.0) == 1.0
    assert compute_overload_step_kg("CABLE_FACE_PULL", "CABLE", ["Mat_Muscle_Shoulders"], 25.0) == 2.5
    assert compute_overload_step_kg("LEG_EXTENSION", "MACHINE", ["Mat_Muscle_Quads"], 40.0) == 2.5
    assert compute_overload_step_kg("LEG_PRESS", "MACHINE", ["Mat_Muscle_Quads"], 50.0) == 2.5
    assert compute_overload_step_kg("LEG_PRESS", "MACHINE", ["Mat_Muscle_Quads"], 120.0) == 5.0
    assert compute_overload_step_kg("LEG_PRESS", "MACHINE", ["Mat_Muscle_Quads"], 160.0) == 10.0

    ex_contexts = [
        ExerciseHistoryContext(
            exercise_code="DUMBBELL_LATERAL_RAISE", exercise_name_vi="Nâng vai ngang",
            primary_muscles=["Mat_Muscle_Shoulders"], equipment_type="DUMBBELL",
            target_rep_min=10, target_rep_max=12, last_weight_kg=6.0,
            last_avg_reps=12.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
        ),
        ExerciseHistoryContext(
            exercise_code="CABLE_GLUTE_KICKBACK", exercise_name_vi="Đá mông cáp",
            primary_muscles=["Mat_Muscle_Glutes"], equipment_type="CABLE",
            target_rep_min=10, target_rep_max=12, last_weight_kg=10.0,
            last_avg_reps=12.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
        ),
        ExerciseHistoryContext(
            exercise_code="BULGARIAN_SPLIT_SQUAT", exercise_name_vi="Bulgarian Split Squat",
            primary_muscles=["Mat_Muscle_Quads"], equipment_type="DUMBBELL",
            target_rep_min=8, target_rep_max=12, last_weight_kg=16.0,
            last_avg_reps=12.0, last_avg_rpe=7.8, last_session_hit_target_reps=True,
        ),
        ExerciseHistoryContext(
            exercise_code="BARBELL_SQUAT", exercise_name_vi="Squat tạ đòn",
            primary_muscles=["Mat_Muscle_Quads"], equipment_type="BARBELL",
            target_rep_min=6, target_rep_max=8, last_weight_kg=95.0,
            last_avg_reps=8.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
        ),
        ExerciseHistoryContext(
            exercise_code="INCLINE_DUMBBELL_PRESS", exercise_name_vi="Đẩy ngực trên tạ đơn",
            primary_muscles=["Mat_Muscle_Chest"], equipment_type="DUMBBELL",
            target_rep_min=8, target_rep_max=12, last_weight_kg=20.0,
            last_avg_reps=12.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
        ),
        ExerciseHistoryContext(
            exercise_code="KETTLEBELL_SWING", exercise_name_vi="Vung tạ ấm",
            primary_muscles=["Mat_Muscle_Glutes"], equipment_type="KETTLEBELL",
            target_rep_min=12, target_rep_max=15, last_weight_kg=20.0,
            last_avg_reps=15.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
        ),
        ExerciseHistoryContext(
            exercise_code="LEG_PRESS", exercise_name_vi="Đạp đùi máy",
            primary_muscles=["Mat_Muscle_Quads"], equipment_type="MACHINE",
            target_rep_min=8, target_rep_max=12, last_weight_kg=160.0,
            last_avg_reps=12.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
        ),
    ]
    ctx = ExtractedReadinessContext(
        user_id="smart-step", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=14, completed_workouts_28d=8,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=ex_contexts,
    )
    recs = {r["exercise_code"]: r for r in ReadinessMlService().build_weight_recommendations(ctx, 88.0)}
    assert recs["DUMBBELL_LATERAL_RAISE"]["recommended_weight_kg"] == 7.0
    assert recs["CABLE_GLUTE_KICKBACK"]["recommended_weight_kg"] == 11.0
    assert recs["BULGARIAN_SPLIT_SQUAT"]["recommended_weight_kg"] == 18.0
    assert recs["BARBELL_SQUAT"]["recommended_weight_kg"] == 100.0
    assert recs["INCLINE_DUMBBELL_PRESS"]["recommended_weight_kg"] == 22.0
    assert recs["KETTLEBELL_SWING"]["recommended_weight_kg"] == 24.0
    assert recs["LEG_PRESS"]["recommended_weight_kg"] == 170.0


def test_model_c_no_weight_history_starter_guidance():
    from datetime import date
    from app.services.ai_readiness_ml import ReadinessMlService
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        ReadinessFeatures12,
        empty_fatigue_map,
    )

    ex = ExerciseHistoryContext(
        exercise_code="INCLINE_DUMBBELL_PRESS",
        exercise_name_vi="Đẩy ngực trên tạ đơn",
        primary_muscles=["Mat_Muscle_Chest"],
        equipment_type="DUMBBELL",
        target_rep_min=8,
        target_rep_max=12,
        last_weight_kg=None,
        last_avg_reps=None,
        last_avg_rpe=None,
        last_session_hit_target_reps=False,
    )
    svc = ReadinessMlService()

    # MAINTAIN path (no history -> starter weight guidance, no awkward "Duy trì mức tạ")
    ctx_ok = ExtractedReadinessContext(
        user_id="no-hist", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=7, completed_workouts_28d=4,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=[ex],
    )
    rec_ok = svc.build_weight_recommendations(ctx_ok, 85.0)[0]
    assert rec_ok["action"] == "MAINTAIN"
    assert rec_ok["recommended_weight_kg"] == 0.0
    assert "khởi điểm" in rec_ok["reason"].lower()
    assert "duy trì" not in rec_ok["reason"].lower()

    # DELOAD path (no history -> light RPE 5-6 guidance, no "giảm 12.5%")
    ctx_lo = ExtractedReadinessContext(
        user_id="no-hist-lo", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=7, completed_workouts_28d=4,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.7, target_muscle_fatigue_raw=0.75),
        muscle_fatigue_map={k: 0.75 for k in empty_fatigue_map()},
        exercise_contexts=[ex],
    )
    rec_lo = svc.build_weight_recommendations(ctx_lo, 40.0)[0]
    assert rec_lo["action"] == "DELOAD"
    assert rec_lo["recommended_weight_kg"] == 0.0
    assert "chưa có lịch sử" in rec_lo["reason"].lower()
    assert "12.5%" not in rec_lo["reason"]


def test_model_c_double_progression_and_consecutive_plateau_deload():
    import asyncio
    import uuid
    from datetime import date, datetime, timedelta, timezone
    from app.models.entities import DailyHealthLog, Exercise, RoutineExercise, WorkoutRoutine, WorkoutSession, WorkoutSet
    from app.services.ai_readiness_ml import ReadinessMlService
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        FeatureExtractor,
        ReadinessFeatures12,
        empty_fatigue_map,
    )

    svc = ReadinessMlService()
    # 1) Double Progression: hit rep_min (8) in 8-12 range at RPE 8.0 -> MAINTAIN & push reps 9-12!
    ex_dp = ExerciseHistoryContext(
        exercise_code="BARBELL_BENCH_PRESS", exercise_name_vi="Đẩy ngực tạ đòn",
        primary_muscles=["Mat_Muscle_Chest"], equipment_type="BARBELL",
        target_rep_min=8, target_rep_max=12, last_weight_kg=60.0,
        last_avg_reps=8.0, last_avg_rpe=8.0, last_session_hit_target_reps=True,
    )
    # Control: hit rep_min (8) at EASY RPE 7.5 -> ready to INCREASE!
    ex_easy = ExerciseHistoryContext(
        exercise_code="BARBELL_BENT_OVER_ROW", exercise_name_vi="Kéo xô tạ đòn",
        primary_muscles=["Mat_Muscle_Back_Lats"], equipment_type="BARBELL",
        target_rep_min=8, target_rep_max=12, last_weight_kg=60.0,
        last_avg_reps=8.0, last_avg_rpe=7.5, last_session_hit_target_reps=True,
    )
    # Control: hit rep_max (12) at RPE 8.0 -> ready to INCREASE!
    ex_top = ExerciseHistoryContext(
        exercise_code="MACHINE_CHEST_PRESS", exercise_name_vi="Đẩy ngực máy",
        primary_muscles=["Mat_Muscle_Chest"], equipment_type="MACHINE",
        target_rep_min=8, target_rep_max=12, last_weight_kg=60.0,
        last_avg_reps=12.0, last_avg_rpe=8.0, last_session_hit_target_reps=True,
    )
    ctx_dp = ExtractedReadinessContext(
        user_id="dp-test", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=14, completed_workouts_28d=8,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=[ex_dp, ex_easy, ex_top],
    )
    recs_dp = {r["exercise_code"]: r for r in svc.build_weight_recommendations(ctx_dp, 88.0)}
    assert recs_dp["BARBELL_BENCH_PRESS"]["action"] == "MAINTAIN"
    assert recs_dp["BARBELL_BENCH_PRESS"]["recommended_weight_kg"] == 60.0
    assert recs_dp["BARBELL_BENCH_PRESS"]["recommended_reps"] == "9-12"
    assert "Double Progression" in recs_dp["BARBELL_BENCH_PRESS"]["reason"]
    assert recs_dp["BARBELL_BENT_OVER_ROW"]["action"] == "INCREASE"
    assert recs_dp["BARBELL_BENT_OVER_ROW"]["recommended_weight_kg"] == 62.5
    assert recs_dp["MACHINE_CHEST_PRESS"]["action"] == "INCREASE"
    assert recs_dp["MACHINE_CHEST_PRESS"]["recommended_weight_kg"] == 62.5

    # 2) End-to-end consecutive struggle (2 sessions failing reps / RPE 9.5) -> local -10% DELOAD even at readiness 85!
    user = _make_demo_user()
    now = datetime.now(timezone.utc)
    today = now.date()
    ex_stall = Exercise(
        id=uuid.uuid4(), code="BARBELL_OVERHEAD_PRESS", name_vi="Đẩy vai tạ đòn", name_en="OHP",
        equipment_type="BARBELL", primary_muscles=["Mat_Muscle_Shoulders"],
        secondary_muscles=["Mat_Muscle_Triceps"], stabilizer_muscles=["Mat_Muscle_Abs_Core"],
        model_3d_glb_url="clips/ohp.glb", asset_checksum="o1",
    )
    ex_plat = Exercise(
        id=uuid.uuid4(), code="BARBELL_BENT_OVER_ROW", name_vi="Kéo xô tạ đòn", name_en="Row",
        equipment_type="BARBELL", primary_muscles=["Mat_Muscle_Back_Lats"],
        secondary_muscles=["Mat_Muscle_Biceps"], stabilizer_muscles=[],
        model_3d_glb_url="clips/row.glb", asset_checksum="r1",
    )
    sessions = []
    sets = []
    # 2 consecutive struggle sessions on OHP (6/8 reps, RPE 9.5 @ 50 kg)
    for h_ago in (96, 48):
        sid = uuid.uuid4()
        sessions.append(WorkoutSession(
            id=sid, user_id=user.id, session_title="OHP",
            started_at=now - timedelta(hours=h_ago + 1), completed_at=now - timedelta(hours=h_ago),
            duration_seconds=3600, total_volume_kg=900.0, status="COMPLETED",
        ))
        for s_i in range(3):
            sets.append(WorkoutSet(
                id=uuid.uuid4(), session_id=sid, exercise_id=ex_stall.id,
                set_number=s_i + 1, set_type="NORMAL", weight_kg=50.0, reps=6, rpe=9.5,
                completed_at=now - timedelta(hours=h_ago),
            ))
    # 3-session heavy plateau on Row (identical 60 kg, non-increasing reps 9->8->8, latest 2 RPE 8.6 >= 8.5)
    for h_ago, r_val, rpe_val in ((144, 9, 8.0), (96, 8, 8.6), (48, 8, 8.7)):
        sid = uuid.uuid4()
        sessions.append(WorkoutSession(
            id=sid, user_id=user.id, session_title="Row",
            started_at=now - timedelta(hours=h_ago + 1), completed_at=now - timedelta(hours=h_ago),
            duration_seconds=3600, total_volume_kg=1440.0, status="COMPLETED",
        ))
        for s_i in range(3):
            sets.append(WorkoutSet(
                id=uuid.uuid4(), session_id=sid, exercise_id=ex_plat.id,
                set_number=s_i + 1, set_type="NORMAL", weight_kg=60.0, reps=r_val, rpe=rpe_val,
                completed_at=now - timedelta(hours=h_ago),
            ))
    daily = [
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=today - timedelta(days=i),
            steps_count=8500, water_ml=2500, target_water_ml=2500, sleep_hours=8.0,
        )
        for i in range(6)
    ]
    routine = WorkoutRoutine(
        id=uuid.uuid4(), user_id=user.id, name="Upper",
        split_type="CUSTOM", scheduled_weekdays=[today.isoweekday()], is_template=False,
    )
    re_list = [
        RoutineExercise(id=uuid.uuid4(), routine_id=routine.id, exercise_id=ex_stall.id, order_index=0, target_sets=3, target_rep_min=8, target_rep_max=10),
        RoutineExercise(id=uuid.uuid4(), routine_id=routine.id, exercise_id=ex_plat.id, order_index=1, target_sets=3, target_rep_min=8, target_rep_max=10),
    ]
    fake_db = _FakeReadinessAsyncSession(
        user=user, daily=daily, bio=[], meals=[],
        sessions=sessions, sets=sets, routines=[routine], routine_exercises=re_list,
        exercises=[ex_stall, ex_plat],
    )
    ctx_fe = asyncio.run(FeatureExtractor().extract_context(user.id, fake_db, user=user, now_utc=now))
    by_code = {ec.exercise_code: ec for ec in ctx_fe.exercise_contexts}
    assert by_code["BARBELL_OVERHEAD_PRESS"].consecutive_struggle_sessions == 2
    assert by_code["BARBELL_BENT_OVER_ROW"].consecutive_struggle_sessions == 2

    # High global readiness (85), low muscle fatigue (0.10) -> STILL triggers local -10% DELOAD!
    ctx_hi = ExtractedReadinessContext(
        user_id=str(user.id), target_date=today, is_new_user=False,
        history_days_count=10, completed_workouts_28d=5,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=ctx_fe.exercise_contexts,
    )
    recs_hi = {r["exercise_code"]: r for r in svc.build_weight_recommendations(ctx_hi, 85.0)}
    assert recs_hi["BARBELL_OVERHEAD_PRESS"]["action"] == "DELOAD"
    assert recs_hi["BARBELL_OVERHEAD_PRESS"]["recommended_weight_kg"] == 45.0  # -10% of 50 kg
    assert "2 buổi liên tiếp" in recs_hi["BARBELL_OVERHEAD_PRESS"]["reason"]
    assert recs_hi["BARBELL_BENT_OVER_ROW"]["action"] == "DELOAD"
    assert recs_hi["BARBELL_BENT_OVER_ROW"]["recommended_weight_kg"] == 54.0  # -10% of 60 kg


def test_model_c_ignores_unlogged_zero_sleep_partial_today_and_uses_vn_timezone():
    import asyncio
    import uuid
    from datetime import date, datetime, timedelta, timezone
    from app.models.entities import (
        BiometricLog,
        DailyHealthLog,
        Exercise,
        MealLog,
        RoutineExercise,
        WorkoutRoutine,
        WorkoutSession,
        WorkoutSet,
    )
    from app.services.feature_extractor import FeatureExtractor

    user = _make_demo_user()
    # 2026-12-29 22:30 UTC == 2026-12-30 05:30 ICT (UTC+7)
    now_utc = datetime(2026, 12, 29, 22, 30, tzinfo=timezone.utc)
    vn_today = date(2026, 12, 30)

    # Today has partial morning water/steps & default unlogged sleep_hours=0.0;
    # Yesterday (2026-12-29) intentionally missing -> must fallback to 2026-12-28 (2400 ml, 8200 steps)
    daily = [
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=vn_today,
            steps_count=300, water_ml=250, target_water_ml=2500, sleep_hours=0.0,
        ),
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=vn_today - timedelta(days=2),
            steps_count=8200, water_ml=2400, target_water_ml=2500, sleep_hours=7.8,
        ),
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=vn_today - timedelta(days=3),
            steps_count=7900, water_ml=2300, target_water_ml=2500, sleep_hours=7.6,
        ),
    ]
    bio = [
        BiometricLog(
            id=uuid.uuid4(), user_id=user.id, weight_kg=70.0, bmi=22.9,
            logged_date=vn_today - timedelta(days=1),
        )
    ]
    # 2 breakfast meals logged at 22:30 UTC (05:30 ICT on 2026-12-30) should bucket into same VN day
    meals = [
        MealLog(
            id=uuid.uuid4(), user_id=user.id, meal_type="BREAKFAST",
            total_calories=600.0, protein_g=40.0, carbs_g=70.0, fat_g=15.0,
            logged_at=now_utc,
        ),
        MealLog(
            id=uuid.uuid4(), user_id=user.id, meal_type="BREAKFAST",
            total_calories=400.0, protein_g=30.0, carbs_g=40.0, fat_g=10.0,
            logged_at=now_utc - timedelta(minutes=10),
        ),
    ]
    ex_vn = Exercise(
        id=uuid.uuid4(), code="BARBELL_BENCH_PRESS", name_vi="Đẩy ngực tạ đòn", name_en="Bench",
        equipment_type="BARBELL", primary_muscles=["Mat_Muscle_Chest"],
        secondary_muscles=["Mat_Muscle_Triceps"], stabilizer_muscles=[],
        model_3d_glb_url="clips/bench.glb", asset_checksum="b1",
    )
    ex_other = Exercise(
        id=uuid.uuid4(), code="BARBELL_SQUAT", name_vi="Squat tạ đòn", name_en="Squat",
        equipment_type="BARBELL", primary_muscles=["Mat_Muscle_Quads"],
        secondary_muscles=[], stabilizer_muscles=[],
        model_3d_glb_url="clips/squat.glb", asset_checksum="s1",
    )
    sid = uuid.uuid4()
    sessions = [
        WorkoutSession(
            id=sid, user_id=user.id, session_title="Bench",
            started_at=now_utc - timedelta(hours=36), completed_at=now_utc - timedelta(hours=35),
            duration_seconds=3600, total_volume_kg=1800.0, status="COMPLETED",
        )
    ]
    sets = [
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid, exercise_id=ex_vn.id,
            set_number=1, set_type="NORMAL", weight_kg=60.0, reps=10, rpe=7.5,
            completed_at=now_utc - timedelta(hours=35),
        )
    ]
    # Routine scheduled for VN today (Wednesday 2026-12-30 -> isoweekday=3) vs UTC day (Tuesday=2)
    r_vn = WorkoutRoutine(
        id=uuid.uuid4(), user_id=user.id, name="VN Wed Bench",
        split_type="CUSTOM", scheduled_weekdays=[vn_today.isoweekday()], is_template=False,
    )
    r_utc = WorkoutRoutine(
        id=uuid.uuid4(), user_id=user.id, name="UTC Tue Squat",
        split_type="CUSTOM", scheduled_weekdays=[(vn_today - timedelta(days=1)).isoweekday()], is_template=False,
    )
    re_list = [
        RoutineExercise(id=uuid.uuid4(), routine_id=r_vn.id, exercise_id=ex_vn.id, order_index=0, target_sets=3, target_rep_min=8, target_rep_max=10),
        RoutineExercise(id=uuid.uuid4(), routine_id=r_utc.id, exercise_id=ex_other.id, order_index=0, target_sets=3, target_rep_min=6, target_rep_max=8),
    ]
    fake_db = _FakeReadinessAsyncSession(
        user=user, daily=daily, bio=bio, meals=meals,
        sessions=sessions, sets=sets, routines=[r_utc, r_vn], routine_exercises=re_list,
        exercises=[ex_vn, ex_other],
    )
    ctx = asyncio.run(FeatureExtractor().extract_context(user.id, fake_db, user=user, now_utc=now_utc))
    assert ctx.target_date == vn_today
    assert ctx.features.sleep_hours_last_night == pytest.approx(7.8, abs=1e-3)
    assert ctx.features.sleep_avg_3d == pytest.approx(7.7, abs=1e-3)
    assert ctx.features.hydration_ratio_yesterday == pytest.approx(2400.0 / 2500.0, abs=1e-3)
    assert ctx.features.steps_ratio_yesterday == pytest.approx(8200.0 / 8000.0, abs=1e-3)
    assert ctx.features.protein_compliance_3d == pytest.approx(70.0 / 140.0, abs=1e-3)
    assert ctx.exercise_contexts[0].exercise_code == "BARBELL_BENCH_PRESS"


def test_model_c_insights_cover_hydration_calories_and_plateau_warnings():
    from datetime import date
    from app.services.ai_readiness_ml import ReadinessMlService
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        ReadinessFeatures12,
        empty_fatigue_map,
    )

    svc = ReadinessMlService()
    stalled = [
        ExerciseHistoryContext(
            exercise_code="BARBELL_OVERHEAD_PRESS", exercise_name_vi="Đẩy vai tạ đòn",
            primary_muscles=["Mat_Muscle_Shoulders"], equipment_type="BARBELL",
            consecutive_struggle_sessions=2,
        ),
        ExerciseHistoryContext(
            exercise_code="BARBELL_BENT_OVER_ROW", exercise_name_vi="Kéo xô tạ đòn",
            primary_muscles=["Mat_Muscle_Back_Lats"], equipment_type="BARBELL",
            consecutive_struggle_sessions=3,
        ),
        ExerciseHistoryContext(
            exercise_code="BARBELL_BENCH_PRESS", exercise_name_vi="Đẩy ngực tạ đòn",
            primary_muscles=["Mat_Muscle_Chest"], equipment_type="BARBELL",
            consecutive_struggle_sessions=2,
        ),
    ]
    ctx_def = ExtractedReadinessContext(
        user_id="ins-def", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=10, completed_workouts_28d=6,
        features=ReadinessFeatures12(
            sleep_hours_last_night=7.5, sleep_avg_3d=7.5, protein_compliance_3d=0.95,
            hydration_ratio_yesterday=0.60, calorie_balance_ratio_3d=0.72,
            acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10,
        ),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=stalled,
    )
    ins_def = " | ".join(svc.build_insights(ctx_def, 76.0, "READY"))
    assert "60%" in ins_def and "nước" in ins_def.lower()
    assert "72%" in ins_def and "năng lượng" in ins_def.lower()
    assert "Đẩy vai tạ đòn" in ins_def and "(+1 bài khác)" in ins_def

    ctx_sur = ExtractedReadinessContext(
        user_id="ins-sur", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=10, completed_workouts_28d=6,
        features=ReadinessFeatures12(
            sleep_hours_last_night=7.5, sleep_avg_3d=7.5, protein_compliance_3d=0.95,
            hydration_ratio_yesterday=0.95, calorie_balance_ratio_3d=1.42,
            acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.10,
        ),
        muscle_fatigue_map={k: 0.10 for k in empty_fatigue_map()},
        exercise_contexts=[],
    )
    ins_sur = " | ".join(svc.build_insights(ctx_sur, 80.0, "READY"))
    assert "142%" in ins_sur and "cao" in ins_sur.lower()


def test_model_c_secondary_fatigue_guard_deload_rack_rounding_and_drop_set_filter():
    import asyncio
    import uuid
    from datetime import date, datetime, timedelta, timezone
    from app.models.entities import (
        DailyHealthLog,
        Exercise,
        RoutineExercise,
        WorkoutRoutine,
        WorkoutSession,
        WorkoutSet,
    )
    from app.services.ai_readiness_ml import ReadinessMlService, round_deload_weight_kg
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        FeatureExtractor,
        ReadinessFeatures12,
        empty_fatigue_map,
    )

    # 1) Rack-accurate DELOAD rounding
    assert round_deload_weight_kg(20.0, 0.875, "DUMBBELL") == 18.0
    assert round_deload_weight_kg(10.0, 0.875, "DUMBBELL") == 9.0
    assert round_deload_weight_kg(24.0, 0.875, "KETTLEBELL") == 20.0
    assert round_deload_weight_kg(20.0, 0.875, "KETTLEBELL") == 18.0
    assert round_deload_weight_kg(60.0, 0.875, "BARBELL") == 52.5

    # 2) Secondary-muscle fatigue guard & natural wording when last_avg_rpe is None
    svc = ReadinessMlService()
    f_map = empty_fatigue_map()
    f_map["Mat_Muscle_Chest"] = 0.05
    f_map["Mat_Muscle_Triceps"] = 0.80  # red fatigue on secondary muscle!
    f_map["Mat_Muscle_Quads"] = 0.05
    ex_sec = ExerciseHistoryContext(
        exercise_code="BARBELL_BENCH_PRESS", exercise_name_vi="Đẩy ngực tạ đòn",
        primary_muscles=["Mat_Muscle_Chest"],
        secondary_muscles=["Mat_Muscle_Triceps"],
        equipment_type="BARBELL", target_rep_min=8, target_rep_max=10,
        last_weight_kg=70.0, last_avg_reps=10.0, last_avg_rpe=None,
        last_session_hit_target_reps=True,
    )
    ex_no_rpe = ExerciseHistoryContext(
        exercise_code="BARBELL_SQUAT", exercise_name_vi="Squat tạ đòn",
        primary_muscles=["Mat_Muscle_Quads"], secondary_muscles=[],
        equipment_type="BARBELL", target_rep_min=6, target_rep_max=8,
        last_weight_kg=95.0, last_avg_reps=8.0, last_avg_rpe=None,
        last_session_hit_target_reps=True,
    )
    ctx_sec = ExtractedReadinessContext(
        user_id="sec-guard", target_date=date(2026, 12, 30), is_new_user=False,
        history_days_count=10, completed_workouts_28d=6,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.05),
        muscle_fatigue_map=f_map,
        exercise_contexts=[ex_sec, ex_no_rpe],
    )
    recs = {r["exercise_code"]: r for r in svc.build_weight_recommendations(ctx_sec, 88.0)}
    assert recs["BARBELL_BENCH_PRESS"]["action"] == "MAINTAIN"
    assert recs["BARBELL_BENCH_PRESS"]["recommended_weight_kg"] == 70.0
    assert "Tay sau" in recs["BARBELL_BENCH_PRESS"]["reason"]
    assert "cơ phụ" in recs["BARBELL_BENCH_PRESS"]["reason"].lower()

    assert recs["BARBELL_SQUAT"]["action"] == "INCREASE"
    assert recs["BARBELL_SQUAT"]["recommended_weight_kg"] == 100.0
    assert "rpe ổn định" not in recs["BARBELL_SQUAT"]["reason"].lower()

    # 3) DROP_SET filtering: keeps fatigue contribution but does not inflate reps for Double Progression
    user = _make_demo_user()
    now_utc = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)
    today_vn = now_utc.astimezone(timezone(timedelta(hours=7))).date()
    ex_bench = Exercise(
        id=uuid.uuid4(), code="BARBELL_BENCH_PRESS", name_vi="Đẩy ngực tạ đòn", name_en="Bench",
        equipment_type="BARBELL", primary_muscles=["Mat_Muscle_Chest"],
        secondary_muscles=["Mat_Muscle_Triceps"], stabilizer_muscles=[],
        model_3d_glb_url="clips/bench.glb", asset_checksum="b2",
    )
    sid = uuid.uuid4()
    sessions = [
        WorkoutSession(
            id=sid, user_id=user.id, session_title="Bench + Drop",
            started_at=now_utc - timedelta(hours=25), completed_at=now_utc - timedelta(hours=24),
            duration_seconds=3600, total_volume_kg=2040.0, status="COMPLETED",
        )
    ]
    sets = [
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid, exercise_id=ex_bench.id,
            set_number=i + 1, set_type="NORMAL", weight_kg=60.0, reps=8, rpe=8.0,
            completed_at=now_utc - timedelta(hours=24),
        )
        for i in range(3)
    ]
    sets.append(
        WorkoutSet(
            id=uuid.uuid4(), session_id=sid, exercise_id=ex_bench.id,
            set_number=4, set_type="DROP_SET", weight_kg=40.0, reps=15, rpe=9.5,
            completed_at=now_utc - timedelta(hours=24),
        )
    )
    daily = [
        DailyHealthLog(
            id=uuid.uuid4(), user_id=user.id, log_date=today_vn - timedelta(days=i),
            steps_count=8000, water_ml=2500, target_water_ml=2500, sleep_hours=7.8,
        )
        for i in range(5)
    ]
    routine = WorkoutRoutine(
        id=uuid.uuid4(), user_id=user.id, name="Push",
        split_type="CUSTOM", scheduled_weekdays=[today_vn.isoweekday()], is_template=False,
    )
    re_list = [
        RoutineExercise(
            id=uuid.uuid4(), routine_id=routine.id, exercise_id=ex_bench.id,
            order_index=0, target_sets=3, target_rep_min=8, target_rep_max=12,
        )
    ]
    fake_db = _FakeReadinessAsyncSession(
        user=user, daily=daily, bio=[], meals=[],
        sessions=sessions, sets=sets, routines=[routine], routine_exercises=re_list,
        exercises=[ex_bench],
    )
    ctx_drop = asyncio.run(FeatureExtractor().extract_context(user.id, fake_db, user=user, now_utc=now_utc))
    ex_ctx = ctx_drop.exercise_contexts[0]
    assert ex_ctx.last_weight_kg == 60.0
    assert ex_ctx.last_avg_reps == pytest.approx(8.0, abs=1e-4)  # DROP_SET 15 reps excluded!
    assert ex_ctx.last_avg_rpe == pytest.approx(8.0, abs=1e-4)
    assert ex_ctx.consecutive_struggle_sessions == 0
    assert ctx_drop.muscle_fatigue_map["Mat_Muscle_Chest"] > 0.15  # fatigue still counted

    # With fresh muscles + high readiness, Double Progression keeps 60 kg and pushes 9-12 reps
    ctx_dp = ExtractedReadinessContext(
        user_id="dp-drop", target_date=today_vn, is_new_user=False,
        history_days_count=10, completed_workouts_28d=6,
        features=ReadinessFeatures12(acute_chronic_workload_ratio=1.0, target_muscle_fatigue_raw=0.05),
        muscle_fatigue_map={k: 0.05 for k in empty_fatigue_map()},
        exercise_contexts=[ex_ctx],
    )
    rec_dp = svc.build_weight_recommendations(ctx_dp, 88.0)[0]
    assert rec_dp["action"] == "MAINTAIN"
    assert rec_dp["recommended_weight_kg"] == 60.0
    assert rec_dp["recommended_reps"] == "9-12"


# --------------------------------------------------------------------------- #
# Kiem thu tich hop ONNX Runtime that (chay khi co file food_yolo_v1.onnx)
# --------------------------------------------------------------------------- #
def test_real_onnx_inference_end_to_end(client, monkeypatch):
    pytest.importorskip("onnxruntime")
    onnx_file = PROJECT_ROOT / "ai_models" / "weights" / "food_yolo_v1.onnx"
    if not onnx_file.is_file():
        pytest.skip("Chua dat food_yolo_v1.onnx vao backend/ai_models/weights/")

    manifest_path = PROJECT_ROOT / "ai_models" / "model_b_manifest.json"
    expected_version = (
        json.loads(manifest_path.read_text(encoding="utf-8")).get("model_version")
        if manifest_path.is_file()
        else "yolov8s-gymfood-v1.1"
    )

    real_svc = FoodYoloService()
    monkeypatch.setattr(client.ai_router, "get_food_service", lambda: real_svc)
    monkeypatch.setenv("VIGOR_FOOD_ALLOW_STUB", "0")

    # 0. Endpoint /food-model/info phan anh dung version & backend ONNX that
    info_resp = client.get("/api/v1/ai/food-model/info")
    assert info_resp.status_code == 200
    info_body = info_resp.json()
    assert info_body["available"] is True
    assert info_body["backend"] == "onnxruntime"
    assert info_body["model_version"] == expected_version

    # 1. Anh trang khong co do an -> tra mang rong + EMPTY_DISCLAIMER, khong crash
    blank_resp = _post(client, _png_bytes((320, 240), (245, 245, 245)))
    assert blank_resp.status_code == 200
    blank_body = blank_resp.json()
    assert blank_body["model_version"] == expected_version
    assert blank_body["disclaimer"]

    # 2. Anh mon an that tu tap test (uu tien model_b_v8 69 lop, fallback v7/v6/v5/v4/v3/v2)
    test_dir = next(
        (
            REPO_ROOT / "ai_research" / "datasets" / name / "images" / "test"
            for name in ("model_b_v13", "model_b_v12", "model_b_v11", "model_b_v10", "model_b_v9", "model_b_v8", "model_b_v7", "model_b_v6", "model_b_v5", "model_b_v4", "model_b_v3", "model_b_v2")
            if (REPO_ROOT / "ai_research" / "datasets" / name / "images" / "test").is_dir()
        ),
        REPO_ROOT / "ai_research" / "datasets" / "model_b_v2" / "images" / "test",
    )
    if test_dir.is_dir():
        test_imgs = sorted(test_dir.glob("*.jpg"))[:8]
        detected_any = False
        for img_path in test_imgs:
            resp = _post(client, img_path.read_bytes())
            assert resp.status_code == 200
            body = resp.json()
            assert body["inference_time_ms"] < 3000
            assert body["disclaimer"]
            if body["detected_items"]:
                detected_any = True
                item = body["detected_items"][0]
                x1, y1, x2, y2 = item["bbox_norm"]
                assert 0.0 <= x1 < x2 <= 1.0
                assert 0.0 <= y1 < y2 <= 1.0
                assert item["estimated_grams"] > 0
                assert item["calories"] >= 0
        assert detected_any, "Model ONNX khong phat hien duoc mon nao trong 5 anh test dau tien"


def test_detect_zoomout_closeup_maps_normalized_coordinates():
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    svc.conf = 0.30
    img = Image.new("RGB", (200, 200), (210, 210, 210))
    # 1.42x padding of 200 -> pad=284, ox=42, oy=42; inner [42..242] -> padded norm [42/284..242/284]
    calls = []

    def _fake_onnx(canvas):
        calls.append(canvas.size)
        return [Detection("CHIPS_POPCORN_SNACK", 0.72, (42 / 284.0, 56 / 284.0, 242 / 284.0, 228 / 284.0))]

    svc._detect_onnx = _fake_onnx
    out = svc._detect_zoomout_closeup(img)
    assert calls == [(284, 284)]
    assert len(out) == 1
    assert out[0].class_code == "CHIPS_POPCORN_SNACK"
    assert out[0].bbox_norm == pytest.approx((0.0, 14 / 200.0, 1.0, 186 / 200.0), abs=0.01)


def test_detect_peripheral_strips_finds_adjacent_snack_pack():
    from PIL import Image
    import numpy as np

    svc = FoodYoloService()
    svc._onnx_session = object()
    svc.conf = 0.30
    arr = np.random.default_rng(7).integers(20, 235, size=(240, 320, 3), dtype=np.uint8)
    img = Image.fromarray(arr, mode="RGB")

    d0 = Detection("CHIPS_POPCORN_SNACK", 0.65, (0.04, 0.35, 0.42, 0.75))
    svc._detect_onnx = lambda sub: [Detection("CHIPS_POPCORN_SNACK", 0.61, (0.15, 0.25, 0.80, 0.75))]

    out = svc._detect_peripheral_strips(img, [d0])
    assert len(out) == 2
    assert all(d.class_code == "CHIPS_POPCORN_SNACK" for d in out)
    assert out[1].bbox_norm[0] > 0.40


def test_detect_zoomout_closeup_rotates_horizontal_snack_pack():
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    svc.conf = 0.30
    img = Image.new("RGB", (300, 200), (210, 210, 210))

    def _fake_single_pass(im, pad_scale=1.42, min_conf=None):
        if im.size == (300, 200):
            return [Detection("WAFER_RICE_CRACKER", 0.58, (0.12, 0.15, 0.88, 0.85))]
        if im.size == (200, 300):
            return [
                Detection("CHIPS_POPCORN_SNACK", 0.74, (0.15, 0.12, 0.85, 0.88)),
                Detection("WAFER_RICE_CRACKER", 0.10, (0.15, 0.12, 0.85, 0.88)),
            ]
        return []

    svc._zoomout_single_pass = _fake_single_pass
    out = svc._detect_zoomout_closeup(img)
    assert len(out) == 1
    assert out[0].class_code == "CHIPS_POPCORN_SNACK"
    assert out[0].confidence == pytest.approx(0.74, abs=1e-4)
    assert out[0].bbox_norm == (0.12, 0.15, 0.88, 0.85)


def test_detect_dominant_lowconf_fallback_requires_clear_margin():
    from PIL import Image
    import numpy as np

    class _FakeSession:
        def __init__(self, raw):
            self._raw = raw

        def run(self, *_args, **_kwargs):
            return [self._raw]

    svc = FoodYoloService()
    svc._onnx_input_name = "images"
    svc._onnx_names = {0: "DRINK_BOTTLED_COFFEE", 1: "WHOLE_WHEAT_BREAD", 2: "APPLE"}
    svc.conf = 0.30
    svc.iou = 0.45
    svc.imgsz = 640
    img = Image.new("RGB", (240, 240), (230, 230, 230))

    # Case 1: Clear margin (top1=0.25 vs top2=0.03 <= 0.25*0.28) -> recovers item
    raw_clear = np.zeros((1, 7, 4), dtype=np.float32)
    raw_clear[0, :4, 0] = [320.0, 320.0, 160.0, 320.0]
    raw_clear[0, 4, 0] = 0.25
    raw_clear[0, 5, 0] = 0.03
    svc._onnx_session = _FakeSession(raw_clear)
    out_clear = svc._detect_dominant_lowconf_fallback(img)
    assert len(out_clear) == 1
    assert out_clear[0].class_code == "DRINK_BOTTLED_COFFEE"

    # Case 2: Ambiguous (top1=0.25 vs top2=0.15 > 0.25*0.28) -> stays empty
    raw_ambig = raw_clear.copy()
    raw_ambig[0, 5, 0] = 0.15
    svc._onnx_session = _FakeSession(raw_ambig)
    assert svc._detect_dominant_lowconf_fallback(img) == []


def test_v22_brand_aliases_and_single_piece_candy_portion():
    sys.path.insert(0, str(REPO_ROOT / "ai_research" / "model_b_food_yolo"))
    from food_classes import resolve_class  # noqa: E402

    assert resolve_class("abben bcaa") == "DRINK_ENERGY"
    assert resolve_class("kopiko") == "GUMMY_HARD_CANDY"
    assert resolve_class("chuối laba") == "BANANA"

    cat = {e["class_code"]: dict(e) for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}
    # Goi nho le (< 9% khung hinh): 5.0..14.0g (< 60 kcal)
    small_det = Detection("GUMMY_HARD_CANDY", 0.80, (0.30, 0.30, 0.48, 0.48))
    small_item = build_items([small_det], cat)[0]
    assert 5.0 <= small_item["estimated_grams"] <= 14.0
    assert small_item["calories"] < 60.0

    # Ca goi lon: giu nguyen clamp [0.75x, 1.30x] cua default_serving_g (35g -> 26.3..45.5g)
    bag_det = Detection("GUMMY_HARD_CANDY", 0.85, (0.15, 0.20, 0.85, 0.75))
    bag_item = build_items([bag_det], cat)[0]
    assert 26.3 <= bag_item["estimated_grams"] <= 45.5


def test_v23_snack_mungbean_and_mango_aliases_and_labels():
    sys.path.insert(0, str(REPO_ROOT / "ai_research" / "model_b_food_yolo"))
    from food_classes import resolve_class  # noqa: E402

    assert resolve_class("chikki") == "CHIPS_POPCORN_SNACK"
    assert resolve_class("banh dau xanh") == "BANH_PIA_TRUNG_THU"
    assert resolve_class("xoai xanh") == "MANGO"

    cat = {e["class_code"]: dict(e) for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}
    assert "Chikki" in cat["CHIPS_POPCORN_SNACK"]["name_vi"]
    assert "Bánh đậu xanh" in cat["BANH_PIA_TRUNG_THU"]["name_vi"]
    assert "Xoài xanh" in cat["MANGO"]["name_vi"]


def test_disambiguate_sideways_snack_foil_flips_horizontal_pouch_only():
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    img = Image.new("RGB", (320, 220), (205, 205, 205))
    d0 = Detection("CHOCOLATE_CANDY", 0.58, (0.15, 0.15, 0.85, 0.80))

    # Case 1: 90/270 rotation reveals clear CHIPS_POPCORN_SNACK without CHOCOLATE_CANDY -> flips
    svc._zoomout_single_pass = lambda im, pad_scale=1.35: (
        [Detection("CHIPS_POPCORN_SNACK", 0.80, (0.15, 0.15, 0.85, 0.85))]
        if im.size == (220, 320)
        else []
    )
    out_flipped = svc._disambiguate_sideways_snack_foil(img, [d0])
    assert len(out_flipped) == 1
    assert out_flipped[0].class_code == "CHIPS_POPCORN_SNACK"
    assert out_flipped[0].confidence == pytest.approx(0.80, abs=1e-4)
    assert out_flipped[0].bbox_norm == d0.bbox_norm


def test_disambiguate_sideways_snack_foil_keeps_true_chocolate():
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    img = Image.new("RGB", (320, 220), (205, 205, 205))
    d0 = Detection("CHOCOLATE_CANDY", 0.58, (0.15, 0.15, 0.85, 0.80))

    # Case 2: True chocolate bar stays CHOCOLATE_CANDY across 90/270 rotations -> keeps CHOCOLATE_CANDY
    svc._zoomout_single_pass = lambda im, pad_scale=1.35: [
        Detection("CHOCOLATE_CANDY", 0.65, (0.15, 0.15, 0.85, 0.85)),
        Detection("CHIPS_POPCORN_SNACK", 0.42, (0.15, 0.15, 0.85, 0.85)),
    ]
    out_kept = svc._disambiguate_sideways_snack_foil(img, [d0])
    assert out_kept == [d0]


def test_cup_beverage_portion_clamped_to_realistic_cup_range():
    from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED

    cat = {e["class_code"]: dict(e) for e in FOOD_CATALOG_SEED}
    for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG:
        cat.setdefault(e["class_code"], dict(e))

    for code in ("COFFEE_MILK_TEA", "FRUIT_JUICE_SMOOTHIE", "WHEY_SHAKE"):
        default_g = float(cat[code]["default_serving_g"])
        small = build_items([Detection(code, 0.88, (0.40, 0.40, 0.60, 0.60))], cat)[0]  # area=0.04
        large = build_items([Detection(code, 0.90, (0.04, 0.04, 0.96, 0.96))], cat)[0]  # area~0.85
        assert small["estimated_grams"] == round(default_g * 0.70, 1)
        assert large["estimated_grams"] == round(default_g * 1.45, 1)


def test_low_light_rescue_activates_only_for_dark_images():
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    svc.conf = 0.30
    calls = []

    def _fake_onnx(im):
        calls.append(im.size)
        return [Detection("COM_TAM_SUON", 0.56, (0.15, 0.15, 0.85, 0.85))]

    svc._detect_onnx = _fake_onnx

    bright = Image.new("RGB", (240, 240), (200, 200, 200))
    assert svc._detect_low_light_rescue(bright, []) == []
    assert calls == []

    dark = Image.new("RGB", (240, 240), (28, 26, 24))
    rescued = svc._detect_low_light_rescue(dark, [])
    assert len(rescued) == 1
    assert rescued[0].class_code == "COM_TAM_SUON"
    assert len(calls) == 1


def test_verify_closeup_lowconf_single_rescues_meal_box_and_skips_confident_or_drinks():
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    img = Image.new("RGB", (240, 240), (210, 210, 210))

    svc._zoomout_single_pass = lambda im, pad_scale=1.42: [
        Detection("WHITE_RICE", 0.50, (0.10, 0.10, 0.90, 0.90)),
        Detection("BBQ_GRILLED_MEAT", 0.44, (0.20, 0.25, 0.65, 0.70)),
    ]

    uncertain_box = [Detection("BANH_BAO", 0.32, (0.08, 0.08, 0.92, 0.92))]
    out_rescued = svc._verify_closeup_lowconf_single(img, uncertain_box)
    assert [d.class_code for d in out_rescued] == ["WHITE_RICE", "BBQ_GRILLED_MEAT"]

    confident_box = [Detection("BANH_BAO", 0.70, (0.08, 0.08, 0.92, 0.92))]
    assert svc._verify_closeup_lowconf_single(img, confident_box) == confident_box

    drink_box = [Detection("DRINK_MINERAL_WATER", 0.34, (0.08, 0.08, 0.92, 0.92))]
    assert svc._verify_closeup_lowconf_single(img, drink_box) == drink_box


def test_detect_peripheral_strips_rescues_second_dish_on_wide_tray():
    import numpy as np
    from PIL import Image

    svc = FoodYoloService()
    svc._onnx_session = object()
    svc.conf = 0.30
    arr = np.random.default_rng(11).integers(15, 245, size=(240, 320, 3), dtype=np.uint8)
    img = Image.fromarray(arr, mode="RGB")

    d0 = Detection("WHITE_RICE", 0.72, (0.04, 0.30, 0.42, 0.76))  # bw=0.38, right_gap=0.58
    svc._detect_onnx = lambda sub: [Detection("GRILLED_CHICKEN_BREAST", 0.55, (0.20, 0.25, 0.78, 0.78))]

    out = svc._detect_peripheral_strips(img, [d0])
    assert len(out) == 2
    assert out[0].class_code == "WHITE_RICE"
    assert out[1].class_code == "GRILLED_CHICKEN_BREAST"
    assert out[1].bbox_norm[0] > 0.40


def test_drink_ocr_brand_zero_sugar_and_volume_matching():
    from app.services.ai_drink_ocr import match_drink_label_text

    cls, brand, zero, vol = match_drink_label_text("ABBEN BCAA ENERGY 330ml")
    assert (cls, brand, zero, vol) == ("DRINK_ENERGY", "ABBEN", False, 330.0)

    cls, brand, zero, vol = match_drink_label_text("ENENGY STRAW")
    assert (cls, zero) == ("DRINK_ENERGY", False)

    cls, brand, zero, vol = match_drink_label_text("Milo Active Energy 180ml")
    assert (cls, brand, zero, vol) == ("DRINK_MILK_CARTON", "MILO", False, 180.0)

    cls, brand, zero, vol = match_drink_label_text("Cozy Tra Tac Mat Ong")
    assert (cls, brand, zero) == ("DRINK_BOTTLED_TEA", "COZY", False)

    # Critical: "KHONG DO" (Tra Xanh Khong Do) must NOT be flagged as zero_sugar!
    cls, brand, zero, vol = match_drink_label_text("TRA XANH KHONG DO 455ML")
    assert (cls, brand, zero, vol) == ("DRINK_BOTTLED_TEA", "KHONG DO", False, 455.0)

    cls, brand, zero, vol = match_drink_label_text("Coca-Cola Zero Sugar 1.5L")
    assert (cls, brand, zero, vol) == ("DRINK_COLA", "COCA-COLA", True, 1500.0)

    cls, brand, zero, vol = match_drink_label_text("AQUAFINA SODA 320ML")
    assert (cls, brand, zero, vol) == ("DRINK_CITRUS_SODA", "AQUAFINA SODA", False, 320.0)

    cls, brand, zero, vol = match_drink_label_text("AQUAFINA 1.5L")
    assert (cls, brand, zero, vol) == ("DRINK_MINERAL_WATER", "AQUAFINA", False, 1500.0)

    # Short unrelated noise must not trigger brand override
    assert match_drink_label_text("HI OK 12")[0] is None


def test_build_items_applies_ocr_volume_and_zero_sugar_override():
    cat = {e["class_code"]: dict(e) for e in food.EXTENDED_BEVERAGE_SNACK_CATALOG}

    det_zero = Detection(
        "DRINK_COLA",
        0.88,
        (0.25, 0.10, 0.75, 0.90),
        volume_ml_override=1500.0,
        zero_sugar=True,
    )
    item = build_items([det_zero], cat)[0]
    assert item["estimated_grams"] == 1500.0
    assert item["calories"] == 0.0
    assert item["carbs_g"] == 0.0
    assert item["calories_range_label"] == "0 kcal"
    assert "Không đường" in item["name_vi"]

    det_water = Detection(
        "DRINK_MINERAL_WATER",
        0.90,
        (0.25, 0.10, 0.75, 0.90),
        volume_ml_override=1500.0,
    )
    w_item = build_items([det_water], cat)[0]
    assert w_item["estimated_grams"] == 1500.0
    assert w_item["calories"] == 0.0


def test_drink_ocr_pure_numpy_connected_components_and_ctc_decode():
    import numpy as np
    from app.services.ai_drink_ocr import ctc_greedy_decode, extract_text_boxes_from_prob_map

    prob = np.zeros((64, 128), dtype=np.float32)
    prob[16:30, 20:70] = 0.85
    boxes = extract_text_boxes_from_prob_map(prob, orig_w=256, orig_h=128, scaled_w=128, scaled_h=64)
    assert len(boxes) == 1
    x1, y1, x2, y2, score = boxes[0]
    assert x1 < 40 and x2 > 140 and y1 < 32 and y2 > 60
    assert score >= 0.80

    # CTC: index 0=blank, 1='A', 2='B', 3='C' -> "ABBA"
    chars = ["A", "B", "C"]
    seq = np.zeros((1, 7, 4), dtype=np.float32)
    for t, idx in enumerate((1, 1, 0, 2, 2, 0, 1)):
        seq[0, t, idx] = 0.95
    decoded = ctc_greedy_decode(seq, chars)
    assert decoded[0][0] == "ABA"
    assert decoded[0][1] == pytest.approx(0.95, abs=1e-3)


def test_drink_ocr_disambiguation_hook_skips_non_drinks_and_overrides_bottle(monkeypatch):
    from PIL import Image
    from app.services import ai_drink_ocr as ocr_mod

    class _FakeOcr:
        available = True

        def __init__(self):
            self.calls = 0

        def read_label(self, _crop):
            self.calls += 1
            return ocr_mod.OcrLabelResult(
                lines=[("ABBEN", 0.99)],
                normalized_text="ABBEN",
                matched_class_code="DRINK_ENERGY",
                matched_brand="ABBEN",
                zero_sugar=False,
                volume_ml=330.0,
            )

    fake_ocr = _FakeOcr()
    monkeypatch.setattr(ocr_mod, "get_drink_ocr_service", lambda: fake_ocr)

    svc = FoodYoloService()
    img = Image.new("RGB", (300, 400), (220, 220, 220))
    dets = [
        Detection("WHITE_RICE", 0.85, (0.10, 0.20, 0.50, 0.80)),
        Detection("DRINK_MINERAL_WATER", 0.34, (0.55, 0.10, 0.90, 0.90)),
    ]
    out = svc._disambiguate_drinks_with_ocr(img, dets)
    assert fake_ocr.calls == 1
    assert out[0] == dets[0]
    assert out[1].class_code == "DRINK_ENERGY"
    assert out[1].confidence >= 0.72
    assert out[1].volume_ml_override == 330.0


def test_food_text_vietnamese_meal_and_units():
    from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED
    from app.services.ai_food_text import analyze_food_text
    from app.services.ai_food_yolo import EXTENDED_BEVERAGE_SNACK_CATALOG

    cat = {e["class_code"]: dict(e) for e in FOOD_CATALOG_SEED}
    for e in EXTENDED_BEVERAGE_SNACK_CATALOG:
        cat.setdefault(e["class_code"], dict(e))

    res = analyze_food_text(
        dish_name="Cơm gà tập gym",
        ingredients_text="200g cơm trắng, 150g ức gà áp chảo, 2 quả trứng luộc, 1 muỗng canh dầu ăn",
        base_catalog=cat,
    )
    assert res["model_version"] == "vn-nutrition-nlp-v1.0"
    assert res["unmatched_items"] == []
    codes = [it["class_code"] for it in res["detected_items"]]
    assert codes == ["WHITE_RICE", "GRILLED_CHICKEN_BREAST", "BOILED_EGG", "ING_COOKING_OIL"]
    grams = [it["estimated_grams"] for it in res["detected_items"]]
    assert grams == [200.0, 150.0, 100.0, 14.0]
    assert res["total_nutrition"]["calories"] == pytest.approx(260.0 + 247.5 + 155.0 + 123.8, abs=1.0)
    assert res["total_nutrition"]["protein_g"] > 60.0


def test_food_text_vn_drinks_brands_zero_sugar_and_khong_do_guard():
    from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED
    from app.services.ai_food_text import analyze_food_text
    from app.services.ai_food_yolo import EXTENDED_BEVERAGE_SNACK_CATALOG

    cat = {e["class_code"]: dict(e) for e in FOOD_CATALOG_SEED}
    for e in EXTENDED_BEVERAGE_SNACK_CATALOG:
        cat.setdefault(e["class_code"], dict(e))

    res = analyze_food_text(
        ingredients_text="1 chai Sting 330ml, 1 lon Coca Zero 330ml, 1 chai Trà Xanh Không Độ 455ml",
        base_catalog=cat,
    )
    items = res["detected_items"]
    assert len(items) == 3
    assert items[0]["class_code"] == "DRINK_ENERGY"
    assert items[0]["estimated_grams"] == 330.0
    assert items[0]["calories"] > 100.0

    assert items[1]["class_code"] == "DRINK_COLA"
    assert items[1]["estimated_grams"] == 330.0
    assert items[1]["calories"] == 0.0
    assert "Không đường" in items[1]["name_vi"]

    assert items[2]["class_code"] == "DRINK_BOTTLED_TEA"
    assert items[2]["estimated_grams"] == 455.0
    assert items[2]["calories"] > 50.0
    assert "Không đường" not in items[2]["name_vi"]


def test_food_text_dish_only_accentless_and_less_sugar():
    from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED
    from app.services.ai_food_text import analyze_food_text
    from app.services.ai_food_yolo import EXTENDED_BEVERAGE_SNACK_CATALOG

    cat = {e["class_code"]: dict(e) for e in FOOD_CATALOG_SEED}
    for e in EXTENDED_BEVERAGE_SNACK_CATALOG:
        cat.setdefault(e["class_code"], dict(e))

    reg = analyze_food_text(dish_name="tra sua 500ml", base_catalog=cat)
    less = analyze_food_text(dish_name="tra sua it duong 500ml", base_catalog=cat)
    assert reg["detected_items"][0]["class_code"] == "ING_MILK_TEA"
    assert less["detected_items"][0]["estimated_grams"] == 500.0
    assert "Ít đường" in less["detected_items"][0]["name_vi"]
    assert less["detected_items"][0]["calories"] < reg["detected_items"][0]["calories"]


def test_food_text_prevents_double_count_and_reports_unmatched():
    from app.db.seed_catalog_and_exercises import FOOD_CATALOG_SEED
    from app.services.ai_food_text import analyze_food_text
    from app.services.ai_food_yolo import EXTENDED_BEVERAGE_SNACK_CATALOG

    cat = {e["class_code"]: dict(e) for e in FOOD_CATALOG_SEED}
    for e in EXTENDED_BEVERAGE_SNACK_CATALOG:
        cat.setdefault(e["class_code"], dict(e))

    res = analyze_food_text(
        dish_name="Phở bò đặc biệt",
        ingredients_text="180g bánh phở tươi, 100g thịt bò nạc, món xyz bí mật",
        base_catalog=cat,
    )
    codes = [it["class_code"] for it in res["detected_items"]]
    assert "BEEF_PHO" not in codes
    assert codes == ["ING_RICE_NOODLES", "ING_BEEF_LEAN"]
    assert res["unmatched_items"] == ["món xyz bí mật"]
    assert "món xyz bí mật" in res["disclaimer"]


def test_food_text_api_endpoints_and_catalog_search():
    from fastapi.testclient import TestClient
    from app.db.session import get_db
    from app.main import app

    async def _no_db():
        yield None

    app.dependency_overrides[get_db] = _no_db
    try:
        client = TestClient(app)
        # Empty input -> 400
        r_empty = client.post("/api/v1/ai/food-analyze-text", json={"dish_name": "   "})
        assert r_empty.status_code == 400

        # Structured ingredients
        r_struct = client.post(
            "/api/v1/ai/food-analyze-text",
            json={
                "dish_name": "Bữa trưa tự chọn",
                "ingredients": [
                    {"class_code": "WHITE_RICE", "name": "Cơm trắng", "amount": 200, "unit": "g"},
                    {"class_code": "DRINK_ENERGY", "name": "Sting", "amount": 330, "unit": "ml"},
                ],
                "meal_type": "LUNCH",
            },
        )
        assert r_struct.status_code == 200
        body = r_struct.json()
        assert len(body["detected_items"]) == 2
        assert body["total_nutrition"]["calories"] > 350.0
        assert body["model_version"] == "vn-nutrition-nlp-v1.0"

        # Accentless search & brand search
        r_q1 = client.get("/api/v1/ai/food-catalog/search", params={"q": "uc ga"})
        assert r_q1.status_code == 200
        codes1 = [it["class_code"] for it in r_q1.json()["items"]]
        assert "GRILLED_CHICKEN_BREAST" in codes1
        assert all(it["unit_label"] in {"g", "ml"} for it in r_q1.json()["items"])

        r_q2 = client.get("/api/v1/ai/food-catalog/search", params={"q": "sting"})
        assert r_q2.status_code == 200
        assert r_q2.json()["items"][0]["class_code"] == "DRINK_ENERGY"
        assert r_q2.json()["items"][0]["unit_label"] == "ml"
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_model_c_aligned_f20_f21_thresholds_and_exercise_name_vi():
    from datetime import date
    from app.services.ai_readiness_ml import ReadinessMlService
    from app.services.feature_extractor import (
        ExerciseHistoryContext,
        ExtractedReadinessContext,
        ReadinessFeatures12,
        empty_fatigue_map,
    )

    svc = ReadinessMlService()
    ex = ExerciseHistoryContext(
        exercise_code="BARBELL_BENCH_PRESS",
        exercise_name_vi="Đẩy ngực ngang tạ đòn",
        primary_muscles=["Mat_Muscle_Chest"],
        equipment_type="BARBELL",
        target_rep_min=8,
        target_rep_max=12,
        last_weight_kg=70.0,
        last_avg_reps=12.0,
        last_avg_rpe=7.0,
        last_session_hit_target_reps=True,
    )

    def _ctx(score_acwr: float = 1.0, fatigue: float = 0.10):
        return ExtractedReadinessContext(
            user_id="u-align",
            target_date=date(2027, 1, 1),
            is_new_user=False,
            history_days_count=14,
            completed_workouts_28d=8,
            features=ReadinessFeatures12(
                acute_chronic_workload_ratio=score_acwr,
                target_muscle_fatigue_raw=fatigue,
            ),
            muscle_fatigue_map={k: fatigue for k in empty_fatigue_map()},
            exercise_contexts=[ex],
        )

    assert svc.classify_readiness_level(47.0) == "MODERATE"
    rec_47 = svc.build_weight_recommendations(_ctx(), 47.0)[0]
    assert rec_47["action"] == "MAINTAIN"
    assert rec_47["exercise_name_vi"] == "Đẩy ngực ngang tạ đòn"

    assert svc.classify_readiness_level(44.0) == "REST_RECOMMENDED"
    rec_44 = svc.build_weight_recommendations(_ctx(), 44.0)[0]
    assert rec_44["action"] == "DELOAD"

    assert svc.classify_readiness_level(76.0) == "READY"
    rec_76 = svc.build_weight_recommendations(_ctx(), 76.0)[0]
    assert rec_76["action"] == "INCREASE"


def test_drink_ocr_contrast_fallback_runs_only_when_first_pass_unmatched(monkeypatch):
    from PIL import Image
    from app.services.ai_drink_ocr import DrinkLabelOcrService, OcrLabelResult

    svc = DrinkLabelOcrService()
    monkeypatch.setattr(svc, "_ensure_loaded", lambda: True)
    img = Image.new("RGB", (120, 200), (210, 210, 210))

    # Case 1: pass 1 matches -> only 1 call
    calls_1 = []
    def _match_first(_crop, min_line_conf=0.50):
        calls_1.append(1)
        return OcrLabelResult(
            lines=[("ABBEN", 0.99)],
            normalized_text="ABBEN",
            matched_class_code="DRINK_ENERGY",
            matched_brand="ABBEN",
        )
    monkeypatch.setattr(svc, "_read_label_once", _match_first)
    out1 = svc.read_label(img)
    assert len(calls_1) == 1
    assert out1.matched_class_code == "DRINK_ENERGY"

    # Case 2: pass 1 misses -> contrast pass 2 rescues
    calls_2 = []
    def _match_second(_crop, min_line_conf=0.50):
        calls_2.append(1)
        if len(calls_2) == 1:
            return OcrLabelResult(lines=[], normalized_text="")
        return OcrLabelResult(
            lines=[("WARRIOR", 0.88)],
            normalized_text="WARRIOR",
            matched_class_code="DRINK_ENERGY",
            matched_brand="WARRIOR",
        )
    monkeypatch.setattr(svc, "_read_label_once", _match_second)
    out2 = svc.read_label(img)
    assert len(calls_2) == 2
    assert out2.matched_class_code == "DRINK_ENERGY"
    assert out2.matched_brand == "WARRIOR"



