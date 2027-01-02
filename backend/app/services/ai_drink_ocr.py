# [OWNER: M4] Lightweight Drink-Label OCR Service (Pure ONNX Runtime + NumPy + Pillow)
"""Tang OCR nhe doc nhan chai/lon nuoc uong VN (thuong hieu, khong duong, dung tich).

Khong phu thuoc `cv2`, `scipy`, `rapidocr` hay `pyclipper` de giu nguyen image Docker
Railway hien tai (`backend/requirements.txt` & `backend/Dockerfile.railway` khong doi).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import unicodedata
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

AI_MODELS_DIR = Path(__file__).resolve().parents[2] / "ai_models"
DEFAULT_WEIGHTS_DIR = AI_MODELS_DIR / "weights"
DEFAULT_OCR_MANIFEST_PATH = AI_MODELS_DIR / "ocr_manifest.json"
DEFAULT_DET_FILE = "ocr_det_ppv4.onnx"
DEFAULT_REC_FILE = "ocr_rec_en_ppv3.onnx"

# ImageNet mean/std theo PaddleOCR DBNet (tren kenh BGR hoac RGB tuy channel_order)
_DET_MEAN = (0.485, 0.456, 0.406)
_DET_STD = (0.229, 0.224, 0.225)


@dataclass(frozen=True)
class OcrLabelResult:
    lines: list[tuple[str, float]]
    normalized_text: str
    matched_class_code: str | None = None
    matched_brand: str | None = None
    zero_sugar: bool = False
    volume_ml: float | None = None


def _compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_s3_uri(s3_uri: str, dest_tmp: Path) -> None:
    """Tai file trong so OCR tu private S3 / Railway Storage Bucket (`s3://bucket/key`)."""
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
        "read_timeout": 30,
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


def _load_ocr_manifest(manifest_path: Path = DEFAULT_OCR_MANIFEST_PATH) -> dict[str, Any]:
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        logger.warning("Khong doc duoc %s: %s", manifest_path, exc)
        return {}


# --------------------------------------------------------------------------- #
# Pure-NumPy Connected Components (DBNet) & CTC Greedy Decoder
# --------------------------------------------------------------------------- #
def extract_text_boxes_from_prob_map(
    prob_map: np.ndarray,
    orig_w: int,
    orig_h: int,
    *,
    scaled_w: int | None = None,
    scaled_h: int | None = None,
    prob_threshold: float = 0.30,
    box_threshold: float = 0.45,
    min_box_w: int = 8,
    min_box_h: int = 6,
    unclip_x: float = 0.12,
    unclip_y: float = 0.22,
    max_boxes: int = 10,
) -> list[tuple[int, int, int, int, float]]:
    """Tach bounding box van ban tu ban do xac suat DBNet bang run-length union-find thuan NumPy."""
    if prob_map.ndim == 3:
        prob_map = prob_map[0]
    if prob_map.ndim != 2 or prob_map.size == 0:
        return []

    ph, pw = prob_map.shape
    mask = prob_map > prob_threshold
    if not np.any(mask):
        return []

    # 1) Trich cac doan ngang lien tiep (runs) tren tung hang
    row_runs: list[list[tuple[int, int, int]]] = []  # (x1, x2, run_id)
    run_info: list[tuple[int, int, int, float, int]] = []  # (y, x1, x2, sum_p, count)
    parent: list[int] = []

    def _find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def _union(a: int, b: int) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    for y in range(ph):
        row = mask[y]
        if not np.any(row):
            row_runs.append([])
            continue
        padded = np.concatenate(([False], row, [False]))
        diff = np.diff(padded.astype(np.int8))
        starts = np.nonzero(diff == 1)[0]
        ends = np.nonzero(diff == -1)[0] - 1
        cur: list[tuple[int, int, int]] = []
        p_row = prob_map[y]
        prev = row_runs[y - 1] if y > 0 else []
        pi = 0
        plen = len(prev)
        for s_raw, e_raw in zip(starts, ends):
            sx, ex = int(s_raw), int(e_raw)
            rid = len(parent)
            parent.append(rid)
            cnt = ex - sx + 1
            sum_p = float(p_row[sx : ex + 1].sum())
            run_info.append((y, sx, ex, sum_p, cnt))
            # Hop nhat 4/8-lien thong voi cac doan cua hang tren
            while pi < plen and prev[pi][1] < sx - 1:
                pi += 1
            pj = pi
            while pj < plen and prev[pj][0] <= ex + 1:
                _union(rid, prev[pj][2])
                pj += 1
            cur.append((sx, ex, rid))
        row_runs.append(cur)

    # 2) Gom cac thanh phan lien thong thanh bbox & diem tin cay
    comps: dict[int, list[float]] = {}
    for rid, (y, sx, ex, sum_p, cnt) in enumerate(run_info):
        root = _find(rid)
        st = comps.get(root)
        if st is None:
            comps[root] = [float(sx), float(y), float(ex + 1), float(y + 1), sum_p, float(cnt)]
        else:
            if sx < st[0]:
                st[0] = float(sx)
            if y < st[1]:
                st[1] = float(y)
            if ex + 1 > st[2]:
                st[2] = float(ex + 1)
            if y + 1 > st[3]:
                st[3] = float(y + 1)
            st[4] += sum_p
            st[5] += float(cnt)

    eff_w = float(scaled_w if scaled_w and scaled_w > 0 else pw)
    eff_h = float(scaled_h if scaled_h and scaled_h > 0 else ph)
    scale_x = orig_w / eff_w
    scale_y = orig_h / eff_h

    raw_boxes: list[tuple[int, int, int, int, float]] = []
    for x1, y1, x2, y2, sum_p, cnt in comps.values():
        if cnt < 10:
            continue
        score = sum_p / cnt
        if score < box_threshold:
            continue
        bw = x2 - x1
        bh = y2 - y1
        if bw < min_box_w or bh < min_box_h:
            continue
        ux = bw * unclip_x
        uy = bh * unclip_y
        ox1 = max(0, int(round((x1 - ux) * scale_x)))
        oy1 = max(0, int(round((y1 - uy) * scale_y)))
        ox2 = min(orig_w, int(round((x2 + ux) * scale_x)))
        oy2 = min(orig_h, int(round((y2 + uy) * scale_y)))
        if (ox2 - ox1) >= min_box_w and (oy2 - oy1) >= min_box_h:
            raw_boxes.append((ox1, oy1, ox2, oy2, float(score)))

    if not raw_boxes:
        return []

    # 3) Gop cac box chong lap tren cung mot dong van ban
    merged = _merge_same_line_boxes(raw_boxes)
    merged.sort(key=lambda b: ((b[2] - b[0]) * (b[3] - b[1]) * b[4]), reverse=True)
    return merged[:max_boxes]


def _merge_same_line_boxes(
    boxes: list[tuple[int, int, int, int, float]],
) -> list[tuple[int, int, int, int, float]]:
    if len(boxes) <= 1:
        return list(boxes)
    ordered = sorted(boxes, key=lambda b: (b[1], b[0]))
    out: list[tuple[int, int, int, int, float]] = []
    for bx1, by1, bx2, by2, bscore in ordered:
        bh = max(1, by2 - by1)
        merged_flag = False
        for i, (ax1, ay1, ax2, ay2, ascore) in enumerate(out):
            ah = max(1, ay2 - ay1)
            v_inter = max(0, min(ay2, by2) - max(ay1, by1))
            if v_inter / float(min(ah, bh)) < 0.65:
                continue
            gap_x = max(ax1, bx1) - min(ax2, bx2)
            if gap_x <= max(8, int(min(ah, bh) * 0.45)):
                nx1, ny1 = min(ax1, bx1), min(ay1, by1)
                nx2, ny2 = max(ax2, bx2), max(ay2, by2)
                nscore = max(ascore, bscore)
                out[i] = (nx1, ny1, nx2, ny2, nscore)
                merged_flag = True
                break
        if not merged_flag:
            out.append((bx1, by1, bx2, by2, bscore))
    return out


def ctc_greedy_decode(
    probs: np.ndarray,
    characters: list[str],
) -> list[tuple[str, float]]:
    """Giai ma CTC tham lam cho batch `[B, T, C]` (index 0 = blank)."""
    arr = np.asarray(probs, dtype=np.float32)
    if arr.ndim == 2:
        arr = arr[None, ...]
    if arr.ndim != 3 or arr.size == 0:
        return []

    n_chars = len(characters)
    results: list[tuple[str, float]] = []
    for b in range(arr.shape[0]):
        seq = arr[b]
        idxs = np.argmax(seq, axis=1)
        confs = seq[np.arange(seq.shape[0]), idxs]
        chars_out: list[str] = []
        conf_list: list[float] = []
        prev_idx = -1
        for idx_raw, c_raw in zip(idxs, confs):
            idx = int(idx_raw)
            if idx != 0 and idx != prev_idx:
                char_pos = idx - 1
                if 0 <= char_pos < n_chars:
                    chars_out.append(characters[char_pos])
                    conf_list.append(float(c_raw))
                elif char_pos == n_chars:
                    chars_out.append(" ")
                    conf_list.append(float(c_raw))
            prev_idx = idx
        text = "".join(chars_out).strip()
        avg_conf = (sum(conf_list) / len(conf_list)) if conf_list else 0.0
        results.append((text, round(avg_conf, 4)))
    return results


# --------------------------------------------------------------------------- #
# Vietnam Beverage Brand, Zero-Sugar & Volume Matcher
# --------------------------------------------------------------------------- #
def normalize_ocr_text(raw: str) -> str:
    """Chuan hoa chu OCR ve ASCII in hoa, bo dau tieng Viet, giu 0-9 A-Z + ."""
    if not raw:
        return ""
    s = raw.replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.upper()
    s = re.sub(r"[^A-Z0-9+.]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Sap xep tu cu the nhat -> chung hon (tranh match nham chu ngan)
VN_DRINK_OCR_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    # Specific overrides before base brand names
    ("DRINK_CITRUS_SODA", "AQUAFINA SODA", re.compile(r"\bAQUAF[I1]NA\s+S[O0]DA\b")),
    ("DRINK_BOTTLED_COFFEE", "BOSS COFFEE", re.compile(r"\bB[O0]SS\s+C[O0]FFEE\b")),
    ("DRINK_BOTTLED_TEA", "FUZE TEA", re.compile(r"\bFUZE\s*TEA\b")),
    ("DRINK_BOTTLED_TEA", "TEA PLUS", re.compile(r"\bTEA\s*(\+|PLUS)\b")),
    ("DRINK_BOTTLED_TEA", "KHONG DO", re.compile(r"\bKH[O0]NG\s*D[O0]\b")),
    ("DRINK_BOTTLED_TEA", "COZY", re.compile(r"\bC[O0]Z[YVI1]\b")),
    ("DRINK_BOTTLED_TEA", "BONCHA", re.compile(r"\bB[O0]NCHA\b")),
    ("DRINK_BOTTLED_TEA", "C2", re.compile(r"(?:^|\s)C2(?:\s|$)")),
    ("DRINK_BOTTLED_TEA", "O LONG", re.compile(r"\b[O0]\s*L[O0]NG\b|\bOOLONG\b")),
    ("DRINK_BOTTLED_TEA", "TRA TAC", re.compile(r"\bTRA\s*TAC\b|\bKUMQUAT\b")),
    ("DRINK_BOTTLED_TEA", "TRA XANH", re.compile(r"\bTRA\s*XANH\b|\bGREEN\s*TEA\b")),
    # Energy drinks
    ("DRINK_ENERGY", "ABBEN", re.compile(r"\b[A4][B8][B8]EN\b|\bABBE[NM]\b|\bABB[E3]N\b")),
    ("DRINK_ENERGY", "BCAA", re.compile(r"\bBCAA\b")),
    ("DRINK_ENERGY", "WARRIOR", re.compile(r"\bW[A4]RR[I1][O0]R\b|\bWARR[I1]OR\b|\bARR[I1][O0]R\b")),
    ("DRINK_ENERGY", "STING", re.compile(r"\bST[I1]NG\b")),
    ("DRINK_ENERGY", "RED BULL", re.compile(r"\bRED\s*BULL\b")),
    ("DRINK_ENERGY", "NUMBER 1", re.compile(r"\bNUMBER\s*[1I]\b")),
    ("DRINK_ENERGY", "MONSTER", re.compile(r"\bM[O0]NSTER\b")),
    ("DRINK_ENERGY", "WAKE UP 247", re.compile(r"\bWAKE\s*UP\b|\b247\b")),
    # Sports / Isotonic
    ("DRINK_SPORTS_ISOTONIC", "REVIVE", re.compile(r"\bREV[I1]VE\b")),
    ("DRINK_SPORTS_ISOTONIC", "POCARI", re.compile(r"\bP[O0]CAR[I1]\b")),
    ("DRINK_SPORTS_ISOTONIC", "AQUARIUS", re.compile(r"\bAQUAR[I1]US\b")),
    ("DRINK_SPORTS_ISOTONIC", "ISOTONIC", re.compile(r"\b[I1]S[O0]T[O0]N[I1]C\b")),
    # Mineral water (placed AFTER AQUAFINA SODA!)
    ("DRINK_MINERAL_WATER", "AQUAFINA", re.compile(r"\bAQUAF[I1]NA\b|\bQUAF[I1]NA\b")),
    ("DRINK_MINERAL_WATER", "LAVIE", re.compile(r"\bLA\s*V[I1]E\b")),
    ("DRINK_MINERAL_WATER", "DASANI", re.compile(r"\bDASAN[I1]\b")),
    ("DRINK_MINERAL_WATER", "SATORI", re.compile(r"\bSAT[O0]R[I1]\b")),
    ("DRINK_MINERAL_WATER", "VINH HAO", re.compile(r"\bV[I1]NH\s*HA[O0]\b")),
    ("DRINK_MINERAL_WATER", "ION LIFE", re.compile(r"\b[I1]\s*[O0]N\s*L[I1]FE\b")),
    # Cola
    ("DRINK_COLA", "COCA-COLA", re.compile(r"\bC[O0]CA\b|\bC[O0]KE\b")),
    ("DRINK_COLA", "PEPSI", re.compile(r"\bPEPS[I1]\b")),
    # Citrus / Soda
    ("DRINK_CITRUS_SODA", "7UP", re.compile(r"\b7\s*UP\b")),
    ("DRINK_CITRUS_SODA", "SPRITE", re.compile(r"\bSPR[I1]TE\b")),
    ("DRINK_CITRUS_SODA", "MIRINDA", re.compile(r"\bM[I1]R[I1]NDA\b")),
    ("DRINK_CITRUS_SODA", "FANTA", re.compile(r"\bFANTA\b")),
    ("DRINK_CITRUS_SODA", "MOUNTAIN DEW", re.compile(r"\bM[O0]UNTA[I1]N\s*DEW\b|\bMTN\s*DEW\b")),
    ("DRINK_CITRUS_SODA", "SCHWEPPES", re.compile(r"\bSCHWEPPES\b")),
    ("DRINK_CITRUS_SODA", "SAXI", re.compile(r"\bSA\s*X[I1]\b")),
    # Bottled / canned coffee
    ("DRINK_BOTTLED_COFFEE", "HIGHLANDS", re.compile(r"\bH[I1]GHLANDS\b")),
    ("DRINK_BOTTLED_COFFEE", "NESCAFE", re.compile(r"\bNESCAFE\b")),
    ("DRINK_BOTTLED_COFFEE", "GEORGIA", re.compile(r"\bGE[O0]RG[I1]A\b")),
    ("DRINK_BOTTLED_COFFEE", "KIRIN", re.compile(r"\bK[I1]R[I1]N\b")),
    # Milk carton (placed BEFORE generic ENERGY fallback so "MILO ENERGY" stays MILK!)
    ("DRINK_MILK_CARTON", "MILO", re.compile(r"\bM[I1]L[O0]\b")),
    ("DRINK_MILK_CARTON", "OVALTINE", re.compile(r"\b[O0]VALT[I1]NE\b")),
    ("DRINK_MILK_CARTON", "VINAMILK", re.compile(r"\bV[I1]NAM[I1]LK\b")),
    ("DRINK_MILK_CARTON", "TRUE MILK", re.compile(r"\bTRUE\s*M[I1]LK\b")),
    ("DRINK_MILK_CARTON", "DUTCH LADY", re.compile(r"\bDUTCH\s*LADY\b")),
    ("DRINK_MILK_CARTON", "KUN", re.compile(r"\bKUN\b")),
    # Yogurt probiotic
    ("DRINK_YOGURT_PROBIOTIC", "YOMOST", re.compile(r"\bY[O0]M[O0]ST\b")),
    ("DRINK_YOGURT_PROBIOTIC", "YAKULT", re.compile(r"\bYAKULT\b")),
    ("DRINK_YOGURT_PROBIOTIC", "NUTRIBOOST", re.compile(r"\bNUTR[I1]B[O0]{2}ST\b")),
    ("DRINK_YOGURT_PROBIOTIC", "PROBI", re.compile(r"\bPR[O0]B[I1]\b")),
    # Soy / Nut milk
    ("DRINK_SOY_NUT_MILK", "FAMI", re.compile(r"\bFAM[I1]\b")),
    ("DRINK_SOY_NUT_MILK", "VINASOY", re.compile(r"\bV[I1]NAS[O0]Y\b")),
    ("DRINK_SOY_NUT_MILK", "VEYO", re.compile(r"\bVEY[O0]\b")),
    # Coconut water
    ("DRINK_COCONUT_WATER", "COCOXIM", re.compile(r"\bC[O0]C[O0]X[I1]M\b")),
    ("DRINK_COCONUT_WATER", "VIETCOCO", re.compile(r"\bV[I1]ETC[O0]C[O0]\b")),
    # Herbal tea
    ("DRINK_KOMBUCHA_HERBAL", "WONDERFARM", re.compile(r"\bW[O0]NDERFARM\b")),
    ("DRINK_KOMBUCHA_HERBAL", "DR THANH", re.compile(r"\bDR\.?\s*THANH\b")),
    ("DRINK_KOMBUCHA_HERBAL", "BI DAO", re.compile(r"\bB[I1]\s*DA[O0]\b")),
    # Beer
    ("DRINK_BEER", "HEINEKEN", re.compile(r"\bHE[I1]NEKEN\b")),
    ("DRINK_BEER", "TIGER", re.compile(r"\bT[I1]GER\b")),
    ("DRINK_BEER", "SAIGON", re.compile(r"\bSA[I1]\s*G[O0]N\b")),
    ("DRINK_BEER", "STRONGBOW", re.compile(r"\bSTR[O0]NGB[O0]W\b")),
    ("DRINK_BEER", "BUDWEISER", re.compile(r"\bBUDWE[I1]SER\b")),
    # Generic energy drink descriptors (safe AFTER milk/tea/soda/water brands!)
    ("DRINK_ENERGY", "NUOC TANG LUC", re.compile(r"\bNU[O0]C\s*TANG\s*LUC\b|\bTANG\s*LUC\b")),
    ("DRINK_ENERGY", "ENERGY DRINK", re.compile(r"\bEN[EA][RN]GY\b")),
)

# Chu y: TUYET DOI khong match "KHONG DO" (Tra Xanh Khong Do van co duong!)
_ZERO_SUGAR_RE = re.compile(
    r"\bZER[O0]\b|\bN[O0]\s+SUGAR\b|\bSUGAR\s*FREE\b|\bKH[O0]NG\s+DU[O0]NG\b|\b0\s*CAL[O0]\b|\bKH[O0]NG\s*CAL[O0]\b"
)

_VOLUME_ALLOW_ML = (
    180.0, 200.0, 235.0, 250.0, 320.0, 325.0, 330.0, 350.0,
    390.0, 450.0, 455.0, 500.0, 1000.0, 1250.0, 1500.0,
)
_VOLUME_RE = re.compile(r"(?<!\d)(\d(?:[.,]\d{1,2})?|\d{3,4})\s*(ML|L)\b")


def match_drink_label_text(raw_text: str) -> tuple[str | None, str | None, bool, float | None]:
    """Tra ve `(class_code, brand_name, zero_sugar, volume_ml)` tu chu OCR."""
    norm = normalize_ocr_text(raw_text)
    if not norm:
        return None, None, False, None

    matched_class: str | None = None
    matched_brand: str | None = None
    for cls_code, brand, pat in VN_DRINK_OCR_RULES:
        if pat.search(norm):
            matched_class = cls_code
            matched_brand = brand
            break

    zero_sugar = bool(_ZERO_SUGAR_RE.search(norm))

    volume_ml: float | None = None
    for m in _VOLUME_RE.finditer(norm):
        val_s = m.group(1).replace(",", ".")
        unit = m.group(2)
        try:
            val = float(val_s)
        except ValueError:
            continue
        ml = val * 1000.0 if unit == "L" else val
        if 100.0 <= ml <= 2000.0:
            # Chi nhan cac the tich pho bien (hoac xap xi <= 20 ml) de tranh so nhieu
            best = min(_VOLUME_ALLOW_ML, key=lambda v: abs(v - ml))
            if abs(best - ml) <= (50.0 if ml >= 1000.0 else 15.0):
                volume_ml = best
                break
            volume_ml = round(ml, 0)
            break

    return matched_class, matched_brand, zero_sugar, volume_ml


# --------------------------------------------------------------------------- #
# DrinkLabelOcrService (Lazy, Thread-Safe, Zero cv2/scipy)
# --------------------------------------------------------------------------- #
class DrinkLabelOcrService:
    """Doc chu nhan do uong bang 2 model ONNX sieu nhe (det ~4.5MB + rec ~8.6MB)."""

    def __init__(
        self,
        det_path: str | Path | None = None,
        rec_path: str | Path | None = None,
        manifest_path: Path = DEFAULT_OCR_MANIFEST_PATH,
        channel_order: str = "BGR",
    ) -> None:
        self._explicit_det = str(det_path) if det_path is not None else None
        self._explicit_rec = str(rec_path) if rec_path is not None else None
        self._manifest = _load_ocr_manifest(manifest_path)
        self._channel_order = channel_order.upper()
        self._lock = threading.Lock()
        self._det_sess: Any = None
        self._rec_sess: Any = None
        self._det_input_name = "x"
        self._rec_input_name = "x"
        self._characters: list[str] = [str(c) for c in (self._manifest.get("characters") or [])]
        self._download_attempted = False
        self._load_failed = False

        det_cfg = self._manifest.get("det") or {}
        rec_cfg = self._manifest.get("rec") or {}
        self.det_max_side = int(det_cfg.get("max_side", 480))
        self.det_prob_thr = float(det_cfg.get("prob_threshold", 0.30))
        self.det_box_thr = float(det_cfg.get("box_threshold", 0.42))
        self.rec_img_h = int(rec_cfg.get("img_height", 48))
        self.rec_max_w = int(rec_cfg.get("max_width", 224))

    @staticmethod
    def _is_enabled() -> bool:
        raw = os.environ.get("VIGOR_OCR_ENABLED", "1").strip().lower()
        return raw not in {"0", "false", "no", "off"}

    def _resolve_pair_paths(self) -> tuple[Path | None, Path | None]:
        det_cfg = self._manifest.get("det") or {}
        rec_cfg = self._manifest.get("rec") or {}
        det_file = str(det_cfg.get("active_file") or DEFAULT_DET_FILE)
        rec_file = str(rec_cfg.get("active_file") or DEFAULT_REC_FILE)

        det_exp = self._explicit_det or os.environ.get("VIGOR_OCR_DET_PATH")
        rec_exp = self._explicit_rec or os.environ.get("VIGOR_OCR_REC_PATH")
        det_p = Path(det_exp) if det_exp else (DEFAULT_WEIGHTS_DIR / det_file)
        rec_p = Path(rec_exp) if rec_exp else (DEFAULT_WEIGHTS_DIR / rec_file)

        if det_p.is_file() and rec_p.is_file():
            return det_p, rec_p
        if det_exp or rec_exp or self._download_attempted:
            return None, None

        self._download_attempted = True
        for key, target_p, cfg, url_env in (
            ("det", det_p, det_cfg, "VIGOR_OCR_DET_URL"),
            ("rec", rec_p, rec_cfg, "VIGOR_OCR_REC_URL"),
        ):
            if target_p.is_file():
                continue
            url = (os.environ.get(url_env) or str(cfg.get("download_url") or "")).strip()
            if not url:
                return None, None
            expected_sha = str(cfg.get("sha256") or "").strip() or None
            target_p.parent.mkdir(parents=True, exist_ok=True)
            tmp = target_p.with_suffix(target_p.suffix + ".part")
            try:
                logger.info("Dang tai trong so OCR (%s) tu %s", key, url)
                if url.lower().startswith("s3://"):
                    _download_s3_uri(url, tmp)
                else:
                    req = urllib.request.Request(url, headers={"User-Agent": "VigorAI-Backend/1.0"})
                    with urllib.request.urlopen(req, timeout=30) as resp, tmp.open("wb") as fh:
                        while True:
                            chunk = resp.read(1024 * 1024)
                            if not chunk:
                                break
                            fh.write(chunk)
                if expected_sha:
                    actual = _compute_file_sha256(tmp)
                    if actual.lower() != expected_sha.lower():
                        tmp.unlink(missing_ok=True)
                        logger.error("SHA-256 OCR %s khong khop: %s != %s", key, actual, expected_sha)
                        return None, None
                tmp.replace(target_p)
            except Exception as exc:
                tmp.unlink(missing_ok=True)
                logger.warning("Khong tai duoc trong so OCR %s: %s", key, exc)
                return None, None
        return (det_p, rec_p) if (det_p.is_file() and rec_p.is_file()) else (None, None)

    def _ensure_loaded(self) -> bool:
        if not self._is_enabled() or np is None:
            return False
        if self._det_sess is not None and self._rec_sess is not None:
            return True
        if self._load_failed:
            return False
        with self._lock:
            if self._det_sess is not None and self._rec_sess is not None:
                return True
            if self._load_failed:
                return False
            det_p, rec_p = self._resolve_pair_paths()
            if det_p is None or rec_p is None:
                self._load_failed = True
                return False
            try:
                import onnxruntime as ort

                opts = ort.SessionOptions()
                opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
                default_threads = min(4, max(2, (os.cpu_count() or 8) // 2))
                threads_raw = os.environ.get("VIGOR_OCR_ORT_THREADS", "").strip()
                opts.intra_op_num_threads = int(threads_raw) if threads_raw.isdigit() else default_threads
                opts.inter_op_num_threads = 1

                det_sess = ort.InferenceSession(str(det_p), sess_options=opts, providers=["CPUExecutionProvider"])
                rec_sess = ort.InferenceSession(str(rec_p), sess_options=opts, providers=["CPUExecutionProvider"])
                meta_char = (rec_sess.get_modelmeta().custom_metadata_map or {}).get("character")
                if meta_char:
                    parsed_chars = meta_char.splitlines()
                    if parsed_chars:
                        self._characters = parsed_chars
                self._det_input_name = det_sess.get_inputs()[0].name
                self._rec_input_name = rec_sess.get_inputs()[0].name
                self._det_sess = det_sess
                self._rec_sess = rec_sess
                return True
            except Exception as exc:
                self._load_failed = True
                logger.warning("Khong nap duoc OCR ONNX: %s", exc)
                return False

    @property
    def available(self) -> bool:
        if not self._is_enabled() or np is None:
            return False
        if self._det_sess is not None and self._rec_sess is not None:
            return True
        if self._load_failed:
            return False
        det_cfg = self._manifest.get("det") or {}
        rec_cfg = self._manifest.get("rec") or {}
        det_p = Path(self._explicit_det or os.environ.get("VIGOR_OCR_DET_PATH") or (DEFAULT_WEIGHTS_DIR / str(det_cfg.get("active_file") or DEFAULT_DET_FILE)))
        rec_p = Path(self._explicit_rec or os.environ.get("VIGOR_OCR_REC_PATH") or (DEFAULT_WEIGHTS_DIR / str(rec_cfg.get("active_file") or DEFAULT_REC_FILE)))
        return (det_p.is_file() and rec_p.is_file()) or (
            bool(os.environ.get("VIGOR_OCR_DET_URL") or det_cfg.get("download_url"))
            and bool(os.environ.get("VIGOR_OCR_REC_URL") or rec_cfg.get("download_url"))
            and not self._download_attempted
        )

    def detect_text_boxes(self, crop_image) -> list[tuple[int, int, int, int, float]]:
        """Phat hien vung van ban tren anh crop chai/lon nuoc uong."""
        if not self._ensure_loaded() or np is None:
            return []
        from PIL import Image

        rgb = crop_image.convert("RGB")
        orig_w, orig_h = rgb.size
        if orig_w < 24 or orig_h < 24:
            return []

        scale = min(1.0, float(self.det_max_side) / float(max(orig_w, orig_h)))
        sw = max(32, int(round(orig_w * scale)))
        sh = max(32, int(round(orig_h * scale)))
        pad_w = max(32, ((sw + 31) // 32) * 32)
        pad_h = max(32, ((sh + 31) // 32) * 32)
        resized = rgb.resize((sw, sh), Image.Resampling.BILINEAR) if (sw, sh) != (orig_w, orig_h) else rgb

        arr = np.zeros((pad_h, pad_w, 3), dtype=np.float32)
        r_arr = np.asarray(resized, dtype=np.float32)
        if self._channel_order == "BGR":
            r_arr = r_arr[:, :, ::-1]
        arr[:sh, :sw, :] = r_arr * (1.0 / 255.0)
        mean = np.asarray(_DET_MEAN, dtype=np.float32)
        std = np.asarray(_DET_STD, dtype=np.float32)
        arr = (arr - mean) / std
        blob = np.ascontiguousarray(arr.transpose(2, 0, 1))[None, ...]

        with self._lock:
            out = self._det_sess.run(None, {self._det_input_name: blob})[0]
        prob = out[0, 0] if out.ndim == 4 else out[0]
        return extract_text_boxes_from_prob_map(
            prob,
            orig_w=orig_w,
            orig_h=orig_h,
            scaled_w=sw,
            scaled_h=sh,
            prob_threshold=self.det_prob_thr,
            box_threshold=self.det_box_thr,
            max_boxes=6,
        )

    def recognize_crops(self, crops: list[Any]) -> list[tuple[str, float]]:
        """Nhan dien chu cho nhieu anh dong van ban trong 1 luot ONNX batch duy nhat."""
        if not crops or not self._ensure_loaded() or np is None:
            return []
        from PIL import Image

        img_h = self.rec_img_h
        max_w = self.rec_max_w
        prepped: list[np.ndarray] = []
        widths: list[int] = []
        for crop in crops:
            rgb = crop.convert("RGB")
            cw, ch = rgb.size
            if cw <= 0 or ch <= 0:
                continue
            target_w = max(16, min(max_w, int(round(cw * (float(img_h) / float(ch))))))
            resized = rgb.resize((target_w, img_h), Image.Resampling.BILINEAR)
            arr = np.asarray(resized, dtype=np.float32)
            if self._channel_order == "BGR":
                arr = arr[:, :, ::-1]
            arr = (arr * (1.0 / 255.0) - 0.5) / 0.5
            prepped.append(arr)
            widths.append(target_w)

        if not prepped:
            return []
        batch_w = max(widths)
        batch = np.zeros((len(prepped), 3, img_h, batch_w), dtype=np.float32)
        for i, arr in enumerate(prepped):
            batch[i, :, :, : widths[i]] = arr.transpose(2, 0, 1)

        with self._lock:
            out = self._rec_sess.run(None, {self._rec_input_name: batch})[0]
        return ctc_greedy_decode(out, self._characters)

    def _read_label_once(self, crop_image, *, min_line_conf: float = 0.50) -> OcrLabelResult:
        boxes = self.detect_text_boxes(crop_image)
        if not boxes:
            return OcrLabelResult(lines=[], normalized_text="")
        crops = [crop_image.crop((x1, y1, x2, y2)) for x1, y1, x2, y2, _ in boxes]
        decoded = self.recognize_crops(crops)
        kept = [(txt, conf) for txt, conf in decoded if txt and conf >= min_line_conf]
        if not kept:
            return OcrLabelResult(lines=[], normalized_text="")
        joined = " ".join(txt for txt, _ in kept)
        norm = normalize_ocr_text(joined)
        cls_code, brand, zero_sugar, vol_ml = match_drink_label_text(norm)
        return OcrLabelResult(
            lines=kept,
            normalized_text=norm,
            matched_class_code=cls_code,
            matched_brand=brand,
            zero_sugar=zero_sugar,
            volume_ml=vol_ml,
        )

    @staticmethod
    def _enhance_label_crop_for_ocr(crop_image):
        """Tang tuong phan & do net nhan chai rong / bi choi sang (0 dependency ngoai Pillow)."""
        from PIL import ImageEnhance, ImageOps

        rgb = crop_image.convert("RGB")
        boosted = ImageOps.autocontrast(rgb, cutoff=2)
        boosted = ImageEnhance.Contrast(boosted).enhance(1.45)
        boosted = ImageEnhance.Sharpness(boosted).enhance(1.6)
        return boosted

    def read_label(self, crop_image, *, min_line_conf: float = 0.50) -> OcrLabelResult:
        """Doc toan bo nhan chai/lon -> khop thuong hieu VN, khong duong va dung tich ml."""
        if not self._ensure_loaded():
            return OcrLabelResult(lines=[], normalized_text="")
        res1 = self._read_label_once(crop_image, min_line_conf=min_line_conf)
        if res1.matched_class_code is not None:
            return res1
        # Pass 2 (chi chay khi pass 1 chua khop nhan): tang tuong phan cho chai rong / loa sang
        try:
            enhanced = self._enhance_label_crop_for_ocr(crop_image)
        except Exception:
            return res1
        res2 = self._read_label_once(enhanced, min_line_conf=min_line_conf)
        if res2.matched_class_code is not None:
            return res2
        if len(res2.normalized_text) > len(res1.normalized_text):
            return res2
        return res1


_ocr_service: DrinkLabelOcrService | None = None
_ocr_lock = threading.Lock()


def get_drink_ocr_service() -> DrinkLabelOcrService:
    global _ocr_service
    if _ocr_service is None:
        with _ocr_lock:
            if _ocr_service is None:
                _ocr_service = DrinkLabelOcrService()
    return _ocr_service


def reset_drink_ocr_service() -> None:
    global _ocr_service
    with _ocr_lock:
        _ocr_service = None
