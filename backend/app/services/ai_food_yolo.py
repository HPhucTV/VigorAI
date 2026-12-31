# [OWNER: M4] AI Model B Service - YOLOv8 Food Detection & Macro Estimator (T-M4-04, T-M4-06)
"""Nhan dien mon an tu anh, quy doi bbox -> gram -> Calo/Macro (tra `food_nutrition_catalog`).

Ho tro 2 backend suy luan:
1. ONNX Runtime thuan (`onnxruntime` + `numpy` + `PIL`) cho file `.onnx`:
   - Khong can PyTorch/OpenCV/Ultralytics tren server Production (nhe RAM, nhanh CPU).
   - Tu doc danh sach ten lop tu metadata ONNX hoac `backend/ai_models/model_b_manifest.json`.
   - Letterbox dung chuan YOLOv8 + NMS theo lop + loc trung cheo lop (`cross_class_iou`).
2. Ultralytics (`ultralytics.YOLO`) cho file `.pt` (hoac model gia trong unit test).

Phan tinh toan thuan (quy doi gram, dinh duong, NMS, decode output) khong can onnxruntime/ultralytics
de import hay chay unit test.

Bien moi truong (deu tuy chon):
    VIGOR_FOOD_MODEL_PATH     duong dan weights (.onnx hoac .pt); uu tien manifest / weights/
    VIGOR_FOOD_MODEL_URL      URL HTTPS de tu dong tai weights neu chua co tren dia (Railway/Docker)
    VIGOR_FOOD_MODEL_SHA256   SHA-256 kiem tra toan ven khi tai tu URL
    VIGOR_FOOD_MODEL_VERSION  chuoi phien ban tra ve cho client
    VIGOR_FOOD_CONF           nguong tin cay toi thieu (mac dinh 0.30 hoac theo manifest)
    VIGOR_FOOD_IOU            nguong NMS cung lop (mac dinh 0.45 hoac theo manifest)
    VIGOR_FOOD_CROSS_IOU      nguong loai trung cheo lop (mac dinh 0.75; 0 de tat)
    VIGOR_FOOD_IMGSZ          kich thuoc anh suy luan (mac dinh 640)
    VIGOR_FOOD_DEVICE         cpu (mac dinh) | 0 (GPU cho .pt)
    VIGOR_FOOD_ORT_THREADS    so luong CPU cho ONNX Runtime (mac dinh tu dong)
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import logging
import os
import threading
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import numpy as np
except ImportError:  # pragma: no cover - optional when scientific deps omitted
    np = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

# Quy doi khau phan: gram = default_serving_g * clamp(area_ratio / REF_AREA_RATIO, 0.4, 2.5)
MIN_SCALE = 0.4
MAX_SCALE = 2.5
REF_AREA_RATIO = 0.25
MAX_ITEMS = 20
MIN_BOX_SIDE = 0.01  # bo bbox qua nho (< 1% canh anh), thuong la nhieu
MAX_IMAGE_PIXELS = 40_000_000  # chan decompression bomb (~40 MP)
LETTERBOX_PAD_VALUE = 114

DISCLAIMER = (
    "Lượng calo được AI ước chừng trong khoảng tham khảo từ hình ảnh "
    "(nước lọc đóng chai không đường ~0 kcal); bạn có thể kéo thanh trượt để chỉnh khẩu phần."
)
EMPTY_DISCLAIMER = (
    "Chưa nhận diện được món ăn hay đồ uống nào trong ảnh. Hãy chụp rõ hơn, đủ sáng, "
    "hoặc thêm món thủ công."
)

# Catalog bo sung cho nhom Nuoc uong & Banh snack / Do an nhanh (khop food_classes.py v1.2)
EXTENDED_BEVERAGE_SNACK_CATALOG: list[dict[str, Any]] = [
    {
        "class_code": "BOTTLED_DRINK",
        "name_vi": "Nước đóng chai / Nước giải khát",
        "kcal_per_100g": 28.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 7.0,
        "fat_per_100g": 0.0,
        "default_serving_g": 450.0,
        "kcal_spread_ratio": 0.40,
    },
    {
        "class_code": "COFFEE_MILK_TEA",
        "name_vi": "Cà phê sữa đá / Latte / Trà sữa ly",
        "kcal_per_100g": 54.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 9.2,
        "fat_per_100g": 1.6,
        "default_serving_g": 350.0,
        "kcal_spread_ratio": 0.30,
    },
    {
        "class_code": "FRUIT_JUICE_SMOOTHIE",
        "name_vi": "Nước ép / Sinh tố trái cây",
        "kcal_per_100g": 46.0,
        "protein_per_100g": 0.6,
        "carbs_per_100g": 10.8,
        "fat_per_100g": 0.2,
        "default_serving_g": 300.0,
        "kcal_spread_ratio": 0.28,
    },
    {
        "class_code": "COOKIE_BISCUIT",
        "name_vi": "Bánh quy (Oreo / Goute / Cosy / AFC / Danisa / Slide)",
        "kcal_per_100g": 480.0,
        "protein_per_100g": 5.5,
        "carbs_per_100g": 64.0,
        "fat_per_100g": 22.0,
        "default_serving_g": 45.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CAKE_MUFFIN_PASTRY",
        "name_vi": "Bánh ngọt / Bông lan (Chocopie / Custas / Karò / Tipo / Solite / C'est Bon)",
        "kcal_per_100g": 345.0,
        "protein_per_100g": 5.0,
        "carbs_per_100g": 48.0,
        "fat_per_100g": 15.0,
        "default_serving_g": 90.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "DONUT_WAFFLE_PANCAKE",
        "name_vi": "Bánh Donut / Pancake / Waffle",
        "kcal_per_100g": 360.0,
        "protein_per_100g": 5.8,
        "carbs_per_100g": 47.0,
        "fat_per_100g": 16.5,
        "default_serving_g": 85.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CROISSANT_SWEET_BREAD",
        "name_vi": "Bánh sừng bò / Bánh mì ngọt",
        "kcal_per_100g": 385.0,
        "protein_per_100g": 7.8,
        "carbs_per_100g": 46.0,
        "fat_per_100g": 18.5,
        "default_serving_g": 75.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CHIPS_POPCORN_SNACK",
        "name_vi": "Bánh snack / Bim bim (Poca / Oishi / Chikki / Toonies / Lay's)",
        "kcal_per_100g": 510.0,
        "protein_per_100g": 6.5,
        "carbs_per_100g": 53.0,
        "fat_per_100g": 30.0,
        "default_serving_g": 45.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "CHOCOLATE_CANDY",
        "name_vi": "Sô-cô-la / Kẹo thanh (KitKat / Snickers / M&M's)",
        "kcal_per_100g": 525.0,
        "protein_per_100g": 5.2,
        "carbs_per_100g": 59.0,
        "fat_per_100g": 29.0,
        "default_serving_g": 40.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "ICE_CREAM_DESSERT",
        "name_vi": "Kem / Pudding tráng miệng",
        "kcal_per_100g": 207.0,
        "protein_per_100g": 3.5,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 11.0,
        "default_serving_g": 100.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "FRENCH_FRIES",
        "name_vi": "Khoai tây chiên",
        "kcal_per_100g": 312.0,
        "protein_per_100g": 3.4,
        "carbs_per_100g": 41.0,
        "fat_per_100g": 15.0,
        "default_serving_g": 110.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BURGER_PIZZA_FASTFOOD",
        "name_vi": "Burger / Hamburger / Fastfood",
        "kcal_per_100g": 266.0,
        "protein_per_100g": 12.5,
        "carbs_per_100g": 30.0,
        "fat_per_100g": 10.5,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.22,
    },
    # Mon Viet pho bien bo sung cho v1.3 (RAU_MUONG_XAO da co trong FOOD_CATALOG_SEED)
    {
        "class_code": "BUN_BO_HUE",
        "name_vi": "Bún bò Huế",
        "kcal_per_100g": 108.0,
        "protein_per_100g": 6.8,
        "carbs_per_100g": 13.5,
        "fat_per_100g": 3.0,
        "default_serving_g": 480.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "COM_CHIEN",
        "name_vi": "Cơm chiên / Cơm rang",
        "kcal_per_100g": 168.0,
        "protein_per_100g": 5.8,
        "carbs_per_100g": 24.5,
        "fat_per_100g": 5.2,
        "default_serving_g": 300.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "XOI_MAN",
        "name_vi": "Xôi / Xôi mặn",
        "kcal_per_100g": 215.0,
        "protein_per_100g": 5.5,
        "carbs_per_100g": 37.0,
        "fat_per_100g": 5.0,
        "default_serving_g": 220.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "GOI_CUON_NEM",
        "name_vi": "Gỏi cuốn / Chả giò",
        "kcal_per_100g": 155.0,
        "protein_per_100g": 7.5,
        "carbs_per_100g": 20.0,
        "fat_per_100g": 5.0,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "BUN_DAU",
        "name_vi": "Bún đậu mắm tôm",
        "kcal_per_100g": 162.0,
        "protein_per_100g": 8.5,
        "carbs_per_100g": 18.5,
        "fat_per_100g": 6.0,
        "default_serving_g": 400.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CHAO_THIT",
        "name_vi": "Cháo lòng / Cháo thịt",
        "kcal_per_100g": 78.0,
        "protein_per_100g": 5.2,
        "carbs_per_100g": 9.8,
        "fat_per_100g": 2.0,
        "default_serving_g": 380.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BANH_CUON",
        "name_vi": "Bánh cuốn nóng",
        "kcal_per_100g": 145.0,
        "protein_per_100g": 5.2,
        "carbs_per_100g": 22.5,
        "fat_per_100g": 3.8,
        "default_serving_g": 250.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BANH_GIO",
        "name_vi": "Bánh giò",
        "kcal_per_100g": 165.0,
        "protein_per_100g": 6.5,
        "carbs_per_100g": 21.0,
        "fat_per_100g": 6.0,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "COM_XANH",
        "name_vi": "Cốm / Bánh cốm",
        "kcal_per_100g": 310.0,
        "protein_per_100g": 6.2,
        "carbs_per_100g": 67.0,
        "fat_per_100g": 1.8,
        "default_serving_g": 100.0,
        "kcal_spread_ratio": 0.22,
    },
    # Them 9 mon Viet bo sung cho v1.4 (CANH_CHUA_CA da co trong FOOD_CATALOG_SEED)
    {
        "class_code": "BANH_XEO",
        "name_vi": "Bánh xèo / Bánh khọt",
        "kcal_per_100g": 205.0,
        "protein_per_100g": 6.5,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 9.2,
        "default_serving_g": 220.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BUN_RIEU",
        "name_vi": "Bún riêu cua",
        "kcal_per_100g": 92.0,
        "protein_per_100g": 6.0,
        "carbs_per_100g": 11.8,
        "fat_per_100g": 2.3,
        "default_serving_g": 450.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "HU_TIEU",
        "name_vi": "Hủ tiếu / Bánh canh",
        "kcal_per_100g": 96.0,
        "protein_per_100g": 6.0,
        "carbs_per_100g": 13.5,
        "fat_per_100g": 2.0,
        "default_serving_g": 450.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BANH_BAO",
        "name_vi": "Bánh bao",
        "kcal_per_100g": 245.0,
        "protein_per_100g": 8.5,
        "carbs_per_100g": 37.5,
        "fat_per_100g": 6.5,
        "default_serving_g": 140.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BANH_CHUNG_TET",
        "name_vi": "Bánh chưng / Bánh tét",
        "kcal_per_100g": 215.0,
        "protein_per_100g": 6.2,
        "carbs_per_100g": 34.0,
        "fat_per_100g": 6.0,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "THIT_KHO_TRUNG",
        "name_vi": "Thịt kho tàu (Thịt kho trứng)",
        "kcal_per_100g": 235.0,
        "protein_per_100g": 13.5,
        "carbs_per_100g": 4.5,
        "fat_per_100g": 18.0,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CA_KHO_TO",
        "name_vi": "Cá kho tộ",
        "kcal_per_100g": 175.0,
        "protein_per_100g": 19.5,
        "carbs_per_100g": 4.0,
        "fat_per_100g": 8.8,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "MI_QUANG_XAO",
        "name_vi": "Mì Quảng / Cao lầu / Mì xào",
        "kcal_per_100g": 142.0,
        "protein_per_100g": 7.2,
        "carbs_per_100g": 19.0,
        "fat_per_100g": 4.2,
        "default_serving_g": 360.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "COM_GA_XOI_MO",
        "name_vi": "Cơm gà xối mỡ",
        "kcal_per_100g": 182.0,
        "protein_per_100g": 10.5,
        "carbs_per_100g": 22.0,
        "fat_per_100g": 5.8,
        "default_serving_g": 360.0,
        "kcal_spread_ratio": 0.22,
    },
    # 8 nhom Nuoc uong nhan hieu & bao bi cho v1.5 (50..57) - hieu chuan dung the tich & kcal bao bi VN (v1.9)
    {
        "class_code": "DRINK_COLA",
        "name_vi": "Nước ngọt Cola (Coca-Cola / Pepsi)",
        "kcal_per_100g": 42.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 10.6,
        "fat_per_100g": 0.0,
        "default_serving_g": 320.0,
        "kcal_spread_ratio": 0.18,
    },
    {
        "class_code": "DRINK_CITRUS_SODA",
        "name_vi": "Nước ngọt có gas (7Up / Sprite / Mirinda / Fanta / Mountain Dew / Xá xị)",
        "kcal_per_100g": 41.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 10.2,
        "fat_per_100g": 0.0,
        "default_serving_g": 320.0,
        "kcal_spread_ratio": 0.18,
    },
    {
        "class_code": "DRINK_ENERGY",
        "name_vi": "Nước tăng lực (Sting / ABBEN / Red Bull / Warrior / Number 1 / 247)",
        "kcal_per_100g": 73.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 18.2,
        "fat_per_100g": 0.0,
        "default_serving_g": 330.0,
        "kcal_spread_ratio": 0.14,
    },
    {
        "class_code": "DRINK_SPORTS_ISOTONIC",
        "name_vi": "Nước điện giải (Revive / Chanh muối / Pocari / Aquarius)",
        "kcal_per_100g": 26.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 6.5,
        "fat_per_100g": 0.0,
        "default_serving_g": 500.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "DRINK_BOTTLED_TEA",
        "name_vi": "Trà đóng chai (Tea+ / C2 / Không Độ / Boncha / Cozy)",
        "kcal_per_100g": 20.5,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 5.1,
        "fat_per_100g": 0.0,
        "default_serving_g": 450.0,
        "kcal_spread_ratio": 0.28,
    },
    {
        "class_code": "DRINK_BOTTLED_COFFEE",
        "name_vi": "Cà phê lon / chai (Highlands / Kirin / Nescafé / G7 / Boss)",
        "kcal_per_100g": 60.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 9.8,
        "fat_per_100g": 1.6,
        "default_serving_g": 235.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "DRINK_MILK_CARTON",
        "name_vi": "Sữa hộp / Sữa bịch / Lúa mạch (Vinamilk / TH / Milo / Ovaltine / Kun / Dutch Lady)",
        "kcal_per_100g": 70.0,
        "protein_per_100g": 3.0,
        "carbs_per_100g": 9.2,
        "fat_per_100g": 2.4,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "DRINK_MINERAL_WATER",
        "name_vi": "Nước suối / Nước khoáng (Aquafina / LaVie / Satori / i-on Life / Vĩnh Hảo)",
        "kcal_per_100g": 0.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 0.0,
        "fat_per_100g": 0.0,
        "default_serving_g": 500.0,
        "kcal_spread_ratio": 0.0,
    },
    # 3 nhom do uong bo sung cho v1.6 (cac lop Gym/healthy con lai dung san FOOD_CATALOG_SEED cua M3)
    {
        "class_code": "DRINK_COCONUT_WATER",
        "name_vi": "Nước dừa tươi / đóng hộp (Cocoxim / Vietcoco)",
        "kcal_per_100g": 19.0,
        "protein_per_100g": 0.7,
        "carbs_per_100g": 3.7,
        "fat_per_100g": 0.2,
        "default_serving_g": 330.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "DRINK_YOGURT_PROBIOTIC",
        "name_vi": "Sữa chua uống / Trái cây (Yomost / Yakult / Nutriboost / Probi)",
        "kcal_per_100g": 65.0,
        "protein_per_100g": 1.3,
        "carbs_per_100g": 14.5,
        "fat_per_100g": 0.2,
        "default_serving_g": 170.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "DRINK_BEER",
        "name_vi": "Bia (Heineken / Tiger / Sài Gòn)",
        "kcal_per_100g": 43.0,
        "protein_per_100g": 0.5,
        "carbs_per_100g": 3.6,
        "fat_per_100g": 0.0,
        "default_serving_g": 330.0,
        "kcal_spread_ratio": 0.20,
    },
    # 26 mon Viet, trai cay, rau cu & do uong bo sung cho v1.7 (5 mon Gym con lai da co san trong FOOD_CATALOG_SEED)
    {
        "class_code": "BANH_BEO_BOT_LOC",
        "name_vi": "Bánh bèo / Bánh bột lọc",
        "kcal_per_100g": 178.0,
        "protein_per_100g": 4.8,
        "carbs_per_100g": 31.0,
        "fat_per_100g": 4.0,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BANH_TRANG_NUONG",
        "name_vi": "Bánh tráng nướng",
        "kcal_per_100g": 285.0,
        "protein_per_100g": 9.5,
        "carbs_per_100g": 36.0,
        "fat_per_100g": 11.5,
        "default_serving_g": 120.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BO_KHO",
        "name_vi": "Bò kho / Cà ri gà",
        "kcal_per_100g": 148.0,
        "protein_per_100g": 11.5,
        "carbs_per_100g": 8.5,
        "fat_per_100g": 7.5,
        "default_serving_g": 350.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BUN_MAM",
        "name_vi": "Bún mắm / Bún chả cá",
        "kcal_per_100g": 112.0,
        "protein_per_100g": 8.2,
        "carbs_per_100g": 13.5,
        "fat_per_100g": 2.8,
        "default_serving_g": 450.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "NEM_CHUA_NUONG",
        "name_vi": "Nem chua / Nem nướng / Thịt xiên",
        "kcal_per_100g": 225.0,
        "protein_per_100g": 14.5,
        "carbs_per_100g": 14.0,
        "fat_per_100g": 12.5,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "SUP_CUA",
        "name_vi": "Súp cua",
        "kcal_per_100g": 82.0,
        "protein_per_100g": 6.5,
        "carbs_per_100g": 8.8,
        "fat_per_100g": 2.2,
        "default_serving_g": 300.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CA_CHIEN_NUONG",
        "name_vi": "Cá chiên / Cá nướng",
        "kcal_per_100g": 192.0,
        "protein_per_100g": 20.5,
        "carbs_per_100g": 3.5,
        "fat_per_100g": 10.5,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "TRUNG_VIT_LON",
        "name_vi": "Trứng vịt lộn / Cút lộn xào me",
        "kcal_per_100g": 182.0,
        "protein_per_100g": 13.6,
        "carbs_per_100g": 4.0,
        "fat_per_100g": 12.4,
        "default_serving_g": 100.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "OC_HAI_SAN",
        "name_vi": "Ốc hấp / Hải sản",
        "kcal_per_100g": 115.0,
        "protein_per_100g": 14.0,
        "carbs_per_100g": 5.5,
        "fat_per_100g": 3.8,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "BANH_PIA_TRUNG_THU",
        "name_vi": "Bánh pía / Bánh đậu xanh / Bánh trung thu",
        "kcal_per_100g": 365.0,
        "protein_per_100g": 6.5,
        "carbs_per_100g": 54.0,
        "fat_per_100g": 13.5,
        "default_serving_g": 100.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "CHE_TROINUOC",
        "name_vi": "Chè trôi nước / Bánh da lợn",
        "kcal_per_100g": 210.0,
        "protein_per_100g": 3.5,
        "carbs_per_100g": 42.0,
        "fat_per_100g": 3.2,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "SUSHI_ROLL",
        "name_vi": "Sushi / Cơm cuộn",
        "kcal_per_100g": 150.0,
        "protein_per_100g": 6.2,
        "carbs_per_100g": 26.0,
        "fat_per_100g": 2.2,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "SPAGHETTI_PASTA",
        "name_vi": "Mì Ý sốt bò bằm / Nui xào",
        "kcal_per_100g": 158.0,
        "protein_per_100g": 7.2,
        "carbs_per_100g": 23.0,
        "fat_per_100g": 4.2,
        "default_serving_g": 280.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "WATERMELON",
        "name_vi": "Dưa hấu",
        "kcal_per_100g": 30.0,
        "protein_per_100g": 0.6,
        "carbs_per_100g": 7.6,
        "fat_per_100g": 0.2,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "ORANGE_CITRUS",
        "name_vi": "Cam / Quýt tươi",
        "kcal_per_100g": 47.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 11.8,
        "fat_per_100g": 0.1,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "MANGO",
        "name_vi": "Xoài (Xoài xanh / Xoài chín)",
        "kcal_per_100g": 60.0,
        "protein_per_100g": 0.8,
        "carbs_per_100g": 15.0,
        "fat_per_100g": 0.4,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "PINEAPPLE",
        "name_vi": "Dứa / Thơm",
        "kcal_per_100g": 50.0,
        "protein_per_100g": 0.5,
        "carbs_per_100g": 13.1,
        "fat_per_100g": 0.1,
        "default_serving_g": 160.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "GRAPES",
        "name_vi": "Nho tươi",
        "kcal_per_100g": 69.0,
        "protein_per_100g": 0.7,
        "carbs_per_100g": 18.1,
        "fat_per_100g": 0.2,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "DRAGON_FRUIT",
        "name_vi": "Thanh long",
        "kcal_per_100g": 51.0,
        "protein_per_100g": 1.1,
        "carbs_per_100g": 11.0,
        "fat_per_100g": 0.4,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "STRAWBERRY_BERRY",
        "name_vi": "Dâu tây / Việt quất",
        "kcal_per_100g": 33.0,
        "protein_per_100g": 0.7,
        "carbs_per_100g": 7.7,
        "fat_per_100g": 0.3,
        "default_serving_g": 120.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "CORN_BOILED",
        "name_vi": "Bắp / Ngô luộc",
        "kcal_per_100g": 96.0,
        "protein_per_100g": 3.4,
        "carbs_per_100g": 21.0,
        "fat_per_100g": 1.5,
        "default_serving_g": 160.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "CARROT_VEG",
        "name_vi": "Cà rốt",
        "kcal_per_100g": 41.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 9.6,
        "fat_per_100g": 0.2,
        "default_serving_g": 100.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "CABBAGE_SPINACH",
        "name_vi": "Bắp cải / Rau bina luộc",
        "kcal_per_100g": 25.0,
        "protein_per_100g": 1.8,
        "carbs_per_100g": 5.2,
        "fat_per_100g": 0.2,
        "default_serving_g": 120.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "DRINK_SOY_NUT_MILK",
        "name_vi": "Sữa đậu nành / Sữa hạt (Fami / Vinasoy)",
        "kcal_per_100g": 54.0,
        "protein_per_100g": 3.1,
        "carbs_per_100g": 6.2,
        "fat_per_100g": 1.8,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "DRINK_KOMBUCHA_HERBAL",
        "name_vi": "Trà bí đao / Thảo mộc (Wonderfarm / Dr. Thanh)",
        "kcal_per_100g": 23.0,
        "protein_per_100g": 0.0,
        "carbs_per_100g": 5.7,
        "fat_per_100g": 0.0,
        "default_serving_g": 330.0,
        "kcal_spread_ratio": 0.24,
    },
    {
        "class_code": "DRINK_WINE_CIDER",
        "name_vi": "Rượu vang / Nước táo lên men",
        "kcal_per_100g": 83.0,
        "protein_per_100g": 0.1,
        "carbs_per_100g": 2.7,
        "fat_per_100g": 0.0,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.22,
    },
    # Mo rong Trai cay VN & Banh keo dong goi v2.0 (100..111)
    {
        "class_code": "GUAVA",
        "name_vi": "Ổi tươi",
        "kcal_per_100g": 38.0,
        "protein_per_100g": 2.6,
        "carbs_per_100g": 8.9,
        "fat_per_100g": 0.9,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "PAPAYA",
        "name_vi": "Đu đủ chín",
        "kcal_per_100g": 43.0,
        "protein_per_100g": 0.5,
        "carbs_per_100g": 10.8,
        "fat_per_100g": 0.3,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "POMELO_GRAPEFRUIT",
        "name_vi": "Bưởi da xanh / Bưởi năm roi",
        "kcal_per_100g": 38.0,
        "protein_per_100g": 0.8,
        "carbs_per_100g": 9.6,
        "fat_per_100g": 0.1,
        "default_serving_g": 200.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "PEAR_FRUIT",
        "name_vi": "Lê tươi",
        "kcal_per_100g": 57.0,
        "protein_per_100g": 0.4,
        "carbs_per_100g": 15.2,
        "fat_per_100g": 0.1,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "PEACH_PLUM_APRICOT",
        "name_vi": "Đào / Mận / Mơ tươi",
        "kcal_per_100g": 44.0,
        "protein_per_100g": 0.8,
        "carbs_per_100g": 10.5,
        "fat_per_100g": 0.3,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "KIWI_MELON",
        "name_vi": "Kiwi / Dưa lưới",
        "kcal_per_100g": 52.0,
        "protein_per_100g": 1.0,
        "carbs_per_100g": 12.5,
        "fat_per_100g": 0.4,
        "default_serving_g": 160.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "LYCHEE_LONGAN_RAMBUTAN",
        "name_vi": "Vải / Nhãn / Chôm chôm / Măng cụt",
        "kcal_per_100g": 68.0,
        "protein_per_100g": 0.9,
        "carbs_per_100g": 16.8,
        "fat_per_100g": 0.3,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "JACKFRUIT_DURIAN",
        "name_vi": "Mít / Sầu riêng",
        "kcal_per_100g": 115.0,
        "protein_per_100g": 1.6,
        "carbs_per_100g": 25.0,
        "fat_per_100g": 1.8,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "WAFER_RICE_CRACKER",
        "name_vi": "Bánh xốp / Bánh gạo (Nabati / One One / An / Ichi / Richy)",
        "kcal_per_100g": 475.0,
        "protein_per_100g": 5.8,
        "carbs_per_100g": 68.0,
        "fat_per_100g": 19.5,
        "default_serving_g": 45.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "GUMMY_HARD_CANDY",
        "name_vi": "Kẹo cứng / Kẹo dẻo / Kẹo mút (Kopiko / Alpenliebe / Playmore / Xylitol / Haribo)",
        "kcal_per_100g": 355.0,
        "protein_per_100g": 3.5,
        "carbs_per_100g": 82.0,
        "fat_per_100g": 1.2,
        "default_serving_g": 35.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "DRIED_FRUIT_NUT_SNACK",
        "name_vi": "Trái cây sấy / Mứt / Hạt ăn vặt (Vinamit / Xoài sấy / Nho khô)",
        "kcal_per_100g": 380.0,
        "protein_per_100g": 3.8,
        "carbs_per_100g": 68.0,
        "fat_per_100g": 10.5,
        "default_serving_g": 45.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "PROTEIN_ENERGY_BAR",
        "name_vi": "Thanh Protein Bar / Bánh ngũ cốc Granola",
        "kcal_per_100g": 395.0,
        "protein_per_100g": 22.0,
        "carbs_per_100g": 44.0,
        "fat_per_100g": 14.5,
        "default_serving_g": 45.0,
        "kcal_spread_ratio": 0.20,
    },
    # 15 mon moi cho v2.5 (CHICKEN_PHO, MIEN_GA, EGG_WHITE da co san trong FOOD_CATALOG_SEED)
    {
        "class_code": "INSTANT_NOODLE",
        "name_vi": "Mì gói / Mì ly (Hảo Hảo / Omachi / Cung Đình / Indomie / Modern / Samyang)",
        "kcal_per_100g": 436.0,
        "protein_per_100g": 8.5,
        "carbs_per_100g": 60.0,
        "fat_per_100g": 17.5,
        "default_serving_g": 75.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "SAUSAGE_HOTDOG",
        "name_vi": "Xúc xích / Lạp xưởng / Hotdog (Vissan / CP / Ponnie)",
        "kcal_per_100g": 265.0,
        "protein_per_100g": 12.0,
        "carbs_per_100g": 7.5,
        "fat_per_100g": 21.0,
        "default_serving_g": 55.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "ONIGIRI_RICE_BALL",
        "name_vi": "Cơm nắm tam giác / Onigiri",
        "kcal_per_100g": 175.0,
        "protein_per_100g": 5.2,
        "carbs_per_100g": 31.5,
        "fat_per_100g": 2.8,
        "default_serving_g": 115.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "BANH_MI_CHAO",
        "name_vi": "Bánh mì chảo / Bánh mì ốp la",
        "kcal_per_100g": 260.0,
        "protein_per_100g": 11.5,
        "carbs_per_100g": 26.0,
        "fat_per_100g": 12.0,
        "default_serving_g": 280.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "DRIED_MEAT_SNACK",
        "name_vi": "Khô gà / Khô bò / Khô mực / Cơm cháy chà bông",
        "kcal_per_100g": 345.0,
        "protein_per_100g": 34.0,
        "carbs_per_100g": 28.0,
        "fat_per_100g": 9.5,
        "default_serving_g": 45.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "FRIED_CHICKEN",
        "name_vi": "Gà rán / Gà chiên nước mắm / Cánh gà chiên",
        "kcal_per_100g": 265.0,
        "protein_per_100g": 21.0,
        "carbs_per_100g": 12.5,
        "fat_per_100g": 14.5,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "OMELETTE_EGG_ROLL",
        "name_vi": "Trứng chiên / Trứng cuộn",
        "kcal_per_100g": 195.0,
        "protein_per_100g": 12.8,
        "carbs_per_100g": 1.6,
        "fat_per_100g": 15.2,
        "default_serving_g": 110.0,
        "kcal_spread_ratio": 0.20,
    },
    {
        "class_code": "BRAISED_TOFU_TOMATO",
        "name_vi": "Đậu hũ sốt cà chua / Đậu hũ nhồi thịt",
        "kcal_per_100g": 125.0,
        "protein_per_100g": 8.6,
        "carbs_per_100g": 5.5,
        "fat_per_100g": 7.6,
        "default_serving_g": 180.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BRAISED_PORK_RIBS",
        "name_vi": "Sườn nướng / Sườn xào chua ngọt / Thịt ram",
        "kcal_per_100g": 245.0,
        "protein_per_100g": 19.0,
        "carbs_per_100g": 11.5,
        "fat_per_100g": 13.8,
        "default_serving_g": 160.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "VIETNAMESE_SOUP_CANH",
        "name_vi": "Canh rau nhà nấu (Canh bí đỏ / Khổ qua / Rau ngót)",
        "kcal_per_100g": 42.0,
        "protein_per_100g": 2.4,
        "carbs_per_100g": 5.6,
        "fat_per_100g": 1.1,
        "default_serving_g": 250.0,
        "kcal_spread_ratio": 0.28,
    },
    {
        "class_code": "BOILED_VEGETABLES",
        "name_vi": "Rau củ luộc / Đậu nành Nhật Edamame",
        "kcal_per_100g": 32.0,
        "protein_per_100g": 2.1,
        "carbs_per_100g": 6.2,
        "fat_per_100g": 0.3,
        "default_serving_g": 160.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "KIMCHI_PICKLES",
        "name_vi": "Kim chi / Dưa cải muối chua",
        "kcal_per_100g": 28.0,
        "protein_per_100g": 1.6,
        "carbs_per_100g": 4.4,
        "fat_per_100g": 0.5,
        "default_serving_g": 80.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "BUN_THIT_NUONG",
        "name_vi": "Bún thịt nướng / Bún chả giò",
        "kcal_per_100g": 168.0,
        "protein_per_100g": 8.4,
        "carbs_per_100g": 21.5,
        "fat_per_100g": 5.4,
        "default_serving_g": 380.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "GRANOLA_CEREAL",
        "name_vi": "Ngũ cốc ăn sáng / Granola trộn hạt",
        "kcal_per_100g": 430.0,
        "protein_per_100g": 11.5,
        "carbs_per_100g": 58.0,
        "fat_per_100g": 16.5,
        "default_serving_g": 50.0,
        "kcal_spread_ratio": 0.20,
    },
    # 7 lop moi 100% du lieu that cho v2.6 (129..135)
    {
        "class_code": "SKEWER_STREET_SNACK",
        "name_vi": "Cá viên chiên / Xiên que / Thịt xiên nướng",
        "kcal_per_100g": 225.0,
        "protein_per_100g": 13.0,
        "carbs_per_100g": 14.5,
        "fat_per_100g": 12.5,
        "default_serving_g": 120.0,
        "kcal_spread_ratio": 0.25,
    },
    {
        "class_code": "DIMSUM_DUMPLING",
        "name_vi": "Há cảo / Sủi cảo / Gyoza / Dimsum",
        "kcal_per_100g": 190.0,
        "protein_per_100g": 8.5,
        "carbs_per_100g": 24.0,
        "fat_per_100g": 6.5,
        "default_serving_g": 140.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "FLAN_PUDDING",
        "name_vi": "Bánh flan / Caramel / Panna cotta / Tàu hũ",
        "kcal_per_100g": 162.0,
        "protein_per_100g": 4.2,
        "carbs_per_100g": 21.5,
        "fat_per_100g": 6.6,
        "default_serving_g": 110.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "HOTPOT_LAU",
        "name_vi": "Lẩu Thái / Lẩu bò / Lẩu gà (phần ăn)",
        "kcal_per_100g": 98.0,
        "protein_per_100g": 7.8,
        "carbs_per_100g": 6.5,
        "fat_per_100g": 4.6,
        "default_serving_g": 420.0,
        "kcal_spread_ratio": 0.30,
    },
    {
        "class_code": "SANDWICH_TOAST",
        "name_vi": "Bánh mì sandwich / Toast kẹp",
        "kcal_per_100g": 255.0,
        "protein_per_100g": 9.8,
        "carbs_per_100g": 34.0,
        "fat_per_100g": 8.6,
        "default_serving_g": 140.0,
        "kcal_spread_ratio": 0.22,
    },
    {
        "class_code": "BBQ_GRILLED_MEAT",
        "name_vi": "Thịt nướng BBQ / Ba chỉ nướng / Sườn cốt lết",
        "kcal_per_100g": 268.0,
        "protein_per_100g": 21.5,
        "carbs_per_100g": 5.5,
        "fat_per_100g": 17.8,
        "default_serving_g": 150.0,
        "kcal_spread_ratio": 0.24,
    },
    {
        "class_code": "PIZZA_SLICE",
        "name_vi": "Bánh pizza (miếng / ổ)",
        "kcal_per_100g": 268.0,
        "protein_per_100g": 11.4,
        "carbs_per_100g": 33.2,
        "fat_per_100g": 10.1,
        "default_serving_g": 160.0,
        "kcal_spread_ratio": 0.22,
    },
]

PACKAGED_SNACK_CODES = frozenset({
    "COOKIE_BISCUIT",
    "CHIPS_POPCORN_SNACK",
    "CHOCOLATE_CANDY",
    "WAFER_RICE_CRACKER",
    "GUMMY_HARD_CANDY",
    "DRIED_FRUIT_NUT_SNACK",
    "PROTEIN_ENERGY_BAR",
    "INSTANT_NOODLE",
    "DRIED_MEAT_SNACK",
    "GRANOLA_CEREAL",
})

CUP_BEVERAGE_CODES = frozenset({
    "COFFEE_MILK_TEA",
    "FRUIT_JUICE_SMOOTHIE",
    "WHEY_SHAKE",
})

AI_MODELS_DIR = Path(__file__).resolve().parents[2] / "ai_models"
DEFAULT_MANIFEST_PATH = AI_MODELS_DIR / "model_b_manifest.json"
DEFAULT_WEIGHTS_DIR = AI_MODELS_DIR / "weights"
DEFAULT_WEIGHT_FILES = ("food_yolo_v1.onnx", "food_yolo_v1.pt")


class FoodModelUnavailable(RuntimeError):
    """Chua co file trong so (hoac khong nap duoc)."""


class InvalidImageError(ValueError):
    """Du lieu tai len khong phai anh doc duoc."""


@dataclass(frozen=True)
class Detection:
    class_code: str
    confidence: float
    bbox_norm: tuple[float, float, float, float]  # x1, y1, x2, y2 trong [0, 1]
    volume_ml_override: float | None = None
    zero_sugar: bool = False


# --------------------------------------------------------------------------- #
# Ham thuan: quy doi gram, dinh duong & NMS (T-M4-04)
# --------------------------------------------------------------------------- #
def normalize_class_code(raw: str) -> str:
    return raw.strip().upper().replace(" ", "_").replace("-", "_")


def clamp_bbox(bbox: list[float] | tuple[float, ...]) -> tuple[float, float, float, float] | None:
    """Cat bbox ve [0, 1], doi cho neu nguoc; tra None neu suy bien hoac qua nho."""
    x1, y1, x2, y2 = (float(v) for v in bbox)
    x1, x2 = sorted((min(max(x1, 0.0), 1.0), min(max(x2, 0.0), 1.0)))
    y1, y2 = sorted((min(max(y1, 0.0), 1.0), min(max(y2, 0.0), 1.0)))
    if (x2 - x1) < MIN_BOX_SIDE or (y2 - y1) < MIN_BOX_SIDE:
        return None
    return (x1, y1, x2, y2)


def bbox_area_ratio(bbox: list[float] | tuple[float, ...]) -> float:
    x1, y1, x2, y2 = bbox
    return max(0.0, (x2 - x1) * (y2 - y1))


def bbox_iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ix1 = max(a[0], b[0])
    iy1 = max(a[1], b[1])
    ix2 = min(a[2], b[2])
    iy2 = min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(0.0, (b[2] - b[0]) * (b[3] - b[1]))
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def suppress_cross_class_duplicates(
    detections: list[Detection],
    cross_iou_threshold: float = 0.75,
) -> list[Detection]:
    """Loai bo 2 lop de chong hoac box lon trum toan khung bao boc box chat hon cung lop."""
    if len(detections) <= 1:
        return list(detections)
    ordered = sorted(detections, key=lambda d: d.confidence, reverse=True)
    kept: list[Detection] = []
    for det in ordered:
        duplicate = False
        area_det = bbox_area_ratio(det.bbox_norm)
        for idx, prev in enumerate(kept):
            if prev.class_code != det.class_code:
                iou = bbox_iou(prev.bbox_norm, det.bbox_norm)
                # Uu tien nhan cu the DRINK_* thay cho nhan chung BOTTLED_DRINK khi chong lap
                if (
                    prev.class_code == "BOTTLED_DRINK"
                    and det.class_code.startswith("DRINK_")
                    and iou >= 0.50
                    and (prev.confidence - det.confidence) <= 0.15
                ):
                    kept[idx] = det
                    duplicate = True
                    break
                if (
                    prev.class_code.startswith("DRINK_")
                    and det.class_code == "BOTTLED_DRINK"
                    and iou >= 0.50
                ):
                    duplicate = True
                    break
                if cross_iou_threshold > 0.0 and iou >= cross_iou_threshold:
                    duplicate = True
                    break
                continue
            area_prev = bbox_area_ratio(prev.bbox_norm)
            min_area = min(area_prev, area_det)
            if min_area <= 0.0 or max(area_prev, area_det) <= 0.70 or min_area >= 0.60:
                continue
            ix1 = max(prev.bbox_norm[0], det.bbox_norm[0])
            iy1 = max(prev.bbox_norm[1], det.bbox_norm[1])
            ix2 = min(prev.bbox_norm[2], det.bbox_norm[2])
            iy2 = min(prev.bbox_norm[3], det.bbox_norm[3])
            inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
            if (inter / min_area) >= 0.85:
                if area_prev > 0.70 and det.confidence >= 0.35:
                    kept[idx] = det
                duplicate = True
                break
        if not duplicate:
            kept.append(det)
    return kept


def estimate_portion_grams(
    default_serving_g: float,
    area_ratio: float,
    ref_area_ratio: float = REF_AREA_RATIO,
) -> float:
    scale = max(MIN_SCALE, min(MAX_SCALE, area_ratio / max(ref_area_ratio, 1e-6)))
    return round(default_serving_g * scale, 1)


def compute_item_nutrition(entry: dict[str, Any], grams: float) -> dict[str, float]:
    factor = grams / 100.0
    return {
        "calories": round(float(entry["kcal_per_100g"]) * factor, 1),
        "protein_g": round(float(entry["protein_per_100g"]) * factor, 1),
        "carbs_g": round(float(entry["carbs_per_100g"]) * factor, 1),
        "fat_g": round(float(entry["fat_per_100g"]) * factor, 1),
    }


def compute_calorie_range(
    calories: float,
    spread_ratio: float = 0.12,
    min_span: int = 50,
    max_span: int = 60,
    step_override: int | None = None,
) -> tuple[int, int, str]:
    """Quy doi muc calo diem sang khoang uoc chung (`~min - max kcal`) hep trong 50-100 kcal."""
    if calories <= 0.0:
        return 0, 0, "0 kcal"
    if calories < 60.0:
        step = step_override or 5
        delta = max(float(step), min(20.0, calories * 0.35))
        c_min = int((max(0.0, calories - delta) // step) * step)
        if c_min == 0 and calories >= 10.0:
            c_min = step
        c_min = min(c_min, int(calories))
        c_max = int((((calories + delta) + step - 1e-6) // step) * step)
        if c_max <= c_min:
            c_max = c_min + step
        if c_max - c_min > 45 and (c_max - step) >= calories:
            c_max = min(c_max, c_min + 45)
        return c_min, c_max, f"~{c_min} \u2013 {c_max} kcal"

    step = step_override or (5 if calories < 120.0 else 10)
    half = max(min_span / 2.0, min(max_span / 2.0, calories * spread_ratio))
    c_min = int((max(float(step), calories - half) // step) * step)
    c_min = min(c_min, int(calories))
    c_max = int((((calories + half) + step - 1e-6) // step) * step)
    allowed_max = min(100, max(min_span, max_span + 10)) if max_span <= 90 else max(min_span, max_span)
    while (c_max - c_min) > allowed_max:
        if (c_min + step) <= calories and (calories - (c_min + step)) >= (c_max - calories):
            c_min += step
        elif (c_max - step) >= calories:
            c_max -= step
        else:
            break
    if (c_max - c_min) < min_span:
        needed = min_span - (c_max - c_min)
        c_max += int(((needed + step - 1) // step) * step)
    return c_min, c_max, f"~{c_min} \u2013 {c_max} kcal"


def build_items(
    detections: list[Detection],
    catalog: dict[str, dict[str, Any]],
    cross_class_iou: float = 0.75,
) -> list[dict[str, Any]]:
    """Moi Detection -> 1 DetectedFoodItem (dict). Bo qua lop khong co trong catalog."""
    filtered = suppress_cross_class_duplicates(detections, cross_class_iou)
    valid: list[tuple[Detection, str, dict[str, Any], tuple[float, float, float, float]]] = []
    for det in sorted(filtered, key=lambda d: d.confidence, reverse=True):
        code = normalize_class_code(det.class_code)
        entry = catalog.get(code)
        box = clamp_bbox(det.bbox_norm)
        if entry is None or box is None:
            continue
        valid.append((det, code, entry, box))
        if len(valid) >= MAX_ITEMS:
            break

    n_cal_items = max(1, sum(1 for _, _, entry, _ in valid if float(entry["kcal_per_100g"]) > 0.0))
    if n_cal_items == 1:
        item_min_span, item_max_span, item_step = 50, 60, None
    else:
        item_min_span = max(15, 55 // n_cal_items)
        item_max_span = max(20, 80 // n_cal_items)
        item_step = 5

    items: list[dict[str, Any]] = []
    for det, code, entry, box in valid:
        area = bbox_area_ratio(box)
        if code.startswith("DRINK_") or code == "BOTTLED_DRINK":
            # Do uong dong chai/lon dung dung the tich bao bi VN (hoac OCR doc duoc 1.5L/500ml/...)
            if det.volume_ml_override is not None:
                grams = round(float(det.volume_ml_override), 1)
            else:
                grams = round(float(entry["default_serving_g"]), 1)
        elif code in PACKAGED_SNACK_CODES:
            default_g = float(entry["default_serving_g"])
            if code in {"GUMMY_HARD_CANDY", "CHOCOLATE_CANDY"} and area < 0.09:
                # 1 vien keo goi nho le tren ban/nen: quy doi 5-14g (~15-55 kcal) thay vi ca goi lon
                grams = round(max(5.0, min(14.0, default_g * (area / 0.18))), 1)
            else:
                # Banh keo dong goi giu trong dai [0.75x, 1.30x] khau phan chuan goi/thanh VN
                raw_grams = estimate_portion_grams(default_g, area)
                grams = round(max(default_g * 0.75, min(default_g * 1.30, raw_grams)), 1)
        elif code in CUP_BEVERAGE_CODES:
            # Ly ca phe / tra sua / sinh to / whey shaker giu trong dai co ly S-M-L [0.70x, 1.45x]
            default_g = float(entry["default_serving_g"])
            raw_grams = estimate_portion_grams(default_g, area)
            grams = round(max(default_g * 0.70, min(default_g * 1.45, raw_grams)), 1)
        else:
            grams = estimate_portion_grams(float(entry["default_serving_g"]), area)
        name_vi = entry["name_vi"]
        if det.zero_sugar and code.startswith("DRINK_") and float(entry["kcal_per_100g"]) > 0.0:
            macros = {"calories": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0}
            c_min, c_max, range_label = 0, 0, "0 kcal"
            if "không đường" not in name_vi.lower():
                name_vi = f"{name_vi} (Không đường)"
        else:
            macros = compute_item_nutrition(entry, grams)
            c_min, c_max, range_label = compute_calorie_range(
                macros["calories"],
                min_span=item_min_span,
                max_span=item_max_span,
                step_override=item_step,
            )
        items.append(
            {
                "class_code": code,
                "name_vi": name_vi,
                "confidence": round(float(det.confidence), 3),
                "bbox_norm": [round(v, 4) for v in box],
                "estimated_grams": grams,
                **macros,
                "calories_min": c_min,
                "calories_max": c_max,
                "calories_range_label": range_label,
            }
        )

    if len(items) >= 2 and sum(it["calories"] for it in items) >= 60.0:
        for _ in range(12):
            sum_min = sum(it["calories_min"] for it in items)
            sum_max = sum(it["calories_max"] for it in items)
            diff = sum_max - sum_min
            if 50 <= diff <= 100:
                break
            if diff < 50:
                target = max(items, key=lambda it: it["calories"])
                target["calories_max"] += 5
                target["calories_range_label"] = f"~{target['calories_min']} \u2013 {target['calories_max']} kcal"
            else:
                candidates = [
                    it
                    for it in items
                    if (it["calories_max"] - it["calories_min"]) > 10
                    and (
                        (it["calories_min"] + 5) <= it["calories"]
                        or (it["calories_max"] - 5) >= it["calories"]
                    )
                ]
                if not candidates:
                    break
                target = max(candidates, key=lambda it: it["calories_max"] - it["calories_min"])
                if (target["calories_max"] - target["calories"]) >= (target["calories"] - target["calories_min"]) and (
                    target["calories_max"] - 5
                ) >= target["calories"]:
                    target["calories_max"] -= 5
                elif (target["calories_min"] + 5) <= target["calories"]:
                    target["calories_min"] += 5
                else:
                    target["calories_max"] = max(target["calories_min"] + 5, target["calories_max"] - 5)
                target["calories_range_label"] = f"~{target['calories_min']} \u2013 {target['calories_max']} kcal"
    return items


def summarize(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Tong = tong cac gia tri da lam tron cua tung mon + khoang Calo uoc chung (chenh lech <= 100 kcal)."""
    totals: dict[str, Any] = {
        key: round(sum(item[key] for item in items), 1)
        for key in ("calories", "protein_g", "carbs_g", "fat_g")
    }
    if not items or totals["calories"] <= 0.0:
        totals["calories_min"] = 0
        totals["calories_max"] = 0
        totals["calories_range_label"] = "0 kcal"
    else:
        c_min = sum(int(item.get("calories_min", round(item["calories"] * 0.85))) for item in items)
        c_max = sum(int(item.get("calories_max", round(item["calories"] * 1.15))) for item in items)
        cal = totals["calories"]
        while (c_max - c_min) > 100:
            if (c_min + 5) <= cal and (cal - (c_min + 5)) >= (c_max - cal):
                c_min += 5
            elif (c_max - 5) >= cal:
                c_max -= 5
            else:
                break
        if cal >= 60.0 and (c_max - c_min) < 50:
            c_max = c_min + 50
        totals["calories_min"] = c_min
        totals["calories_max"] = c_max
        totals["calories_range_label"] = f"~{c_min} \u2013 {c_max} kcal"
    return totals


