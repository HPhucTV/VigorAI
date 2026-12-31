# [OWNER: M4] Vietnamese Food, Drink & Ingredient Text Nutrition Engine (0 VND, <10ms, Pure Python)
"""Phan tich ten mon an, thuc uong va danh sach thanh phan tieng Viet -> Calo & Macro.

Khong can API key LLM hay thu vien ngoai. Tai su dung 136+ mon/do uong cua Model B,
bo luat thuong hieu nuoc uong VN (`VN_DRINK_OCR_RULES`), va bo sung ~42 nguyen lieu /
topping / gia vi / do uong pha che pho bien de tinh chi tiet tung thanh phan.
"""
from __future__ import annotations

import difflib
import re
import time
import unicodedata
from typing import Any

from app.services.ai_drink_ocr import VN_DRINK_OCR_RULES, _ZERO_SUGAR_RE, normalize_ocr_text
from app.services.ai_food_yolo import (
    CUP_BEVERAGE_CODES,
    compute_calorie_range,
    compute_item_nutrition,
    summarize,
)

TEXT_ENGINE_VERSION = "vn-nutrition-nlp-v1.0"
TEXT_DISCLAIMER = (
    "Calo và Macro được ước tính từ tên món, thành phần & định lượng bạn nhập "
    "theo bảng dinh dưỡng tham khảo NIN Việt Nam / USDA. Bạn có thể kéo thanh trượt để chỉnh gram/ml."
)
TEXT_EMPTY_DISCLAIMER = (
    "Chưa khớp được món ăn hay nguyên liệu nào trong từ điển dinh dưỡng. "
    "Hãy thử ghi rõ tên món/thành phần phổ biến hơn hoặc dùng nút 'Chọn thành phần'."
)

