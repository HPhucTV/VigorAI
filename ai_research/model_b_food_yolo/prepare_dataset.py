# [OWNER: M4] Loc, gop nhan, kiem tra va chia dataset YOLO cho AI Model B v1.0 (T-M4-01)
"""Bien cac dataset tai tu Roboflow Universe / Kaggle (dinh dang YOLO) thanh 1 dataset chuan.

Cac buoc: doc nhan -> gop ve 18 class_code (food_classes.py, hoac --map rieng tung bo) ->
bo bbox loi/lech chuan -> bo anh trung (SHA-1) -> gom cac ban augment cua cung 1 anh goc ->
chia 70/20/10 theo NHOM anh goc (co phan tang) -> ghi data.yaml + dataset_report.json.

Vi du:
    python prepare_dataset.py \\
        --src ../datasets/raw/pork-rice --src ../datasets/raw/rice-ii \\
        --map "pork-rice:egg=BOILED_EGG" \\
        --out ../datasets/model_b_v1

    python prepare_dataset.py --validate-only --out ../datasets/model_b_v1

--map "TEN_THU_MUC_NGUON:nhan nguon=CLASS_CODE" (lap lai nhieu lan). TEN_THU_MUC_NGUON la ten
thu muc cuoi cua --src (khong phan biet hoa thuong); dung "*" de ap cho moi nguon. --map uu
tien hon bang alias chung, nen cac nhan chung chung nhu `egg` chi gan cho dung bo ban da kiem tra.

Moi nguon la thu muc xuat YOLO (Roboflow "YOLOv8") co data.yaml (hoac classes.txt) va cac
thu muc images/labels theo bat ky bo cuc nao (train/valid/test hoac images/ + labels/).

Ban augment cua Roboflow co ten dang `<ten-goc>_jpg.rf.<ma>.jpg`. Script coi cac file cung
`<ten-goc>` la 1 nhom: ca nhom vao cung 1 tap (khong ro ri giua train va val/test), va o
val/test chi giu 1 anh moi nhom de do khong bi lech boi anh xoay/nhieu.

Chi dung thu vien chuan cua Python.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

from food_classes import CLASS_CODES, normalize_name, resolve_class

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLIT_RATIOS = (0.70, 0.20, 0.10)  # train / val / test
SPLIT_NAMES = ("train", "val", "test")
MIN_BOX_SIDE = 0.005  # canh bbox chuan hoa nho hon nguong nay coi la lech chuan
CLIP_TOLERANCE = 0.005  # cho phep tran bien toi da 0.5% roi cat ve [0, 1]
EDGE_TOL = 2e-6  # sai so lam tron khi ghi 6 chu so thap phan (khung cham sat mep anh bi lech ~5e-7)
MIN_CLASSES, MAX_CLASSES = 15, 180
SEP = "__"  # ngan cach <nguon>__<hash12>__<ten-goc> trong ten file dau ra


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-") or "src"


def group_key(stem: str) -> str:
    """Roboflow: `<ten>_jpg.rf.<ma>` -> `<ten>_jpg`; ten khac giu nguyen."""
    return stem.split(".rf.")[0]


def _long_path_str(abs_path: str) -> str:
    """Them tien to \\\\?\\ de Windows mo duoc duong dan > 260 ky tu."""
    if abs_path.startswith("\\\\?\\"):
        return abs_path
    if abs_path.startswith("\\\\"):  # UNC: \\\\server\\share -> \\\\?\\UNC\\server\\share
        return "\\\\?\\UNC\\" + abs_path[2:]
    return "\\\\?\\" + abs_path


def fs(path: Path) -> Path:
    """Dung cho moi thao tac doc file nguon: ten file Roboflow rat dai, vuot gioi han 260 ky tu
    cua Windows (khi do is_file() tra False va open() bao FileNotFoundError)."""
    if sys.platform != "win32":
        return path
    return Path(_long_path_str(os.path.abspath(path)))


# --------------------------------------------------------------------------- #
# --map
# --------------------------------------------------------------------------- #
def parse_map_args(values: list[str]) -> dict[str, dict[str, str]]:
    """'src:nhan=CLASS' -> {src_lower: {nhan_chuan_hoa: CLASS}}. Bao loi ro rang khi sai."""
    overrides: dict[str, dict[str, str]] = {}
    for raw in values:
        src, sep, rest = raw.partition(":")
        label, eq, code = rest.rpartition("=")
        src, label, code = src.strip(), label.strip(), code.strip()
        if not sep or not eq or not src or not label:
            raise SystemExit(f"[LOI] --map '{raw}' sai dinh dang, can dang 'thu-muc-nguon:nhan=CLASS_CODE'")
        if code not in CLASS_CODES:
            raise SystemExit(
                f"[LOI] --map '{raw}': '{code}' khong phai class_code hop le. Hop le: {', '.join(CLASS_CODES)}"
            )
        overrides.setdefault(src.lower(), {})[normalize_name(label)] = code
    return overrides


def resolve_label(src_name: str, label: str, overrides: dict[str, dict[str, str]]) -> str | None:
    norm = normalize_name(label)
    for key in (src_name.lower(), "*"):
        code = overrides.get(key, {}).get(norm)
        if code:
            return code
    return resolve_class(label)


# --------------------------------------------------------------------------- #
# Doc ten lop
# --------------------------------------------------------------------------- #
def parse_names(yaml_text: str) -> list[str]:
    """Doc khoa `names` cua data.yaml: dang list [..], danh sach '- x' hoac dict '0: x'."""
    lines = yaml_text.splitlines()
    for i, raw in enumerate(lines):
        if not raw.startswith("names:"):
            continue
        rest = raw[len("names:"):].strip()
        if rest.startswith("["):
            inner = rest.strip("[]")
            return [p.strip().strip("'\"") for p in inner.split(",") if p.strip()]
        items: dict[int, str] = {}
        seq: list[str] = []
        for line in lines[i + 1:]:
            if not line.strip():
                continue
            if not line.startswith((" ", "\t", "-")):
                break
            stripped = line.strip()
            if stripped.startswith("- "):
                seq.append(stripped[2:].strip().strip("'\""))
            elif ":" in stripped:
                key, _, value = stripped.partition(":")
                if key.strip().isdigit():
                    items[int(key)] = value.strip().strip("'\"")
        if seq:
            return seq
        if items:
            return [items[k] for k in sorted(items)]
    return []


def load_source_names(src: Path) -> list[str]:
    data_yaml = src / "data.yaml"
    if data_yaml.is_file():
        names = parse_names(data_yaml.read_text(encoding="utf-8"))
        if names:
            return names
    classes_txt = src / "classes.txt"
    if classes_txt.is_file():
        return [ln.strip() for ln in classes_txt.read_text(encoding="utf-8").splitlines() if ln.strip()]
    raise SystemExit(f"[LOI] {src}: khong tim thay data.yaml (khoa names) hoac classes.txt")


# --------------------------------------------------------------------------- #
# Nhan YOLO
# --------------------------------------------------------------------------- #
def label_path_for(image: Path) -> Path | None:
    parts = list(image.parts)
    if "images" in parts:
        idx = len(parts) - 1 - parts[::-1].index("images")
        candidate = Path(*parts[:idx], "labels", *parts[idx + 1:]).with_suffix(".txt")
        if fs(candidate).is_file():
            return candidate
    same_dir = image.with_suffix(".txt")
    return same_dir if fs(same_dir).is_file() else None


def _box_from_tokens(tokens: list[str]) -> tuple[float, float, float, float] | None:
    """5 token -> (xc, yc, w, h); nhieu hon 5 token (polygon) -> bbox bao quanh."""
    try:
        nums = [float(t) for t in tokens[1:]]
    except ValueError:
        return None
    if len(nums) == 4:
        return nums[0], nums[1], nums[2], nums[3]
    if len(nums) >= 6 and len(nums) % 2 == 0:
        xs, ys = nums[0::2], nums[1::2]
        x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
        return (x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1
    return None


def normalize_box(box: tuple[float, float, float, float]) -> tuple[float, float, float, float] | None:
    xc, yc, w, h = box
    x1, x2 = xc - w / 2, xc + w / 2
    y1, y2 = yc - h / 2, yc + h / 2
    if min(x1, y1) < -CLIP_TOLERANCE or max(x2, y2) > 1 + CLIP_TOLERANCE:
        return None
    x1, y1, x2, y2 = (max(0.0, x1), max(0.0, y1), min(1.0, x2), min(1.0, y2))
    nw, nh = x2 - x1, y2 - y1
    if nw < MIN_BOX_SIDE or nh < MIN_BOX_SIDE:
        return None
    return (x1 + x2) / 2, (y1 + y2) / 2, nw, nh


def convert_labels(
    label_file: Path | None,
    names: list[str],
    src_name: str,
    overrides: dict[str, dict[str, str]],
    stats: Counter,
    unmapped: Counter,
    mapping_log: Counter,
) -> list[str]:
    if label_file is None:
        stats["images_without_label_file"] += 1
        return []
    out: list[str] = []
    for raw in fs(label_file).read_text(encoding="utf-8", errors="replace").splitlines():
        tokens = raw.split()
        if not tokens:
            continue
        try:
            class_idx = int(tokens[0])
        except ValueError:
            stats["boxes_invalid"] += 1
            continue
        if not 0 <= class_idx < len(names):
            stats["boxes_invalid"] += 1
            continue
        label = names[class_idx]
        norm_lbl = normalize_name(label)
        src_low = src_name.lower()
        # Priority 3 root-cause label cleaning: drop poisoned generic COCO/FoodSeg103 boxes
        if src_low == "coco-val" and norm_lbl in {"bottle", "cup"}:
            code = None
        elif src_low == "foodseg103" and norm_lbl == "chicken duck":
            code = None
        else:
            code = resolve_label(src_name, label, overrides)
        if code == "BANANA" and src_low in {"v20-fruits-sweets", "multi-item-v20"}:
            code = None
        if code == "CHOCOLATE_CANDY" and src_low == "v21-snacks-synth":
            code = None
        if code is None:
            unmapped[f"{src_name}:{label}"] += 1
            mapping_log[(src_name, label, "-")] += 1
            stats["boxes_dropped_unmapped"] += 1
            continue
        raw_box = _box_from_tokens(tokens)
        box = normalize_box(raw_box) if raw_box else None
        if box is None:
            stats["boxes_invalid"] += 1
            continue
        # Drop tiny cluttered background COCO boxes (< 4% frame area)
        if src_low == "coco-val" and (box[2] * box[3]) < 0.04:
            stats["boxes_dropped_tiny_coco"] += 1
            continue
        mapping_log[(src_name, label, code)] += 1
        new_idx = CLASS_CODES.index(code)
        out.append(f"{new_idx} {box[0]:.6f} {box[1]:.6f} {box[2]:.6f} {box[3]:.6f}")
    return out


# --------------------------------------------------------------------------- #
# Gop, chia, ghi
# --------------------------------------------------------------------------- #
def collect_items(
    sources: list[Path], overrides: dict[str, dict[str, str]]
) -> tuple[list[dict], Counter, Counter, Counter]:
    stats: Counter = Counter()
    unmapped: Counter = Counter()
    mapping_log: Counter = Counter()
    seen_hashes: set[str] = set()
    items: list[dict] = []
    for src in sources:
        names = load_source_names(src)
        src_safe = safe_name(src.name)
        images = sorted(p for p in src.rglob("*") if p.suffix.lower() in IMAGE_EXTS)
        for image in images:
            stats["images_scanned"] += 1
            digest = hashlib.sha1(fs(image).read_bytes()).hexdigest()
            if digest in seen_hashes:
                stats["images_duplicate_dropped"] += 1
                continue
            seen_hashes.add(digest)
            lines = convert_labels(
                label_path_for(image), names, src.name, overrides, stats, unmapped, mapping_log
            )
            if not lines:
                stats["images_dropped_no_valid_box"] += 1
                continue
            if src_safe in {"v24-real", "v24-synth"} and ("__wm_" in image.stem or "__mm_" in image.stem):
                group = f"v24shared:{group_key(image.stem)}"
            else:
                group = f"{src_safe}:{group_key(image.stem)}"
            items.append(
                {
                    "image": image,
                    "hash": digest,
                    "lines": lines,
                    "src": src_safe,
                    "group": group,
                    "gid": hashlib.sha1(group.encode("utf-8")).hexdigest()[:10],
                }
            )
    return items, stats, unmapped, mapping_log


DRINK_CLASS_IDS = frozenset(i for i, c in enumerate(CLASS_CODES) if c.startswith("DRINK_") or c == "BOTTLED_DRINK")
CHIPS_CLASS_ID = CLASS_CODES.index("CHIPS_POPCORN_SNACK")
CHOC_CLASS_ID = CLASS_CODES.index("CHOCOLATE_CANDY")
GUMMY_CLASS_ID = CLASS_CODES.index("GUMMY_HARD_CANDY")
ENERGY_CLASS_ID = CLASS_CODES.index("DRINK_ENERGY")
BANANA_CLASS_ID = CLASS_CODES.index("BANANA")
MANGO_CLASS_ID = CLASS_CODES.index("MANGO")
BANH_PIA_CLASS_ID = CLASS_CODES.index("BANH_PIA_TRUNG_THU")
CITRUS_SODA_CLASS_ID = CLASS_CODES.index("DRINK_CITRUS_SODA")
COLA_CLASS_ID = CLASS_CODES.index("DRINK_COLA")
BOTTLED_COFFEE_CLASS_ID = CLASS_CODES.index("DRINK_BOTTLED_COFFEE")
MINERAL_WATER_CLASS_ID = CLASS_CODES.index("DRINK_MINERAL_WATER")
BOTTLED_TEA_CLASS_ID = CLASS_CODES.index("DRINK_BOTTLED_TEA")
COCONUT_WATER_CLASS_ID = CLASS_CODES.index("DRINK_COCONUT_WATER")
FRUIT_JUICE_CLASS_ID = CLASS_CODES.index("FRUIT_JUICE_SMOOTHIE")
COFFEE_MILK_TEA_CLASS_ID = CLASS_CODES.index("COFFEE_MILK_TEA")
KOMBUCHA_CLASS_ID = CLASS_CODES.index("DRINK_KOMBUCHA_HERBAL")
BEER_CLASS_ID = CLASS_CODES.index("DRINK_BEER")
WINE_CIDER_CLASS_ID = CLASS_CODES.index("DRINK_WINE_CIDER")
SPORTS_CLASS_ID = CLASS_CODES.index("DRINK_SPORTS_ISOTONIC")
MILK_CARTON_CLASS_ID = CLASS_CODES.index("DRINK_MILK_CARTON")
YOGURT_PROB_CLASS_ID = CLASS_CODES.index("DRINK_YOGURT_PROBIOTIC")
SOY_MILK_CLASS_ID = CLASS_CODES.index("DRINK_SOY_NUT_MILK")
WEAK_FOOD_V26_IDS = frozenset(
    CLASS_CODES.index(c)
    for c in (
        "BROWN_RICE",
        "GRILLED_CHICKEN_BREAST",
        "TOFU",
        "SALMON_FILLET",
        "STEAMED_SHRIMP",
        "GREEN_SALAD",
        "BROCCOLI",
        "CHERRY_TOMATO",
        "BEEF_STEAK",
        "WHITE_RICE",
        "COFFEE_MILK_TEA",
        "DONUT_WAFFLE_PANCAKE",
        "ICE_CREAM_DESSERT",
        "CAKE_MUFFIN_PASTRY",
        "INSTANT_NOODLE",
        "SAUSAGE_HOTDOG",
        "DRIED_MEAT_SNACK",
        "BANH_BAO",
        "THIT_KHO_TRUNG",
        "OATMEAL",
        "BOILED_EGG",
        "SWEET_POTATO",
    )
)
WEAK_FOOD_V24_IDS = WEAK_FOOD_V26_IDS
BOOSTED_FRUIT_SNACK_IDS = frozenset(
    CLASS_CODES.index(c)
    for c in (
        "APPLE",
        "PEAR_FRUIT",
        "GUAVA",
        "CAKE_MUFFIN_PASTRY",
        "COOKIE_BISCUIT",
        "WAFER_RICE_CRACKER",
        "DRIED_FRUIT_NUT_SNACK",
    )
)
BOOSTED_SWEET_IDS = frozenset(
    CLASS_CODES.index(c)
    for c in (
        "CAKE_MUFFIN_PASTRY",
        "COOKIE_BISCUIT",
        "WAFER_RICE_CRACKER",
        "CHOCOLATE_CANDY",
        "GUMMY_HARD_CANDY",
        "CROISSANT_SWEET_BREAD",
        "DRIED_FRUIT_NUT_SNACK",
        "PROTEIN_ENERGY_BAR",
    )
)
WEAK_FOOD_V27_IDS = {
    CLASS_CODES.index(c)
    for c in (
        "SUSHI_ROLL", "ALMONDS", "BEEF_STEAK", "SKEWER_STREET_SNACK", "LEAN_PORK",
        "SALMON_FILLET", "APPLE", "OMELETTE_EGG_ROLL", "ICE_CREAM_DESSERT",
        "STEAMED_SHRIMP", "SAUSAGE_HOTDOG", "COFFEE_MILK_TEA", "HOTPOT_LAU",
        "BBQ_GRILLED_MEAT", "CARROT_VEG", "GREEN_SALAD", "ORANGE_CITRUS",
        "DONUT_WAFFLE_PANCAKE", "CROISSANT_SWEET_BREAD", "BRAISED_PORK_RIBS",
        "GRILLED_CHICKEN_BREAST", "CA_CHIEN_NUONG", "PEACH_PLUM_APRICOT",
        "FRIED_CHICKEN", "DRIED_MEAT_SNACK", "WHITE_RICE", "BOILED_VEGETABLES",
        "FRENCH_FRIES", "COM_TAM_SUON",
    )
}
GYM_PROTEIN_V28_IDS = {
    CLASS_CODES.index(c)
    for c in (
        "LEAN_PORK", "BEEF_STEAK", "GRILLED_CHICKEN_BREAST",
        "STEAMED_SHRIMP", "SALMON_FILLET", "TOFU",
    )
}
WEAK17_V29_IDS = frozenset(
    CLASS_CODES.index(c)
    for c in (
        "LEAN_PORK", "GRILLED_CHICKEN_BREAST", "BBQ_GRILLED_MEAT", "ICE_CREAM_DESSERT",
        "BEEF_STEAK", "SUSHI_ROLL", "STRAWBERRY_BERRY", "STEAMED_SHRIMP",
        "CHOCOLATE_CANDY", "GREEN_SALAD", "BRAISED_PORK_RIBS", "ALMONDS",
        "ORANGE_CITRUS", "SANDWICH_TOAST", "STIR_FRIED_BEEF", "CROISSANT_SWEET_BREAD",
        "FRIED_CHICKEN",
    )
)
BOTTLED_DRINK_CLASS_ID = CLASS_CODES.index("BOTTLED_DRINK")
TIER0_PREFIXES = ("v30-beverages-real", "v30-beverages-synth", "v30-userfix-synth", "multi-item-v30", "v29-weak17-real", "v26-real-v29-clean", "vnfood-v27", "takeaway-box-v27-clean", "v28-snack-protein-clean", "uecfood-v26", "v26-", "multi-item-v26", "v25-", "multi-item-v25", "v24-", "multi-item-v24", "v23-", "multi-item-v23", "v22-", "multi-item-v22", "v21-snacks-")
TIER1_PREFIXES = ("myfoodrepo-v29-clean", "myfoodrepo-v28-clean", "multi-item-v21", "vn-beverages-v18")
TIER2_PREFIXES = ("multi-item-v18", "v20-")


def _group_has_oversized_box(
    members: list[dict],
    drink_area_thresh: float = 0.80,
    general_area_thresh: float = 0.93,
) -> int:
    for m in members:
        for ln in m["lines"]:
            parts = ln.split()
            if len(parts) < 5:
                continue
            cid = int(parts[0])
            area = float(parts[3]) * float(parts[4])
            if (cid in DRINK_CLASS_IDS and area > drink_area_thresh) or (
                cid not in DRINK_CLASS_IDS and area > general_area_thresh
            ):
                return 1
    return 0


def balance_items_per_class(items: list[dict], max_per_class: int, seed: int) -> tuple[list[dict], int]:
    """Gioi han `max_per_class` nhom/lop nhung uu tien du lieu that truoc, sau do moi den anh ghep."""
    if max_per_class <= 0:
        return items, 0
    groups: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        it["classes"] = {int(ln.split()[0]) for ln in it["lines"]}
        groups[it["group"]].append(it)

    group_classes = {g: set().union(*(m["classes"] for m in ms)) for g, ms in groups.items()}
    rng = random.Random(seed)
    group_keys = sorted(groups)
    rng.shuffle(group_keys)

    freq: Counter = Counter()
    for cs in group_classes.values():
        freq.update(cs)

    def sort_key(g: str) -> tuple[int, int, int]:
        src = groups[g][0]["src"]
        tier = (
            0
            if src.startswith(TIER0_PREFIXES)
            else (1 if src.startswith(TIER1_PREFIXES) else (2 if src.startswith(TIER2_PREFIXES) else 3))
        )
        return (_group_has_oversized_box(groups[g]), tier, min(freq[c] for c in group_classes[g]))

    buckets: dict[str, list[str]] = {"real_multi": [], "real": [], "synth_v30": [], "synth_multi_v30": [], "synth_takeaway_v27": [], "synth_v26": [], "synth_v25": [], "synth_v24": [], "synth_v23": [], "synth_prior": [], "synth_multi": []}
    for g in group_keys:
        src = groups[g][0]["src"]
        if src.startswith(("v30-beverages-synth", "v30-userfix-synth")):
            buckets["synth_v30"].append(g)
        elif src.startswith("multi-item-v30"):
            buckets["synth_multi_v30"].append(g)
        elif src.startswith(("takeaway-box-v27-clean", "v28-snack-protein-clean")):
            buckets["synth_takeaway_v27"].append(g)
        elif src.startswith("multi-item"):
            buckets["synth_multi"].append(g)
        elif src.startswith("v26-synth"):
            buckets["synth_v26"].append(g)
        elif src.startswith("v25-synth"):
            buckets["synth_v25"].append(g)
        elif src.startswith("v24-synth"):
            buckets["synth_v24"].append(g)
        elif src.startswith("v23-synth"):
            buckets["synth_v23"].append(g)
        elif src.startswith(("vn-beverages", "v20-synth", "v21-snacks-synth", "v22-synth")):
            buckets["synth_prior"].append(g)
        elif (src.startswith("uecfood-v26") or src.startswith("myfoodrepo-v29-clean") or src.startswith("myfoodrepo-v28-clean")) and len(group_classes[g]) >= 2:
            buckets["real_multi"].append(g)
        else:
            buckets["real"].append(g)
    for b_keys in buckets.values():
        b_keys.sort(key=sort_key)

    def class_cap(cid: int, stage: str) -> int:
        if cid >= 129:
            full = max(1, int(round(max_per_class * 1.45)))
            caps = {"real_multi": min(460, full), "real": min(450, full), "synth_v26": min(490, full), "synth_v25": min(490, full), "synth_v24": min(490, full), "synth_prior": min(490, full), "synth_v23": min(490, full), "full": full}
        elif cid >= 112:
            full = max(1, int(round(max_per_class * 1.45)))
            caps = {"real_multi": min(450, full), "real": min(450, full), "synth_v26": min(540, full), "synth_v25": min(540, full), "synth_v24": min(540, full), "synth_prior": min(540, full), "synth_v23": min(540, full), "full": full}
        elif cid == CHIPS_CLASS_ID:
            full = max(1, int(round(max_per_class * 5.60)))
            caps = {"real": min(220, full), "synth_v30": min(900, full), "synth_multi_v30": min(1150, full), "synth_v25": min(1250, full), "synth_v24": min(1180, full), "synth_prior": min(820, full), "synth_v23": min(1400, full), "full": full}
        elif cid == GUMMY_CLASS_ID:
            full = max(1, int(round(max_per_class * 5.00)))
            caps = {"real": min(220, full), "synth_v25": min(1150, full), "synth_v24": min(1100, full), "synth_prior": min(820, full), "synth_v23": min(1420, full), "full": full}
        elif cid == BANANA_CLASS_ID:
            full = max(1, int(round(max_per_class * 3.60)))
            caps = {"real": min(260, full), "synth_v30": min(680, full), "synth_multi_v30": min(820, full), "synth_v25": min(940, full), "synth_v24": min(920, full), "synth_prior": min(820, full), "synth_v23": min(980, full), "full": full}
        elif cid == ENERGY_CLASS_ID:
            full = max(1, int(round(max_per_class * 4.00)))
            caps = {"real": min(260, full), "synth_v30": min(1100, full), "synth_multi_v30": min(1220, full), "synth_v25": min(1150, full), "synth_v24": min(1000, full), "synth_prior": min(900, full), "synth_v23": min(1020, full), "full": full}
        elif cid == MANGO_CLASS_ID:
            full = max(1, int(round(max_per_class * 3.20)))
            caps = {"real": min(200, full), "synth_v25": min(860, full), "synth_v24": min(860, full), "synth_prior": min(460, full), "synth_v23": min(860, full), "full": full}
        elif cid == BANH_PIA_CLASS_ID:
            full = max(1, int(round(max_per_class * 3.30)))
            caps = {"real": min(200, full), "synth_v30": min(620, full), "synth_multi_v30": min(760, full), "synth_v25": min(820, full), "synth_v24": min(820, full), "synth_prior": min(420, full), "synth_v23": min(820, full), "full": full}
        elif cid == MINERAL_WATER_CLASS_ID:
            full = max(1, int(round(max_per_class * 3.50)))
            caps = {"real": min(400, full), "synth_v30": min(960, full), "synth_multi_v30": min(1080, full), "synth_v25": min(1060, full), "synth_v24": min(950, full), "synth_prior": min(980, full), "synth_v23": min(1020, full), "full": full}
        elif cid == BOTTLED_TEA_CLASS_ID:
            full = max(1, int(round(max_per_class * 4.20)))
            caps = {"real": min(380, full), "synth_v30": min(1150, full), "synth_multi_v30": min(1280, full), "synth_v25": min(1200, full), "synth_v24": min(1100, full), "synth_prior": min(1100, full), "synth_v23": min(1120, full), "full": full}
        elif cid in (BEER_CLASS_ID, WINE_CIDER_CLASS_ID, FRUIT_JUICE_CLASS_ID, COFFEE_MILK_TEA_CLASS_ID):
            full = max(1, int(round(max_per_class * 2.50)))
            caps = {"real": min(480, full), "synth_v30": min(700, full), "synth_multi_v30": min(780, full), "synth_v25": min(640, full), "synth_v24": min(540, full), "synth_prior": min(560, full), "synth_v23": min(580, full), "full": full}
        elif cid in (CITRUS_SODA_CLASS_ID, COLA_CLASS_ID, SPORTS_CLASS_ID, MILK_CARTON_CLASS_ID, YOGURT_PROB_CLASS_ID, SOY_MILK_CLASS_ID, COCONUT_WATER_CLASS_ID, KOMBUCHA_CLASS_ID):
            full = max(1, int(round(max_per_class * 2.15)))
            caps = {"real": min(300, full), "synth_v30": min(580, full), "synth_multi_v30": min(660, full), "synth_v25": min(580, full), "synth_v24": min(480, full), "synth_prior": min(500, full), "synth_v23": min(520, full), "full": full}
        elif cid in WEAK17_V29_IDS:
            full = max(1, int(round(max_per_class * 1.85)))
            caps = {
                "real_multi": min(520, full), "real": min(520, full),
                "synth_takeaway_v27": min(680, full),
                "synth_v26": min(620, full), "synth_v25": min(580, full),
                "synth_v24": min(520, full), "synth_prior": min(520, full),
                "synth_v23": min(540, full), "full": full,
            }
        elif cid in GYM_PROTEIN_V28_IDS:
            full = max(1, int(round(max_per_class * 1.85)))
            caps = {
                "real_multi": min(520, full), "real": min(520, full),
                "synth_takeaway_v27": min(680, full),
                "synth_v26": min(620, full), "synth_v25": min(580, full),
                "synth_v24": min(520, full), "synth_prior": min(520, full),
                "synth_v23": min(540, full), "full": full,
            }
        elif cid in WEAK_FOOD_V27_IDS:
            full = max(1, int(round(max_per_class * 1.85)))
            caps = {
                "real_multi": min(550, full), "real": min(550, full),
                "synth_takeaway_v27": min(680, full),
                "synth_v26": min(620, full), "synth_v25": min(580, full),
                "synth_v24": min(520, full), "synth_prior": min(520, full),
                "synth_v23": min(540, full), "full": full,
            }
        elif cid in WEAK_FOOD_V24_IDS:
            full = max(1, int(round(max_per_class * 1.80)))
            caps = {"real_multi": min(500, full), "real": min(480, full), "synth_v26": min(540, full), "synth_v25": min(520, full), "synth_v24": min(460, full), "synth_prior": min(460, full), "synth_v23": min(480, full), "full": full}
        elif cid == BOTTLED_COFFEE_CLASS_ID:
            full = max(1, int(round(max_per_class * 2.80)))
            caps = {"real": min(260, full), "synth_v30": min(750, full), "synth_multi_v30": min(850, full), "synth_v25": min(580, full), "synth_v24": min(460, full), "synth_prior": min(420, full), "synth_v23": min(500, full), "full": full}
        elif cid in BOOSTED_FRUIT_SNACK_IDS:
            full = max(1, int(round(max_per_class * 1.70)))
            caps = {"real": min(240, full), "synth_v25": min(480, full), "synth_v24": min(340, full), "synth_prior": min(260, full), "synth_v23": min(380, full), "full": full}
        elif cid == CHOC_CLASS_ID:
            full = max(1, int(round(max_per_class * 1.05)))
            caps = {"real": min(220, full), "synth_v25": min(340, full), "synth_v24": min(175, full), "synth_prior": min(155, full), "synth_v23": min(170, full), "full": full}
        elif cid in (CITRUS_SODA_CLASS_ID, COLA_CLASS_ID):
            full = max(1, int(round(max_per_class * 1.50)))
            caps = {"real": min(220, full), "synth_v25": min(460, full), "synth_v24": min(360, full), "synth_prior": min(240, full), "synth_v23": min(350, full), "full": full}
        elif cid in DRINK_CLASS_IDS:
            full = max(1, int(round(max_per_class * 1.45)))
            caps = {
                "real": max(1, int(round(full * 0.40))),
                "synth_v25": max(1, int(round(full * 0.85))),
                "synth_v24": max(1, int(round(full * 0.78))),
                "synth_prior": max(1, int(round(full * 0.65))),
                "synth_v23": max(1, int(round(full * 0.78))),
                "full": full,
            }
        else:
            full = max_per_class
            caps = {
                "real": max(1, int(round(full * 0.52))),
                "synth_v25": max(1, int(round(full * 0.84))),
                "synth_v24": max(1, int(round(full * 0.80))),
                "synth_prior": max(1, int(round(full * 0.70))),
                "synth_v23": max(1, int(round(full * 0.78))),
                "full": full,
            }
        return caps.get(stage, full)

    kept_counts: Counter = Counter()
    kept_groups: set[str] = set()
    multi26_c18_kept = 0

    def take_pass(keys: list[str], stage: str) -> None:
        nonlocal multi26_c18_kept
        is_multi = keys is buckets["synth_multi"]
        for g in keys:
            if g in kept_groups:
                continue
            cs = group_classes[g]
            src = groups[g][0]["src"]
            # Permanently cap generic BOTTLED_DRINK inside multi-item-v26 so it never steals branded sodas
            if is_multi and src.startswith("multi-item-v26") and BOTTLED_DRINK_CLASS_ID in cs:
                if multi26_c18_kept >= 45:
                    continue
            if is_multi and CHOC_CLASS_ID in cs and kept_counts[CHOC_CLASS_ID] >= class_cap(CHOC_CLASS_ID, "full"):
                continue
            if any(kept_counts[c] < class_cap(c, stage) for c in cs):
                kept_groups.add(g)
                kept_counts.update(cs)
                if is_multi and src.startswith("multi-item-v26") and BOTTLED_DRINK_CLASS_ID in cs:
                    multi26_c18_kept += 1

    take_pass(buckets["real_multi"], "full")
    take_pass(buckets["real"], "real")
    take_pass(buckets["synth_v30"], "synth_v30")
    take_pass(buckets["synth_multi_v30"], "synth_multi_v30")
    take_pass(buckets["synth_takeaway_v27"], "synth_takeaway_v27")
    take_pass(buckets["synth_v26"], "synth_v26")
    take_pass(buckets["synth_v25"], "synth_v25")
    take_pass(buckets["synth_v24"], "synth_v24")
    take_pass(buckets["synth_prior"], "synth_prior")
    take_pass(buckets["synth_v23"], "synth_v23")
    take_pass(buckets["synth_multi"], "full")
    take_pass(buckets["real"], "full")
    take_pass(buckets["synth_v30"], "full")
    take_pass(buckets["synth_multi_v30"], "full")
    take_pass(buckets["synth_takeaway_v27"], "full")
    take_pass(buckets["synth_v26"], "full")
    take_pass(buckets["synth_v25"], "full")
    take_pass(buckets["synth_v24"], "full")
    take_pass(buckets["synth_prior"], "full")

    kept_items = [it for it in items if it["group"] in kept_groups]
    dropped = len(items) - len(kept_items)
    return kept_items, dropped


def stratified_split(items: list[dict], seed: int) -> tuple[dict[str, list[dict]], int]:
    """Chia 70/20/10 theo NHOM anh goc, phan tang theo lop hiem nhat cua nhom.

    Tra ve (splits, so_anh_augment_bi_bo_o_val_test).
    """
    groups: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        it["classes"] = {int(ln.split()[0]) for ln in it["lines"]}
        groups[it["group"]].append(it)

    group_classes: dict[str, set[int]] = {}
    group_count: Counter = Counter()
    for g, members in groups.items():
        group_classes[g] = set().union(*(m["classes"] for m in members))
        group_count.update(group_classes[g])

    by_rarest: dict[int, list[str]] = defaultdict(list)
    for g in sorted(groups):
        rarest = min(group_classes[g], key=lambda c: (group_count[c], c))
        by_rarest[rarest].append(g)

    rng = random.Random(seed)
    assignment: dict[str, str] = {}
    for cls in sorted(by_rarest):
        gs = by_rarest[cls]
        rng.shuffle(gs)
        n = len(gs)
        if n < 3:
            for g in gs:
                assignment[g] = "train"
            continue
        n_val = max(1, round(n * SPLIT_RATIOS[1]))
        n_test = max(1, round(n * SPLIT_RATIOS[2]))
        n_train = n - n_val - n_test
        for g in gs[:n_train]:
            assignment[g] = "train"
        for g in gs[n_train:n_train + n_val]:
            assignment[g] = "val"
        for g in gs[n_train + n_val:]:
            assignment[g] = "test"

    splits: dict[str, list[dict]] = {name: [] for name in SPLIT_NAMES}
    dropped = 0
    for g in sorted(groups):
        members = sorted(groups[g], key=lambda it: it["image"].name)
        split = assignment[g]
        if split != "train" and len(members) > 1:
            dropped += len(members) - 1
            members = members[:1]
        splits[split].extend(members)
    return splits, dropped


def write_data_yaml(out: Path) -> None:
    names_block = "\n".join(f"  {i}: {code}" for i, code in enumerate(CLASS_CODES))
    out.joinpath("data.yaml").write_text(
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        f"nc: {len(CLASS_CODES)}\n"
        f"names:\n{names_block}\n",
        encoding="utf-8",
    )


def write_dataset(splits: dict[str, list[dict]], out: Path) -> None:
    """Ten file dau ra NGAN (`<nguon>__<hash12>__<ma-nhom>`) de Windows/OpenCV/YOLO khong vuot
    gioi han 260 ky tu; ten goc nam trong manifest.csv."""
    manifest: list[list[str]] = []
    for split, items in splits.items():
        img_dir = out / "images" / split
        lbl_dir = out / "labels" / split
        img_dir.mkdir(parents=True, exist_ok=True)
        lbl_dir.mkdir(parents=True, exist_ok=True)
        for it in items:
            stem = f"{it['src']}{SEP}{it['hash'][:12]}{SEP}{it['gid']}"
            shutil.copy2(fs(it["image"]), img_dir / f"{stem}{it['image'].suffix.lower()}")
            (lbl_dir / f"{stem}.txt").write_text("\n".join(it["lines"]) + "\n", encoding="utf-8")
            manifest.append([stem, split, it["src"], it["group"], str(it["image"])])
    with (out / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["out_stem", "split", "source", "group", "original_file"])
        writer.writerows(manifest)
    write_data_yaml(out)


def build_report(
    splits: dict[str, list[dict]],
    stats: Counter,
    unmapped: Counter,
    mapping_log: Counter,
    eval_copies_dropped: int,
    min_images: int,
) -> dict:
    per_class: dict[str, dict[str, dict[str, int]]] = {}
    total_images: Counter = Counter()
    for split, items in splits.items():
        for it in items:
            for ln in it["lines"]:
                code = CLASS_CODES[int(ln.split()[0])]
                cell = per_class.setdefault(code, {}).setdefault(split, {"images": 0, "boxes": 0})
                cell["boxes"] += 1
            for cls in it["classes"]:
                per_class[CLASS_CODES[cls]][split]["images"] += 1
        total_images[split] = len(items)
    warnings = []
    for code in CLASS_CODES:
        images = sum(per_class.get(code, {}).get(s, {}).get("images", 0) for s in SPLIT_NAMES)
        if images == 0:
            warnings.append(f"{code}: KHONG co anh nao")
        elif images < min_images:
            warnings.append(f"{code}: chi co {images} anh (< {min_images} khuyen nghi)")
        else:
            missing = [s for s in SPLIT_NAMES if per_class[code].get(s, {}).get("images", 0) == 0]
            if missing:
                warnings.append(f"{code}: thieu tap {', '.join(missing)}")
    mapping = [
        {"source": src, "label": label, "class_code": None if code == "-" else code, "boxes": n}
        for (src, label, code), n in sorted(mapping_log.items())
    ]
    return {
        "classes": CLASS_CODES,
        "images_per_split": dict(total_images),
        "stats": dict(stats),
        "augment_copies_dropped_from_val_test": eval_copies_dropped,
        "per_class": per_class,
        "source_class_mapping": mapping,
        "unmapped_source_classes": dict(unmapped.most_common()),
        "warnings": warnings,
    }


# --------------------------------------------------------------------------- #
# Kiem tra dataset da dung (Definition of Done T-M4-01)
# --------------------------------------------------------------------------- #
def parse_stem(stem: str) -> tuple[str, str, str]:
    """`<nguon>__<hash12>__<ma-nhom>` -> (nhom, hash, ma-nhom); khong dung dinh dang thi coi la anh don."""
    parts = stem.split(SEP, 2)
    if len(parts) == 3:
        src, digest, gid = parts
        return f"{src}:{gid}", digest, gid
    return stem, stem, stem


def validate_dataset(out: Path) -> list[str]:
    errors: list[str] = []
    yaml_path = out / "data.yaml"
    if not yaml_path.is_file():
        return [f"thieu {yaml_path}"]
    text = yaml_path.read_text(encoding="utf-8")
    names = parse_names(text)
    nc_line = next((ln for ln in text.splitlines() if ln.startswith("nc:")), "")
    try:
        nc = int(nc_line.split(":")[1])
    except (IndexError, ValueError):
        nc = -1
        errors.append("data.yaml thieu hoac sai 'nc'")
    if nc != len(names):
        errors.append(f"nc={nc} khong khop so ten lop {len(names)}")
    if not MIN_CLASSES <= len(names) <= MAX_CLASSES:
        errors.append(f"so lop {len(names)} ngoai khoang {MIN_CLASSES}-{MAX_CLASSES}")

    split_hashes: dict[str, set[str]] = {}
    split_groups: dict[str, set[str]] = {}
    for split in SPLIT_NAMES:
        img_dir, lbl_dir = out / "images" / split, out / "labels" / split
        if not img_dir.is_dir() or not any(img_dir.iterdir()):
            errors.append(f"tap '{split}' rong hoac khong ton tai")
            continue
        images = {p.stem: p for p in img_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS}
        labels = {p.stem: p for p in lbl_dir.glob("*.txt")} if lbl_dir.is_dir() else {}
        for stem in images.keys() - labels.keys():
            errors.append(f"{split}/{stem}: anh khong co file nhan")
        for stem in labels.keys() - images.keys():
            errors.append(f"{split}/{stem}: nhan khong co anh")
        parsed = [parse_stem(stem) for stem in images]
        split_groups[split] = {g for g, _, _ in parsed}
        split_hashes[split] = {h for _, h, _ in parsed}
        for stem, lbl in labels.items():
            lines = [ln for ln in lbl.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if not lines:
                errors.append(f"{split}/{stem}: file nhan rong")
            for ln in lines:
                tok = ln.split()
                try:
                    cls = int(tok[0])
                    xc, yc, w, h = (float(t) for t in tok[1:])
                except (ValueError, IndexError):
                    errors.append(f"{split}/{stem}: dong sai dinh dang '{ln}'")
                    continue
                if len(tok) != 5 or not 0 <= cls < len(names):
                    errors.append(f"{split}/{stem}: class/so truong sai '{ln}'")
                elif not (
                    -EDGE_TOL <= xc - w / 2
                    and xc + w / 2 <= 1 + EDGE_TOL
                    and -EDGE_TOL <= yc - h / 2
                    and yc + h / 2 <= 1 + EDGE_TOL
                ):
                    errors.append(f"{split}/{stem}: bbox ra ngoai khung '{ln}'")
                elif w < MIN_BOX_SIDE or h < MIN_BOX_SIDE:
                    errors.append(f"{split}/{stem}: bbox lech chuan (qua nho) '{ln}'")
    names_seen = list(split_hashes)
    for i, a in enumerate(names_seen):
        for b in names_seen[i + 1:]:
            overlap = split_hashes[a] & split_hashes[b]
            if overlap:
                errors.append(f"ro ri du lieu: {len(overlap)} anh trung noi dung giua '{a}' va '{b}'")
            group_overlap = split_groups[a] & split_groups[b]
            if group_overlap:
                errors.append(
                    f"ro ri ban augment: {len(group_overlap)} anh goc co mat o ca '{a}' va '{b}'"
                )
    return errors


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", type=Path, action="append", default=[], help="thu muc dataset YOLO nguon (lap lai nhieu lan)")
    parser.add_argument("--map", action="append", default=[], metavar="NGUON:NHAN=CLASS", help="gan nhan nguon -> class_code rieng cho 1 bo (lap lai nhieu lan)")
    parser.add_argument("--out", type=Path, required=True, help="thu muc dau ra (nen nam trong ai_research/datasets/)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--min-images-per-class", type=int, default=100)
    parser.add_argument(
        "--max-images-per-class",
        type=int,
        default=0,
        help="gioi han nhom anh toi da moi lop (0 = khong gioi han)",
    )
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(argv)

    if not args.validate_only:
        if not args.src:
            parser.error("can it nhat 1 --src (hoac dung --validate-only)")
        if args.out.exists() and any(args.out.iterdir()):
            parser.error(f"{args.out} da co du lieu; chon thu muc moi de tranh tron dataset cu")
        overrides = parse_map_args(args.map)
        src_names = {p.name.lower() for p in args.src} | {"*"}
        unknown = sorted(set(overrides) - src_names)
        if unknown:
            parser.error(f"--map nhac toi nguon khong co trong --src: {', '.join(unknown)}")
        items, stats, unmapped, mapping_log = collect_items(args.src, overrides)
        if not items:
            print("[LOI] khong con anh hop le nao sau khi loc.", file=sys.stderr)
            return 1
        if args.max_images_per_class > 0:
            items, capped = balance_items_per_class(items, args.max_images_per_class, args.seed)
            if capped:
                stats["images_dropped_class_cap"] = capped
        splits, eval_dropped = stratified_split(items, args.seed)
        args.out.mkdir(parents=True, exist_ok=True)
        write_dataset(splits, args.out)
        report = build_report(
            splits, stats, unmapped, mapping_log, eval_dropped, args.min_images_per_class
        )
        (args.out / "dataset_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"Anh moi tap: {report['images_per_split']}")
        print(f"Thong ke loc: {report['stats']}")
        if eval_dropped:
            print(f"Bo {eval_dropped} ban augment thua o val/test (giu 1 anh moi anh goc).")
        print("Gan nhan nguon -> lop:")
        for row in report["source_class_mapping"]:
            target = row["class_code"] or "(BO)"
            print(f"  {row['source']}: '{row['label']}' -> {target} ({row['boxes']} khung)")
        if report["unmapped_source_classes"]:
            print("Nhan nguon chua gan duoc: them alias vao food_classes.py hoac dung --map")
        for w in report["warnings"]:
            print(f"[CANH BAO] {w}")

    errors = validate_dataset(args.out)
    if errors:
        print(f"[KHONG HOP LE] {len(errors)} loi, vi du:")
        for e in errors[:20]:
            print(" -", e)
        return 1
    print("[OK] data.yaml hop le, khong co bbox rong/lech chuan, khong ro ri giua cac tap.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