def build_response_payload(
    detections: list[Detection],
    catalog: dict[str, dict[str, Any]],
    inference_ms: int,
    model_version: str,
    cross_class_iou: float = 0.75,
) -> dict[str, Any]:
    """Dict khop `FoodAnalyzeResponse` (app/schemas/ai_schema.py)."""
    items = build_items(detections, catalog, cross_class_iou=cross_class_iou)
    return {
        "inference_time_ms": int(inference_ms),
        "model_version": model_version,
        "detected_items": items,
        "total_nutrition": summarize(items),
        "disclaimer": DISCLAIMER if items else EMPTY_DISCLAIMER,
    }


# --------------------------------------------------------------------------- #
# Tien xu ly & Hau xu ly ONNX YOLOv8 (khong phu thuoc PyTorch / OpenCV)
# --------------------------------------------------------------------------- #
def decode_image(data: bytes):
    """Bytes -> anh PIL RGB, xoay dung chieu theo EXIF (anh chup bang dien thoai)."""
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise FoodModelUnavailable("Thiếu thư viện Pillow để giải mã ảnh.") from exc

    try:
        with Image.open(io.BytesIO(data)) as raw:
            w, h = raw.size
            if w <= 0 or h <= 0 or (w * h) > MAX_IMAGE_PIXELS:
                raise InvalidImageError("Kích thước ảnh không hợp lệ.")
            raw.load()
            return ImageOps.exif_transpose(raw).convert("RGB")
    except InvalidImageError:
        raise
    except Exception as exc:
        raise InvalidImageError("Không đọc được ảnh tải lên.") from exc