# Bo sung ~42 nguyen lieu, gia vi, topping & do uong pha che (per 100g / 100ml, NIN VN / USDA)
INGREDIENT_EXTRA_CATALOG: list[dict[str, Any]] = [
    # Fats & sauces
    {"class_code": "ING_COOKING_OIL", "name_vi": "Dầu ăn / Dầu ô liu", "name_en": "Cooking Oil", "kcal_per_100g": 884.0, "protein_per_100g": 0.0, "carbs_per_100g": 0.0, "fat_per_100g": 100.0, "default_serving_g": 10.0, "is_beverage": False},
    {"class_code": "ING_BUTTER", "name_vi": "Bơ lạt / Bơ động vật", "name_en": "Butter", "kcal_per_100g": 717.0, "protein_per_100g": 0.9, "carbs_per_100g": 0.1, "fat_per_100g": 81.1, "default_serving_g": 10.0, "is_beverage": False},
    {"class_code": "ING_MAYONNAISE", "name_vi": "Sốt mayonnaise", "name_en": "Mayonnaise", "kcal_per_100g": 680.0, "protein_per_100g": 1.0, "carbs_per_100g": 0.6, "fat_per_100g": 75.0, "default_serving_g": 15.0, "is_beverage": False},
    {"class_code": "ING_FISH_SAUCE", "name_vi": "Nước mắm / Nước tương", "name_en": "Fish Sauce / Soy Sauce", "kcal_per_100g": 35.0, "protein_per_100g": 5.1, "carbs_per_100g": 3.6, "fat_per_100g": 0.0, "default_serving_g": 15.0, "is_beverage": False},
    {"class_code": "ING_PATE", "name_vi": "Pa-tê gan", "name_en": "Liver Pate", "kcal_per_100g": 319.0, "protein_per_100g": 14.2, "carbs_per_100g": 1.5, "fat_per_100g": 28.0, "default_serving_g": 30.0, "is_beverage": False},
    # Sweeteners & toppings
    {"class_code": "ING_SUGAR", "name_vi": "Đường trắng / Đường nâu", "name_en": "Sugar", "kcal_per_100g": 387.0, "protein_per_100g": 0.0, "carbs_per_100g": 99.8, "fat_per_100g": 0.0, "default_serving_g": 10.0, "is_beverage": False},
    {"class_code": "ING_HONEY", "name_vi": "Mật ong", "name_en": "Honey", "kcal_per_100g": 304.0, "protein_per_100g": 0.3, "carbs_per_100g": 82.4, "fat_per_100g": 0.0, "default_serving_g": 15.0, "is_beverage": False},
    {"class_code": "ING_CONDENSED_MILK", "name_vi": "Sữa đặc có đường", "name_en": "Sweetened Condensed Milk", "kcal_per_100g": 321.0, "protein_per_100g": 7.9, "carbs_per_100g": 54.4, "fat_per_100g": 8.7, "default_serving_g": 20.0, "is_beverage": False},
    {"class_code": "ING_TAPIOCA_PEARLS", "name_vi": "Trân châu đen / trắng", "name_en": "Tapioca Pearls", "kcal_per_100g": 250.0, "protein_per_100g": 0.5, "carbs_per_100g": 60.0, "fat_per_100g": 0.2, "default_serving_g": 50.0, "is_beverage": False},
    {"class_code": "ING_CHEESE", "name_vi": "Phô mai / Kem cheese", "name_en": "Cheese", "kcal_per_100g": 330.0, "protein_per_100g": 18.0, "carbs_per_100g": 2.5, "fat_per_100g": 27.0, "default_serving_g": 25.0, "is_beverage": False},
    {"class_code": "ING_JELLY_TOPPING", "name_vi": "Thạch dừa / Thạch trái cây", "name_en": "Coconut Jelly Topping", "kcal_per_100g": 75.0, "protein_per_100g": 0.0, "carbs_per_100g": 18.5, "fat_per_100g": 0.1, "default_serving_g": 50.0, "is_beverage": False},
    {"class_code": "ING_PORK_FLOSS", "name_vi": "Chà bông / Ruốc thịt", "name_en": "Pork Floss", "kcal_per_100g": 370.0, "protein_per_100g": 53.0, "carbs_per_100g": 15.0, "fat_per_100g": 10.0, "default_serving_g": 20.0, "is_beverage": False},
    {"class_code": "ING_CHIA_SEEDS", "name_vi": "Hạt chia", "name_en": "Chia Seeds", "kcal_per_100g": 486.0, "protein_per_100g": 16.5, "carbs_per_100g": 42.1, "fat_per_100g": 30.7, "default_serving_g": 15.0, "is_beverage": False},
    # Proteins
    {"class_code": "ING_PORK_RIBS", "name_vi": "Sườn heo nướng / chiên", "name_en": "Grilled Pork Rib", "kcal_per_100g": 265.0, "protein_per_100g": 22.0, "carbs_per_100g": 3.0, "fat_per_100g": 18.0, "default_serving_g": 140.0, "is_beverage": False},
    {"class_code": "ING_PORK_BELLY", "name_vi": "Thịt heo ba chỉ", "name_en": "Pork Belly", "kcal_per_100g": 390.0, "protein_per_100g": 15.0, "carbs_per_100g": 0.0, "fat_per_100g": 36.0, "default_serving_g": 120.0, "is_beverage": False},
    {"class_code": "ING_CHICKEN_THIGH", "name_vi": "Đùi gà / Cánh gà", "name_en": "Chicken Thigh", "kcal_per_100g": 209.0, "protein_per_100g": 26.0, "carbs_per_100g": 0.0, "fat_per_100g": 10.9, "default_serving_g": 150.0, "is_beverage": False},
    {"class_code": "ING_BEEF_LEAN", "name_vi": "Thịt bò nạc thăn", "name_en": "Lean Beef", "kcal_per_100g": 180.0, "protein_per_100g": 27.0, "carbs_per_100g": 0.0, "fat_per_100g": 7.5, "default_serving_g": 150.0, "is_beverage": False},
    {"class_code": "ING_FISH_WHITE", "name_vi": "Cá phi lê / Cá lóc / Cá basa", "name_en": "White Fish Fillet", "kcal_per_100g": 118.0, "protein_per_100g": 22.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.0, "default_serving_g": 150.0, "is_beverage": False},
    {"class_code": "ING_CHA_LUA", "name_vi": "Chả lụa / Giò chả / Thịt nguội", "name_en": "Vietnamese Pork Roll", "kcal_per_100g": 220.0, "protein_per_100g": 18.0, "carbs_per_100g": 3.0, "fat_per_100g": 15.0, "default_serving_g": 60.0, "is_beverage": False},
    {"class_code": "ING_QUAIL_EGG", "name_vi": "Trứng cút", "name_en": "Quail Egg", "kcal_per_100g": 158.0, "protein_per_100g": 13.0, "carbs_per_100g": 0.4, "fat_per_100g": 11.1, "default_serving_g": 50.0, "is_beverage": False},
    {"class_code": "ING_SQUID_SEAFOOD", "name_vi": "Mực / Hải sản tươi", "name_en": "Squid / Seafood", "kcal_per_100g": 92.0, "protein_per_100g": 15.6, "carbs_per_100g": 3.1, "fat_per_100g": 1.4, "default_serving_g": 120.0, "is_beverage": False},
    # Carbs & staples
    {"class_code": "ING_RICE_NOODLES", "name_vi": "Bún tươi / Bánh phở tươi", "name_en": "Fresh Rice Noodles", "kcal_per_100g": 110.0, "protein_per_100g": 2.0, "carbs_per_100g": 25.0, "fat_per_100g": 0.2, "default_serving_g": 180.0, "is_beverage": False},
    {"class_code": "ING_GLASS_NOODLES", "name_vi": "Miến dong đã trụng", "name_en": "Cooked Glass Noodles", "kcal_per_100g": 108.0, "protein_per_100g": 0.2, "carbs_per_100g": 26.8, "fat_per_100g": 0.0, "default_serving_g": 150.0, "is_beverage": False},
    {"class_code": "ING_BREAD_BAGUETTE", "name_vi": "Bánh mì không / Bánh mì ổ", "name_en": "Vietnamese Baguette", "kcal_per_100g": 265.0, "protein_per_100g": 9.0, "carbs_per_100g": 51.0, "fat_per_100g": 2.5, "default_serving_g": 80.0, "is_beverage": False},
    {"class_code": "ING_POTATO", "name_vi": "Khoai tây luộc / hấp", "name_en": "Boiled Potato", "kcal_per_100g": 87.0, "protein_per_100g": 1.9, "carbs_per_100g": 20.1, "fat_per_100g": 0.1, "default_serving_g": 150.0, "is_beverage": False},
    {"class_code": "ING_RICE_PAPER", "name_vi": "Bánh tráng cuốn", "name_en": "Rice Paper", "kcal_per_100g": 330.0, "protein_per_100g": 5.0, "carbs_per_100g": 78.0, "fat_per_100g": 0.5, "default_serving_g": 30.0, "is_beverage": False},
    # Veggies & mushrooms
    {"class_code": "ING_GREEN_VEG", "name_vi": "Rau xanh luộc / Cải ngọt / Cải thìa", "name_en": "Boiled Leafy Greens", "kcal_per_100g": 24.0, "protein_per_100g": 2.1, "carbs_per_100g": 3.8, "fat_per_100g": 0.3, "default_serving_g": 120.0, "is_beverage": False},
    {"class_code": "ING_MUSHROOM", "name_vi": "Nấm tươi các loại", "name_en": "Fresh Mushrooms", "kcal_per_100g": 28.0, "protein_per_100g": 3.1, "carbs_per_100g": 4.0, "fat_per_100g": 0.3, "default_serving_g": 80.0, "is_beverage": False},
    {"class_code": "ING_BEAN_SPROUTS", "name_vi": "Giá đỗ / Rau thơm", "name_en": "Bean Sprouts / Herbs", "kcal_per_100g": 30.0, "protein_per_100g": 3.0, "carbs_per_100g": 5.9, "fat_per_100g": 0.2, "default_serving_g": 60.0, "is_beverage": False},
    {"class_code": "ING_ONION_GARLIC", "name_vi": "Hành tây / Hành lá", "name_en": "Onion / Scallion", "kcal_per_100g": 40.0, "protein_per_100g": 1.1, "carbs_per_100g": 9.3, "fat_per_100g": 0.1, "default_serving_g": 40.0, "is_beverage": False},
    # Drinks / Dairy bases
    {"class_code": "ING_FRESH_MILK_SWEET", "name_vi": "Sữa tươi có đường", "name_en": "Sweetened Fresh Milk", "kcal_per_100g": 74.0, "protein_per_100g": 3.0, "carbs_per_100g": 8.2, "fat_per_100g": 3.2, "default_serving_g": 220.0, "is_beverage": True},
    {"class_code": "ING_FRESH_MILK_UNSWEET", "name_vi": "Sữa tươi không đường", "name_en": "Unsweetened Fresh Milk", "kcal_per_100g": 61.0, "protein_per_100g": 3.2, "carbs_per_100g": 4.8, "fat_per_100g": 3.3, "default_serving_g": 220.0, "is_beverage": True},
    {"class_code": "ING_OAT_NUT_MILK", "name_vi": "Sữa yến mạch / Sữa hạnh nhân", "name_en": "Oat / Almond Milk", "kcal_per_100g": 45.0, "protein_per_100g": 1.0, "carbs_per_100g": 6.5, "fat_per_100g": 1.6, "default_serving_g": 250.0, "is_beverage": True},
    {"class_code": "ING_BLACK_COFFEE", "name_vi": "Cà phê đen / Americano không đường", "name_en": "Black Coffee / Americano", "kcal_per_100g": 5.0, "protein_per_100g": 0.3, "carbs_per_100g": 0.5, "fat_per_100g": 0.0, "default_serving_g": 200.0, "is_beverage": True},
    {"class_code": "ING_MILK_COFFEE", "name_vi": "Cà phê sữa đá / Bạc xỉu", "name_en": "Vietnamese Iced Milk Coffee", "kcal_per_100g": 62.0, "protein_per_100g": 1.8, "carbs_per_100g": 10.2, "fat_per_100g": 1.6, "default_serving_g": 250.0, "is_beverage": True},
    {"class_code": "ING_PLAIN_TEA", "name_vi": "Trà đá / Trà nguyên chất không đường", "name_en": "Unsweetened Tea", "kcal_per_100g": 2.0, "protein_per_100g": 0.0, "carbs_per_100g": 0.3, "fat_per_100g": 0.0, "default_serving_g": 300.0, "is_beverage": True},
    {"class_code": "ING_MILK_TEA", "name_vi": "Trà sữa trân châu / Trà sữa truyền thống", "name_en": "Bubble Milk Tea", "kcal_per_100g": 68.0, "protein_per_100g": 1.1, "carbs_per_100g": 12.2, "fat_per_100g": 1.7, "default_serving_g": 450.0, "is_beverage": True},
    {"class_code": "ING_COCONUT_MILK", "name_vi": "Nước cốt dừa", "name_en": "Coconut Milk", "kcal_per_100g": 197.0, "protein_per_100g": 2.0, "carbs_per_100g": 2.8, "fat_per_100g": 21.3, "default_serving_g": 60.0, "is_beverage": True},
    {"class_code": "ING_ORANGE_JUICE", "name_vi": "Nước cam vắt / Nước ép cam", "name_en": "Fresh Orange Juice", "kcal_per_100g": 45.0, "protein_per_100g": 0.7, "carbs_per_100g": 10.4, "fat_per_100g": 0.2, "default_serving_g": 250.0, "is_beverage": True},
    {"class_code": "ING_LEMON_TEA", "name_vi": "Trà chanh / Trà tắc / Trà đào", "name_en": "Lemon / Peach Iced Tea", "kcal_per_100g": 36.0, "protein_per_100g": 0.1, "carbs_per_100g": 8.8, "fat_per_100g": 0.0, "default_serving_g": 450.0, "is_beverage": True},
    {"class_code": "ING_ICE_CUBES", "name_vi": "Đá viên", "name_en": "Ice Cubes", "kcal_per_100g": 0.0, "protein_per_100g": 0.0, "carbs_per_100g": 0.0, "fat_per_100g": 0.0, "default_serving_g": 100.0, "is_beverage": True},
]

_EXTRA_CODES = {item["class_code"] for item in INGREDIENT_EXTRA_CATALOG}

_PARTIAL_ZERO_SUGAR_CODES = {
    "COFFEE_MILK_TEA",
    "ING_MILK_TEA",
    "ING_MILK_COFFEE",
    "FRUIT_JUICE_SMOOTHIE",
    "DRINK_MILK_CARTON",
    "DRINK_SOY_NUT_MILK",
    "DRINK_YOGURT_PROBIOTIC",
    "ING_FRESH_MILK_SWEET",
    "ING_OAT_NUT_MILK",
    "ING_ORANGE_JUICE",
}

_FRYABLE_LEAN_CODES = {
    "BOILED_EGG",
    "BOILED_CHICKEN_BREAST",
    "TOFU",
    "LEAN_PORK",
    "ING_FISH_WHITE",
    "ING_CHICKEN_THIGH",
}

# Alias tieng Viet (khong dau, thuong) -> class_code (sap xep theo do dai giam dan khi match)
ALIAS_TO_CODE: dict[str, str] = {
    # Rice & VN meals
    "com gao lut": "BROWN_RICE",
    "gao lut": "BROWN_RICE",
    "com tam suon nuong": "COM_TAM_SUON",
    "com tam suon": "COM_TAM_SUON",
    "com tam": "COM_TAM_SUON",
    "com chien": "COM_CHIEN",
    "com rang": "COM_CHIEN",
    "com ga xoi mo": "COM_GA_XOI_MO",
    "com ga": "COM_GA_XOI_MO",
    "com trang": "WHITE_RICE",
    "com": "WHITE_RICE",
    "xoi man": "XOI_MAN",
    "xoi": "XOI_MAN",
    "pho bo tai": "BEEF_PHO",
    "pho bo": "BEEF_PHO",
    "pho ga": "CHICKEN_PHO",
    "pho": "BEEF_PHO",
    "bun bo hue": "BUN_BO_HUE",
    "bun bo": "BUN_BO_HUE",
    "bun cha ha noi": "BUN_CHA",
    "bun cha": "BUN_CHA",
    "bun thit nuong": "BUN_THIT_NUONG",
    "bun dau mam tom": "BUN_DAU",
    "bun dau": "BUN_DAU",
    "bun rieu cua": "BUN_RIEU",
    "bun rieu": "BUN_RIEU",
    "bun mam": "BUN_MAM",
    "bun tuoi": "ING_RICE_NOODLES",
    "banh pho tuoi": "ING_RICE_NOODLES",
    "banh pho": "ING_RICE_NOODLES",
    "bun": "ING_RICE_NOODLES",
    "hu tieu": "HU_TIEU",
    "banh canh": "HU_TIEU",
    "mien ga": "MIEN_GA",
    "mien dong": "ING_GLASS_NOODLES",
    "mien": "ING_GLASS_NOODLES",
    "mi quang": "MI_QUANG_XAO",
    "mi xao": "MI_QUANG_XAO",
    "mi tom": "INSTANT_NOODLE",
    "mi goi": "INSTANT_NOODLE",
    "mi an lien": "INSTANT_NOODLE",
    "banh mi nguyen cam": "WHOLE_WHEAT_BREAD",
    "banh mi thit nguoi": "BANH_MI_THIT",
    "banh mi thit": "BANH_MI_THIT",
    "banh mi chao": "BANH_MI_CHAO",
    "banh mi khong": "ING_BREAD_BAGUETTE",
    "banh mi o": "ING_BREAD_BAGUETTE",
    "banh mi": "BANH_MI_THIT",
    "sandwich": "SANDWICH_TOAST",
    "banh bao": "BANH_BAO",
    "banh cuon": "BANH_CUON",
    "banh gio": "BANH_GIO",
    "banh xeo": "BANH_XEO",
    "banh khot": "BANH_XEO",
    "banh chung": "BANH_CHUNG_TET",
    "banh tet": "BANH_CHUNG_TET",
    "banh trang cuon": "ING_RICE_PAPER",
    "banh trang nuong": "BANH_TRANG_NUONG",
    "banh trang": "ING_RICE_PAPER",
    "goi cuon": "GOI_CUON_NEM",
    "cha gio": "GOI_CUON_NEM",
    "nem ran": "GOI_CUON_NEM",
    "chao long": "CHAO_THIT",
    "chao thit": "CHAO_THIT",
    "chao ga": "CHAO_THIT",
    "chao": "CHAO_THIT",
    "canh chua ca": "CANH_CHUA_CA",
    "canh chua": "CANH_CHUA_CA",
    "thit kho trung": "THIT_KHO_TRUNG",
    "thit kho": "THIT_KHO_TRUNG",
    "ca kho to": "CA_KHO_TO",
    "ca kho": "CA_KHO_TO",
    "bo kho": "BO_KHO",
    "lau": "HOTPOT_LAU",
    "sushi": "SUSHI_ROLL",
    "onigiri": "ONIGIRI_RICE_BALL",
    "com nam": "ONIGIRI_RICE_BALL",
    "spaghetti": "SPAGHETTI_PASTA",
    "mi y": "SPAGHETTI_PASTA",
    "pasta": "SPAGHETTI_PASTA",
    "pizza": "PIZZA_SLICE",
    "burger": "BURGER_PIZZA_FASTFOOD",
    "hamburger": "BURGER_PIZZA_FASTFOOD",
    "khoai tay chien": "FRENCH_FRIES",
    "khoai tay": "ING_POTATO",
    "khoai lang luoc": "SWEET_POTATO",
    "khoai lang": "SWEET_POTATO",
    "yen mach": "OATMEAL",
    "granola": "GRANOLA_CEREAL",
    # Proteins
    "uc ga ap chao": "GRILLED_CHICKEN_BREAST",
    "uc ga nuong": "GRILLED_CHICKEN_BREAST",
    "uc ga luoc": "BOILED_CHICKEN_BREAST",
    "uc ga": "GRILLED_CHICKEN_BREAST",
    "dui ga": "ING_CHICKEN_THIGH",
    "canh ga": "ING_CHICKEN_THIGH",
    "ga ran": "FRIED_CHICKEN",
    "ga chien": "FRIED_CHICKEN",
    "long trang trung": "EGG_WHITE",
    "trung ga luoc": "BOILED_EGG",
    "trung luoc": "BOILED_EGG",
    "trung op la": "FRIED_EGG",
    "op la": "FRIED_EGG",
    "trung chien": "OMELETTE_EGG_ROLL",
    "trung cuon": "OMELETTE_EGG_ROLL",
    "trung cut": "ING_QUAIL_EGG",
    "trung ga": "BOILED_EGG",
    "trung": "BOILED_EGG",
    "suon heo nuong": "ING_PORK_RIBS",
    "suon nuong": "ING_PORK_RIBS",
    "suon heo": "ING_PORK_RIBS",
    "suon": "ING_PORK_RIBS",
    "thit ba chi": "ING_PORK_BELLY",
    "ba chi": "ING_PORK_BELLY",
    "ba roi": "ING_PORK_BELLY",
    "thit heo nac": "LEAN_PORK",
    "thit lon nac": "LEAN_PORK",
    "heo nac": "LEAN_PORK",
    "thit bo bit tet": "BEEF_STEAK",
    "bit tet": "BEEF_STEAK",
    "bo bit tet": "BEEF_STEAK",
    "bo xao": "STIR_FRIED_BEEF",
    "thit bo xao": "STIR_FRIED_BEEF",
    "thit bo nac": "ING_BEEF_LEAN",
    "thit bo": "ING_BEEF_LEAN",
    "ca hoi ap chao": "SALMON_FILLET",
    "ca hoi": "SALMON_FILLET",
    "ca ngu ngam nuoc": "TUNA_CANNED",
    "ca ngu hop": "TUNA_CANNED",
    "ca ngu": "TUNA_CANNED",
    "ca phi le": "ING_FISH_WHITE",
    "ca basa": "ING_FISH_WHITE",
    "ca loc": "ING_FISH_WHITE",
    "ca chien": "CA_CHIEN_NUONG",
    "ca nuong": "CA_CHIEN_NUONG",
    "tom hap": "STEAMED_SHRIMP",
    "tom luoc": "STEAMED_SHRIMP",
    "tom": "STEAMED_SHRIMP",
    "muc": "ING_SQUID_SEAFOOD",
    "hai san": "ING_SQUID_SEAFOOD",
    "dau hu sot ca": "BRAISED_TOFU_TOMATO",
    "dau hu trang": "TOFU",
    "dau phu": "TOFU",
    "dau hu": "TOFU",
    "cha lua": "ING_CHA_LUA",
    "gio cha": "ING_CHA_LUA",
    "thit nguoi": "ING_CHA_LUA",
    "xuc xich": "SAUSAGE_HOTDOG",
    "hotdog": "SAUSAGE_HOTDOG",
    "cha bong": "ING_PORK_FLOSS",
    "ruoc thit": "ING_PORK_FLOSS",
    "ruoc": "ING_PORK_FLOSS",
    "whey protein": "WHEY_SHAKE",
    "whey isolate": "WHEY_SHAKE",
    "whey": "WHEY_SHAKE",
    "sua chua hy lap": "GREEK_YOGURT",
    "greek yogurt": "GREEK_YOGURT",
    "pate": "ING_PATE",
    "pa te": "ING_PATE",
    # Fats, sauces, toppings
    "dau o liu": "ING_COOKING_OIL",
    "dau olive": "ING_COOKING_OIL",
    "dau an": "ING_COOKING_OIL",
    "olive oil": "ING_COOKING_OIL",
    "bo dau phong": "PEANUT_BUTTER",
    "bo lat": "ING_BUTTER",
    "mayonnaise": "ING_MAYONNAISE",
    "mayo": "ING_MAYONNAISE",
    "nuoc mam": "ING_FISH_SAUCE",
    "nuoc tuong": "ING_FISH_SAUCE",
    "xi dau": "ING_FISH_SAUCE",
    "sua dac co duong": "ING_CONDENSED_MILK",
    "sua dac": "ING_CONDENSED_MILK",
    "duong trang": "ING_SUGAR",
    "duong nau": "ING_SUGAR",
    "duong": "ING_SUGAR",
    "mat ong": "ING_HONEY",
    "tran chau den": "ING_TAPIOCA_PEARLS",
    "tran chau trang": "ING_TAPIOCA_PEARLS",
    "tran chau": "ING_TAPIOCA_PEARLS",
    "pho mai": "ING_CHEESE",
    "kem cheese": "ING_CHEESE",
    "cheese": "ING_CHEESE",
    "thach dua": "ING_JELLY_TOPPING",
    "thach": "ING_JELLY_TOPPING",
    "hat chia": "ING_CHIA_SEEDS",
    "hanh nhan": "ALMONDS",
    # Veggies & fruits
    "bong cai xanh": "BROCCOLI",
    "sup lo xanh": "BROCCOLI",
    "broccoli": "BROCCOLI",
    "rau muong xao toi": "RAU_MUONG_XAO",
    "rau muong xao": "RAU_MUONG_XAO",
    "rau muong": "RAU_MUONG_XAO",
    "xa lach tron": "GREEN_SALAD",
    "xa lach": "GREEN_SALAD",
    "salad": "GREEN_SALAD",
    "ca chua bi": "CHERRY_TOMATO",
    "ca chua": "CHERRY_TOMATO",
    "dua leo": "CUCUMBER",
    "dua chuot": "CUCUMBER",
    "cai ngot": "ING_GREEN_VEG",
    "cai thia": "ING_GREEN_VEG",
    "rau luoc": "BOILED_VEGETABLES",
    "rau xanh": "ING_GREEN_VEG",
    "rau": "ING_GREEN_VEG",
    "nam": "ING_MUSHROOM",
    "gia do": "ING_BEAN_SPROUTS",
    "rau thom": "ING_BEAN_SPROUTS",
    "hanh tay": "ING_ONION_GARLIC",
    "hanh la": "ING_ONION_GARLIC",
    "kim chi": "KIMCHI_PICKLES",
    "dua chua": "KIMCHI_PICKLES",
    "chuoi tieu": "BANANA",
    "chuoi": "BANANA",
    "tao tuoi": "APPLE",
    "tao": "APPLE",
    "qua bo": "AVOCADO",
    "trai bo": "AVOCADO",
    "bo": "AVOCADO",
    "dua hau": "WATERMELON",
    "cam": "ORANGE_CITRUS",
    "xoai": "MANGO",
    "dua": "PINEAPPLE",
    "nho": "GRAPES",
    "thanh long": "DRAGON_FRUIT",
    "dau tay": "STRAWBERRY_BERRY",
    "bap luoc": "CORN_BOILED",
    "ngo luoc": "CORN_BOILED",
    "ca rot": "CARROT_VEG",
    "bap cai": "CABBAGE_SPINACH",
    "oi": "GUAVA",
    "du du": "PAPAYA",
    "buoi": "POMELO_GRAPEFRUIT",
    "le": "PEAR_FRUIT",
    "vai": "LYCHEE_LONGAN_RAMBUTAN",
    "nhan": "LYCHEE_LONGAN_RAMBUTAN",
    "mit": "JACKFRUIT_DURIAN",
    "sau rieng": "JACKFRUIT_DURIAN",
    # Drinks & dairy
    "sua tuoi khong duong": "ING_FRESH_MILK_UNSWEET",
    "sua tuoi co duong": "ING_FRESH_MILK_SWEET",
    "sua tuoi": "ING_FRESH_MILK_SWEET",
    "sua yen mach": "ING_OAT_NUT_MILK",
    "sua hanh nhan": "ING_OAT_NUT_MILK",
    "sua dau nanh": "DRINK_SOY_NUT_MILK",
    "sua hop": "DRINK_MILK_CARTON",
    "sua chua uong": "DRINK_YOGURT_PROBIOTIC",
    "tra sua tran chau": "ING_MILK_TEA",
    "tra sua": "ING_MILK_TEA",
    "ca phe sua da": "ING_MILK_COFFEE",
    "ca phe sua": "ING_MILK_COFFEE",
    "cafe sua": "ING_MILK_COFFEE",
    "bac xiu": "ING_MILK_COFFEE",
    "latte": "COFFEE_MILK_TEA",
    "ca phe den": "ING_BLACK_COFFEE",
    "cafe den": "ING_BLACK_COFFEE",
    "americano": "ING_BLACK_COFFEE",
    "espresso": "ING_BLACK_COFFEE",
    "tra chanh": "ING_LEMON_TEA",
    "tra tac": "ING_LEMON_TEA",
    "tra dao": "ING_LEMON_TEA",
    "tra da": "ING_PLAIN_TEA",
    "tra nguyen chat": "ING_PLAIN_TEA",
    "nuoc cot dua": "ING_COCONUT_MILK",
    "nuoc dua": "DRINK_COCONUT_WATER",
    "nuoc cam vat": "ING_ORANGE_JUICE",
    "nuoc ep cam": "ING_ORANGE_JUICE",
    "nuoc cam": "ING_ORANGE_JUICE",
    "nuoc ep": "FRUIT_JUICE_SMOOTHIE",
    "sinh to": "FRUIT_JUICE_SMOOTHIE",
    "nuoc loc": "DRINK_MINERAL_WATER",
    "nuoc suoi": "DRINK_MINERAL_WATER",
    "nuoc khoang": "DRINK_MINERAL_WATER",
    "nuoc tinh khiet": "DRINK_MINERAL_WATER",
    "nuoc tang luc": "DRINK_ENERGY",
    "nuoc ngot co gas": "DRINK_CITRUS_SODA",
    "nuoc ngot": "DRINK_COLA",
    "tra dong chai": "DRINK_BOTTLED_TEA",
    "ca phe lon": "DRINK_BOTTLED_COFFEE",
    "ca phe chai": "DRINK_BOTTLED_COFFEE",
    "bia": "DRINK_BEER",
    "da vien": "ING_ICE_CUBES",
    # Snacks
    "banh quy": "COOKIE_BISCUIT",
    "oreo": "COOKIE_BISCUIT",
    "bim bim": "CHIPS_POPCORN_SNACK",
    "snack": "CHIPS_POPCORN_SNACK",
    "socola": "CHOCOLATE_CANDY",
    "so co la": "CHOCOLATE_CANDY",
    "chocolate": "CHOCOLATE_CANDY",
    "keo": "GUMMY_HARD_CANDY",
    "kem": "ICE_CREAM_DESSERT",
    "flan": "FLAN_PUDDING",
    "pudding": "FLAN_PUDDING",
    "thanh protein": "PROTEIN_ENERGY_BAR",
    "protein bar": "PROTEIN_ENERGY_BAR",
    "kho bo": "DRIED_MEAT_SNACK",
    "kho ga": "DRIED_MEAT_SNACK",
}