def letterbox_image(image, target_size: int = 640) -> tuple[np.ndarray, float, int, int, int, int]:
    """Resize giu ty le + dem vien xam 114 dung chuan YOLOv8 -> tensor float32 (1, 3, H, W)."""
    if np is None:
        raise FoodModelUnavailable("Thiếu thư viện NumPy để tiền xử lý ảnh.")
    try:
        from PIL import Image
    except ImportError as exc:
        raise FoodModelUnavailable("Thiếu thư viện Pillow để giải mã ảnh.") from exc

    orig_w, orig_h = image.size
    scale = min(target_size / float(orig_w), target_size / float(orig_h))
    new_w = max(1, int(round(orig_w * scale)))
    new_h = max(1, int(round(orig_h * scale)))

    if (new_w, new_h) != (orig_w, orig_h):
        resized = image.resize((new_w, new_h), Image.Resampling.BILINEAR)
    else:
        resized = image

    pad_x = (target_size - new_w) / 2.0
    pad_y = (target_size - new_h) / 2.0
    left = int(round(pad_x - 0.1))
    top = int(round(pad_y - 0.1))

    canvas = np.full((target_size, target_size, 3), LETTERBOX_PAD_VALUE, dtype=np.uint8)
    canvas[top : top + new_h, left : left + new_w] = np.asarray(resized, dtype=np.uint8)
    blob = np.ascontiguousarray(canvas.transpose(2, 0, 1), dtype=np.float32) * (1.0 / 255.0)
    return blob[None, ...], scale, left, top, orig_w, orig_h