_SORTED_ALIASES = sorted(ALIAS_TO_CODE.items(), key=lambda kv: len(kv[0]), reverse=True)
_ALIAS_PATTERNS = [
    (alias, code, re.compile(rf"(?:^|\s){re.escape(alias)}(?:\s|$)"))
    for alias, code in _SORTED_ALIASES
]

_LESS_SUGAR_RE = re.compile(
    r"\bit\s+duong\b|\b30\s*%?\s*duong\b|\b50\s*%?\s*duong\b|\b70\s*%?\s*duong\b|\bless\s+sugar\b|\bgiam\s+duong\b"
)
_FRY_MOD_RE = re.compile(r"\bchien\b|\bran\b")
_SIZE_LARGE_RE = re.compile(r"\bsize\s*l\b|\bco\s*lon\b|\blon\b|\bto\b")
_SIZE_SMALL_RE = re.compile(r"\bsize\s*s\b|\bco\s*nho\b|\bnho\b")
_HALF_RE = re.compile(r"\bnua\b|\b1/2\b")

_SPLIT_RE = re.compile(r"[,;\n+]+|\s+(?:kem|va|voi)\s+", flags=re.IGNORECASE)

_UNIT_MAP = {
    "g": "g",
    "gr": "g",
    "gam": "g",
    "gram": "g",
    "grams": "g",
    "kg": "kg",
    "ml": "ml",
    "l": "l",
    "lit": "l",
    "liter": "l",
    "qua": "qua",
    "trai": "qua",
    "cu": "qua",
    "chen": "chen",
    "bat": "chen",
    "to": "to",
    "dia": "dia",
    "phan": "phan",
    "suat": "phan",
    "chai": "chai",
    "lon": "lon",
    "hop": "hop",
    "ly": "ly",
    "coc": "ly",
    "goi": "goi",
    "bich": "goi",
    "cai": "cai",
    "chiec": "cai",
    "o": "cai",
    "lat": "lat",
    "mieng": "mieng",
    "vien": "vien",
    "muong canh": "tbsp",
    "thia canh": "tbsp",
    "tbsp": "tbsp",
    "muong ca phe": "tsp",
    "thia ca phe": "tsp",
    "muong cafe": "tsp",
    "tsp": "tsp",
    "muong": "tbsp",
    "thia": "tbsp",
    "scoop": "scoop",
}

_QTY_UNIT_PATTERN = (
    r"(\d+\s*/\s*\d+|\d+(?:[.,]\d+)?)\s*"
    r"(muong\s+ca\s+phe|muong\s+cafe|muong\s+canh|thia\s+ca\s+phe|thia\s+canh|"
    r"grams?|gam|gr|kg|ml|lit|liter|l|g|qua|trai|cu|chen|bat|to|dia|phan|suat|"
    r"chai|lon|hop|ly|coc|goi|bich|cai|chiec|o|lat|mieng|vien|muong|thia|tbsp|tsp|scoop)\b"
)
_LEADING_QTY_RE = re.compile(rf"^\s*{_QTY_UNIT_PATTERN}", flags=re.IGNORECASE)
_ANY_QTY_RE = re.compile(rf"(?<!\w){_QTY_UNIT_PATTERN}", flags=re.IGNORECASE)
_LEADING_BARE_NUM_RE = re.compile(r"^\s*(\d+\s*/\s*\d+|\d+(?:[.,]\d+)?)\s+(?=[a-z])")


def normalize_vi_text(raw: str) -> str:
    """Bo dau tieng Viet, giu chu thuong, so, dau cham, dau / va +."""
    if not raw:
        return ""
    s = raw.replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower()
    s = re.sub(r"[^a-z0-9./+\s%]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_beverage_entry(code: str, entry: dict[str, Any] | None = None) -> bool:
    if entry and entry.get("is_beverage") is True:
        return True
    upper = (code or "").upper()
    return (
        upper.startswith("DRINK_")
        or upper in {"BOTTLED_DRINK", "COFFEE_MILK_TEA", "FRUIT_JUICE_SMOOTHIE", "WHEY_SHAKE"}
    )


def _entry_category(code: str, entry: dict[str, Any]) -> str:
    if is_beverage_entry(code, entry):
        return "DRINK"
    if code in _EXTRA_CODES:
        return "INGREDIENT"
    return "FOOD"


def build_full_text_catalog(base_catalog: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Gop 136+ mon/do uong goc voi ~42 nguyen lieu/topping/do uong bo sung."""
    merged: dict[str, dict[str, Any]] = {}
    for code, entry in base_catalog.items():
        copied = dict(entry)
        copied["class_code"] = code
        copied.setdefault("is_beverage", is_beverage_entry(code, copied))
        merged[code] = copied
    for extra in INGREDIENT_EXTRA_CATALOG:
        code = extra["class_code"]
        if code not in merged:
            merged[code] = dict(extra)
    return merged


def _parse_number(raw: str) -> float | None:
    s = raw.strip().replace(",", ".")
    if "/" in s:
        a, _, b = s.partition("/")
        try:
            num, den = float(a.strip()), float(b.strip())
            if den > 0:
                return num / den
        except ValueError:
            return None
    try:
        return float(s)
    except ValueError:
        return None


def _normalize_unit(raw_unit: str) -> str:
    u = normalize_vi_text(raw_unit)
    return _UNIT_MAP.get(u, u)


def _extract_quantity_and_unit(norm_text: str) -> tuple[float | None, str | None, str]:
    """Trich (amount, unit_norm, text_without_qty) tu mot phan doan van ban."""
    half_prefix = False
    working = norm_text
    if re.search(r"^\s*nua\b", working):
        half_prefix = True
        working = re.sub(r"^\s*nua\b", "0.5", working, count=1).strip()

    # Uu tien luong g/ml/l/kg neu co ca "1 chai sting 330ml"
    matches = list(_ANY_QTY_RE.finditer(working))
    chosen = None
    for m in matches:
        unit_norm = _normalize_unit(m.group(2))
        if unit_norm in {"g", "kg", "ml", "l"}:
            chosen = (m, unit_norm)
            break
    if chosen is None and matches:
        m = matches[0]
        chosen = (m, _normalize_unit(m.group(2)))

    if chosen is not None:
        m, unit_norm = chosen
        val = _parse_number(m.group(1))
        if val is not None and val > 0:
            # Loai bo doan so+don vi da chon, va neu la "1 chai sting 330ml" thi bo luon "1 chai" o dau
            cleaned = (working[: m.start()] + " " + working[m.end() :]).strip()
            if unit_norm in {"g", "kg", "ml", "l"}:
                cleaned = re.sub(r"^\s*\d+(?:[.,]\d+)?\s*(?:chai|lon|hop|ly|coc|goi|bich|phan|suat|to|chen|bat)\b", "", cleaned).strip()
            cleaned = re.sub(r"\s+", " ", cleaned)
            return val, unit_norm, cleaned

    # Bare leading number e.g. "2 trung luoc"
    bm = _LEADING_BARE_NUM_RE.match(working)
    if bm:
        val = _parse_number(bm.group(1))
        if val is not None and val > 0:
            cleaned = working[bm.end() :].strip()
            return val, "count", cleaned

    if half_prefix:
        return 0.5, "count", re.sub(r"^0\.5\s*", "", working).strip()
    return None, None, norm_text


def _unit_to_grams(
    amount: float | None,
    unit: str | None,
    code: str,
    entry: dict[str, Any],
) -> float:
    default_g = float(entry.get("default_serving_g") or 100.0)
    if amount is None or amount <= 0:
        return round(default_g, 1)

    u = _normalize_unit(unit or "g")
    if u in {"g", "ml"}:
        return round(min(5000.0, max(1.0, amount)), 1)
    if u in {"kg", "l"}:
        return round(min(5000.0, max(1.0, amount * 1000.0)), 1)
    if u == "qua":
        if code in {"BOILED_EGG", "FRIED_EGG"}:
            return round(amount * 50.0, 1)
        if code == "EGG_WHITE":
            return round(amount * 33.0, 1)
        if code == "ING_QUAIL_EGG":
            return round(amount * 10.0, 1)
        if code == "BANANA":
            return round(amount * 120.0, 1)
        if code == "APPLE":
            return round(amount * 150.0, 1)
        if code == "AVOCADO":
            return round(amount * 140.0, 1)
        return round(amount * default_g, 1)
    if u == "chen":
        if code in {"WHITE_RICE", "BROWN_RICE", "COM_CHIEN", "XOI_MAN"}:
            return round(amount * 150.0, 1)
        return round(amount * min(250.0, max(120.0, default_g)), 1)
    if u == "to":
        return round(amount * max(400.0, default_g), 1)
    if u == "lon":
        if code in {"DRINK_COLA", "DRINK_CITRUS_SODA", "DRINK_BEER"}:
            return round(amount * 330.0, 1)
        if code == "DRINK_ENERGY":
            return round(amount * 250.0, 1)
        return round(amount * default_g, 1)
    if u in {"chai", "hop", "ly", "dia", "phan", "goi", "cai", "count"}:
        return round(amount * default_g, 1)
    if u in {"tbsp", "scoop"}:
        if code == "ING_COOKING_OIL":
            return round(amount * 14.0, 1)
        if code == "ING_SUGAR":
            return round(amount * 12.0, 1)
        if code == "ING_CONDENSED_MILK":
            return round(amount * 20.0, 1)
        if code == "ING_HONEY":
            return round(amount * 21.0, 1)
        if code == "PEANUT_BUTTER":
            return round(amount * 16.0, 1)
        if code == "WHEY_SHAKE":
            return round(amount * 32.0, 1)
        if code in {"ING_FISH_SAUCE", "ING_MAYONNAISE"}:
            return round(amount * 15.0, 1)
        if code == "ING_BUTTER":
            return round(amount * 14.0, 1)
        return round(amount * 15.0, 1)
    if u == "tsp":
        return round(amount * 5.0, 1)
    if u == "lat":
        if code in {"WHOLE_WHEAT_BREAD", "ING_BREAD_BAGUETTE", "SANDWICH_TOAST"}:
            return round(amount * 35.0, 1)
        if code == "ING_CHEESE":
            return round(amount * 20.0, 1)
        if code in {"ING_CHA_LUA", "ING_PORK_RIBS", "BEEF_STEAK", "ING_BEEF_LEAN"}:
            return round(amount * 60.0, 1)
        return round(amount * 30.0, 1)
    if u == "mieng":
        if code == "TOFU":
            return round(amount * 60.0, 1)
        if code in {"ING_PORK_RIBS", "FRIED_CHICKEN", "GRILLED_CHICKEN_BREAST"}:
            return round(amount * 85.0, 1)
        return round(amount * max(40.0, default_g * 0.5), 1)
    if u == "vien":
        if code in {"GUMMY_HARD_CANDY", "CHOCOLATE_CANDY"}:
            return round(amount * 8.0, 1)
        return round(amount * 15.0, 1)
    return round(amount * default_g, 1)


def _match_brand_rule(raw_text: str, catalog: dict[str, dict[str, Any]]) -> tuple[str | None, str | None]:
    upper_norm = normalize_ocr_text(raw_text)
    if not upper_norm:
        return None, None
    for cls_code, brand, pat in VN_DRINK_OCR_RULES:
        if cls_code in catalog and pat.search(upper_norm):
            return cls_code, brand.title()
    return None, None


def match_segment_to_item(
    raw_segment: str,
    catalog: dict[str, dict[str, Any]],
) -> tuple[str | None, str | None]:
    """Khop mot cum ten mon/nguyen lieu -> (class_code, brand_label | None)."""
    norm = normalize_vi_text(raw_segment)
    if not norm:
        return None, None

    # 1) Nhan hieu nuoc uong VN (Sting, ABBEN, Coca Zero, Cozy, Khong Do, Aquafina...)
    brand_code, brand_name = _match_brand_rule(raw_segment, catalog)
    if brand_code is not None:
        return brand_code, brand_name

    # 2) Alias tieng Viet (cu the nhat -> ngan nhat)
    for alias, code, pat in _ALIAS_PATTERNS:
        if code in catalog and pat.search(norm):
            return code, None

    # 3) Khop truc tiep / chua chuoi / Jaccard token tren catalog
    norm_entries: list[tuple[str, str, set[str]]] = []
    for code, entry in catalog.items():
        name_norm = normalize_vi_text(str(entry.get("name_vi") or ""))
        en_norm = normalize_vi_text(str(entry.get("name_en") or ""))
        combined = f"{name_norm} {en_norm}".strip()
        if not combined:
            continue
        if norm == name_norm or norm == code.lower().replace("_", " "):
            return code, None
        tokens = set(combined.split())
        norm_entries.append((code, combined, tokens))

    q_tokens = [t for t in norm.split() if len(t) >= 2]
    if q_tokens:
        q_set = set(q_tokens)
        best_code: str | None = None
        best_score = 0.0
        for code, combined, t_set in norm_entries:
            if len(norm) >= 4 and norm in combined:
                score = 0.88 + (len(norm) / max(len(combined), 1)) * 0.1
            else:
                inter = len(q_set & t_set)
                if inter == 0:
                    continue
                score = inter / max(len(q_set), 1)
                if inter == len(q_set):
                    score += 0.15
            if score > best_score:
                best_score = score
                best_code = code
        if best_code is not None and best_score >= 0.72:
            return best_code, None

    # 4) Fallback difflib cho loi chinh ta nhe
    alias_keys = list(ALIAS_TO_CODE.keys())
    close = difflib.get_close_matches(norm, alias_keys, n=1, cutoff=0.72)
    if close:
        code = ALIAS_TO_CODE[close[0]]
        if code in catalog:
            return code, None

    return None, None


def _compute_single_item(
    code: str,
    entry: dict[str, Any],
    grams: float,
    *,
    brand_label: str | None = None,
    zero_sugar: bool = False,
    less_sugar: bool = False,
    fried_bump: bool = False,
    item_min_span: int = 50,
    item_max_span: int = 60,
    item_step: int | None = None,
) -> dict[str, Any]:
    working_entry = dict(entry)
    name_vi = str(entry.get("name_vi") or code)
    if brand_label and brand_label.lower() not in name_vi.lower():
        if code.startswith("DRINK_"):
            base_label = name_vi.split("(", 1)[0].strip()
            name_vi = f"{base_label} ({brand_label})"

    if fried_bump and code in _FRYABLE_LEAN_CODES:
        working_entry["kcal_per_100g"] = float(working_entry["kcal_per_100g"]) + 35.0
        working_entry["fat_per_100g"] = float(working_entry["fat_per_100g"]) + 4.0
        if "chiên" not in name_vi.lower() and "rán" not in name_vi.lower():
            name_vi = f"{name_vi} (Chiên/rán)"

    bev = is_beverage_entry(code, working_entry)
    if zero_sugar and bev and float(working_entry["kcal_per_100g"]) > 0.0:
        if code in _PARTIAL_ZERO_SUGAR_CODES:
            working_entry["kcal_per_100g"] = round(float(working_entry["kcal_per_100g"]) * 0.65, 1)
            working_entry["carbs_per_100g"] = round(float(working_entry["carbs_per_100g"]) * 0.65, 1)
        else:
            working_entry["kcal_per_100g"] = 0.0
            working_entry["protein_per_100g"] = 0.0
            working_entry["carbs_per_100g"] = 0.0
            working_entry["fat_per_100g"] = 0.0
        if "không đường" not in name_vi.lower():
            name_vi = f"{name_vi} (Không đường)"
    elif less_sugar and bev and float(working_entry["kcal_per_100g"]) > 0.0:
        working_entry["kcal_per_100g"] = round(float(working_entry["kcal_per_100g"]) * 0.75, 1)
        working_entry["carbs_per_100g"] = round(float(working_entry["carbs_per_100g"]) * 0.75, 1)
        if "ít đường" not in name_vi.lower():
            name_vi = f"{name_vi} (Ít đường)"

    macros = compute_item_nutrition(working_entry, grams)
    c_min, c_max, range_label = compute_calorie_range(
        macros["calories"],
        min_span=item_min_span,
        max_span=item_max_span,
        step_override=item_step,
    )
    return {
        "class_code": code,
        "name_vi": name_vi,
        "confidence": 1.0,
        "bbox_norm": [0.0, 0.0, 1.0, 1.0],
        "estimated_grams": round(float(grams), 1),
        **macros,
        "calories_min": c_min,
        "calories_max": c_max,
        "calories_range_label": range_label,
    }


def _apply_size_modifier(grams: float, norm_text: str, has_explicit_weight: bool) -> float:
    if has_explicit_weight:
        return grams
    if _HALF_RE.search(norm_text):
        return round(grams * 0.5, 1)
    if _SIZE_LARGE_RE.search(norm_text):
        return round(grams * 1.35, 1)
    if _SIZE_SMALL_RE.search(norm_text):
        return round(grams * 0.70, 1)
    return grams


def analyze_food_text(
    *,
    dish_name: str = "",
    ingredients_text: str = "",
    ingredients: list[dict[str, Any]] | None = None,
    base_catalog: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Phan tich ten mon + thanh phan tieng Viet -> dict khop `FoodAnalyzeResponse`."""
    t0 = time.perf_counter()
    catalog = build_full_text_catalog(base_catalog)
    resolved_specs: list[dict[str, Any]] = []
    unmatched: list[str] = []

    structured = ingredients or []
    ing_text = (ingredients_text or "").strip()
    dish_text = (dish_name or "").strip()

    # Quy tac chong dem trung: neu da nhap thanh phan thi uu tien thanh phan, khong tinh them dish_name
    if structured or ing_text:
        for item in structured:
            raw_code = (item.get("class_code") or "").strip().upper()
            raw_name = str(item.get("name") or "").strip()
            amount = item.get("amount")
            unit = str(item.get("unit") or "g")
            brand_label = None
            if raw_code and raw_code in catalog:
                code = raw_code
            else:
                code, brand_label = match_segment_to_item(raw_name, catalog)
            if not code:
                if raw_name:
                    unmatched.append(raw_name)
                continue
            entry = catalog[code]
            norm_name = normalize_vi_text(raw_name)
            norm_ocr = normalize_ocr_text(raw_name)
            zero_sugar = bool(_ZERO_SUGAR_RE.search(norm_ocr))
            less_sugar = (not zero_sugar) and bool(_LESS_SUGAR_RE.search(norm_name))
            fried_bump = bool(_FRY_MOD_RE.search(norm_name))
            grams = _unit_to_grams(float(amount) if amount else None, unit, code, entry)
            resolved_specs.append(
                {
                    "code": code,
                    "entry": entry,
                    "grams": grams,
                    "brand_label": brand_label,
                    "zero_sugar": zero_sugar,
                    "less_sugar": less_sugar,
                    "fried_bump": fried_bump,
                }
            )

        if ing_text:
            segments = [s.strip() for s in _SPLIT_RE.split(ing_text) if s.strip()]
            for seg in segments:
                norm_seg = normalize_vi_text(seg)
                norm_ocr = normalize_ocr_text(seg)
                zero_sugar = bool(_ZERO_SUGAR_RE.search(norm_ocr))
                less_sugar = (not zero_sugar) and bool(_LESS_SUGAR_RE.search(norm_seg))
                fried_bump = bool(_FRY_MOD_RE.search(norm_seg))
                amount, unit, text_no_qty = _extract_quantity_and_unit(norm_seg)
                code, brand_label = match_segment_to_item(text_no_qty or seg, catalog)
                if not code:
                    code, brand_label = match_segment_to_item(seg, catalog)
                if not code:
                    unmatched.append(seg)
                    continue
                entry = catalog[code]
                has_explicit = unit in {"g", "kg", "ml", "l"}
                grams = _unit_to_grams(amount, unit, code, entry)
                if not has_explicit and amount is None:
                    grams = _apply_size_modifier(grams, norm_seg, False)
                resolved_specs.append(
                    {
                        "code": code,
                        "entry": entry,
                        "grams": grams,
                        "brand_label": brand_label,
                        "zero_sugar": zero_sugar,
                        "less_sugar": less_sugar,
                        "fried_bump": fried_bump,
                    }
                )
    elif dish_text:
        segments = [s.strip() for s in _SPLIT_RE.split(dish_text) if s.strip()]
        for seg in segments:
            norm_seg = normalize_vi_text(seg)
            norm_ocr = normalize_ocr_text(seg)
            zero_sugar = bool(_ZERO_SUGAR_RE.search(norm_ocr))
            less_sugar = (not zero_sugar) and bool(_LESS_SUGAR_RE.search(norm_seg))
            fried_bump = bool(_FRY_MOD_RE.search(norm_seg))
            amount, unit, text_no_qty = _extract_quantity_and_unit(norm_seg)
            code, brand_label = match_segment_to_item(text_no_qty or seg, catalog)
            if not code:
                code, brand_label = match_segment_to_item(seg, catalog)
            if not code:
                unmatched.append(seg)
                continue
            entry = catalog[code]
            has_explicit = unit in {"g", "kg", "ml", "l"}
            grams = _unit_to_grams(amount, unit, code, entry)
            if not has_explicit and amount is None:
                grams = _apply_size_modifier(grams, norm_seg, False)
            resolved_specs.append(
                {
                    "code": code,
                    "entry": entry,
                    "grams": grams,
                    "brand_label": brand_label,
                    "zero_sugar": zero_sugar,
                    "less_sugar": less_sugar,
                    "fried_bump": fried_bump,
                }
            )

    n_cal_items = max(1, sum(1 for sp in resolved_specs if float(sp["entry"]["kcal_per_100g"]) > 0.0))
    if n_cal_items == 1:
        item_min_span, item_max_span, item_step = 50, 60, None
    else:
        item_min_span = max(15, 55 // n_cal_items)
        item_max_span = max(20, 80 // n_cal_items)
        item_step = 5

    items = [
        _compute_single_item(
            sp["code"],
            sp["entry"],
            sp["grams"],
            brand_label=sp["brand_label"],
            zero_sugar=sp["zero_sugar"],
            less_sugar=sp["less_sugar"],
            fried_bump=sp["fried_bump"],
            item_min_span=item_min_span,
            item_max_span=item_max_span,
            item_step=item_step,
        )
        for sp in resolved_specs
    ]

    # Loai bo ten trung trong unmatched
    dedup_unmatched: list[str] = []
    seen_u: set[str] = set()
    for u in unmatched:
        key = u.strip().lower()
        if key and key not in seen_u:
            seen_u.add(key)
            dedup_unmatched.append(u.strip())

    disclaimer = TEXT_DISCLAIMER if items else TEXT_EMPTY_DISCLAIMER
    if items and dedup_unmatched:
        disclaimer = (
            f"Chưa tìm thấy: {', '.join(dedup_unmatched)}. "
            + TEXT_DISCLAIMER
        )

    elapsed_ms = max(1, int(round((time.perf_counter() - t0) * 1000.0)))
    return {
        "inference_time_ms": elapsed_ms,
        "model_version": TEXT_ENGINE_VERSION,
        "detected_items": items,
        "total_nutrition": summarize(items),
        "disclaimer": disclaimer,
        "unmatched_items": dedup_unmatched,
    }


_POPULAR_ORDER = (
    "GRILLED_CHICKEN_BREAST",
    "BOILED_CHICKEN_BREAST",
    "WHITE_RICE",
    "BROWN_RICE",
    "BOILED_EGG",
    "FRIED_EGG",
    "BEEF_PHO",
    "COM_TAM_SUON",
    "BANH_MI_THIT",
    "BUN_CHA",
    "ING_MILK_TEA",
    "ING_MILK_COFFEE",
    "ING_BLACK_COFFEE",
    "DRINK_ENERGY",
    "DRINK_COLA",
    "DRINK_BOTTLED_TEA",
    "DRINK_MINERAL_WATER",
    "ING_FRESH_MILK_UNSWEET",
    "ING_FRESH_MILK_SWEET",
    "ING_COOKING_OIL",
    "ING_SUGAR",
    "ING_CONDENSED_MILK",
    "ING_TAPIOCA_PEARLS",
    "ING_PORK_RIBS",
    "ING_CHA_LUA",
    "SALMON_FILLET",
    "SWEET_POTATO",
    "OATMEAL",
    "WHEY_SHAKE",
    "BROCCOLI",
    "BANANA",
    "AVOCADO",
    "PEANUT_BUTTER",
)


def search_food_catalog(
    query: str,
    base_catalog: dict[str, dict[str, Any]],
    limit: int = 30,
) -> list[dict[str, Any]]:
    """Tim kiem khong dau tren 136+ mon/do uong + ~42 nguyen lieu/topping."""
    catalog = build_full_text_catalog(base_catalog)
    lim = max(1, min(100, int(limit)))
    q_norm = normalize_vi_text(query or "")

    def _serialize(code: str, entry: dict[str, Any]) -> dict[str, Any]:
        bev = is_beverage_entry(code, entry)
        return {
            "class_code": code,
            "name_vi": str(entry.get("name_vi") or code),
            "kcal_per_100g": round(float(entry.get("kcal_per_100g") or 0.0), 1),
            "protein_per_100g": round(float(entry.get("protein_per_100g") or 0.0), 1),
            "carbs_per_100g": round(float(entry.get("carbs_per_100g") or 0.0), 1),
            "fat_per_100g": round(float(entry.get("fat_per_100g") or 0.0), 1),
            "default_serving_g": round(float(entry.get("default_serving_g") or 100.0), 1),
            "unit_label": "ml" if bev else "g",
            "category": _entry_category(code, entry),
        }

    if not q_norm:
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for code in _POPULAR_ORDER:
            if code in catalog:
                out.append(_serialize(code, catalog[code]))
                seen.add(code)
                if len(out) >= lim:
                    return out
        for code in sorted(catalog.keys()):
            if code not in seen:
                out.append(_serialize(code, catalog[code]))
                if len(out) >= lim:
                    break
        return out

    # Diem khop bao gom ca brand rules & aliases (vd: "sting" -> DRINK_ENERGY, "cozy" -> DRINK_BOTTLED_TEA)
    scores: dict[str, float] = {}
    brand_code, _ = _match_brand_rule(query, catalog)
    if brand_code is not None:
        scores[brand_code] = 100.0

    for alias, code in ALIAS_TO_CODE.items():
        if code not in catalog:
            continue
        if alias == q_norm:
            scores[code] = max(scores.get(code, 0.0), 95.0)
        elif alias.startswith(q_norm):
            scores[code] = max(scores.get(code, 0.0), 82.0)
        elif q_norm in alias:
            scores[code] = max(scores.get(code, 0.0), 70.0)

    q_tokens = q_norm.split()
    for code, entry in catalog.items():
        name_norm = normalize_vi_text(str(entry.get("name_vi") or ""))
        en_norm = normalize_vi_text(str(entry.get("name_en") or ""))
        code_norm = code.lower().replace("_", " ")
        hay = f"{name_norm} {en_norm} {code_norm}"
        if name_norm == q_norm:
            scores[code] = max(scores.get(code, 0.0), 98.0)
        elif name_norm.startswith(q_norm):
            scores[code] = max(scores.get(code, 0.0), 88.0)
        elif q_norm in name_norm:
            scores[code] = max(scores.get(code, 0.0), 76.0)
        elif q_norm in hay:
            scores[code] = max(scores.get(code, 0.0), 62.0)
        elif q_tokens and all(t in hay for t in q_tokens):
            scores[code] = max(scores.get(code, 0.0), 58.0)

    ranked = sorted(
        scores.items(),
        key=lambda kv: (-kv[1], str(catalog[kv[0]].get("name_vi") or "")),
    )
    return [_serialize(code, catalog[code]) for code, _ in ranked[:lim]]