def _nms_numpy(boxes_xyxy: np.ndarray, scores: np.ndarray, iou_threshold: float) -> list[int]:
    """Greedy Non-Maximum Suppression thuan NumPy."""
    if boxes_xyxy.size == 0:
        return []
    x1 = boxes_xyxy[:, 0]
    y1 = boxes_xyxy[:, 1]
    x2 = boxes_xyxy[:, 2]
    y2 = boxes_xyxy[:, 3]
    areas = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    order = scores.argsort()[::-1]

    keep: list[int] = []
    while order.size > 0:
        idx = int(order[0])
        keep.append(idx)
        if order.size == 1:
            break
        rest = order[1:]
        xx1 = np.maximum(x1[idx], x1[rest])
        yy1 = np.maximum(y1[idx], y1[rest])
        xx2 = np.minimum(x2[idx], x2[rest])
        yy2 = np.minimum(y2[idx], y2[rest])
        inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
        union = areas[idx] + areas[rest] - inter
        ious = np.where(union > 0.0, inter / union, 0.0)
        order = rest[ious <= iou_threshold]
    return keep


def parse_onnx_names(raw_meta: str | None, fallback_classes: list[str]) -> dict[int, str]:
    """Doc bang anh xa {idx: class_code} tu custom_metadata_map['names'] cua ONNX Ultralytics."""
    if raw_meta:
        for parser in (json.loads, ast.literal_eval):
            try:
                parsed = parser(raw_meta)
                if isinstance(parsed, dict):
                    return {int(k): str(v) for k, v in parsed.items()}
                if isinstance(parsed, list):
                    return {i: str(v) for i, v in enumerate(parsed)}
            except Exception:
                continue
    return {i: code for i, code in enumerate(fallback_classes)}


def decode_yolov8_output(
    raw_output: np.ndarray,
    names: dict[int, str],
    scale: float,
    pad_left: int,
    pad_top: int,
    orig_w: int,
    orig_h: int,
    conf_threshold: float,
    iou_threshold: float,
) -> list[Detection]:
    """Giai ma tensor dau ra YOLOv8 ONNX (`[1, 4+C, N]` hoac `[1, N, 6]` end2end) -> list[Detection]."""
    arr = np.asarray(raw_output, dtype=np.float32)
    if arr.ndim == 3:
        arr = arr[0]
    if arr.ndim != 2 or arr.size == 0:
        return []

    # Dang end2end NMS [N, 6]: [x1, y1, x2, y2, conf, cls]
    expected_dim = (4 + len(names)) if names else 0
    if arr.shape[1] == 6 and expected_dim != 6:
        detections: list[Detection] = []
        for row in arr:
            conf = float(row[4])
            if conf < conf_threshold:
                continue
            cls_idx = int(round(float(row[5])))
            class_code = names.get(cls_idx)
            if not class_code:
                continue
            x1 = float(np.clip((row[0] - pad_left) / scale / orig_w, 0.0, 1.0))
            y1 = float(np.clip((row[1] - pad_top) / scale / orig_h, 0.0, 1.0))
            x2 = float(np.clip((row[2] - pad_left) / scale / orig_w, 0.0, 1.0))
            y2 = float(np.clip((row[3] - pad_top) / scale / orig_h, 0.0, 1.0))
            detections.append(Detection(class_code, conf, (x1, y1, x2, y2)))
        return detections

    # Chuan YOLOv8 ONNX: [4 + C, N] -> chuyen vi thanh [N, 4 + C]
    if expected_dim > 0 and arr.shape[0] == expected_dim and arr.shape[1] != expected_dim:
        arr = arr.T
    elif expected_dim > 0 and arr.shape[1] == expected_dim:
        pass
    elif arr.shape[0] < arr.shape[1]:
        arr = arr.T

    if arr.shape[1] <= 4:
        return []

    boxes_xywh = arr[:, :4]
    class_scores = arr[:, 4:]
    max_scores = class_scores.max(axis=1)
    mask = max_scores >= conf_threshold
    if not np.any(mask):
        return []

    boxes_xywh = boxes_xywh[mask]
    filtered_scores = class_scores[mask]
    class_ids = np.argmax(filtered_scores, axis=1)
    confidences = filtered_scores[np.arange(filtered_scores.shape[0]), class_ids]

    # xywh (letterbox pixels) -> xyxy (original image normalized [0, 1])
    half_w = boxes_xywh[:, 2] * 0.5
    half_h = boxes_xywh[:, 3] * 0.5
    x1 = np.clip((boxes_xywh[:, 0] - half_w - pad_left) / scale / orig_w, 0.0, 1.0)
    y1 = np.clip((boxes_xywh[:, 1] - half_h - pad_top) / scale / orig_h, 0.0, 1.0)
    x2 = np.clip((boxes_xywh[:, 0] + half_w - pad_left) / scale / orig_w, 0.0, 1.0)
    y2 = np.clip((boxes_xywh[:, 1] + half_h - pad_top) / scale / orig_h, 0.0, 1.0)
    boxes_norm = np.stack([x1, y1, x2, y2], axis=1)

    # NMS rieng theo tung lop (giong Ultralytics class-aware NMS)
    detections = []
    for cls_idx in np.unique(class_ids):
        cls_mask = class_ids == cls_idx
        cls_boxes = boxes_norm[cls_mask]
        cls_confs = confidences[cls_mask]
        keep = _nms_numpy(cls_boxes, cls_confs, iou_threshold)
        class_code = names.get(int(cls_idx))
        if not class_code:
            continue
        for k in keep:
            bx = cls_boxes[k]
            detections.append(
                Detection(
                    class_code=class_code,
                    confidence=float(cls_confs[k]),
                    bbox_norm=(float(bx[0]), float(bx[1]), float(bx[2]), float(bx[3])),
                )
            )
    return detections


# --------------------------------------------------------------------------- #
# Manifest & Tu dong tai trong so (Railway / Docker deploy)
# --------------------------------------------------------------------------- #
def load_model_manifest(manifest_path: Path = DEFAULT_MANIFEST_PATH) -> dict[str, Any]:
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        logger.warning("Khong doc duoc %s: %s", manifest_path, exc)
        return {}


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_int(name: str, default: int | None) -> int | None:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _download_s3_uri(s3_uri: str, dest_tmp: Path) -> None:
    """Tai trong so tu private S3 / Railway Storage Bucket (`s3://bucket/key`)."""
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

    cfg_kwargs: dict[str, Any] = {"signature_version": "s3v4"}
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


# --------------------------------------------------------------------------- #
# Service suy luan Model B (ONNX Runtime uu tien, fallback Ultralytics .pt)
# --------------------------------------------------------------------------- #
class FoodYoloService:
    """Nap trong so YOLOv8 (.onnx hoac .pt) va suy luan mon an, an toan da luong."""

    def __init__(
        self,
        model_path: str | os.PathLike[str] | None = None,
        manifest_path: Path = DEFAULT_MANIFEST_PATH,
    ) -> None:
        self._explicit_path = model_path
        self._manifest_path = manifest_path
        self._manifest = load_model_manifest(manifest_path)
        self._model: Any = None  # Ultralytics YOLO hoac mock trong unit test
        self._onnx_session: Any = None
        self._onnx_input_name: str = "images"
        self._onnx_names: dict[int, str] = {}
        self._loaded_backend: str | None = None
        self._lock = threading.Lock()
        self._download_attempted = False

        self.conf = _env_float("VIGOR_FOOD_CONF", float(self._manifest.get("conf_threshold", 0.30)))
        self.iou = _env_float("VIGOR_FOOD_IOU", float(self._manifest.get("iou_threshold", 0.45)))
        self.cross_class_iou = _env_float(
            "VIGOR_FOOD_CROSS_IOU",
            float(self._manifest.get("cross_class_iou_threshold", 0.75)),
        )
        self.imgsz = int(_env_float("VIGOR_FOOD_IMGSZ", float(self._manifest.get("imgsz", 640))))
        self.device = os.environ.get("VIGOR_FOOD_DEVICE", "cpu")

    # ----- duong dan, phien ban & trang thai ----- #
    def _manifest_candidate_files(self) -> list[str]:
        candidates: list[str] = []
        remote_name = self._remote_download_spec()[2]
        for key in ("active_file", "fallback_file"):
            val = str(self._manifest.get(key) or "").strip()
            if val and val not in candidates:
                candidates.append(val)
        if remote_name and remote_name not in candidates:
            candidates.append(remote_name)
        for name in DEFAULT_WEIGHT_FILES:
            if name not in candidates:
                candidates.append(name)
        return candidates

    def _remote_download_spec(self) -> tuple[str, str | None, str]:
        url = (os.environ.get("VIGOR_FOOD_MODEL_URL") or str(self._manifest.get("download_url") or "")).strip()
        sha = (os.environ.get("VIGOR_FOOD_MODEL_SHA256") or str(self._manifest.get("sha256") or "")).strip() or None
        filename = str(self._manifest.get("active_file") or DEFAULT_WEIGHT_FILES[0]).strip()
        if url:
            tail = url.split("?")[0].rstrip("/").rsplit("/", 1)[-1]
            if tail.endswith((".onnx", ".pt")):
                filename = tail
        return url, sha, filename

    def _maybe_download_weights(self) -> Path | None:
        if self._explicit_path or os.environ.get("VIGOR_FOOD_MODEL_PATH") or self._download_attempted:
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
                logger.info("Dang tai trong so Model B tu %s -> %s", url, dest)
                if url.lower().startswith("s3://"):
                    _download_s3_uri(url, tmp)
                else:
                    req = urllib.request.Request(url, headers={"User-Agent": "VigorAI-Backend/1.0"})
                    with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("wb") as fh:
                        while True:
                            chunk = resp.read(1024 * 1024)
                            if not chunk:
                                break
                            fh.write(chunk)
                if expected_sha:
                    actual = compute_file_sha256(tmp)
                    if actual.lower() != expected_sha.lower():
                        tmp.unlink(missing_ok=True)
                        logger.error("SHA-256 khong khop cho %s: ky vong %s, thuc te %s", filename, expected_sha, actual)
                        return None
                tmp.replace(dest)
                logger.info("Da tai xong trong so Model B (%d bytes).", dest.stat().st_size)
                return dest
            except Exception as exc:
                tmp.unlink(missing_ok=True)
                logger.warning("Khong tai duoc trong so Model B tu %s: %s", url, exc)
                return None

    @property
    def model_path(self) -> Path | None:
        explicit = self._explicit_path or os.environ.get("VIGOR_FOOD_MODEL_PATH")
        if explicit:
            path = Path(explicit)
            return path if path.is_file() else None
        for name in self._manifest_candidate_files():
            candidate = DEFAULT_WEIGHTS_DIR / name
            if candidate.is_file():
                return candidate
        return self._maybe_download_weights()

    @property
    def available(self) -> bool:
        if self._model is not None or self._onnx_session is not None:
            return True
        path = self.model_path
        if path is None:
            return False
        if path.suffix.lower() == ".onnx" and np is None:
            return False
        return True

    @property
    def backend_name(self) -> str:
        if self._loaded_backend:
            return self._loaded_backend
        if self._model is not None:
            return "ultralytics"
        if self._onnx_session is not None:
            return "onnxruntime"
        path = self.model_path
        if path is None:
            return "stub"
        return "onnxruntime" if path.suffix.lower() == ".onnx" else "ultralytics"

    @property
    def model_version(self) -> str:
        override = os.environ.get("VIGOR_FOOD_MODEL_VERSION")
        if override:
            return override
        path = self.model_path
        if path is None:
            return "unavailable"
        # Neu dung file trong manifest (khong truyen explicit path tu test), uu tien ten phien ban trong manifest
        if self._explicit_path is None and not os.environ.get("VIGOR_FOOD_MODEL_PATH"):
            manifest_ver = str(self._manifest.get("model_version") or "").strip()
            if manifest_ver:
                return manifest_ver
        return path.stem

    @property
    def supported_classes(self) -> list[str]:
        if self._onnx_names:
            return [self._onnx_names[k] for k in sorted(self._onnx_names)]
        manifest_classes = self._manifest.get("classes")
        if isinstance(manifest_classes, list) and manifest_classes:
            return [str(c) for c in manifest_classes]
        return []

    # ----- nap model (double-checked locking) ----- #
    def _load_onnx(self, path: Path) -> None:
        if np is None:
            raise FoodModelUnavailable("Thiếu thư viện NumPy để suy luận ONNX.")
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise FoodModelUnavailable("Thiếu thư viện onnxruntime để chạy file .onnx.") from exc
        try:
            opts = ort.SessionOptions()
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            default_threads = min(4, max(2, (os.cpu_count() or 8) // 2))
            threads = _env_int("VIGOR_FOOD_ORT_THREADS", default_threads)
            if threads and threads > 0:
                opts.intra_op_num_threads = threads
            opts.inter_op_num_threads = 1
            session = ort.InferenceSession(
                str(path),
                sess_options=opts,
                providers=["CPUExecutionProvider"],
            )
            inp = session.get_inputs()[0]
            if len(inp.shape) == 4 and isinstance(inp.shape[2], int) and inp.shape[2] > 0:
                self.imgsz = int(inp.shape[2])
            meta_map = session.get_modelmeta().custom_metadata_map
            fallback_classes = [str(c) for c in self._manifest.get("classes", [])]
            self._onnx_names = parse_onnx_names(meta_map.get("names"), fallback_classes)
            self._onnx_input_name = inp.name
            self._onnx_session = session
            self._loaded_backend = "onnxruntime"
        except FoodModelUnavailable:
            raise
        except Exception as exc:
            raise FoodModelUnavailable(f"Không nạp được model ONNX: {exc}") from exc

    def _load_ultralytics(self, path: Path) -> None:
        try:
            from ultralytics import YOLO

            self._model = YOLO(str(path))
            self._loaded_backend = "ultralytics"
        except Exception as exc:
            raise FoodModelUnavailable(f"Không nạp được model PyTorch/Ultralytics: {exc}") from exc

    def _ensure_loaded(self) -> None:
        if self._model is not None or self._onnx_session is not None:
            return
        with self._lock:
            if self._model is not None or self._onnx_session is not None:
                return
            path = self.model_path
            if path is None:
                raise FoodModelUnavailable("Chưa có file trọng số Model B.")
            if path.suffix.lower() == ".onnx":
                self._load_onnx(path)
            else:
                self._load_ultralytics(path)

    # ----- suy luan ----- #
    def _detect_onnx(self, image) -> list[Detection]:
        blob, scale, left, top, orig_w, orig_h = letterbox_image(image, self.imgsz)
        with self._lock:
            raw = self._onnx_session.run(None, {self._onnx_input_name: blob})[0]
        return decode_yolov8_output(
            raw_output=raw,
            names=self._onnx_names,
            scale=scale,
            pad_left=left,
            pad_top=top,
            orig_w=orig_w,
            orig_h=orig_h,
            conf_threshold=self.conf,
            iou_threshold=self.iou,
        )

    def _detect_ultralytics(self, image) -> list[Detection]:
        with self._lock:  # predictor cua ultralytics khong an toan khi goi dong thoi
            result = self._model.predict(
                source=image,
                conf=self.conf,
                iou=self.iou,
                imgsz=self.imgsz,
                device=self.device,
                verbose=False,
            )[0]
        names = result.names
        detections: list[Detection] = []
        for box in result.boxes:
            class_code = str(names[int(box.cls[0])])
            x1, y1, x2, y2 = (float(v) for v in box.xyxyn[0].tolist())
            detections.append(Detection(class_code, float(box.conf[0]), (x1, y1, x2, y2)))
        return detections

    @staticmethod
    def _is_crimson_energy_pet(image, box_norm: tuple[float, float, float, float]) -> bool:
        """Phan biet chai nhua do Sting Do / Warrior Dau voi nuoc khoang hoac sua chua."""
        if np is None:
            return False
        arr = np.asarray(image)
        if arr.ndim != 3 or arr.shape[2] < 3:
            return False
        h, w = arr.shape[:2]
        x1, y1, x2, y2 = box_norm
        bx1, by1 = max(0, int(x1 * w)), max(0, int(y1 * h))
        bx2, by2 = min(w, int(x2 * w)), min(h, int(y2 * h))
        bw, bh = bx2 - bx1, by2 - by1
        if bw < 20 or bh < 40 or (bh / max(1, bw)) < 1.75:
            return False
        inner = arr[by1:by2, bx1 + int(bw * 0.20) : bx2 - int(bw * 0.20)].astype(np.float32)
        ih = inner.shape[0]
        if ih < 20 or inner.shape[1] < 8:
            return False
        mid = inner[int(ih * 0.40) : int(ih * 0.72)]
        bot = inner[int(ih * 0.72) : int(ih * 0.95)]
        mid_red = float(((mid[:, :, 0] - mid[:, :, 1] > 45) & (mid[:, :, 0] - mid[:, :, 2] > 45) & (mid[:, :, 0] > 105)).mean())
        bot_red = float(((bot[:, :, 0] - bot[:, :, 1] > 35) & (bot[:, :, 0] - bot[:, :, 2] > 35) & (bot[:, :, 0] > 95)).mean())
        mid_gb = float(0.5 * (mid[:, :, 1].mean() + mid[:, :, 2].mean()))
        bot_r = float(bot[:, :, 0].mean())
        return mid_red >= 0.60 and bot_red >= 0.28 and mid_gb < 85.0 and bot_r >= 105.0

    @classmethod
    def _disambiguate_crimson_energy_pet(cls, image, detections: list[Detection]) -> list[Detection]:
        """Chuyen chai PET do trong bi nham thanh Isotronic/Yogurt/Water sang DRINK_ENERGY."""
        disambiguate_from = {"DRINK_SPORTS_ISOTONIC", "DRINK_YOGURT_PROBIOTIC", "DRINK_MINERAL_WATER"}
        return [
            Detection("DRINK_ENERGY", d.confidence, d.bbox_norm)
            if d.class_code in disambiguate_from and cls._is_crimson_energy_pet(image, d.bbox_norm)
            else d
            for d in detections
        ]

    def _zoomout_single_pass(
        self,
        image,
        pad_scale: float = 1.42,
        min_conf: float | None = None,
    ) -> list[Detection]:
        """Thu nho khung hinh bang dem nen trung vi bien (1 luot, khong xoay)."""
        if self._onnx_session is None or np is None or min(image.size) < 96:
            return []
        try:
            from PIL import Image
        except ImportError:
            return []

        w, h = image.size
        arr = np.asarray(image)
        if arr.ndim != 3 or arr.shape[2] < 3:
            return []
        k = min(6, max(1, min(w, h) // 16))
        strips = np.concatenate(
            [
                arr[:k, :, :3].reshape(-1, 3),
                arr[-k:, :, :3].reshape(-1, 3),
                arr[:, :k, :3].reshape(-1, 3),
                arr[:, -k:, :3].reshape(-1, 3),
            ],
            axis=0,
        )
        med = np.median(strips, axis=0)
        bg_rgb = (int(med[0]), int(med[1]), int(med[2]))
        pad_w = max(w + 2, int(round(w * pad_scale)))
        pad_h = max(h + 2, int(round(h * pad_scale)))
        ox = (pad_w - w) // 2
        oy = (pad_h - h) // 2
        canvas = Image.new("RGB", (pad_w, pad_h), bg_rgb)
        canvas.paste(image, (ox, oy))

        thresh = self.conf if min_conf is None else min_conf
        mapped: list[Detection] = []
        for det in self._detect_onnx(canvas):
            if det.confidence < thresh:
                continue
            gx1 = float(np.clip((det.bbox_norm[0] * pad_w - ox) / w, 0.0, 1.0))
            gy1 = float(np.clip((det.bbox_norm[1] * pad_h - oy) / h, 0.0, 1.0))
            gx2 = float(np.clip((det.bbox_norm[2] * pad_w - ox) / w, 0.0, 1.0))
            gy2 = float(np.clip((det.bbox_norm[3] * pad_h - oy) / h, 0.0, 1.0))
            gbox = (gx1, gy1, gx2, gy2)
            if (gx2 - gx1) > MIN_BOX_SIDE and (gy2 - gy1) > MIN_BOX_SIDE and bbox_area_ratio(gbox) >= 0.12:
                mapped.append(Detection(det.class_code, det.confidence, gbox))
        return suppress_cross_class_duplicates(mapped, self.cross_class_iou)

    def _detect_zoomout_closeup(
        self,
        image,
        pad_scale: float = 1.42,
        min_conf: float | None = None,
        allow_rot: bool = True,
    ) -> list[Detection]:
        """Thu nho khung hinh va kiem tra them goc xoay 90/270 khi goi snack bi nham/nam ngang."""
        mapped = self._zoomout_single_pass(image, pad_scale=pad_scale, min_conf=min_conf)
        if not allow_rot or self._onnx_session is None or np is None or min(image.size) < 96:
            return mapped

        ambiguous_foil = {"GUMMY_HARD_CANDY", "WAFER_RICE_CRACKER", "CHOCOLATE_CANDY", "CROISSANT_SWEET_BREAD", "PEANUT_BUTTER"}
        need_rot = (not mapped) or (
            len(mapped) == 1
            and mapped[0].class_code in ambiguous_foil
            and mapped[0].confidence < 0.72
            and bbox_area_ratio(mapped[0].bbox_norm) >= 0.22
        )
        if not need_rot:
            return mapped

        best_rot: tuple[Detection, int] | None = None
        comp_cls = mapped[0].class_code if mapped else None
        for deg in (90, 270):
            rot_im = image.rotate(deg, expand=True)
            rot_dets = self._zoomout_single_pass(rot_im, pad_scale=1.35, min_conf=min_conf)
            chips = [d for d in rot_dets if d.class_code == "CHIPS_POPCORN_SNACK" and d.confidence >= 0.45]
            if not chips:
                continue
            top_c = max(chips, key=lambda d: d.confidence)
            comp_c = max((d.confidence for d in rot_dets if comp_cls and d.class_code == comp_cls), default=0.0)
            if top_c.confidence - comp_c >= 0.12:
                if best_rot is None or top_c.confidence > best_rot[0].confidence:
                    best_rot = (top_c, deg)

        if best_rot is None:
            return mapped
        top_c, deg = best_rot
        if mapped:
            return [Detection("CHIPS_POPCORN_SNACK", max(mapped[0].confidence, top_c.confidence), mapped[0].bbox_norm)]

        rx1, ry1, rx2, ry2 = top_c.bbox_norm
        if deg == 90:
            gbox = (
                float(np.clip(1.0 - ry2, 0.0, 1.0)),
                float(np.clip(rx1, 0.0, 1.0)),
                float(np.clip(1.0 - ry1, 0.0, 1.0)),
                float(np.clip(rx2, 0.0, 1.0)),
            )
        else:
            gbox = (
                float(np.clip(ry1, 0.0, 1.0)),
                float(np.clip(1.0 - rx2, 0.0, 1.0)),
                float(np.clip(ry2, 0.0, 1.0)),
                float(np.clip(1.0 - rx1, 0.0, 1.0)),
            )
        return [Detection("CHIPS_POPCORN_SNACK", top_c.confidence, gbox)]

    def _disambiguate_sideways_snack_foil(self, image, detections: list[Detection]) -> list[Detection]:
        """Xac minh goi snack nam ngang bi nham sang CHOCOLATE_CANDY bang cach thu xoay 90/270 do."""
        if self._onnx_session is None or np is None or len(detections) != 1 or min(image.size) < 96:
            return detections
        d0 = detections[0]
        if d0.class_code != "CHOCOLATE_CANDY" or d0.confidence >= 0.72 or bbox_area_ratio(d0.bbox_norm) < 0.22:
            return detections
        best_conf = 0.0
        for deg in (90, 270):
            rot_im = image.rotate(deg, expand=True)
            rot_dets = self._zoomout_single_pass(rot_im, pad_scale=1.35)
            chips_c = max((d.confidence for d in rot_dets if d.class_code == "CHIPS_POPCORN_SNACK"), default=0.0)
            choc_c = max((d.confidence for d in rot_dets if d.class_code == "CHOCOLATE_CANDY"), default=0.0)
            if chips_c >= max(0.55, d0.confidence + 0.08) and (chips_c - choc_c) >= 0.25:
                if chips_c > best_conf:
                    best_conf = chips_c
        if best_conf > 0.0:
            return [Detection("CHIPS_POPCORN_SNACK", best_conf, d0.bbox_norm)]
        return detections

    @staticmethod
    def _enhance_low_light_image(image, *, max_mean_luma: float = 92.0, max_p90_luma: float = 145.0):
        """Tang sang nhe (stretch 1%-98% + gamma) khi anh qua toi; tra (None, mean, p90) neu du sang."""
        if np is None or min(image.size) < 96:
            return None, 128.0, 200.0
        try:
            from PIL import Image
        except ImportError:
            return None, 128.0, 200.0

        thumb = image.copy()
        thumb.thumbnail((160, 160))
        t_arr = np.asarray(thumb, dtype=np.float32)
        if t_arr.ndim != 3 or t_arr.shape[2] < 3:
            return None, 128.0, 200.0
        luma = 0.299 * t_arr[:, :, 0] + 0.587 * t_arr[:, :, 1] + 0.114 * t_arr[:, :, 2]
        mean_l = float(luma.mean())
        p90_l = float(np.percentile(luma, 90))
        if mean_l >= max_mean_luma and p90_l >= max_p90_luma:
            return None, mean_l, p90_l

        arr = np.asarray(image, dtype=np.float32)
        if arr.ndim != 3 or arr.shape[2] < 3:
            return None, mean_l, p90_l
        lo = float(np.percentile(luma, 1))
        hi = float(np.percentile(luma, 98))
        span = max(32.0, hi - lo)
        norm = np.clip((arr[:, :, :3] - lo) / span, 0.0, 1.0)
        gamma = 0.62 if mean_l < 65.0 else 0.74
        lifted = np.clip(np.power(norm, gamma) * 255.0, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(lifted, mode="RGB"), mean_l, p90_l

    def _detect_low_light_rescue(self, image, existing: list[Detection]) -> list[Detection]:
        """Cuu anh chup trong quan toi / thieu sang ma khong ton chi phi tren anh du sang."""
        if self._onnx_session is None or np is None or min(image.size) < 96:
            return existing
        if not existing:
            enhanced, _mean_l, _p90_l = self._enhance_low_light_image(
                image, max_mean_luma=92.0, max_p90_luma=145.0
            )
            if enhanced is None:
                return existing
            min_c = max(self.conf, 0.34)
            rescued = [d for d in self._detect_onnx(enhanced) if d.confidence >= min_c]
            if not rescued:
                rescued = [
                    d
                    for d in self._detect_zoomout_closeup(enhanced, allow_rot=False)
                    if d.confidence >= min_c
                ]
            return rescued if rescued else existing

        max_conf = max(d.confidence for d in existing)
        if max_conf >= 0.40:
            return existing
        enhanced, _mean_l, _p90_l = self._enhance_low_light_image(
            image, max_mean_luma=60.0, max_p90_luma=120.0
        )
        if enhanced is None:
            return existing
        rescued = self._detect_onnx(enhanced)
        if not rescued:
            return existing
        new_max = max(d.confidence for d in rescued)
        if new_max >= max_conf + 0.12 and new_max >= 0.42:
            return rescued
        return existing

    def _verify_closeup_lowconf_single(self, image, detections: list[Detection]) -> list[Detection]:
        """Xac minh lai bang zoom-out khi anh can canh chi ra 1 box lon do tin cay thap (vi du hop com xop)."""
        if self._onnx_session is None or np is None or len(detections) != 1 or min(image.size) < 96:
            return detections
        d0 = detections[0]
        if (
            d0.confidence >= 0.45
            or bbox_area_ratio(d0.bbox_norm) < 0.48
            or d0.class_code.startswith("DRINK_")
            or d0.class_code == "BOTTLED_DRINK"
        ):
            return detections
        zo = self._zoomout_single_pass(image, pad_scale=1.42)
        if not zo:
            return detections
        if (
            len(zo) >= 2
            and max(d.confidence for d in zo) >= d0.confidence + 0.08
            and min(d.confidence for d in zo) >= 0.32
        ):
            return zo
        if len(zo) == 1 and zo[0].confidence >= max(0.52, d0.confidence + 0.15):
            return zo
        return detections

    def _detect_dominant_lowconf_fallback(self, image) -> list[Detection]:
        """Cuu vat the don doc ap dao lop thu 2 khi ca luot chinh va zoomout deu rong."""
        if self._onnx_session is None or np is None:
            return []
        blob, scale, left, top, orig_w, orig_h = letterbox_image(image, self.imgsz)
        with self._lock:
            raw = self._onnx_session.run(None, {self._onnx_input_name: blob})[0]
        arr = raw[0] if raw.ndim == 3 else raw
        expected_dim = 4 + len(self._onnx_names)
        if expected_dim <= 4 or arr.ndim != 2:
            return []
        if arr.shape[0] != expected_dim:
            if arr.shape[1] == expected_dim:
                arr = arr.T
            else:
                return []
        cls_max = arr[4:, :].max(axis=1)
        if cls_max.size < 2:
            return []
        order = np.argsort(-cls_max)
        top1 = float(cls_max[order[0]])
        top2 = float(cls_max[order[1]])
        if top1 < 0.22 or top2 > top1 * 0.28:
            return []
        dets = decode_yolov8_output(
            raw_output=raw,
            names=self._onnx_names,
            scale=scale,
            pad_left=left,
            pad_top=top,
            orig_w=orig_w,
            orig_h=orig_h,
            conf_threshold=0.22,
            iou_threshold=self.iou,
        )
        dets = suppress_cross_class_duplicates(dets, self.cross_class_iou)
        if len(dets) == 1 and 0.08 <= bbox_area_ratio(dets[0].bbox_norm) <= 0.88:
            return dets
        return []

    def _detect_peripheral_strips(self, image, detections: list[Detection]) -> list[Detection]:
        """Tim them chai/lon hoac goi snack phu o ria anh khi 1 vat the chi chiem mot nua khung hinh."""
        if self._onnx_session is None or len(detections) != 1 or min(image.size) < 160 or np is None:
            return detections
        d0 = detections[0]
        is_drink = d0.class_code.startswith("DRINK_") or d0.class_code in {
            "BOTTLED_DRINK",
            "COFFEE_MILK_TEA",
            "FRUIT_JUICE_SMOOTHIE",
            "WHEY_SHAKE",
        }
        is_snack_pack = d0.class_code in PACKAGED_SNACK_CODES
        is_side_dish = (not is_drink) and (not is_snack_pack)
        x1, y1, x2, y2 = d0.bbox_norm
        bw, bh = x2 - x1, y2 - y1
        if is_drink and (bh < 0.62 or bw > 0.50):
            return detections
        if is_snack_pack and (bh < 0.24 or bw > 0.48):
            return detections
        if is_side_dish and (bh < 0.28 or bw > 0.46):
            return detections
        gap_thresh = 0.44 if is_side_dish else (0.40 if is_snack_pack else 0.28)
        left_gap = x1
        right_gap = 1.0 - x2
        if max(left_gap, right_gap) < gap_thresh:
            return detections

        w, h = image.size
        sides: list[tuple[str, float, float, Any]] = []
        if left_gap >= gap_thresh:
            l_sub = image.crop((0, int(0.06 * h), int(min(1.0, x1 + 0.04) * w), int(0.94 * h)))
            l_std = float(np.asarray(l_sub, dtype=np.float32).std())
            sides.append(("left", left_gap, l_std, l_sub))
        if right_gap >= gap_thresh:
            r_sub = image.crop((int(max(0.0, x2 - 0.04) * w), int(0.06 * h), w, int(0.94 * h)))
            r_std = float(np.asarray(r_sub, dtype=np.float32).std())
            sides.append(("right", right_gap, r_std, r_sub))

        if is_side_dish:
            valid_sides = [s for s in sides if s[2] >= 40.0]
        else:
            valid_sides = [
                s for s in sides if (s[1] >= 0.44 and s[2] >= 32.0) or (s[1] < 0.44 and s[2] >= 46.0)
            ]
        if not valid_sides:
            return detections

        side_name, gap, _, full_sub = max(valid_sides, key=lambda s: s[1] * s[2])
        probes: list[tuple[float, float, float, float, Any]] = []
        if side_name == "left":
            if gap >= 0.45:
                left_tight_x2 = min(0.56, x1 - 0.02) if is_snack_pack else min(0.45, x1 - 0.02)
                probes.append((0.0, 0.28 if is_snack_pack else 0.30, left_tight_x2, 0.94 if is_snack_pack else 0.96, None))
            probes.append((0.0, 0.06, min(1.0, x1 + 0.04), 0.94, full_sub))
        else:
            if gap >= 0.45:
                right_tight_x1 = max(0.44, x2 + 0.02) if is_snack_pack else max(0.55, x2 + 0.02)
                probes.append((right_tight_x1, 0.28 if is_snack_pack else 0.30, 1.0, 0.94 if is_snack_pack else 0.96, None))
            probes.append((max(0.0, x2 - 0.04), 0.06, 1.0, 0.94, full_sub))

        max_sub_w = 0.56 if is_snack_pack else 0.50
        max_sub_area = 0.46 if is_side_dish else (0.50 if is_snack_pack else 0.45)
        min_direct_conf = 0.44 if is_side_dish else (0.30 if is_snack_pack else 0.34)
        min_box_area = 0.10 if is_side_dish else (0.12 if is_snack_pack else 0.15)
        max_box_area = 0.48 if is_side_dish else (0.88 if is_snack_pack else 0.85)
        min_std = 40.0 if is_side_dish else 32.0
        for sx1, sy1, sx2, sy2, cached_sub in probes:
            sub = cached_sub if cached_sub is not None else image.crop((int(sx1 * w), int(sy1 * h), int(sx2 * w), int(sy2 * h)))
            if float(np.asarray(sub, dtype=np.float32).std()) < min_std:
                continue
            sub_dets = [
                sd
                for sd in self._detect_onnx(sub)
                if sd.confidence >= min_direct_conf and min_box_area <= bbox_area_ratio(sd.bbox_norm) <= max_box_area
            ]
            if is_snack_pack and (not sub_dets or max(sd.confidence for sd in sub_dets) < 0.50):
                zoom_dets = [
                    sd
                    for sd in self._detect_zoomout_closeup(sub, min_conf=0.32, allow_rot=False)
                    if min_box_area <= bbox_area_ratio(sd.bbox_norm) <= max_box_area
                ]
                if zoom_dets and max(sd.confidence for sd in zoom_dets) > max((sd.confidence for sd in sub_dets), default=0.0):
                    sub_dets = zoom_dets
            sub_dets = suppress_cross_class_duplicates(sub_dets, self.cross_class_iou)
            mapped_probe: list[Detection] = []
            for sd in sub_dets:
                gx1 = sx1 + sd.bbox_norm[0] * (sx2 - sx1)
                gy1 = sy1 + sd.bbox_norm[1] * (sy2 - sy1)
                gx2 = sx1 + sd.bbox_norm[2] * (sx2 - sx1)
                gy2 = sy1 + sd.bbox_norm[3] * (sy2 - sy1)
                gbox = (gx1, gy1, gx2, gy2)
                if (gx2 - gx1) <= max_sub_w and bbox_area_ratio(gbox) < max_sub_area and bbox_iou(gbox, d0.bbox_norm) < 0.15:
                    mapped_probe.append(Detection(sd.class_code, sd.confidence, gbox))
            if mapped_probe:
                return list(detections) + mapped_probe
        return list(detections)

    def _refine_uncertain_items(self, image, detections: list[Detection]) -> list[Detection]:
        """Zoom-xac minh lai chai/ly phu co do tin cay thap trong khung hinh nhieu vat the."""
        if self._onnx_session is None or len(detections) < 2 or min(image.size) < 160:
            return detections
        w, h = image.size
        refined: list[Detection] = []
        for det in detections:
            area = bbox_area_ratio(det.bbox_norm)
            is_drink = det.class_code.startswith("DRINK_") or det.class_code in {
                "BOTTLED_DRINK",
                "COFFEE_MILK_TEA",
                "FRUIT_JUICE_SMOOTHIE",
            }
            if det.confidence >= 0.45 or area >= 0.28 or not is_drink:
                refined.append(det)
                continue
            x1, y1, x2, y2 = det.bbox_norm
            mx = (x2 - x1) * 0.22
            my = (y2 - y1) * 0.22
            cx1, cy1 = max(0.0, x1 - mx), max(0.0, y1 - my)
            cx2, cy2 = min(1.0, x2 + mx), min(1.0, y2 + my)
            pw, ph = int((cx2 - cx1) * w), int((cy2 - cy1) * h)
            if pw < 64 or ph < 64:
                refined.append(det)
                continue
            sub = image.crop((int(cx1 * w), int(cy1 * h), int(cx2 * w), int(cy2 * h)))
            candidates = [
                sd
                for sd in self._detect_onnx(sub)
                if 0.18 <= ((sd.bbox_norm[0] + sd.bbox_norm[2]) * 0.5) <= 0.82
                and 0.18 <= ((sd.bbox_norm[1] + sd.bbox_norm[3]) * 0.5) <= 0.82
                and bbox_area_ratio(sd.bbox_norm) >= 0.18
            ]
            if not candidates:
                refined.append(det)
                continue
            best_sd = max(candidates, key=lambda sd: sd.confidence)
            if (
                best_sd.confidence >= max(0.48, det.confidence + 0.10)
                and not (best_sd.class_code == "DRINK_WINE_CIDER" and det.class_code != "DRINK_WINE_CIDER")
            ):
                gx1 = cx1 + best_sd.bbox_norm[0] * (cx2 - cx1)
                gy1 = cy1 + best_sd.bbox_norm[1] * (cy2 - cy1)
                gx2 = cx1 + best_sd.bbox_norm[2] * (cx2 - cx1)
                gy2 = cy1 + best_sd.bbox_norm[3] * (cy2 - cy1)
                gbox = (gx1, gy1, gx2, gy2)
                use_box = gbox if bbox_iou(gbox, det.bbox_norm) >= 0.45 else det.bbox_norm
                refined.append(Detection(best_sd.class_code, best_sd.confidence, use_box))
            else:
                refined.append(det)
        return refined

    def _disambiguate_drinks_with_ocr(self, image, detections: list[Detection]) -> list[Detection]:
        """Doc chu nhan do uong bang OCR ONNX nhe de sua chai rong / nham nhan / Zero Sugar / 1.5L."""
        if not detections:
            return detections
        from app.services.ai_drink_ocr import get_drink_ocr_service

        ocr = get_drink_ocr_service()
        if not ocr.available:
            return detections

        w, h = image.size
        out: list[Detection] = []
        checked = 0
        for det in detections:
            is_drink = det.class_code.startswith("DRINK_") or det.class_code == "BOTTLED_DRINK"
            if not is_drink or checked >= 3:
                out.append(det)
                continue
            x1, y1, x2, y2 = det.bbox_norm
            mx = (x2 - x1) * 0.04
            my = (y2 - y1) * 0.04
            cx1 = int(max(0.0, x1 - mx) * w)
            cy1 = int(max(0.0, y1 - my) * h)
            cx2 = int(min(1.0, x2 + mx) * w)
            cy2 = int(min(1.0, y2 + my) * h)
            if (cx2 - cx1) < 48 or (cy2 - cy1) < 64:
                out.append(det)
                continue
            checked += 1
            crop = image.crop((cx1, cy1, cx2, cy2))
            res = ocr.read_label(crop)
            new_cls = det.class_code
            new_conf = det.confidence
            if res.matched_class_code and res.matched_class_code != det.class_code:
                new_cls = res.matched_class_code
                if det.class_code in {"BOTTLED_DRINK", "DRINK_MINERAL_WATER"} and det.confidence < 0.72:
                    new_conf = max(det.confidence, 0.72)
            out.append(
                Detection(
                    new_cls,
                    new_conf,
                    det.bbox_norm,
                    volume_ml_override=res.volume_ml if res.volume_ml is not None else det.volume_ml_override,
                    zero_sugar=bool(res.zero_sugar or det.zero_sugar),
                )
            )
        return out

    def detect(self, image) -> list[Detection]:
        self._ensure_loaded()
        if self._onnx_session is not None:
            return self._detect_onnx(image)
        return self._detect_ultralytics(image)

    def analyze(self, image_bytes: bytes, catalog: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """Bytes anh -> payload `FoodAnalyzeResponse`. Ham dong bo, goi qua threadpool."""
        image = decode_image(image_bytes)
        self._ensure_loaded()
        started = time.perf_counter()
        detections = self.detect(image)
        ran_zoomout = False
        if not detections:
            detections = self._detect_zoomout_closeup(image)
            ran_zoomout = True
        detections = self._detect_low_light_rescue(image, detections)
        if not detections:
            detections = self._detect_dominant_lowconf_fallback(image)
        detections = suppress_cross_class_duplicates(detections, self.cross_class_iou)
        if not ran_zoomout:
            detections = self._verify_closeup_lowconf_single(image, detections)
        detections = self._disambiguate_sideways_snack_foil(image, detections)
        detections = self._detect_peripheral_strips(image, detections)
        detections = suppress_cross_class_duplicates(detections, self.cross_class_iou)
        detections = self._refine_uncertain_items(image, detections)
        detections = self._disambiguate_crimson_energy_pet(image, detections)
        detections = self._disambiguate_drinks_with_ocr(image, detections)
        inference_ms = int(round((time.perf_counter() - started) * 1000))
        return build_response_payload(
            detections,
            catalog,
            inference_ms,
            self.model_version,
            cross_class_iou=self.cross_class_iou,
        )

    def info(self, catalog_size: int, stub_allowed: bool) -> dict[str, Any]:
        path = self.model_path
        return {
            "available": self.available,
            "backend": self.backend_name,
            "model_version": self.model_version if self.available else "yolov8s-gymfood-stub",
            "model_file": path.name if path else None,
            "imgsz": self.imgsz,
            "conf_threshold": self.conf,
            "iou_threshold": self.iou,
            "cross_class_iou_threshold": self.cross_class_iou,
            "supported_classes": self.supported_classes,
            "catalog_size": catalog_size,
            "stub_fallback_enabled": stub_allowed,
        }

    # Giu tuong thich voi ban stub cu
    @staticmethod
    def estimate_portion_grams(
        default_serving_g: float,
        bbox_area_ratio: float,
        ref_area_ratio: float = REF_AREA_RATIO,
    ) -> float:
        return estimate_portion_grams(default_serving_g, bbox_area_ratio, ref_area_ratio)


_service: FoodYoloService | None = None


def get_food_service() -> FoodYoloService:
    global _service
    if _service is None:
        _service = FoodYoloService()
    return _service


def reset_food_service() -> None:
    """Dung cho test khi doi bien moi truong hoac thay file trong so."""
    global _service
    _service = None
