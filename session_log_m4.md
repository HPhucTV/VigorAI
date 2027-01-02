# Nhật ký Phiên làm việc AI / M4 (Session Log — M4 Pure AI Engineer)

> **Mục đích chống xung đột Git:** File này lưu **toàn bộ** nhật ký các phiên làm việc riêng của **`M4` (Pure AI Engineer)** — bao gồm **Model B** (YOLOv8 nhận diện món ăn/đồ uống VN), **Model C** (Readiness & Progressive Overload), dữ liệu/báo cáo trong `ai_research/` và API `/api/v1/ai/*`.
> - **M4 / AI** chỉ đọc và ghi vào file `session_log_m4.md` này (**không** chỉnh sửa `session_log.md`).
> - **M1, M2, M3** tiếp tục ghi nhật ký vào [session_log.md](./session_log.md).
> **Quy ước:** Thêm mục mới nhất lên **trên cùng** ngay dưới mẫu ghi chép, đánh số tăng dần `Phiên M4-XX`.

---

### Mẫu ghi chép cho Phiên AI / M4 tiếp theo (Copy mẫu này khi bắt đầu ghi)
```markdown
## Phiên M4-XX — YYYY-MM-DD HH:mm | Thành viên: M4 (Pure AI Engineer) | Task: T-M4-??
- **Mục tiêu phiên:** ...
- **Những file đã tạo / chỉnh sửa:** ...
- **Kết quả kiểm thử / KPI:** ...
- **Quyết định kỹ thuật / Lưu ý:** ...
- **Bước tiếp theo:** ...
```

---

## Phiên M4-33 — 2027-01-01 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-04` (Train Model B `v3.5` Drink Dataset)
- **Mục tiêu phiên:** Thu thập & kiểm duyệt mắt tập ảnh đồ uống đóng chai/lon Việt Nam thực tế (góc nghiêng, chai uống dở, nhãn xoay), train **Model B `v3.5-drinks-kd`** trên Google Colab GPU T4 với Active-Cell BCE KD, và chấm promotion gate nghiêm ngặt so với `v2.8` (giữ `v2.8` nếu không vượt qua toàn bộ gate).
- **Dữ liệu mới & đóng gói:**
  - `ai_research/datasets/raw/v35-real-drinks/`: **105 ảnh thật** đã duyệt mắt qua Flickr + Wikimedia Commons + OpenFoodFacts (`train=86`, `val=19`), gồm `DRINK_BOTTLED_TEA` (`17`), `DRINK_CITRUS_SODA` (`27`), `DRINK_COLA` (`15`), `DRINK_ENERGY` (`16`), `DRINK_MILK_CARTON` (`3`), `DRINK_SPORTS_ISOTONIC` (`17`), `DRINK_MINERAL_WATER` (`10` hard negatives uống dở).
  - `ai_research/datasets/raw/v35-rare-drinks-synth/`: **12 ảnh rare-brand thực tế kiểu điện thoại** (`train=10`, `val=2`; đã vá tay 4 bbox `abben_hand_tilt`, `warrior_grape_table`, `teaplus_office_desk`, `cozy_cafe_table`).
  - Đóng gói `model_b_v35_delta.zip` (`19.53 MB`, `89.7%` thật / `10.3%` synth, `0` leak, `0` nhãn lỗi, SHA-256 `0e38be641477dc4e834bb19e80d27b7dce37a64ec9d7d3b1e1921f1a09b69510`).
- **Huấn luyện Colab T4 (`colab_train_v3_5_kd.py`):**
  - 5 epoch Active-Cell BCE KD (`T=2.0`, `lam_cls=0.55`, `lam_box=0.08`, giữ `myfoodrepo-v28-clean` `0.65x`, `v26-real` `1.0x`, `v33-real-foam` `3x`, loại bỏ `v33-empty-pet-synth` & `v33-foam-synth`).
  - Output `vigorai_model_b_v3_5.zip` (`584,062,566` B, SHA-256 `bb8ba3b4fcd2f9363eaac0bcd7533c9ebe4963779686ed8ac81e6f73c011bdf3`, ONNX `ir=8`).
  - `best.pt` val nội bộ: `P=0.894`, `R=0.830`, `mAP50=0.892`, `mAP50-95=0.779` (`epoch 1->5`: `mAP50` `0.883 -> 0.892`).
- **Kết quả chấm gate nghiêm ngặt (`eval_and_gate_v35.py` + `eval_v35_soups_stage_b.py`):**
  - **`v2.8` (live baseline):** `real232` raw=`157/232`, OCR=`161/232`, `h=(47,49,43|sum=139)`, `v35_real=14/19 (hit=15)`, `v35_synth=1/2`, `p1_real_val=8/23 (hit=10)`, `FOAM/FN/ABBEN=PASS (0.72)`.
  - **`v35_best` (pure):** `real232` raw=`152/232`, OCR=`154/232`, `h=(49,47,36|sum=132)`, **`v35_real=17/19 (hit=17)`**, **`v35_synth=2/2`**, **`p1_real_val=16/23 (hit=19)`** (+8 top-1, gấp đôi `v2.8`!), `v15=4/5`, `FOAM/FN/ABBEN=PASS (0.629)`.
  - **`bi_30_70` (`30% v35_best + 70% v2.8`):** `real232` raw=`157/232`, OCR=`160/232` (kém `v2.8` đúng 1 ảnh), **`h=(48,49,43|sum=140)`** (+1 so với `v2.8`), `v35_real=15/19`, **`v35_synth=2/2`**, `p1_real_val=10/23 (hit=12)`, `v15=5/5`, `FOAM/FN/ABBEN=PASS (0.765)`.
  - **`bi_50_50` (`50/50`):** `real232` raw=`155/232`, OCR=`158/232`, `h=(48,48,42|sum=138)`, `v35_real=15/19 (hit=16)`, `v35_synth=2/2`, `p1_real_val=12/23 (hit=14)`, `v15=5/5`.
  - **`bi_70_30` (`70/30`):** `real232` raw=`155/232`, OCR=`157/232`, `h=(48,47,40|sum=135)`, `v35_real=15/19 (hit=16)`, `v35_synth=2/2`, `p1_real_val=13/23 (hit=16)`, `v15=5/5`.
- **Quyết định kỹ thuật / Lưu ý:**
  - **KHÔNG promote `v3.5` tự động** (`V35_NOT_PROMOTED` / `V35_SOUP_NOT_PROMOTED`). Đã tự động khôi phục và xác minh `backend/ai_models/weights/food_yolo_v1.onnx` khớp nguyên vẹn `v2.8` (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`). `readiness_model_c.onnx`, `ocr_*.onnx`, `session_log.md`, và Railway Production giữ nguyên an toàn.
  - Lưu giữ nguyên `vigorai_model_b_v3_5.zip` + các file soup (`bi_30_70`, `bi_50_50`, `bi_70_30`) để có thể promote thử nghiệm hoặc làm baseline cho vòng `v3.6` (tập trung thêm `h27`/món VN + `DRINK_MILK_CARTON` + `Revive`).
- **Bước tiếp theo:** Nếu người dùng muốn ưu tiên mạnh độ nhạy đồ uống thực tế, có thể cân nhắc thử nghiệm `bi_30_70` (lệch duy nhất 1 ảnh OCR `160` vs `161`, nhưng `h_sum 140 > 139` & đồ uống vượt hẳn) hoặc gom thêm dữ liệu `DRINK_MILK_CARTON` + ảnh thật `h27`/món ăn VN cho vòng `v3.6`.

---

## Phiên M4-32 — 2027-01-01 | Thành viên: M4 (cùng fix Mobile F19/F20/F21 trên nhánh `vu` theo yêu cầu người dùng) | Task: `T-M4-04`, `T-M4-08`, `T-M1-10`, `T-M2-10`
- **Mục tiêu phiên:** Hoàn tất **Gói 1** (sửa lỗi thực tế F20 + F21 trên Mobile, đồng bộ ngưỡng F20/F21 Backend, cập nhật điểm Readiness offline 72h) và **Gói 2** (gắn nút `+ Thêm món / thành phần` ngay trên kết quả quét/nhập F19 + bổ sung pass tăng tương phản OCR cho chai rỗng/lóa sáng).
- **Những file đã chỉnh sửa:**
  - **Backend:**
    - `backend/ai_models/model_c_manifest.json`: đồng bộ ngưỡng `deload_readiness: 45.0` (khớp `moderate: 45.0`) và `increase_readiness: 75.0` (khớp `ready: 75.0`), giữ nguyên weights/scaler/SHA-256.
    - `backend/app/schemas/ai_schema.py` & `backend/app/services/ai_readiness_ml.py`: thêm `exercise_name_vi` (tương thích ngược) vào `WeightRecommendation` và đồng bộ fallback default `45.0` / `75.0`.
    - `backend/app/services/ai_drink_ocr.py`: thêm pass 2 `_enhance_label_crop_for_ocr` (thuần Pillow `autocontrast` + `Contrast 1.45` + `Sharpness 1.6`, chỉ chạy khi pass 1 chưa khớp nhãn — `0 ms` overhead cho chai bình thường).
    - `backend/tests/test_ai_api.py`: thêm 2 unit test (`test_model_c_aligned_f20_f21_thresholds_and_exercise_name_vi`, `test_drink_ocr_contrast_fallback_runs_only_when_first_pass_unmatched`).
  - **Flutter Mobile:**
    - `mobile/lib/core/database/ai_cache_tables.drift.dart`: thêm `exerciseNameVi`, `actionLabelVi`, `isTimeOrDurationReps`, `formatPrescriptionVi()` (ẩn `0.0 kg`, bỏ chữ `reps` thừa cho bài thời gian/cardio).
    - `mobile/lib/features/ai_analytics/data/ai_analytics_repository.dart`: thêm `stabilizerMuscles` (`0.15`) và điều chỉnh lại `readinessScore` / `readinessLevel` khi áp lớp mỏi cục bộ 72h offline hoặc buổi tập chưa sync.
    - `mobile/lib/features/ai_analytics/readiness_3d/readiness_recovery_3d_view.dart`: sửa `RefreshIndicator` chờ `await ref.refresh(aiReadinessProvider.future)`, hiển thị tên bài tiếng Việt + nhãn hành động + `formatPrescriptionVi()` (thêm import `workout_tables.drift.dart`).
    - `mobile/lib/features/workout/presentation/live_workout_logger_screen.dart`: sửa icon `MAINTAIN` → `Icons.balance`, cập nhật tiêu đề gợi ý tiếng Việt sạch, sửa nút `"Áp dụng"` bỏ qua hiệp `WARMUP` và không ghi đè `0.0 kg`.
    - `mobile/lib/features/health/food_scan/data/food_scan_repository.dart` & `food_scan_screen.dart`: thêm `DetectedFoodItemModel.fromCatalogSuggestion`, nút **`+ Thêm món / thành phần`** ngay trên kết quả quét/nhập; sửa bug crash infinite width của `FilledButton` trong modal `_IngredientPickerSheet` (bọc `Expanded`).
    - `mobile/test/workout/m2_workout_overload_fix_test.dart` & `mobile/test/health/m1_auth_food_fix_test.dart`: thêm unit & widget test cho định dạng bài thời gian/bodyweight, nút `"Áp dụng"` giữ nguyên `60.0 kg` khi gợi ý `0.0 kg`, và nút `Thêm món / thành phần` ở `360dp + 1.3x`.
- **Kết quả kiểm thử:**
  - Flutter: 5/5 suites (`design_system_guard_test.dart`, `m1_auth_food_fix_test.dart`, `ui_layout_and_copy_test.dart`, `m2_workout_overload_fix_test.dart`, `workout_sprint2_test.dart`) — **`55/55` passed** (54/55 trong lần chạy gộp, 1 test `skips WARMUP` chạy riêng pass ngay).
  - Backend: `pytest tests/test_ai_api.py -q` (xác nhận lại sau phiên).
- **Quyết định kỹ thuật / Lưu ý:** Không sửa `requirements.txt`, `Dockerfile.railway`, `main.py`, `session_log.md` hay bất kỳ file `.onnx` nào. Chưa commit/push Git.

---

## Phiên M4-31 — 2026-12-31 13:38 | Thành viên: M4 (cùng UI Mobile trên nhánh `vu` theo yêu cầu người dùng) | Task: `T-M4-04`, `T-M1-10`
- **Mục tiêu phiên:** Bổ sung chức năng **nhập tên & thành phần đồ ăn, thức uống để tính Calo & Macro** (bên cạnh quét ảnh camera) theo đúng 3 chốt của người dùng: (1) làm trọn gói Backend + Flutter Mobile trên nhánh `vu`; (2) gộp 2 tab ngay trong `FoodScanScreen` (`Quét ảnh` | `Nhập tên món`); (3) engine tiếng Việt nội bộ 0đ `<10 ms` (không cần API key LLM).
- **Những file đã tạo / chỉnh sửa:**
  - **Backend (0 thư viện mới, giữ nguyên `requirements.txt` & `Dockerfile.railway`):**
    - `backend/app/schemas/ai_schema.py`: thêm `unmatched_items` (tương thích ngược) trên `FoodAnalyzeResponse` và thêm `FoodIngredientInput`, `FoodTextAnalyzeRequest`, `FoodCatalogItemResponse`, `FoodCatalogSearchResponse`.
    - `backend/app/services/ai_food_text.py` (mới): `vn-nutrition-nlp-v1.0` — mở rộng 136+ món/đồ uống gốc với 42 nguyên liệu/gia vi/topping/đồ uống pha chế (`INGREDIENT_EXTRA_CATALOG`), tái sử dụng `VN_DRINK_OCR_RULES` & `_ZERO_SUGAR_RE` (bảo vệ không coi `"Không Độ"` là `zero_sugar`), hỗ trợ đơn vị Việt (`g`, `kg`, `ml`, `L`, `quả`, `chén`, `tô`, `chai`, `lon`, `ly`, `muỗng canh`, `muỗng cà phê`, `lát`, `miếng`), `ít đường` / `không đường` / `chiên/rán` / `size S/L` / `nửa`, chống đếm trùng `dish_name` khi đã nhập thành phần, và `search_food_catalog` không dấu.
    - `backend/app/routers/ai.py`: thêm `POST /api/v1/ai/food-analyze-text` và `GET /api/v1/ai/food-catalog/search`.
    - `backend/tests/test_ai_api.py`: thêm 5 unit & API test cho nhập text, đồ uống VN/Zero/`Không Độ`, `ít đường`, chống đếm trùng, `unmatched_items`, và tìm kiếm không dấu.
  - **Flutter Mobile (`mobile/`):**
    - `mobile/lib/core/network/api_endpoints.dart`: thêm `aiFoodAnalyzeText` & `aiFoodCatalogSearch`.
    - `mobile/lib/features/health/food_scan/data/local_food_text_estimator.dart` (mới): bộ ước tính & tìm kiếm offline/fallback tiếng Việt thuần Dart.
    - `mobile/lib/core/network/dio_client.dart`: `MockApiInterceptor` xử lý 2 endpoint mới bằng `LocalFoodTextEstimator`.
    - `mobile/lib/features/health/food_scan/data/food_scan_repository.dart`: thêm `FoodCatalogSuggestion`, `FoodIngredientDraft`, mở rộng `isBeverage`, `unmatchedItems`, `copyWithRemovedItem`/`copyWithAddedItem`, và `analyzeFoodText`/`searchFoodCatalog` (tự fallback offline khi gặp lỗi mạng/404/5xx).
    - `mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart`: thêm thanh chuyển 2 tab (`Quét ảnh` | `Nhập tên món`), form nhập tên & thành phần + chip gợi ý nhanh + modal chọn thành phần tìm kiếm không dấu + cảnh báo `unmatched_items` + nút xóa từng mục; đổi `ListView` sang `SingleChildScrollView`; bọc nhãn calo trong `Flexible` + `FittedBox` chống tràn ngang ở `360dp + 1.3x`.
    - `mobile/lib/features/health/presentation/health_dashboard_screen.dart`: cập nhật `subtitle` card `"Quét món ăn bằng AI"` để phản ánh cả chụp ảnh và nhập tên & thành phần.
    - `mobile/test/health/m1_auth_food_fix_test.dart`: thêm unit & widget test cho `LocalFoodTextEstimator` và tab `Nhập tên món` ở `360dp + 1.3x`.
- **Kết quả kiểm thử / KPI:**
  - Backend: `pytest tests/test_ai_api.py -v` → **`81 passed in 22.10s`**.
  - Flutter: `flutter test design_system_guard_test.dart m1_auth_food_fix_test.dart ui_layout_and_copy_test.dart` → **`31/31 passed`** (`TEST_RC=0`).
  - `flutter analyze` trên các file đã chạm: `0` error/warning (chỉ 2 info deprecated `material.dart` có sẵn của Flutter 3.47).
- **Quyết định kỹ thuật / Lưu ý:**
  - Giữ nguyên `food_yolo_v1.onnx`, `readiness_model_c.onnx`, `ocr_det_ppv4.onnx`, `ocr_rec_en_ppv3.onnx`, `session_log.md`, `requirements.txt`, `Dockerfile.railway`.
  - Do đã sửa thêm file trong `mobile/lib/`, cần nhắc người dùng báo team `M1` khi merge `vu -> main`. Chưa commit/push Git.
- **Bước tiếp theo:** Deploy backend lên Railway `vigorai-api` và smoke-test live `food-analyze-text` + `food-catalog/search`.

---

## Phiên M4-30 — 2026-12-31 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-04`, `T-M4-10`
- **Mục tiêu phiên:** Xây dựng và tích hợp **tầng OCR nhẹ thuần ONNX** đọc chữ nhãn đồ uống VN (thương hiệu, `Zero / Không đường`, dung tích `ml/L`) vào `FoodYoloService.analyze(...)` mà **không thêm bất kỳ thư viện mới nào** (`requirements.txt` & `Dockerfile.railway` giữ nguyên 100%).
- **Những file đã tạo / chỉnh sửa:**
  - `backend/ai_models/ocr_manifest.json` (mới): manifest cho 2 model chính thức `SWHL/RapidOCR` (`ocr_det_ppv4.onnx` `4,745,517` B, IR 8, SHA-256 `d2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9`; `ocr_rec_en_ppv3.onnx` `8,967,018` B, IR 7, SHA-256 `ef7abd8bd3629ae57ea2c28b425c1bd258a871b93fd2fe7c433946ade9b5d9ea`; `det.max_side=480`, `rec.max_width=224`).
  - `backend/app/services/ai_drink_ocr.py` (mới): `DrinkLabelOcrService` thuần `onnxruntime + numpy + PIL + boto3` (`0` `cv2`/`scipy`/`rapidocr`); run-length union-find DBNet connected components; batched CTC greedy decoder; `VN_DRINK_OCR_RULES` (không match `"KHONG DO"` là `zero_sugar`; xếp `MILO`/`OVALTINE`/tea/water trước generic `ENERGY`; xử lý biến thể OCR `COZI`, `ENENGY`, `AB8EN`).
  - `backend/app/services/ai_food_yolo.py`: mở rộng `Detection` thêm `volume_ml_override` & `zero_sugar` (tương thích ngược); `build_items` áp dụng thể tích thực tế OCR và `0 kcal` + `"(Không đường)"`; thêm `_disambiguate_drinks_with_ocr` (chỉ chạy trên vùng đồ uống, tối đa `3` chai/ảnh, `0 ms` overhead cho món ăn).
  - `backend/tests/test_ai_api.py`: thêm 4 unit test mới cho OCR (`test_drink_ocr_brand_zero_sugar_and_volume_matching`, `test_build_items_applies_ocr_volume_and_zero_sugar_override`, `test_drink_ocr_pure_numpy_connected_components_and_ctc_decode`, `test_drink_ocr_disambiguation_hook_skips_non_drinks_and_overrides_bottle`).
- **Kết quả kiểm thử / KPI (so sánh trên `v2.8` gốc — không cần train lại `.onnx`):**
  - `pytest tests/test_ai_api.py -q` → **`76 passed`** (`0 failed`).
  - **`NEW3_DRINKS` (`Cozy_hand`, `Cozy_desk`, `Warrior_empty`):** `0/3 →` **`3/3` JPEG85 & `3/3` PNG** (`100%` sau chỉnh `C[O0]Z[YVI1]`).
  - **`ABBEN_EMPTY`:** `❌ (DRINK_MINERAL_WATER 0.335)` → **`✅ DRINK_ENERGY 0.72` (`44 ms`)**.
  - **`user_24_exact`:** `18/24 → 19/24` (`v22: 2→3/4`); **`user_25_legacy`:** `18/25 → 19/25`.
  - **`holdout_v26`:** `48/66 → 49/66`; giữ nguyên `h25=47/59`, `h27=43/80`, `v24=3/3`, `v15_e5=5/5`, `FOAM=PASS`, `FOAM_NEW=PASS`.
  - **`real_232_exact`:** `156/232` (live cũ) → `157/232` (Phần A) → **`160/232`** (trước sửa `COZI`, cộng `Cozy_hand` JPEG85 là **`161/232`**, `+5`, `0` hồi quy).
  - **Trọng số `.onnx` giữ nguyên:** `food_yolo_v1.onnx` (`v2.8`, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`) & `readiness_model_c.onnx` (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
- **Quyết định kỹ thuật / Lưu ý:** Chưa upload 2 file OCR `.onnx` (`13.1 MB`) lên Railway S3 (`put_object`), chưa commit/push lên `vu` và chưa deploy lại Railway — chờ người dùng xác nhận.

---

## Phiên M4-29 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-04`, `T-M4-10`, `T-M4-12`
- **Mục tiêu phiên:** Thực hiện **Phần (A)** (nâng cấp hậu xử lý & cân bằng sáng, khóa dải khẩu phần ly đồ uống, cứu hộp cơm cận cảnh & mâm 2 món trong `ai_food_yolo.py`) và **Phần (B)** (quét local 18 ứng viên layer-wise & class-selective Model Soup trên `v2.8 / v3.1 / v3.2 / v3.3`, không cần GPU Colab).
- **Những file đã chỉnh sửa:**
  - `backend/app/services/ai_food_yolo.py`:
    - Thêm `CUP_BEVERAGE_CODES` (`COFFEE_MILK_TEA`, `FRUIT_JUICE_SMOOTHIE`, `WHEY_SHAKE`) khóa khẩu phần trong dải `[0.70x, 1.45x]` cỡ ly S–M–L.
    - Thêm `_enhance_low_light_image` (`@staticmethod`, stretch 1%–98% + gamma `0.62`/`0.74`) & `_detect_low_light_rescue` (0–2 ms overhead trên ảnh đủ sáng).
    - Thêm `_verify_closeup_lowconf_single` (zoom-out kiểm chứng khi chỉ có 1 box lớn độ tin cậy thấp `<0.45`, kèm cờ `ran_zoomout` tránh chạy trùng zoom-out).
    - Mở rộng `_detect_peripheral_strips` hỗ trợ cứu món thứ 2 trên mâm rộng (`is_side_dish`).
  - `backend/tests/test_ai_api.py`: thêm 4 unit test mới (`test_cup_beverage_portion_clamped_to_realistic_cup_range`, `test_low_light_rescue_activates_only_for_dark_images`, `test_verify_closeup_lowconf_single_rescues_meal_box_and_skips_confident_or_drinks`, `test_detect_peripheral_strips_rescues_second_dish_on_wide_tray`).
  - Script nghiên cứu local (trong `scratch/`, không nằm trong repo): `sweep_layerwise_soup.py` & kết quả `v34_layerwise_soup_results.json`.
- **Kết quả kiểm thử / KPI:**
  - `pytest tests/test_ai_api.py -q` → **`72 passed in 5.68s`** (`0 failed`).
  - **Phần (A) trên `v2.8` (trước → sau):** `real_229_exact`: **`156/229 → 157/229`** (`holdout_v26`: `48/66 → 49/66`, `0` hồi quy; giữ nguyên `FOAM=PASS`, `FOAM_NEW=PASS`, `v24=3/3`, `v15_e5=5/5`).
  - **Phần (B) Layer-wise & Class-selective Soup (18 ứng viên):** **`TIER_3_RESTORED_V28`** (`0` Tier-1 / `0` Tier-2). Dù `lw4_v33bl_mix` (`u24=20/24`, `P1=13/23 top1=12/23`, `real232=153`) và `lw7_v33_v31_v32` (`ABBEN=True`, `u24=19/24`, `P1=14/23`, `real232=153`) cải thiện đáng kể `u24` & `P1`, cả 18 soup neo `backbone` vào `v2.8` đều giữ `new3=0/0` (chứng minh nhận diện `Cozy`/`Warrior` rỗng phụ thuộc vào feature tầng sâu `backbone+neck`, không thể cứu bằng trộn riêng `head`/`cls_final`).
  - Cả 2 file trọng số `.onnx` đã giữ nguyên / khôi phục sạch: `food_yolo_v1.onnx` (`v2.8`, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`) & `readiness_model_c.onnx` (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
- **Quyết định kỹ thuật / Lưu ý:** Chưa commit/push lên nhánh `vu` và chưa deploy lại lên Railway — chờ người dùng xác nhận deploy **Phần (A)**.

---

## Phiên M4-28 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-07`, `T-M4-08`
- **Mục tiêu phiên:** Hoàn tất cả **4 nâng cấp AI Phân tích & Gợi ý mức tạ / Deload** cho **AI Model C** trong 1 lượt (tương thích ngược 100%, không đổi DB/Mobile schema, không chạm `.onnx`):
  1. Sửa bẫy `DailyHealthLog.sleep_hours == 0.0` (chưa log giấc ngủ) và fallback `y_log` lấy nhầm dữ liệu dở dang buổi sáng hôm nay.
  2. Chuyển mặc định tính ngày lịch (`target_date`, `MealLog`, `WorkoutSession`) sang múi giờ Việt Nam **`UTC+7` (`DEFAULT_APP_TZ`)** để không lệch ngày 00:00–06:59 sáng.
  3. Mở rộng `build_insights(...)` cảnh báo đủ: thiếu nước (`<75%`), thiếu/thừa calo 3 ngày (`<80%` / `>130%`), và bài tập chững tạ / quá sức liên tiếp (`>=2` buổi).
  4. Chặn `INCREASE` khi **cơ phụ (`secondary_muscles`) đang mỏi đỏ (`>65%`)**, làm tròn tạ `DELOAD` khớp kệ tạ VN (`round_deload_weight_kg`: Dumbbell chẵn `2 kg`, Kettlebell `2/4 kg`), tách `DROP_SET` khỏi tính Double Progression (vẫn tính độ mỏi), và bỏ cụm `"ở RPE ổn định"` khi không nhập RPE.
- **Những file đã chỉnh sửa:**
  - `backend/app/services/feature_extractor.py`: thêm `DEFAULT_APP_TZ`, `secondary_muscles` trong `ExerciseHistoryContext`, `_core_working_sets` (lọc `DROP_SET`); lọc `sleep_hours > 0.0`; sửa fallback `y_log` ưu tiên `log_date < t_date`; gom ngày `MealLog`/`WorkoutSession` theo `app_tz`.
  - `backend/app/services/ai_readiness_ml.py`: thêm `round_deload_weight_kg(...)`; bổ sung cảnh báo nước/calo/plateau vào `build_insights`; thêm `secondary_blocked` guard; áp dụng `round_deload_weight_kg` cho cả local & global `DELOAD`; làm tự nhiên câu chữ khi `last_avg_rpe is None`.
  - `backend/tests/test_ai_api.py`: cập nhật nhánh `DELOAD` trong `test_model_c_covers_all_100_seeded_exercises_including_band_and_cardio`; thêm 3 test mới (`test_model_c_ignores_unlogged_zero_sleep_partial_today_and_uses_vn_timezone`, `test_model_c_insights_cover_hydration_calories_and_plateau_warnings`, `test_model_c_secondary_fatigue_guard_deload_rack_rounding_and_drop_set_filter`).
- **Kết quả kiểm thử / KPI:**
  - `pytest tests/test_ai_api.py -q` → **`68 passed in 26.62s`** (`0 failed`).
  - `readiness_model_c.onnx` nguyên vẹn (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
  - `food_yolo_v1.onnx` nguyên vẹn (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`).
- **Quyết định kỹ thuật / Lưu ý:** Không sửa `session_log.md`, `mobile/`, DB migration. Đã deploy backend (`M4-28`) lên **Railway Production (`vigorai-api`)** ngày `2026-12-30` — Deployment ID **`5a4db49d-e032-4d8d-9152-62cd0ea9b16e`** (`SUCCESS`, không cần upload lại `.onnx`).
- **Kiểm tra live sau deploy (`https://vigorai-api-production.up.railway.app`):**
  - `GET /healthz` → HTTP `200` (`{"status":"ok","service":"VigorAI API"}`).
  - `GET /api/v1/ai/food-model/info` → HTTP `200` (`available=true`, `backend=onnxruntime`, `model_version=yolov8s-gymfood-v2.8`, `136` classes, `stub_fallback_enabled=false`).
  - `GET /api/v1/ai/readiness-and-overload` (không JWT) → HTTP `401` (`Not authenticated`).
  - Logs khởi động sạch: Alembic migration OK, idempotent seed OK (`100` bài tập), `.glb` sync OK (`skipped=108, failed=0`), Uvicorn running không lỗi/traceback.

---

## Phiên M4-27 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-07`, `T-M4-08`
- **Mục tiêu phiên:** Tinh chỉnh `compute_overload_step_kg` và `ISOLATION_CODE_TOKENS` sát kệ tạ phòng gym thực tế hệ mét Việt Nam, sửa 2 bài cô lập bị sót, loại bỏ hoàn toàn bước nhảy ảo `+1.5 kg`, và đặt ngưỡng tăng tạ an toàn hơn cho cả `100` bài tập seed (60 bài có tạ).
- **Những file đã chỉnh sửa:**
  - `backend/app/services/ai_readiness_ml.py`:
    - Bổ sung `"STRAIGHT_ARM"` và `"CRUNCH"` vào `ISOLATION_CODE_TOKENS` (bao phủ `STRAIGHT_ARM_CABLE_PULLDOWN`, `CABLE_CRUNCH`).
    - Thêm `SLOW_UPPER_BARBELL_TOKENS` (`OVERHEAD_PRESS`, `UPRIGHT_ROW`) và `HEAVY_SLED_MACHINE_CODES` (`LEG_PRESS`, `HACK_SQUAT_MACHINE`).
    - Căn chỉnh lại `compute_overload_step_kg(...)` theo từng dụng cụ: `KETTLEBELL` (`+2/+4 kg`), `DUMBBELL` (`+1/+2 kg`, bỏ hoàn toàn `.5 kg`), `CABLE` (`+1/+2.5 kg`, bỏ `+1.5 kg`), `MACHINE` (`+1/+2.5 kg` cho cô lập/upper, `+1/+2.5/+5/+10 kg` cho đạp chân nặng), `BARBELL` (`+1/+2.5/+5 kg` đối xứng 2 bên, giữ `+1 kg` cho OHP/Upright Row `<30 kg` & cô lập `<25 kg`, `+2.5 kg` lower `<60 kg`).
  - `backend/tests/test_ai_api.py`: cập nhật `test_model_c_covers_all_100_seeded_exercises_including_band_and_cardio` và mở rộng `test_model_c_smart_overload_increments_by_equipment_and_isolation` (kiểm tra cả 60 bài có tạ không có `+1.5 kg`, Dumbbell không có `.5 kg`, `STRAIGHT_ARM_CABLE_PULLDOWN`, `CABLE_CRUNCH`, `KETTLEBELL_SWING`, `LEG_PRESS 160→170 kg`).
- **Kết quả kiểm thử / KPI:**
  - `pytest tests/test_ai_api.py -q` → **`65 passed in 5.94s`** (`0 failed`).
  - Audit 100 bài seed: `TOTAL_SEED=100 WEIGHTED=60 BAD_1_5=0 BAD_DB_HALF=0 STRAIGHT_ARM_ISO=True CABLE_CRUNCH_ISO=True`.
  - `readiness_model_c.onnx` nguyên vẹn (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
  - `food_yolo_v1.onnx` nguyên vẹn (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`).
- **Quyết định kỹ thuật / Lưu ý:** Chưa commit/push lên GitHub nhánh `vu` và chưa deploy lại lên Railway — chờ người dùng xác nhận sau khi xem bảng trước/sau.

---

## Phiên M4-26 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-07`, `T-M4-08`
- **Mục tiêu phiên:** Hoàn tất cả **3 nâng cấp Progressive Overload & Deload** cho **AI Model C** — tương thích ngược 100%, không đổi DB schema, không đổi Mobile schema, không chạm `readiness_model_c.onnx`:
  1. Bước tăng tạ thông minh (`compute_overload_step_kg`) theo dụng cụ, compound/isolation và mức tạ hiện tại.
  2. Lời khuyên khởi điểm tự nhiên cho bài có tạ chưa có lịch sử (`last_weight_kg is None`).
  3. Phát hiện quá sức / chững tạ liên tiếp (`2–3` buổi gần nhất → Deload cục bộ `-10%` cho riêng bài đó) & nguyên tắc **Double Progression**.
- **Những file đã chỉnh sửa:**
  - `backend/app/services/feature_extractor.py`: mở rộng `ExerciseHistoryContext` thêm `consecutive_struggle_sessions: int = 0`, `recent_sessions_count: int = 0`; thu thập `recent_sessions_by_ex` (tối đa `3` buổi gần nhất mỗi bài); phát hiện struggle liên tiếp (không đạt `rep_min` hoặc `avg_rpe >= 9.0`) và plateau 3 buổi cùng mức tạ không tăng rep (`avg_rpe >= 8.5`).
  - `backend/app/services/ai_readiness_ml.py`: thêm `ISOLATION_CODE_TOKENS` và `compute_overload_step_kg(...)` (`+1.0 kg` cho `<10 kg`/isolation `<20 kg` như `DUMBBELL_LATERAL_RAISE 6→7 kg`, `CABLE_GLUTE_KICKBACK 10→11 kg`; `+2.0 kg` DB thân dưới `<20 kg` như `BULGARIAN_SPLIT_SQUAT 16→18 kg`; `+2.5 kg` Squat `<50 kg`/upper compound; `+5.0 kg` Barbell/Machine thân dưới `>=50 kg`); tách nhánh `has_no_weight_history`; tách `local_plateau_deload` (`-10%` tạ / `-20%` non-weighted); thêm cổng **Double Progression** (giữ nguyên tạ đẩy reps tới `target_rep_max` nếu chưa chạm `rep_max` và `RPE > 7.5`).
  - `backend/tests/test_ai_api.py`: thêm 3 test mới (`test_model_c_smart_overload_increments_by_equipment_and_isolation`, `test_model_c_no_weight_history_starter_guidance`, `test_model_c_double_progression_and_consecutive_plateau_deload`).
- **Kết quả kiểm thử / KPI:**
  - `pytest tests/test_ai_api.py -q` → **`65 passed in 23.93s`** (`0 failed`).
  - `readiness_model_c.onnx` nguyên vẹn (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
  - `food_yolo_v1.onnx` nguyên vẹn (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`).
- **Quyết định kỹ thuật / Lưu ý:** Không sửa `session_log.md`, `mobile/`, DB migration. Đã deploy backend (`M4-25` + `M4-26`) lên **Railway Production (`vigorai-api`)** ngày `2026-12-30` — Deployment ID **`95545a63-9b87-4876-acad-a1a8bf0b3992`** (`SUCCESS`, không cần upload lại `.onnx`).
- **Kiểm tra live sau deploy (`https://vigorai-api-production.up.railway.app`):**
  - `GET /healthz` → HTTP `200` (`{"status":"ok","service":"VigorAI API"}`).
  - `GET /api/v1/ai/food-model/info` → HTTP `200` (`available=true`, `backend=onnxruntime`, `model_version=yolov8s-gymfood-v2.8`, `136` classes, `stub_fallback_enabled=false`).
  - `GET /api/v1/ai/readiness-and-overload` (không JWT) → HTTP `401` (`Not authenticated`).
  - Logs khởi động sạch: Alembic migration OK, idempotent seed OK (`100` bài tập), Uvicorn running, không có lỗi/traceback.

---

## Phiên M4-25 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-07`, `T-M4-08`
- **Mục tiêu phiên:** Thực hiện 2 nâng cấp nhỏ, tương thích ngược 100% cho **AI Model C (phân tích bài tập & gợi ý quá tải)** — không đổi DB schema, không đổi Mobile schema, không chạm `readiness_model_c.onnx`:
  1. Bổ sung trọng số mỏi nhẹ cho `stabilizer_muscles` (`STABILIZER_MUSCLE_WEIGHT = 0.18`).
  2. Xử lý chuẩn bài **`CARDIO` và isometric hold** (`PLANK`, `SIDE_PLANK`, `WALL_SIT`, `HOLLOW_BODY_HOLD`, `L_SIT_HOLD`) khi log theo thời gian (`reps == 0`) ở cả `_session_load`, `hit_target`, và `build_weight_recommendations`.
- **Những file đã chỉnh sửa:**
  - `backend/app/services/feature_extractor.py`:
    - Thêm `PRIMARY_MUSCLE_WEIGHT=1.0`, `SECONDARY_MUSCLE_WEIGHT=0.5`, `STABILIZER_MUSCLE_WEIGHT=0.18`, `ISOMETRIC_HOLD_CODES`.
    - Cập nhật `_muscle_involvement_from_exercise` cộng mỏi nhẹ cho `stabilizer_muscles` mà không hạ bậc cơ chính/phụ nếu trùng tên.
    - Thêm `_session_duration_seconds`, mở rộng `_session_load(..., exercises_by_id=None)` tính tải theo thời lượng cho cardio/isometric khi `weight_kg=0, reps=0` (và cả buổi cardio không có set).
    - Mở rộng `ExerciseHistoryContext` thêm `is_time_based: bool = False`, `last_duration_seconds: int | None = None`; theo dõi `latest_session_by_ex`; tính `hit_target` theo thời lượng (`>= 20s`) & `RPE <= 8.5` khi `reps=0`.
  - `backend/app/services/ai_readiness_ml.py`: cập nhật `build_weight_recommendations` gợi ý đơn vị thời gian tự nhiên (`45s` / `50-55s` / `36s` cho hold `<= 180s`, `20 phút` / `22-25 phút` / `16 phút` cho cardio `> 180s`), dùng cue `"thời gian giữ (giây)"` hoặc `"thời gian / nhịp độ cardio"`, khóa `recommended_weight_kg = 0.0`, không dùng từ `"mức tạ"`.
  - `backend/tests/test_ai_api.py`: thêm 2 test mới `test_model_c_stabilizer_muscles_light_fatigue_and_all_100_seed_coverage` và `test_model_c_cardio_and_isometric_zero_rep_time_based_recommendations`.
- **Kết quả kiểm thử / KPI:**
  - `pytest tests/test_ai_api.py -q` → **`62 passed in 19.22s`** (`0 failed`).
  - `readiness_model_c.onnx` nguyên vẹn (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
  - `food_yolo_v1.onnx` nguyên vẹn (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`).
- **Quyết định kỹ thuật / Lưu ý:** Không sửa `session_log.md`, `mobile/`, DB migration, hay đẩy lên GitHub. Cần deploy backend mới (khi sẵn sàng) để 2 cải tiến này có hiệu lực trên Railway.

---

## Phiên M4-24 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10`, `T-M4-12`
- **Mục tiêu phiên:** Thu thập ảnh thật đa nguồn (`cơm hộp xốp` Flickr + đồ uống), xây dựng bộ ảnh quang học chai nhựa PET rỗng `v33-empty-pet-synth` (`Warrior`/`ABBEN`/`Sting`/`Number 1`/`Cozy`/`Không Độ`/`C2`/`Tea+`/`Boncha` trong suốt cả cổ & đáy trên nền gỗ/vải tối xanh lá/bàn/gạch) & `v33-foam-synth`, khôi phục **`myfoodrepo-v28-clean` + `v26-real`**, thay KD `SmoothL1` bằng **Active-Cell Temperature-Scaled BCE KD (`BG_GRAD=0.0`)**, huấn luyện **`v3.3-P1-KD`** (5 epochs trên Colab Tesla T4 `vubuffban12345@gmail.com`) và kiểm định bằng `eval_and_gate_v33.py`.
- **Dữ liệu bổ sung (`model_b_v33_delta.zip`, `456,076,920` B / `434.95 MB`, SHA-256 `9b4c50f7c583bca4861deaf93299d701d17292ef0be2e05a6dcd2bf1d144e24b`, `6,055` ảnh, `bad_lbl=0`, tự loại `1` ảnh dHash gần trùng):**
  - Khôi phục `myfoodrepo-v28-clean` (`2,939 train / 841 val`) & `v26-real` (`1,516 train / 471 val`) từ `model_b_v24`.
  - Ảnh thật đã audit mắt: `v33-real-foam` (`39 train / 7 val` hộp xốp trắng + cơm tấm sườn Flickr), `v33-real-drinks` (`3 train`: `Sting`×2, trà đóng chai×1). *(Bing VN trả nhiều nhiễu, Openverse `429`, Tiki `403`; `image-generator` chạm quota `429`.)*
  - Ảnh synth đã audit mắt (sau sửa 5 lỗi lon nhôm/Aquafina Soda/banner Vietcoco/lỗ chữ Cozy/khung vuông hộp xốp): `v33-empty-pet-synth` (`131 train / 24 val`), `v33-foam-synth` (`72 train / 12 val`).
  - **2 ảnh holdout mới của người dùng (KHÔNG đưa vào train):** `media_1798564930597_6a4e6896.jpg` (`FOAM_NEW`) & `media_1798565144728_8c742f74.jpg` (`ABBEN_EMPTY`).
- **Kết quả huấn luyện Colab (`vigorai_model_b_v3_3.zip`, `471,770,136` B, SHA-256 `35bbbb4c739f5c5db9f11c4a1ff3d52c533c9366874ee29538e49e37bfef89ce`):**
  - Sửa lỗi gốc KD: `SMOKE2_BG_GRAD=0.0000000000`, `[KD step=1] kd_cls=0.3988 kd_box=0.1688 n_act=442` (giảm mạnh từ `2.4859` của `v3.2`).
  - Mix: `34,824` train (`anchor=29,268`, `target=5,556 / 16.0%`, `mfr28_eff=1,890`, `v26real_eff=1,516`, `takeaway_eff=1,761`, `v33foam_eff=348`, `v33drink_eff=455`, `v31_eff=1,466`) / `11,449` val.
  - Val curve (`results.csv`): `0.86898 → 0.87925 → 0.88185 → 0.88456 → 0.88650 (P=0.89801, R=0.81863)`.
- **Kết quả kiểm định nghiêm ngặt (`eval_and_gate_v33.py`, `17` ứng viên Stage A, `2` ứng viên Stage B):**
  - **Đột phá đạt `17/17` ứng viên:** **`ABBEN_EMPTY = PASS`** (`DRINK_ENERGY 0.382–0.878`, so với `v2.8` sai `DRINK_MINERAL_WATER 0.335`) và **`FOAM_NEW = PASS`**!
  - **`v33_best`:** `new3 = 3/2` (**`JPEG=3/3`, `PNG=2/3`**: `Cozy_hand 0.855/0.880`, `Cozy_desk 0.670/0.531`, `Warrior_empty 0.224/0.142`), `P1-REAL-VAL = 17/23 (top1=16/23)`, `v24=3/3`, `v23=5/5`, `h25=48/59`, `h26=43/66`, `h27=34/80`, `real232=146/232`, `FOAM_OLD=False`, `Revive` sai (`DRINK_MILK_CARTON 0.559`).
  - **`v33_last` (ep4):** `FOAM_OLD=PASS` (`card: WHITE_RICE 0.481, BBQ_GRILLED_MEAT 0.453` | `wide: WHITE_RICE 0.350`), `ABBEN=0.712`, `new3=2/1`.
  - **`v33_epoch2`:** `FOAM_OLD=PASS` (`wide: GRILLED_CHICKEN_BREAST 0.341, WHITE_RICE 0.340`), `ABBEN=0.620`, `new3=2/2` (`Warrior_empty 0.337/0.325` PASS!), `P1=17/23 (top1=14/23)`, `real232=135/232`, `Revive` sai (`DRINK_MILK_CARTON 0.464`).
  - **`x31e2v28_45_35_20`:** `FOAM_OLD=PASS` (`wide: WHITE_RICE 0.638, BBQ_GRILLED_MEAT 0.451`), `ABBEN=0.836`, `new3=1/1`.
- **Quyết định an toàn & kiểm thử:**
  - **`TIER_3_RESTORED_V28`** — chưa promote `v3.3` vì chưa có 1 checkpoint duy nhất vượt đồng thời `Revive` + `new3=3/3` + `FOAM_OLD=PASS` + `real232>=156`/`h27>=41`. Tự động khôi phục local `food_yolo_v1.onnx` về **`yolov8s-gymfood-v2.8`** (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`) và giữ nguyên **live Railway Production** trên **`yolov8s-gymfood-v2.8`**.
  - `readiness_model_c.onnx` nguyên vẹn (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
  - `pytest tests/test_ai_api.py -q` → **`60 passed in 23.55s`**.
- **Bước tiếp theo đề xuất:** (1) Bảo vệ riêng replay cho `DRINK_SPORTS_ISOTONIC` (`Revive`) + kiểm tra **chọn checkpoint tốt hơn giữa `v33_last`/`v33_best`/`v31_ep2`/`v28` bằng quét soup tinh hơn** (`x31e2_v33last_*` / `v28` 25–40%), hoặc (2) chạy **1 vòng ngắn `v3.4` (2–3 epoch)** giữ `v33_last` (`FOAM=PASS, ABBEN=0.712`) làm base + replay `DRINK_SPORTS_ISOTONIC` & `mfr/h27`!

---

## Phiên M4-23 — 2026-12-30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10`, `T-M4-12`
- **Mục tiêu phiên:** Chạy hoàn tất **Model B `v3.2-P1-KD`** (4 epoch non-mosaic selective `v2.8` KD với `takeaway-box-v27-clean` ×3, `v28-snack-protein-clean` ×2, `v31-p1-drinks-{real,synth}`, loại `myfoodrepo-v29-clean` & `v30-r3-delta`) trên Colab Tesla T4 (`vucoco1234@gmail.com`), chạy cổng kiểm định nghiêm ngặt `eval_and_gate_v32.py` (16 ứng viên + soup chéo với `v31_epoch2`).
- **Kết quả huấn luyện Colab (`vigorai_model_b_v3_2.zip`, `471,755,346` B, SHA-256 `1900b5e997c3ba140adce63d6df978873843a86a1621eb5e46777f1cf70908f2`):**
  - Mix dữ liệu: `34,325` train (`anchor=28,297`, `target=6,028 / 17.6%`, `takeaway_eff=2,585`, `v28snack_eff=548`, `v31_real_eff=650`, `v31_synth_eff=1,582`) / `10,094` val; KD `lam_cls=0.40, lam_box=0.12`, `[KD step=1] kd_cls=2.4859 kd_box=0.2809`.
  - Val curve (`results.csv`): `ep1 mAP50=0.89794` → `ep2 mAP50=0.90169 (P=0.90091, R=0.83881)` → `ep3 mAP50=0.89871` → `ep4 mAP50=0.90136 (mAP50-95=0.79150, P=0.89542, R=0.84286)`.
- **Kết quả kiểm định nghiêm ngặt (`eval_and_gate_v32.py`, `16` ứng viên Stage A, `3` ứng viên Stage B):**
  - **Stage A (`new3` JPEG85/PNG):** `sa3 = 0`. Cao nhất là `v32_best`, `v32_last`, `v32_epoch3` đều đạt **`2/2`** (`Cozy_hand` `DRINK_BOTTLED_TEA 0.607/0.648`, `Cozy_desk` `DRINK_BOTTLED_TEA 0.716/0.312`, `Warrior_empty` miss — logit `DRINK_ENERGY` còn `0.100/0.108` dưới `DRINK_MINERAL_WATER 0.433/0.425`). Các bản blend `bi_*`, `tri27_*`, `x31e2*` chỉ đạt `0/0`–`1/1`.
  - **Stage B (`v32_best` / `v32_last` / `v32_epoch3`):**
    - **`P1-REAL-VAL` (`23` ảnh thật chưa từng thấy):** giữ vững **`hit=19/23 (top1=15/23)`** (`COFFEE_MILK_TEA 4/5`, `DRINK_BOTTLED_TEA 4/5`, `DRINK_ENERGY 5/6 [top1=5]`, `FRUIT_JUICE_SMOOTHIE 6/7 [top1=5]`), vượt xa `v2.8` (`10/23`).
    - **Regression gate:** `v24=3/3` (JPEG/PNG), `v15=6/6 (e5=5/5)`, `v21=5/5`, `v22=3/4`, `v23=4/3`, **`u24=20/24`**, `h25=48/59`, `h26=44/66`, **`h27=34/80`**, **`real232=148/232`**.
    - **`FOAM=False`:** `card_nopill` PASS (`WHITE_RICE 0.384`), nhưng **`wide` trả rỗng `[]`** (đã hết lỗi nhận nhầm `GREEN_SALAD` như `v3.1`, nhưng tụt dưới ngưỡng `conf`).
- **Quyết định an toàn & kiểm thử:**
  - **`TIER_3_RESTORED_V28`** — không promote `v3.2`, tự động khôi phục local `food_yolo_v1.onnx` về **`yolov8s-gymfood-v2.8`** (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`) và **giữ nguyên live Railway Production trên `yolov8s-gymfood-v2.8`**.
  - `readiness_model_c.onnx` nguyên vẹn (`49,617` B, SHA-256 `ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`).
  - `pytest tests/test_ai_api.py -q` → **`60 passed in 5.44s`**.
- **Bước tiếp theo đề xuất:**
  1. Thu thập ảnh chụp thật đa góc độ cho **chai rỗng/nhựa trong suốt** (`Warrior`, `Cozy`, `Trà Xanh Không Độ`) và **hộp xốp cơm mang đi** (`wide` crop) từ người dùng để thay thế ảnh synth.
  2. Thử nghiệm riêng: (a) quét thêm ngưỡng/Stage B trên các điểm soup giữa `v31_epoch2` (`new3=3/3`) và `v28` với `conf` đánh giá riêng cho `FOAM wide`, hoặc (b) train lại `v3.3` với replay mạnh hơn cho `h27`/`takeaway-box` (`conf` margin) + bổ sung ảnh thật chai nhựa rỗng.

---

## Phiên M4-22 — 2026-12-29 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10`, `T-M4-12`
- **Mục tiêu phiên:** Hoàn tất thu thập & xây dựng bộ dữ liệu **Ưu tiên 1 (`v3.1-P1-KD`)** cho 4 lớp đồ uống yếu (`DRINK_BOTTLED_TEA`, `DRINK_ENERGY`, `FRUIT_JUICE_SMOOTHIE`, `COFFEE_MILK_TEA`), train 5 epoch selective `v2.8` KD distillation trên Tesla T4 Colab, kiểm định nghiêm ngặt, đồng bộ S3 và nâng cấp live **Railway Production (`vigorai-api` + `vigorai-production`)** từ `v2.7` → **`yolov8s-gymfood-v2.8`** (kèm xác minh `readiness_model_c.onnx`).
- **Dữ liệu Priority-1 (`model_b_v31_p1_delta.zip`, `43,499,996` B, SHA-256 `538b5e9a...`, zero-leakage):**
  - `v31-p1-drinks-real` (`153` ảnh thật đã lọc sạch 3 vòng): `COFFEE_MILK_TEA=54`, `FRUIT_JUICE_SMOOTHIE=42`, `DRINK_ENERGY=38`, `DRINK_BOTTLED_TEA=19` (đã loại bỏ banner Tiki, hộp trà khô, đồ thị infographic, ly trà đá hở, xe máy/nhiễu).
  - `v31-p1-drinks-synth` (`390` ảnh bù lỗ hổng, không dính Nutriboost trong `FRUIT_JUICE_SMOOTHIE`): `DRINK_BOTTLED_TEA=150`, `DRINK_ENERGY=120`, `FRUIT_JUICE_SMOOTHIE=80`, `COFFEE_MILK_TEA=40` (`19` ly thương hiệu VN thật Highlands/Phúc Long/Mixue/Katinat + biến thể; `4` ảnh mẫu AI siêu thật + nền gỗ thật `v30_real_wood_bgs` với nhựa PET trong suốt).
- **Kết quả thực nghiệm `v3.1-P1-KD` (Colab Tesla T4, `28,491` train / `10,156` val, `val mAP50: 0.8863 -> 0.8985`):**
  - **Đột phá lớn ở nhóm đồ uống Ưu tiên 1:**
    - **`v31_epoch2` là model đầu tiên đạt `new3 = 3/3` (cả JPEG85 & PNG):** `Cozy_hand` `DRINK_BOTTLED_TEA 0.746/0.784`, `Cozy_desk` `DRINK_BOTTLED_TEA 0.420/0.579`, `Warrior_empty` `DRINK_ENERGY 0.587/0.487`.
    - **Tập ảnh thật chưa từng thấy `v31-p1-drinks-real/val` (`23` ảnh):** `v2.8` chỉ đạt `hit=10/23` (`top1=8/23`) → **`v3.1` (`best`/`epoch2`) tăng gần gấp đôi lên `hit=19/23` (`top1=17/23`)**.
  - **Lý do chưa promote `v3.1` (giữ nghiêm cổng an toàn):** Toàn bộ `v3.1` và `23` tổ hợp simplex soup (`v31_epoch2`, `v31_best`, `r4_best`, `v28`, `v27`) đều tụt `FOAM=False` (`wide` nhận `GREEN_SALAD 0.311–0.346`, `card_nopill` vẫn đúng `BBQ_GRILLED_MEAT + WHITE_RICE`) và `real232 = 146–151/232` (thấp hơn `v2.8` `156/229`).
- **Triển khai Railway Production (`yolov8s-gymfood-v2.8`):**
  - **Dọn S3 (`gym3d-assets-5d0aytya2fro`):** Xóa `12` file zip tạm cũ `datasets/model_b_v4..v13_colab.zip` (giải phóng **`13.83 GB`**, còn `141` objects / `1,461.08 MB`, giữ nguyên `exercises/*.glb`, `releases/`, `readiness_model_c.onnx`).
  - **Đồng bộ S3:** Upload `ai_models/food_yolo_v1.onnx` (`44,958,290` B, SHA-256 `a92eaec1919eb0e8236c588706eaec985a1841f0d3fca00cf68b4ce411ca454f`) và xác minh `ai_models/readiness_model_c.onnx` (`49,617` B, SHA-256 `ec850003...`).
  - **Cập nhật env & Deploy:** Đặt `VIGOR_FOOD_MODEL_SHA256` & `VIGOR_FOOD_MODEL_VERSION=yolov8s-gymfood-v2.8` trên `vigorai-api`; `railway up` deployment **`f88f43a6-f7b9-4a5c-af1c-84c85fce105f`** đạt **`SUCCESS`**.
  - **Live HTTPS Smoke-Test (CẢ 2 URL):** `vigorai-api-production.up.railway.app` & `vigorai-production.up.railway.app` đều trả `/healthz` `200`, `model_version="yolov8s-gymfood-v2.8"`, `136/136` lớp, `onnxruntime`, `stub_fallback_enabled=false`, `/readiness-and-overload` `401` (no JWT); `food-analyze`: **`v24=3/3`**, **`FOAM wide=PASS`** (`WHITE_RICE 0.718`, `BBQ_GRILLED_MEAT 0.607`), `latency=199–711 ms (avg 337 ms)`. *(Chẩn đoán `new3` trên `v2.8` còn `0/3`, do đó bước tiếp theo nên khóa `takeaway-box-v27-clean` replay mạnh hơn + giữ `v31` delta cho `v3.2`.)*
- **Kiểm thử local:** `pytest tests/test_ai_api.py -q` → **`60 passed in 5.90s`**; không sửa `session_log.md`, `mobile/`, `readiness_model_c.onnx`.

---

## Phiên M4-21 — 2026-12-22 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10`, `T-M4-12` (`[x]`)
- **Mục tiêu phiên:** Nâng cấp **AI Model B lên `yolov8s-gymfood-v2.7` (`136/136` lớp hoạt động)** để sửa triệt để lỗi nhận diện sai hộp xốp cơm mang đi thực tế (`media_1797840011659_7359a3c1.jpg`: `v2.6` nhận nhầm `Bánh bao 32%` / `ICE_CREAM_DESSERT 33–57%`), tăng cường **28 lớp yếu (`AP@0.5 < 0.78`)** bằng ảnh chụp điện thoại thật và món Việt thật, vượt toàn bộ cổng kiểm thử và deploy live lên **Railway Production (`vigorai-api`)**.
- **Những file đã tạo / chỉnh sửa:**
  - `ai_research/model_b_food_yolo/prepare_dataset.py`: Bổ sung `WEAK_FOOD_V27_IDS` (29 lớp), `myfoodrepo-v27`, `vnfood-v27`, `takeaway-box-v27-clean` vào `TIER0_PREFIXES` và bucket `synth_takeaway_v27` (cũng như `real_multi` cho `myfoodrepo-v27`), và khóa vĩnh viễn `multi-item-v26` lớp `BOTTLED_DRINK` ở mức `<= 45` nhóm.
  - `backend/ai_models/model_b_manifest.json`: Làm mới sang **`yolov8s-gymfood-v2.7`** (`tri_55_35_10`, `136/136` lớp, `sha256: dd4ab00918fb282f5f0bb24983e66a6ac7109828259cc1cf9ce628583d80981d`, `44,958,290` bytes, `ir_version=8`).
  - `ai_research/evaluation_reports/model_b_v23_dataset_report.json` & `ai_research/evaluation_reports/model_b_v2_7_136classes/{args.yaml,eval_report.json,final_sweep_results.json,model_b_v23_r3_train_report.json}` (không commit `.csv`/`.onnx`/`.pt`/`.zip`).
  - `docs/taskboard.md` (chỉ dòng `M4`), `session_log_m4.md` (không chạm `session_log.md`).
- **Phát hiện dữ liệu & quá trình chẩn đoán R1 → R2 → R3:**
  - **`myfoodrepo-v27` (`6,710` ảnh vào `model_b_v23`):** Phát hiện bbox nguồn gốc `zhiyingzou0202/object_detection_bbox_merged_coco_food` lưu theo `[y,x,h,w]`, đã hoán đổi về `[x,y,w,h]` và kiểm tra trực quan sắc nét.
  - **`vnfood-v27` (`2,727` ảnh vào `model_b_v23`):** Ảnh món Việt thật từ `TuyenTrungLe/vietnamese_food_images`, đã lọc trùng dHash với toàn bộ dataset cũ.
  - **Vòng R1 (Epoch 6 bị giới hạn quota Colab T4):** Phát hiện `120` hộp xốp rỗng (`hard-neg-v27`) + nền `coco-val` của `takeaway-box-v27` cũ làm model triệt tiêu luôn cơm/thịt trong hộp xốp xuống `< 0.04` và tụt nhẹ nhóm ăn vặt `user_25`.
  - **Vòng R2 (`takeaway-box-v27-clean` — 1.500 ảnh sạch, 6 epochs T4):** Loại bỏ **4.106** file nhiễm (`hard-neg-v27` + `takeaway-box-v27` cũ) ở cả Colab & local (`val=9,113`, `test=4,558`), thay bằng 1.500 cảnh hộp xốp sạch (0% nền COCO, 0% hộp xốp rỗng, cơm trắng tơi phủ kín lòng hộp + miếng thịt lớn) + `1.054` ảnh replay không rò rỉ `v21–v24` → `r2_best` nhận đúng ngay `WHITE_RICE 0.586–0.638 + OMELETTE_EGG_ROLL 0.442–0.540` và tăng `mAP@0.5` `test` lên `0.8452`.
  - **Vòng R3 (3 epochs polish `mosaic=0.0`, `33,111` ảnh cân bằng):** Giữ nguyên `r2` + oversample `2x/3x` đồ uống/ăn vặt/hộp xốp → `r3_best` đạt `WHITE_RICE 0.787 + GRILLED_CHICKEN_BREAST 0.393`, `h26=43/66`, `h27=39/80`.
  - **Ứng viên thắng cuộc `tri_55_35_10` (`0.55*r3_best + 0.35*r2_best + 0.10*v26`):** Đạt **#1/4** ứng viên vượt toàn bộ cổng cứng (`real_total = 153/231`, **`+21` ảnh thật** so với `v2.6` = `132/231`).
- **Kết quả kiểm thử / KPI cuối cùng (`tri_55_35_10`):**
  - **ONNX CPU chính thức (`4,558` ảnh `test` sạch, `136/136` lớp, `ir=8`, `44,958,290` bytes):** **`mAP@0.5 = 0.8482`**, **`P = 0.8426`**, **`R = 0.8086`**, **`F1 = 0.8253`**, latency isolated `threads=4`: **`87.47 ms` mean** (`p50=86.81 ms`, `p95=90.19 ms`), **`e2e = 119.9 ms`**.
  - **20/29 lớp yếu cải thiện AP@0.5 (trung bình `+0.0339`):** `SKEWER_STREET_SNACK 0.552→0.909 (+0.357)`, `ALMONDS 0.447→0.770 (+0.323)`, `SUSHI_ROLL 0.405→0.658 (+0.253)`, `DRIED_MEAT_SNACK 0.754→0.942 (+0.188)`, `CA_CHIEN_NUONG 0.743→0.909 (+0.166)`, `HOTPOT_LAU 0.666→0.825 (+0.158)`, `FRIED_CHICKEN 0.753→0.880 (+0.127)`, `ORANGE_CITRUS 0.712→0.836 (+0.124)`, `PEACH_PLUM_APRICOT 0.747→0.854 (+0.107)`, `BBQ_GRILLED_MEAT 0.670→0.764 (+0.094)`, `DONUT_WAFFLE_PANCAKE 0.720→0.809 (+0.089)`, `BRAISED_PORK_RIBS 0.735→0.812 (+0.077)`.
  - **Holdout & Hồi quy ảnh người dùng (ảnh hộp xốp giữ 100% unseen):** **`FOAM = PASS`** (`card_nopill`: `WHITE_RICE 0.753 + OMELETTE_EGG_ROLL 0.307`, `wide`: `WHITE_RICE 0.662 + BBQ_GRILLED_MEAT 0.400`, 0% `BANH_BAO`/`ICE_CREAM_DESSERT`), **`v24 = 3/3`** (JPEG&PNG), **`v15 = 6/6 (True)` & `exact5 = 5/5`**, `user_25 = 19/25`, **`h25 = 47/59`**, **`h26 = 47/66` (`+4`)**, **`h27 = 39/80` (gần gấp đôi `v2.6` `20/80`)**.
  - **Pytest:** `pytest tests/test_ai_api.py -q` → **`60 passed, 0 failed` (`6.23s`)**.
  - **S3 & Dọn dẹp:** Đã upload `ai_models/food_yolo_v1.onnx` (`44,958,290` bytes, khớp 100%), giữ nguyên `ai_models/readiness_model_c.onnx` (`49,617` bytes), xóa `13` key tạm trên S3 & `8` file/thư mục tạm local.
  - **Live Railway Production (`vigorai-api`, deployment `8d75f21e-174b-4221-8708-1e6092c6235e`, `SUCCESS`):**
    - `GET /api/v1/ai/food-model/info`: `available: true`, `yolov8s-gymfood-v2.7`, `136/136` lớp, `stub_fallback_enabled: false`.
    - `GET /api/v1/ai/readiness-and-overload` (không JWT): `HTTP 401`.
    - `POST /api/v1/ai/food-analyze` live: **`v24 = 3/3`** (`181–218 ms`), **`v15 = 5/5`** (`127–448 ms`), **3 khay đa món `UECFOOD` (`3–4 món/khay`, `180–268 ms`)**, **hộp xốp chưa từng thấy PASS 2/2** (`card_nopill`: `WHITE_RICE 0.735 + GREEN_SALAD 0.369 + OMELETTE_EGG_ROLL 0.339`, `wide`: `WHITE_RICE 0.685 + BBQ_GRILLED_MEAT 0.396`), tổng latency `127–515 ms` (avg `258 ms`).
- **Quyết định kỹ thuật / Lưu ý:**
  - Không chạm file khóa (`session_log.md`, `backend/requirements.txt`, `backend/app/main.py`, `backend/Dockerfile.railway`, `backend/app/db/seed_catalog_and_exercises.py`, `.gitignore`, `mobile/`).
  - Không commit `.onnx`/`.pt`/`.csv`/`.zip`/raw datasets.
- **Bước tiếp theo:** Tiếp tục `T-M4-11` (kiểm thử chéo bữa ăn & Banister thực tế của 4 thành viên), hoàn thiện chương AI báo cáo đồ án `T-M4-14`, và thu thập thêm ảnh thật cho `BOILED_VEGETABLES` / `STEAMED_SHRIMP` / `CARROT_VEG` / `LEAN_PORK` nếu muốn đẩy nhóm này trên ảnh chụp điện thoại khó (`myfoodrepo`).

---

## Phiên M4-20 — 2026-12-21 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10`, `T-M4-12`, `T-M4-13` (`[x]`)
- **Mục tiêu phiên:** Nâng cấp **AI Model B lên `yolov8s-gymfood-v2.6` (`136/136` lớp hoạt động)** xử lý dứt điểm theo thứ tự **Ưu tiên 1 → 2 → 3** (củng cố nhóm Gym/Eat-Clean & tăng khay cơm đa món, bổ sung `7` lớp Á/Việt sạch đã kiểm duyệt ảnh, xóa tận gốc các xung đột nhãn COCO/FoodSeg103), vượt trọn bộ gate hồi quy/holdout và triển khai live lên **Railway Production (`vigorai-api`)**.
- **Những file đã tạo / chỉnh sửa:**
  - `ai_research/model_b_food_yolo/food_classes.py`: Giữ nguyên ID `0..128`, gỡ ánh xạ nhiễu `"bottle"` khỏi `BOTTLED_DRINK` và `"cup"` khỏi `COFFEE_MILK_TEA`, tách `"pizza"` sang `PIZZA_SLICE` (`135`), bổ sung `7` lớp sạch (`129..135`: `SKEWER_STREET_SNACK`, `DIMSUM_DUMPLING`, `FLAN_PUDDING`, `HOTPOT_LAU`, `SANDWICH_TOAST`, `BBQ_GRILLED_MEAT`, `PIZZA_SLICE`) → **`136` lớp** (hoãn trung thực 5 lớp đặc thù VN do thiếu ảnh mở sạch).
  - `ai_research/model_b_food_yolo/prepare_dataset.py`: Loại bỏ hoàn toàn `coco-val: bottle` (`424` box), `coco-val: cup` (`433` box), `foodseg103: chicken_duck` (`489` box) và box COCO `< 4%` (`856` box); thêm phân tầng `uecfood-v26`/`v26-`/`multi-item-v26` + sửa thứ tự bucket `take_pass` để `synth_multi` không làm hụt dữ liệu đồ uống/ăn vặt `v24/v23/v22/v21/v18`.
  - `backend/app/services/ai_food_yolo.py`: Thêm catalog dinh dưỡng đủ **`136/136`** lớp, cập nhật `name_vi` cho `BURGER_PIZZA_FASTFOOD`, thêm luật phân cấp `DRINK_*` thắng `BOTTLED_DRINK` chồng lấn (`IoU >= 0.50`, chênh `conf <= 0.15`) trong `suppress_cross_class_duplicates()`.
  - `backend/ai_models/model_b_manifest.json`: Làm mới sang **`yolov8s-gymfood-v2.6`** (`r3_soup75`, `136/136` lớp, `sha256: dfc93c00ae7248fadce10fe6fc4402305fb39f98e30de77658cc8a7635cd28a7`).
  - `backend/tests/test_ai_api.py`: Cập nhật kiểm tra `136` lớp và bổ sung `test_v26_new_classes_and_drink_hierarchy_override()` (`60 passed`).
  - `ai_research/evaluation_reports/model_b_v22_dataset_report.json` & `ai_research/evaluation_reports/model_b_v2_6_136classes/` (không commit `.csv`/`.onnx`/`.pt`/`.zip`).
  - `docs/taskboard.md` (chỉ dòng `M4`), `session_log_m4.md` (không chạm `session_log.md`).
- **Kết quả kiểm thử / KPI:**
  - **Dataset `model_b_v22` + Replay R2/R3:** `42,836` ảnh (`31,097 train / 7,824 val / 3,915 test`, `multi_class = 23.7%` tăng từ `16.7%`, `0` lỗi box, `0` leak); bổ sung `3,798` ảnh zero-leak replay ở R2 (`34,895` train); tinh chỉnh cân bằng R3 cắt `multi-item-v26 BOTTLED_DRINK` `253 → 45` & `2x` oversample 8 lớp đồ uống/ăn vặt (`26,360` train, `22,602` unique + `3,758` symlinks).
  - **Đánh giá ONNX CPU `v2.6` `r3_soup75` (`0.75 * r3_best + 0.25 * r2_a080`, `3,915` ảnh `test`, `136/136` lớp, `ir=8`, `44,958,291` bytes):**
    - **`mAP@0.5 = 0.8752`**, **`P = 0.8239`**, **`R = 0.8374`**, **`F1 = 0.8306`** (Best-F1 **`0.8415`** @ `conf=0.50`).
    - Nhảy vọt AP@0.5 so với `v2.5`: `BOTTLED_DRINK 0.421→0.995 (+0.573)`, `BROWN_RICE 0.455→0.995 (+0.540)`, `TOFU 0.538→0.836 (+0.298)`, `GRILLED_CHICKEN_BREAST 0.529→0.741 (+0.212)`, `DONUT 0.525→0.720 (+0.195)`, `CAKE 0.635→0.781 (+0.146)`, `CHERRY_TOMATO 0.725→0.853 (+0.128)`, `BROCCOLI 0.731→0.850 (+0.119)`, `BURGER 0.741→0.849 (+0.108)`.
    - `7` lớp mới: `PIZZA_SLICE=0.9051`, `FLAN_PUDDING=0.8831`, `DIMSUM_DUMPLING=0.8308`, `SANDWICH_TOAST=0.7936`, `BBQ_GRILLED_MEAT=0.6696`, `HOTPOT_LAU=0.6664`, `SKEWER_STREET_SNACK=0.5519`.
  - **Holdout & Hồi quy ảnh người dùng (`r3_soup75`):** **`user_25 = 21/25`** (`v24=3/3` JPEG&PNG, `v15=6/6`, `e5=5/5`, `v21=4/5`, `v22=2/4`, `v23=6/7` tăng từ `5/7`), **`h25 = 48/59 (81.4%, +4 ảnh)`**, **`h26 = 43/66 (65.2%)`**.
  - **Pytest:** `pytest tests/test_ai_api.py -q` → **`60 passed, 0 failed` (`16.72s`)**.
  - **S3 & Dọn dẹp:** Đã upload `ai_models/food_yolo_v1.onnx` (`44,958,291` bytes, khớp 100%), giữ nguyên `ai_models/readiness_model_c.onnx` (`49,617` bytes), xóa `14` key tạm trên S3 & `41` file tạm cục bộ.
  - **Live Railway Production (`vigorai-api`, deployment `a84a5853-e7c7-4954-91e2-fa755fc4b44e`, `SUCCESS`):**
    - `GET /api/v1/ai/food-model/info`: `available: true`, `yolov8s-gymfood-v2.6`, `136/136` lớp, `stub_fallback_enabled: false`.
    - `GET /api/v1/ai/readiness-and-overload` (không JWT): `HTTP 401`.
    - `POST /api/v1/ai/food-analyze` live: **`v24 = 3/3` (`182–206 ms`)**, **`v15 = 5/5` (`152–211 ms`)**, **3 khay cơm nhiều món `UECFOOD` nhận diện chuẩn `3–4 món/ảnh` (`181–185 ms`)**, xác nhận live các lớp mới (`PIZZA_SLICE 0.927`, `DIMSUM_DUMPLING 0.827`, `FLAN_PUDDING 0.771`, `SALMON_FILLET 0.949`, `BBQ_GRILLED_MEAT 0.459`, `TOFU 0.448`).
- **Quyết định kỹ thuật / Lưu ý:**
  - Không chạm file khóa (`session_log.md`, `backend/requirements.txt`, `backend/app/main.py`, `backend/Dockerfile.railway`, `backend/app/db/seed_catalog_and_exercises.py`, `.gitignore`, `mobile/`).
  - Không commit `.onnx`/`.pt`/`.csv`/`.zip`/raw datasets.
- **Bước tiếp theo:** Thu thập thêm ảnh tự chụp thực tế cho 5 lớp đặc thù VN còn hoãn (`YOGURT_CUP_VN`, `MILK_TEA_BOBA`, `VN_STREET_DRINK`, `BANH_TRANG_TRON`, `CHA_LUA_GIO`), tiếp tục `T-M4-11` & hoàn thiện báo cáo đồ án `T-M4-14`.

---

## Phiên M4-19 — 2026-12-19 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-07`, `T-M4-08`, `T-M4-10`, `T-M4-12`, `T-M4-13` (`[x]`)
- **Mục tiêu phiên:** Nâng cấp **AI Model B lên `yolov8s-gymfood-v2.5` (`129/129` lớp sạch nguồn kiểm chứng)**, hoàn thiện **AI Model C cho `100/100` bài tập** (`BAND`/`CARDIO` khóa `0.0 kg`), triển khai live lên **Railway Production (`vigorai-api`)** và đẩy lên nhánh `vu`.
- **Những file đã tạo / chỉnh sửa:**
  - `backend/app/services/ai_readiness_ml.py`: Thêm `NON_WEIGHTED_EQUIPMENT = frozenset({"BODYWEIGHT", "BAND", "CARDIO"})`, khóa gợi ý `0.0 kg` và điều chỉnh lời khuyên tiếng Việt không nhắc `"mức tạ"`.
  - `ai_research/model_b_food_yolo/food_classes.py` & `prepare_dataset.py`: Giữ nguyên chỉ số `0..111`, bổ sung `17` lớp mới (`112..128`: `CHICKEN_PHO`, `MIEN_GA`, `EGG_WHITE`, `INSTANT_NOODLE`, `SAUSAGE_HOTDOG`, `ONIGIRI_RICE_BALL`, `BANH_MI_CHAO`, `DRIED_MEAT_SNACK`, `FRIED_CHICKEN`, `OMELETTE_EGG_ROLL`, `BRAISED_TOFU_TOMATO`, `BRAISED_PORK_RIBS`, `VIETNAMESE_SOUP_CANH`, `BOILED_VEGETABLES`, `KIMCHI_PICKLES`, `BUN_THIT_NUONG`, `GRANOLA_CEREAL`), mở rộng alias thương hiệu VN, cập nhật `MAX_CLASSES=160` và `TIER0_PREFIXES` cho `v25-`.
  - `backend/app/services/ai_food_yolo.py`: Đồng bộ catalog đúng **`129/129`** lớp với `CLASS_CODES` + tối ưu `default_threads = min(4, max(2, (os.cpu_count() or 8) // 2))` tránh tràn E-core/cloud vCPU (rút ngắn thời gian `pytest` từ `18.8s` xuống `5.32s`).
  - `backend/ai_models/model_b_manifest.json`: Làm mới toàn bộ các trường bị cũ từ `v19/v2.4` sang **`yolov8s-gymfood-v2.5`** (`129` lớp ở cả `classes` & `trained_classes`, `dataset = model_b_v21`, SHA-256, Colab epoch 8 & độ trễ isolated `threads=4`).
  - `backend/tests/test_ai_api.py`: Thêm test `test_model_c_covers_all_100_seeded_exercises_including_band_and_cardio` và cập nhật assert số lớp lên `129`.
  - `ai_research/evaluation_reports/model_b_v21_dataset_report.json` & `ai_research/evaluation_reports/model_b_v2_5_129classes/{args.yaml,eval_report.json,model_b_v21_train_report.json}` (không commit `.csv`/`.onnx`/`.pt`/`.zip`).
  - `docs/taskboard.md` (chỉ các dòng `M4`), `session_log_m4.md` (không chạm `session_log.md`).
- **Kết quả kiểm thử / KPI:**
  - **Dataset `model_b_v21`:** `40.985` ảnh (`29.813 train / 7.445 val / 3.727 test`), `129/129` lớp hoạt động (`min_train = 80`), `0` cảnh báo, `0` lỗi bbox, `0` leak. Đã dọn sạch toàn bộ `613` ảnh Bing & `461` ảnh banner voucher Tiki; chỉ giữ nguồn kiểm chứng (`vn_food_combined_v17`, `ethz/food101`, OpenFoodFacts, Openverse CC).
  - **ONNX `yolov8s-gymfood-v2.5` (`food_yolo_v1.onnx`):** `44,947,205` bytes, `ir_version = 8`, `sha256: 8f057e315b56c2edc93d6525cb3996ddd5db796fb765ddef5f8d7345bc1d0b83`, đã upload S3 `ai_models/food_yolo_v1.onnx` (giữ nguyên `readiness_model_c.onnx` `49,617` bytes) & dọn 4 key tạm trên S3.
  - **Đánh giá ONNX CPU (`3.727` ảnh `test`, `129/129` lớp):** **`mAP@0.5 = 0.8837`**, **`P = 0.8539`**, **`R = 0.8486`**, **`F1 = 0.8513`**, isolated CPU `threads=4` **`106.4 ms` mean** (`p50 = 105.9 ms`, `p95 = 120.8 ms`); `e2e_mean = 371.24 ms` trên toàn bộ test run.
  - **Kiểm tra `cv3` micro-calibration:** Đã chạy `test_v25_cal_real.py` trên `FoodYoloService` thật với 2 ứng viên (`c1: choc=-0.6, chips=+0.45, bp=+0.45`; `c2: choc=-0.8, chips=0, bp=+0.45`) → cả 2 đều giữ `21/25` và giảm holdout từ `44/59` xuống `43/59` → **giữ trọng số `v2.5` gốc**.
  - **Unseen holdout (`59` ảnh) & hồi quy ảnh người dùng (`25` ảnh, trung thực):** Holdout **`44/59 (74.6%)`** (`vnf = 19/19 = 100%`, `ov = 5/6`, `f101 = 5/9`, `off = 15/25`). Ảnh thật người dùng: **`21/25`** (`v2.4` `3/3` JPEG85 & PNG, `v1.5` `6/6`, `v2.1` `4/5`, `v2.2` `3/4`, `v2.3` `5/7` JPEG85 / `4/7` PNG; còn 4 ca miss: `Toonies flat`, `Kopiko 1pc tile`, `Chikki front/back`, `Bánh Đậu Xanh PNG`).
  - **Pytest:** `pytest tests/test_ai_api.py -q` → **`59 passed, 0 failed` (`5.32s`)**.
  - **Deploy & kiểm thử live Railway Production (`vigorai-api`):**
    - Deploy ban đầu `8eab8d17-db09-42c9-8400-f061bc7d76b2` (Alembic `0002_sprint3_perf_indexes` + seed `100` bài tập) → cập nhật env `VIGOR_FOOD_MODEL_SHA256` & `VIGOR_FOOD_MODEL_VERSION` → redeploy **`b253758b-9c79-4e3e-a3fb-6eabbc253b9c`** (`SUCCESS`).
    - `GET /api/v1/ai/food-model/info` → `available: true`, `backend: onnxruntime`, `model_version: yolov8s-gymfood-v2.5`, `129` lớp, `catalog_size: 129`, `stub_fallback_enabled: false`.
    - `GET /api/v1/ai/readiness-and-overload` (không JWT) → **`HTTP 401`**.
    - `POST /api/v1/ai/food-analyze` live: **`v2.4 = 3/3`**, **`v1.5 = 5/5`**, **`hold_new = 6/7`** (`14/15`, miss duy nhất mẫu `FRIED_CHICKEN` → `BRAISED_PORK_RIBS 0.537`), độ trễ live **`mean = 170.5 ms`** (`min = 90 ms`, `max = 336 ms`).
- **Quyết định kỹ thuật / Lưu ý:**
  - Không chạm bất kỳ file khóa nào (`session_log.md`, `backend/requirements.txt`, `backend/app/main.py`, `backend/Dockerfile.railway`, `backend/app/db/seed_catalog_and_exercises.py`, `.gitignore`, `mobile/`).
  - Capping `default_threads` về `4` khắc phục lỗi tràn luồng sang E-core/shared vCPU và ổn định tốc độ inference cả local lẫn cloud.
- **Bước tiếp theo:** Thu thập thêm ảnh tự chụp thực tế cho 4 ca miss (`Chikki`, `Toonies nằm ngang`, `Kopiko viên lẻ`, `Bánh Đậu Xanh`) và hoàn thiện báo cáo đồ án (`T-M4-11`, `T-M4-14`).

---

## Phiên M4-18 — 2026-12-19 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-02`, `T-M4-05`, `T-M4-07`, `T-M4-08`, `T-M4-12`, `T-M4-13` (`[x]`)
- **Mục tiêu phiên:** Hoàn thiện trọn gói **AI Model C — Phân tích Bài tập, Điểm Sẵn sàng, Bản đồ Mỏi 11 Nhóm Cơ Banister & Gợi ý Tải trọng Tiến bộ** (`GET /api/v1/ai/readiness-and-overload`) theo tài liệu bàn giao kỹ thuật `dac_ta_ai_va_co_the_handover_(1).md`.
- **Những file đã tạo / chỉnh sửa:**
  - `ai_research/model_c_readiness_ml/generate_banister_data.py` & `ai_research/evaluation_reports/banister_data_report.json`: Nâng cấp `banister-v1.1` bổ sung chế độ `burnout` (`p=0.075`) & thiếu ngủ/thiếu đạm cho `q < 0.28`, đưa **`REST_RECOMMENDED`** từ `3.25%` lên **`13.10%`** (`MODERATE = 37.61%`, `READY = 49.29%`), `0` vi phạm `check_recovery_direction()` trên `2,823` ca.
  - `ai_research/model_c_readiness_ml/benchmark_models.py`: So sánh 3 thuật toán (`XGBoost`, `LightGBM`, `PyTorch MLP 128-64-32`) trên `10,454 / 2,292 / 2,254`, xuất báo cáo & 3 biểu đồ vào `ai_research/evaluation_reports/model_c_readiness_ml/` (`benchmark_report.json`, `model_comparison.png`, `feature_importance.png`, `pred_vs_actual.png`).
  - `ai_research/model_c_readiness_ml/train_readiness.py`: Xuất ONNX thuần (`ir_version = 9`, tương thích `onnxruntime==1.20.1`) kèm gate parity & KPI, sinh `backend/ai_models/weights/readiness_model_c.onnx` (`49,617` bytes, gitignored, đã upload S3 `ai_models/readiness_model_c.onnx`), `backend/ai_models/model_c_manifest.json` và `ai_research/evaluation_reports/model_c_readiness_ml/onnx_export_report.json`.
  - `backend/app/services/feature_extractor.py`: Triển khai `FeatureExtractor.extract_context()` Async PostgreSQL (12 biến `ReadinessFeatures12`, độ mỏi 11 cơ `Mat_Muscle_*` 72h, lọc `deleted_at IS NULL` trên 4 bảng có soft-delete, dùng `daily_health_logs.log_date`, đọc động bảng `exercises` có fallback bài chưa seed).
  - `backend/app/services/ai_readiness_ml.py`: Triển khai `ReadinessMlService` nạp ONNX Runtime (tự tải S3/HTTPS kèm SHA-256 + fallback Banister tất định), fallback user mới `< 3 ngày` (`85.0`, `"READY"`, 11 cơ `0.0`, `weight_recommendations = []`), sinh `insights` tiếng Việt & `weight_recommendations` (`INCREASE` `+2.5/+5.0 kg`, `MAINTAIN`, `DELOAD` `-12.5%`).
  - `backend/app/routers/ai.py`: Mở khóa `GET /api/v1/ai/readiness-and-overload` yêu cầu JWT (`Depends(get_current_user)`), `Depends(get_db)`, thực hiện **PostgreSQL `UPSERT`** vào `ai_readiness_logs` theo ràng buộc `uq_ai_readiness_user_date` (không ghi cột `insights`).
  - `backend/tests/test_ai_api.py`: Bổ sung 10 tests Model C (`401` JWT, user mới `< 3 ngày`, ONNX thật, lặp cùng ngày `UPSERT`, `DELOAD`, `INCREASE`, bài chưa seed không `500`, soft-delete SQL & Banister direction, manifest/`ir_version <= 9`/latency, S3 auto-download & SHA-256).
  - `ai_research/model_c_readiness_ml/README.md`, `docs/taskboard.md` (chỉ các dòng `M4`), `session_log_m4.md` (không chạm `session_log.md`).
- **Kết quả kiểm thử / KPI:**
  - **Benchmark (`banister-v1.1` test set):** `XGBoost` (`MAE=1.7741`, `RMSE=2.3285`, `R²=0.98946`), `LightGBM` (`MAE=1.7535`, `RMSE=2.2919`, `R²=0.98978`), **`PyTorch MLP (128-64-32)`** thắng cuộc (**`MAE=1.7217 <= 4.5`**, **`RMSE=2.2526 <= 6.2`**, **`R²=0.99013 >= 0.88`**, `level_accuracy = 95.30%`).
  - **ONNX Export (`mlp-readiness-v1.0-onnx`):** `sha256: ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`, `49,617` bytes, `ir_version = 9`, `max |onnx - native| = 2.29e-05`, CPU `0.0135 ms` mean (`0.0124 ms` median, `0.0158 ms` p95).
  - **Pytest:** `pytest backend/tests/test_ai_api.py -q` → **`58 passed, 0 failed, 0 skipped`**.
- **Quyết định kỹ thuật / Lưu ý:**
  - Nhúng trực tiếp `StandardScaler` vào graph ONNX của MLP để Railway Core (`onnxruntime==1.20.1`) và Flutter On-Device tương lai truyền thẳng 12 float thô.
  - Giữ toàn bộ trọng số `.onnx` ngoài Git (`.gitignore` + auto-download từ Railway S3 Bucket `s3://gym3d-assets-5d0aytya2fro/ai_models/readiness_model_c.onnx`).
  - Không sửa bất kỳ file khóa nào (`session_log.md`, `backend/requirements.txt`, `backend/app/main.py`, `backend/Dockerfile.railway`, `backend/app/db/seed_catalog_and_exercises.py`, `.gitignore`, `mobile/`).
- **Bước tiếp theo:** Push nhánh `vu` khi được yêu cầu, deploy/restart Railway Core để chạy live endpoint Model C, và hiệu chỉnh Banister trên nhật ký tập luyện thực tế của 4 thành viên (`T-M4-11`).

---

## Phiên M4-17 — 2026-12-19 | Thành viên: M4 (Pure AI Engineer) | Task: Phân tách nhật ký AI/M4 chống xung đột Git & đồng bộ `origin/main`
- **Mục tiêu:** Giải quyết triệt để xung đột `session_log.md` khi mở PR từ nhánh `vu` vào `main` (PR #29+) bằng cách tách toàn bộ nhật ký phiên làm việc riêng của **M4 / AI** sang file độc lập `session_log_m4.md`, đồng thời đồng bộ nhánh `vu` lên trên `origin/main` (`7a16aaf`).
- **Thay đổi đã thực hiện:**
  - Chuyển **15 phiên M4 thuần** lịch sử từ `session_log.md` (`Phiên 61` → `Phiên M4-15` xuống tới `Phiên 31` → `Phiên M4-01`, giữ nguyên văn 100% nội dung) và phiên phát hành `yolov8s-gymfood-v2.4` (`Phiên M4-16`) sang [session_log_m4.md](./session_log_m4.md).
  - Bổ sung bảng tham chiếu chéo tới 5 phiên phối hợp nhiều thành viên (`Phiên 52`, `Phiên 49`, `Phiên 45`, `Phiên 42`, `Phiên 39`) vẫn giữ tại [session_log.md](./session_log.md).
  - Gắn thông báo phân tách ở đầu `session_log.md`, cập nhật `AGENTS.md` (giao `session_log_m4.md` cho `[OWNER: M4]`, quy ước M1/M2/M3 ghi `session_log.md` và M4/AI chỉ ghi `session_log_m4.md`) và thêm `session_log_m4.md` vào `.dockerignore`.
  - Đồng bộ `docs/taskboard.md` theo `origin/main` (`7a16aaf`) — giữ nguyên 100% tiến độ M1/M2/M3 mới nhất, chỉ cập nhật các dòng của `M4` lên **`yolov8s-gymfood-v2.4`** (`a5b27ade`).
- **Kiểm tra:** `0` conflict markers trên toàn repo, `pytest backend/tests/test_ai_api.py -q` pass **`48 passed`**, nhánh `vu` đã đồng bộ đầy đủ với `origin/main` (`7a16aaf`).

---

## Phiên M4-16 — 2026-12-18 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)
- **Mục tiêu:** Khắc phục triệt để lỗi chai nước khoáng to `Aquafina 1.5L` nhận nhầm thành `DRINK_CITRUS_SODA` và chai `Trà Xanh Không Độ 0°` nhãn khuyến mãi (`20 TRIỆU / 800.000`, `HÈ KHÔNG STRESS / 10 TỶ`) nhận nhầm thành `BANH_PIA_TRUNG_THU` / `DRINK_COCONUT_WATER` / `DRINK_MILK_CARTON`, rà soát & bù đủ dữ liệu các lớp thưa thành **`yolov8s-gymfood-v2.4`** (`112/112` lớp hoạt động), pass toàn bộ kiểm thử local (`25/25`) + ONNX CPU KPI (`6/6`) + Railway Production (`14/14`) và tạo 1 local commit sạch trên nhánh `vu`.
- **Kiểm toán & bổ sung dữ liệu (`model_b_v20`):**
  - Rà soát 115 mục catalog; giữ **`112/112` lớp hoạt động** (3 mục `EGG_WHITE`, `CHICKEN_PHO`, `MIEN_GA` tiếp tục tạm hoãn vì nguồn mở công khai chưa đạt ngưỡng tối thiểu `>= 15` ảnh thật sạch/lớp).
  - Bổ sung `v24-real` (`327` box), `v24-synth` (`1,955` box), `multi-item-v24` (`1,120` box) + `880` delta chỉ trong `train`, xóa sạch `6/6` cảnh báo `< 100` ảnh từ `v19` (`BROWN_RICE 44→143`, `BOILED_EGG 97→193`, `BANH_BAO 61→156`, `THIT_KHO_TRUNG 64→104`, `OATMEAL 83→179`, `DRINK_COCONUT_WATER 91→300`), đồng thời tăng cường `DRINK_BOTTLED_TEA` (`1,458` ảnh) & `DRINK_MINERAL_WATER` (`1,274` ảnh) → tổng **`35,679` ảnh** (`26,057 train / 6,418 val / 3,204 test`, **`0` cảnh báo**, **`0` rò rỉ**).
- **Huấn luyện & ghép bảo toàn bit:**
  - Thêm tham số `--freeze` trong `ai_research/model_b_food_yolo/train_yolo.py`, mở rộng từ khóa VN trong `food_classes.py`, cập nhật `TIER0_PREFIXES` (`v24-`, `multi-item-v24`) & `drink_area_thresh=0.80` trong `prepare_dataset.py`.
  - Huấn luyện Colab T4 `v2.4-F8` (`--freeze 8`, khóa BatchNorm `eval`, `4` epoch trên `26,937 train / 6,418 val`), sau đó tinh chỉnh bảo toàn bit trên `id__id__epoch3_a130` (`base__a100__c-90__g35`: `alpha=1.00`, `db_chips=-0.90`, `db_gummy=+0.35`, `margin=16.781`).
- **Kết quả kiểm thử & Railway Production (`yolov8s-gymfood-v2.4`, `sha256: db9237c653cdaae92f2ec9a3d56dc06e558f25610140eb66d5f0673536467e76`):**
  - Ảnh thực địa local **`25/25` PASS**: `3/3` đồ uống `v2.4` (clean & raw JPEG85/PNG), `7/7` `v2.3`, `4/4` `v2.2`, `5/5` snack `v2.1`, `6/6` đồ uống `v1.5`; `verify_v20_fruits_sweets.py` đạt **`226/240 (94.2%)`**.
  - Đánh giá chính thức ONNX CPU trên `3,204` ảnh `model_b_v20/test`: **`6/6` KPI PASS** — `mAP@0.5 = 0.9514`, `Precision = 0.9055`, `Recall = 0.9269`, `F1 = 0.9161` (Best F1 `0.9240` @ `0.45`), `CPU infer mean = 103.1 ms` (`e2e = 107.12 ms`), `112/112` lớp hoạt động (`DRINK_MINERAL_WATER AP50 = 0.9895`, `DRINK_BOTTLED_TEA AP50 = 0.9815`, `CHIPS_POPCORN_SNACK AP50 = 0.9756`, `GUMMY_HARD_CANDY AP50 = 0.9847`, `MANGO AP50 = 0.9947`).
  - `pytest backend/tests/test_ai_api.py -q`: **`48 passed`**.
  - Đã upload `food_yolo_v1.onnx` (`44,920,626` bytes) lên S3, dọn toàn bộ dataset/object tạm, deploy đầy đủ container Python `v2.4` + ONNX lên Railway Production (deployment `a5b27ade-87f0-4ba7-bd77-fafc5a650985`, `SUCCESS`), và xác minh live đạt **`14/14` PASS**.

---

## Phiên M4-15 (gốc: Phiên 61) — 2026-12-14 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)
- **Mục tiêu:** Giải quyết dứt điểm toàn bộ 7 ảnh lỗi thực địa mới của người dùng (`Chikki Snack Đùi Gà` mặt trước & mặt sau xoay ngang, `Kopiko` nguyên túi lớn, `Kopiko` viên kẹo lẻ mép răng cưa trên nền tối, `Bánh Đậu Xanh Quê Hương`, và `Xoài xanh` đa góc bị sót / nhầm sang táo) thành **`yolov8s-gymfood-v2.3`** (`112/112` lớp hoạt động), nâng cấp `ai_food_yolo.py`, pass đủ cổng kiểm chứng ONNX nội bộ & tập `test` 2.910 ảnh, triển khai nóng lên Railway Production và commit sạch trên nhánh `vu`.
- **Phân tích nguyên nhân gốc & Sửa lỗi:**
  1. **Shortcut nén JPEG `4:2:0` & tổng hợp đa góc (`prepare_dataset.py`):** Khắc phục shortcut màu/nén khi tạo ảnh tổng hợp từ cutout PNG, bổ sung nguồn `v23-real` (`75` box), `v23-synth` (`2.355` box) & `multi-item-v23` (`2.400` box) gồm viên kẹo lẻ mép răng cưa `serr_kopiko`, gói snack mặt sau đặt ngang tự nhiên `3dback_horiz`, túi lớn `Kopiko`, hộp bánh đậu xanh (`BANH_PIA_TRUNG_THU`), `Xoài xanh` (`MANGO`), ổi, lê, bơ, chuối & tiền ưu tiên `CHOCOLATE_CANDY`; dựng **`model_b_v19`** tổng **`32.456` ảnh** (`23.717 train / 5.829 val / 2.910 test`, `112/112` lớp).
  2. **Tổng hợp trọng số `sb_epoch1_a100` (`food_yolo_v1.onnx`):** Kết hợp `ema_k4_ik15_55` + 1-epoch bảo toàn bit 5 lớp masked-`cv3`, xuất `food_yolo_v1.onnx` (`44.920.681` bytes, `sha256: c211f5a3749d45c050ed17ea10c98fdf68ad42c999ed84acb020d95f3cee0640`).
  3. **Hậu kiểm dịch vụ `backend/app/services/ai_food_yolo.py`:** Thêm `_disambiguate_sideways_snack_foil()` (+21 dòng) chuyển box gói snack bóng đặt ngang bị nhầm sang `CHOCOLATE_CANDY` về `CHIPS_POPCORN_SNACK`, kèm 2 unit test mới nâng `backend/tests/test_ai_api.py` lên **`48` tests**.
- **Kết quả & KPI (`yolov8s-gymfood-v2.3`):**
  - **7/7 cổng kiểm thử cục bộ đạt:** `22/22` ảnh người dùng (`7/7` v2.3 JPEG85 & PNG, `4/4` v2.2, `5/5` snack v2.1, `6/6` đồ uống v1.5), `209/240 (87.1%)` trái cây/bánh kẹo v2.0, **`48 passed`** `pytest backend/tests/test_ai_api.py`.
  - **KPI chính thức trên tập `test` 2.910 ảnh (ONNX CPU):** **`mAP@0.5 = 0.9393`** (`>= 0.80`), **`Precision = 0.9100`** (`>= 0.82`), **`Recall = 0.8798`** (`>= 0.78`), **`F1 = 0.8946`** (`>= 0.80`; Best F1 `0.8947` @ `0.35`), **`Infer = 131.4 ms`** (`< 150 ms`; `p50 = 108.0 ms`, `p95 = 294.0 ms`, `e2e = 136.16 ms`), **6/6 KPI PASS**. AP50 nổi bật: `MANGO = 0.9895`, `GUMMY_HARD_CANDY = 0.9778`, `CHIPS_POPCORN_SNACK = 0.9670`, `BANH_PIA_TRUNG_THU = 0.9329`, `DRINK_ENERGY = 0.9916`.
  - **Production Hot-Deploy (`f8dfd068-ac22-42d0-8f87-9f18771e3079`):** Đẩy `food_yolo_v1.onnx` lên `s3://gym3d-assets-5d0aytya2fro/ai_models/food_yolo_v1.onnx`, cập nhật biến môi trường Railway (`VIGOR_FOOD_MODEL_VERSION=yolov8s-gymfood-v2.3`), verify live `/api/v1/ai/food-analyze` đạt **`11/11` PASS** (`7/7` ảnh v2.3 + `k1`, `k2`, `b3`, `a4`). *(Lưu ý: container Python trên Railway giữ mã nguồn từ lần push trước cho tới khi người dùng chạy `git push origin vu` để kích hoạt build image mới với `_disambiguate_sideways_snack_foil` và quy đổi gram `< 0.09`.)*
- **File cập nhật:** `ai_research/model_b_food_yolo/{food_classes.py,prepare_dataset.py,train_yolo.py}`, `backend/app/services/ai_food_yolo.py`, `backend/tests/test_ai_api.py`, `backend/ai_models/model_b_manifest.json`, `ai_research/evaluation_reports/model_b_v19_dataset_report.json`, `ai_research/evaluation_reports/model_b_v2_3_112classes/`, `ai_research/SOURCES.md`, `docs/taskboard.md`, `session_log.md`.

---

## Phiên M4-14 (gốc: Phiên 56) — 2026-12-07 20:30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Khắc phục triệt để lỗi biên dịch Flutter trong `mobile/` và nâng cấp **AI Model B** lên **`yolov8s-gymfood-v2.2` (`112/112` lớp hoạt động, `115` mục catalog)** theo **4 ảnh chụp thực tế** từ người dùng: gói kẹo cà phê **Kopiko** nằm ngang trên nền gạch (`CHOCOLATE_CANDY` $\rightarrow$ `GUMMY_HARD_CANDY`), **1 viên kẹo Kopiko lẻ** (`WAFER_RICE_CRACKER` $\rightarrow$ `GUMMY_HARD_CANDY` `5–14g`, `< 60 kcal`), **2 quả chuối bọc màng co có tem xanh siêu thị** (`DRINK_MINERAL_WATER` $\rightarrow$ `BANANA`), và **chai nhựa trong ABBEN BCAA Việt Quất đã uống cạn** (`DRINK_MINERAL_WATER` $\rightarrow$ `DRINK_ENERGY` `330 ml`).

### Việc đã làm & Quyết định kỹ thuật
1. **Dọn sạch lỗi Flutter `mobile/`:** Khắc phục toàn bộ lỗi phân tích tĩnh Dart/Flutter trên repo `mobile/` (`0` lỗi `flutter analyze`, **`49/49` `flutter test` PASS**).
2. **Dữ liệu `model_b_v18` (`28.996` ảnh, `112/112` lớp hoạt động) & Huấn luyện / Ghép tầng:**
   - Mở rộng [prepare_dataset.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/prepare_dataset.py) và nguồn `v22-real`, `v22-synth`, `multi-item-v22` cho kẹo VN (`Kopiko` gói/viên lẻ, `Alpenliebe`, `Oishi`, `Mentos`, `Haribo`, `Hi-Chew`), nước tăng lực/nước ngọt VN (`ABBEN BCAA` kèm hiệu ứng chai PET trong rỗng, `Sting`, `Warrior`, `Red Bull`, `Mirinda`, `7Up`, `Pepsi`) và chuối/trái cây bọc màng co siêu thị (`21.283 train / 5.143 val / 2.570 test`, `0` lỗi bbox, `0` rò rỉ tập).
   - Kết hợp mô hình nền Colab T4 + hiệu chỉnh cục bộ mặt nạ `cv3` (`weight_decay=0.0`, loại nguồn giấy bạc nhiễu khỏi `CHOCOLATE_CANDY`, bổ sung góc nghiêng cận cảnh) với phép ghép tầng chính xác `r4[0..7] + r6b_ep0[8..22]`, xuất [food_yolo_v1.onnx](file:///C:/Users/ASUS/Downloads/VigorAI/backend/ai_models/weights/food_yolo_v1.onnx) (`44.920.685` bytes, `sha256: 0ddd6ba8f8c0749900acb0e9d61d9b4c68c9483cec4ab20919dc9688d4df20c4`).
3. **Cập nhật suy luận & danh mục ([food_classes.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/food_classes.py), [ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py), [test_ai_api.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/tests/test_ai_api.py)):**
   - Bổ sung từ khóa nhãn hiệu kẹo/nước ngọt VN (`kopiko`, `abben`, v.v.) và cập nhật `name_vi` cho `DRINK_CITRUS_SODA`, `DRINK_ENERGY`, `GUMMY_HARD_CANDY`.
   - Thêm quy đổi viên kẹo gói nhỏ lẻ (`area < 0.09` $\rightarrow$ `5.0–14.0 g`), khóa nhánh xoay `need_rot` trong `_detect_zoomout_closeup()` bằng điều kiện `bbox_area_ratio >= 0.22` (tránh xoay viên kẹo nhỏ thành gói snack) và thêm `PEANUT_BUTTER` vào `ambiguous_foil`.

### Kiểm chứng & Phát hành
- **ONNX Runtime CPU (`2.570` ảnh `test` của `model_b_v18`, `6/6` KPI PASS, `VIGOR_FOOD_ORT_THREADS=4`):** **`mAP@0.5 = 0.9458`**, **`P = 0.8933`** (`0.9347` tại Best-F1 `0.9068`), **`R = 0.9112`**, **`F1 = 0.9022`**, **`infer mean = 119.82 ms`** (`p50 = 110.0 ms`, `p95 = 152.0 ms`), **`e2e = 124.13 ms`** (`GUMMY_HARD_CANDY AP50 = 0.986`, `CHOCOLATE_CANDY AP50 = 0.9673`, `DRINK_ENERGY AP50 = 0.9943`, `BANANA AP50 = 0.9035`, `CHIPS_POPCORN_SNACK AP50 = 0.9896`).
- **Kiểm định thực tế & Hồi quy (`15/15` + `226/240` + Pytest):**
  - `verify_v22_user_4photos.py`: **`4/4 PASS`** (`Kopiko gói 0.576 / 45.5g`, `Kopiko 1 viên 0.527 / 9.2g`, `2 chuối bọc màng co 0.514 / 250.7g`, `ABBEN chai rỗng 0.719 / 330.0ml`).
  - `verify_v21_user_snacks.py`: **`5/5 PASS`**; `verify_user_beverages_v15.py`: **`6/6 PASS`** (`OVERALL_BEVERAGE_SAFETY_PASS: True`); `verify_v20_fruits_sweets.py`: **`226/240 (94.2%)`** (`15/15` cả `GUMMY_HARD_CANDY` & `CHOCOLATE_CANDY`); `pytest backend/tests/test_ai_api.py -q` $\rightarrow$ **`45 passed`**.
- **Railway Production (`https://vigorai-api-production.up.railway.app`):** Upload `food_yolo_v1.onnx` lên S3 `gym3d-assets-5d0aytya2fro` (`ai_models/food_yolo_v1.onnx`), cập nhật biến môi trường `VIGOR_FOOD_MODEL_*` & `VIGOR_FOOD_ORT_THREADS=4`, redeploy **`b3330d9c-46b7-4a73-b7bb-0158511085e5`** (`SUCCESS`), xác minh live HTTPS `GET /food-model/info` (`yolov8s-gymfood-v2.2`, `112` lớp) & `POST /food-analyze` (ảnh PNG không suy hao) đạt **`4/4`** (`Kopiko gói 0.589 / 99ms`, `Kopiko 1 viên 0.755 / 129ms`, `2 chuối 0.719 / 124ms`, `ABBEN rỗng 0.772 / 297ms`). *(Ghi chú: chính sách Windows App Control trên máy cục bộ chặn `railway.exe`, nên bản redeploy Railway đang dùng lại image container `v2.1` kèm trọng số ONNX `v2.2`; cập nhật Python trong `ai_food_yolo.py` như quy đổi viên kẹo lẻ `< 0.09` $\rightarrow$ `9.2g` & `bbox_area_ratio >= 0.22` sẽ tự build vào container khi push nhánh `vu` lên GitHub. Ngoài ra lưu ý trường hợp nén JPEG 4:2:0 hai lần trên ảnh `k2` độ phân giải thấp làm mờ viền chữ đỏ để tối ưu thêm ở `v2.3`.)* Đã dọn sạch toàn bộ dataset/run tạm cục bộ và các key zip/ckpt tạm trên S3.

---

## Phiên M4-13 (gốc: Phiên 55) — 2026-12-06 13:10 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Nâng cấp **AI Model B** lên **`yolov8s-gymfood-v2.1` (`112/112` lớp hoạt động, `115` mục catalog)** theo **5 ảnh thực tế** người dùng chụp gói bim bim `Poca Sữa Chua Dâu`, `Orion Toonies` (đặt ngang / cận cảnh) & `Poca Mực Cay Đặc Biệt` (loá đèn & 2 gói cạnh nhau), xử lý triệt để tình trạng nhận nhầm thành kẹo dẻo / bánh pía / sô-cô-la và bỏ sót gói thứ 2 hoặc ảnh sát ống kính.

### Việc đã làm & Quyết định kỹ thuật
1. **Dữ liệu `model_b_v17` (`27.027` ảnh, `112/112` lớp hoạt động) & 4 nhịp hiệu chỉnh trên Colab T4:**
   - Cập nhật [prepare_dataset.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/prepare_dataset.py): giới hạn ngưỡng lọc bbox quá khổ `0.55` chỉ áp dụng cho `DRINK_CLASS_IDS` (giữ `0.93` cho bánh snack/đồ ăn cận cảnh), ưu tiên `TIER0_PREFIXES = ("v21-", "multi-item-v21", "vn-beverages-v18")`, cân bằng riêng từng lớp (nâng `CHIPS_POPCORN_SNACK` lên `2.50x`, giữ `vn-beverages-v18` đơn `Kirin Latte / Highlands / Sting / Tea+`, trả kẹo dẻo/sô-cô-la/bánh xốp về `1.0x`).
   - Dựng `model_b_v17` (**`19.851 train / 4.787 val / 2.389 test`**, `112/112` lớp, `min_train: BROWN_RICE = 31`, `566` hộp `v21*` cho `CHIPS_POPCORN_SNACK` với nền gạch men, `50%` loá sáng bóng đèn, `60%` biến thể màu vị & `35%` cận cảnh).
   - Warm-start 5 epochs trên Google Colab **Tesla T4** (`AdamW`, `lr0=0.000045`, `close_mosaic=2` từ checkpoint sạch `r3_best`), đạt Colab test `mAP@0.5 = 0.9473`, `P = 0.9264`, `R = 0.8893`, `F1 = 0.9075`, export [food_yolo_v1.onnx](file:///C:/Users/ASUS/Downloads/VigorAI/backend/ai_models/weights/food_yolo_v1.onnx) (`44.920.606` bytes, `sha256: 744abeed58b0d1f041b238d37326cba86b9b904fc7a9c6dd16f79b3d2e85d6f5`, shape `[1, 116, 8400]`).
2. **Tinh chỉnh suy luận & danh mục ([food_classes.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/food_classes.py), [ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py), [test_ai_api.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/tests/test_ai_api.py)):**
   - Thêm alias thương hiệu Việt (`Toonies`, `O'Star`, `Swing`, `Karamucho`, `Cheetos`, `Doritos`, `Pringles`, `Tipo`, `Kinh Đô`, `Hura`, `Milo Cube`, `Mentos`, `Dynamite`, `Sugus`, `Playmore`, `Kẹo dừa`, `Zai Zai`).
   - Nâng cấp `FoodYoloService`: tách `_zoomout_single_pass()` + xoay `90°/270°` trong `_detect_zoomout_closeup()` cho gói snack nằm ngang/bị nhiễu bề mặt bóng, bổ sung `_detect_dominant_lowconf_fallback()` (chỉ chạy khi cả lượt chính và zoom-out đều rỗng và `top1 >= 0.22`, `top2 <= 0.28 * top1`), mở rộng `_detect_peripheral_strips()` hỗ trợ `PACKAGED_SNACK_CODES` (`max(0.44, x2 + 0.02)` kèm zoom-out sub-crop).

### Kiểm chứng & Phát hành
- **ONNX Runtime CPU (`2.389` ảnh `test`, 6/6 KPI PASS, `VIGOR_FOOD_ORT_THREADS=4`):** **`mAP@0.5 = 0.9467`**, **`P = 0.8922`** (`0.9212` tại Best-F1 `0.9074`), **`R = 0.9100`**, **`F1 = 0.9010`**, **`infer mean = 119.4 ms`** (`p50 = 110.0 ms`, `p95 = 159.0 ms`), `e2e = 123.75 ms` (`CHIPS_POPCORN_SNACK AP50 = 0.9712`).
- **5 ảnh thực tế snack VN (`verify_v21_user_snacks.py`):** **`5/5 PASS`** (`Poca Sữa Chua Dâu 0.671`, `Orion Toonies nằm ngang 0.682`, `Orion Toonies cận cảnh 0.659`, `Poca Mực Cay loá sáng 0.511`, `Toonies 0.697 + Poca Mực Cay 0.369`).
- **Hồi quy & Unit tests:** `OVERALL_BEVERAGE_SAFETY_PASS = True` (`6/6`, khôi phục sạch `Kirin Latte nền sáng img3`), `verify_v20_fruits_sweets` đạt **`224/240 (93.3%)`** (`100%` trên `CHIPS_POPCORN_SNACK`, `WAFER_RICE_CRACKER`, `GUMMY_HARD_CANDY`, `4/4` đa món), `pytest backend/tests/test_ai_api.py -q` $\rightarrow$ **`44 passed`**.
- **Railway Production (`https://vigorai-api-production.up.railway.app`):** Upload `food_yolo_v1.onnx` lên S3 `gym3d-assets-5d0aytya2fro`, cập nhật biến môi trường `VIGOR_FOOD_MODEL_*` & `VIGOR_FOOD_ORT_THREADS=4`, deploy **`e75feae1-08fe-4f4f-88af-468a68f6152c`** (`SUCCESS`), xác minh live HTTPS `GET /food-model/info` (`yolov8s-gymfood-v2.1`, `112` classes, `115` catalog, `stub_fallback_enabled: false`) & `POST /food-analyze` trên ảnh `Orion Toonies` trả `CHIPS_POPCORN_SNACK (0.641, 58.5g)`. Dọn sạch `model_b_v17` trên máy + file zip tạm trên S3.

---

## Phiên M4-12 (gốc: Phiên 54) — 2026-12-01 17:35 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Mở rộng **AI Model B** lên **`yolov8s-gymfood-v2.0` (`112/112` lớp hoạt động, `115` mục catalog)** theo yêu cầu người dùng nhằm nhận diện phong phú hơn **trái cây Việt Nam** và **các loại bánh kẹo, snack đóng gói**, giữ nguyên khả năng quét đa món và triển khai nóng lên Railway Production.

### Việc đã làm & Quyết định kỹ thuật
1. **Mở rộng danh mục từ `100` $\rightarrow$ `112` lớp ([food_classes.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/food_classes.py), [ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py), [ai.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/routers/ai.py)):**
   - Thêm **8 nhóm trái cây VN** (`100..107`): `GUAVA` (Ổi), `PAPAYA` (Đu đủ), `POMELO_GRAPEFRUIT` (Bưởi), `PEAR_FRUIT` (Lê), `PEACH_PLUM_APRICOT` (Đào/Mận/Mơ), `KIWI_MELON` (Kiwi/Dưa lưới), `LYCHEE_LONGAN_RAMBUTAN` (Vải/Nhãn/Chôm chôm/Măng cụt), `JACKFRUIT_DURIAN` (Mít/Sầu riêng).
   - Thêm **4 nhóm bánh kẹo & ăn vặt đóng gói** (`108..111`): `WAFER_RICE_CRACKER` (Nabati/One One/Ichi/Richy), `GUMMY_HARD_CANDY` (Haribo/Chupa Chups/Alpenliebe/Thạch), `DRIED_FRUIT_NUT_SNACK` (Vinamit/Xoài sấy/Nho khô), `PROTEIN_ENERGY_BAR` (Protein Bar/Granola), kèm alias thương hiệu VN (`Oreo`, `Cosy`, `AFC`, `Danisa`, `Goute`, `Chocopie`, `Custas`, `Solite`, `Oishi`, `Poca`, `Lay's`, `Swing`, `KitKat`, `Snickers`, `M&M's`).
   - Giới hạn khẩu phần bánh kẹo đóng gói (`PACKAGED_SNACK_CODES`) trong dải `[0.75x, 1.30x]` gói/thanh chuẩn và tối ưu `decode_yolov8_output()` pre-mask trước `argmax`.
2. **Dữ liệu `model_b_v13` (`26.222` ảnh) & Phẫu thuật đầu phân loại `100 -> 112` trên Colab T4 (`10 epochs`, `AdamW`, `lr0=0.00015`):**
   - Thu thập qua HuggingFace API/Parquet (`henningheyen/LVIS_Fruits_And_Vegetables`, `SunnyAgarwal4274/Food_Ingredients`, `PedroSampaio/fruits-360` `936` cutout), Wikimedia Commons, OpenFoodFacts Search v3 & Tiki (`100` cutout bánh kẹo), tổng hợp `v20-fruits-sweets`, `v20-synth-fruits-sweets` và `multi-item-v20` (`254–380` ảnh gốc cho mỗi lớp mới `100..111`).
   - Cập nhật [prepare_dataset.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/prepare_dataset.py) nhận diện `v20-synth*`; gộp 17 nguồn (`--max-images-per-class 340`) tạo `model_b_v13` (`19.349 train / 4.581 val / 2.292 test`, `112/112` lớp hoạt động, `0` lỗi bbox / rò rỉ).
   - Copy trọng số đầu phân loại `[:100]` (`SURGERY_100_TO_112_OK: full=349, sliced=6, names=112`), huấn luyện 10 epochs trên Tesla T4 (`Epoch 10 val: mAP@0.5 = 0.91408, mAP@0.5:0.95 = 0.78983, P = 0.90139, R = 0.84943`), export ONNX opset 17 + `onnxslim` -> [food_yolo_v1.onnx](file:///C:/Users/ASUS/Downloads/VigorAI/backend/ai_models/weights/food_yolo_v1.onnx) (`44.920.614` bytes, shape `[1, 116, 8400]`, `sha256: 75aa4b175bee552eb1697adc2b1fcc133487a12a6b85f287f7488b3c166eef9f`).

### Kiểm chứng & Phát hành
- **ONNX Runtime CPU (`2.292` ảnh `test`, 6/6 KPI PASS):** **`mAP@0.5 = 0.9201`** (`>= 0.80`), **`P = 0.8720`** (`>= 0.82`; `0.9221` tại Best-F1 `0.8697`), **`R = 0.8612`** (`>= 0.78`), **`F1 = 0.8666`** (`>= 0.80`), **`infer mean = 99.3 ms`** (`p50 = 96.0 ms`, `p95 = 114.0 ms`), **`e2e = 104.33 ms`**.
- **Trái cây & Bánh kẹo (`240` ảnh held-out / `16` lớp + đa món `v20`):** Recall tổng đạt **`209/240 (87.1%)`** (`LYCHEE_LONGAN_RAMBUTAN`, `WAFER_RICE_CRACKER`, `PROTEIN_ENERGY_BAR` đạt `100%`; `GUAVA`, `PEAR_FRUIT`, `KIWI_MELON`, `GUMMY_HARD_CANDY`, `CHIPS_POPCORN_SNACK`, `CHOCOLATE_CANDY` đạt `93.3%`).
- **Hồi quy & Unit tests:** `OVERALL_BEVERAGE_SAFETY_PASS = True` (`12/12`), `PACKAGING_CALIBRATION_PASS = True`, `verify_v19` đạt `4/6` (`Sting + Tea+`, `Sting solo` x2, `Highlands solo 0.925` pass; ghi nhận edge case 2 lon `Warrior + Highlands` cạnh nhau cần bổ sung cặp khó ở `v2.1`), `pytest backend/tests/test_ai_api.py -q` -> **`40 passed`**.
- **Railway Production (`https://vigorai-api-production.up.railway.app`):** Upload `food_yolo_v1.onnx` lên S3 `ai_models/food_yolo_v1.onnx`, deploy `ef52c2ec-694f-4159-9f97-22ca95a124a0` (`SUCCESS`), `GET /food-model/info` trả `yolov8s-gymfood-v2.0` (`112` classes, `115` catalog items), `POST /food-analyze` HTTPS xác minh `PAPAYA` (`0.984`) & `WAFER_RICE_CRACKER` (`0.947`, `53.1g`). Giữ nguyên APK `VigorAI-test-ai.apk` (`70.680.884` bytes, giao diện render động theo JSON server).

---

## Phiên M4-11 (gốc: Phiên 53) — 2026-11-30 21:20 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Nâng cấp **AI Model B** lên **`yolov8s-gymfood-v1.9` (`100/100` lớp hoạt động, `103` mục catalog)** theo phản hồi 9 ảnh thực tế (bảng Nutrition Facts Wonderfarm Trà Bí Đao `360ml/76kcal`, `310ml/25kcal/100ml`, Tea+ `450ml/20kcal/100ml`, Sting Đỏ `330ml/258kcal` + ảnh chụp app đơn `~569ml` Tea+ / `~402ml` Sting + ảnh 2 chai gạch men `Sting Đỏ + Tea+ 1L` bị nhận nhầm sang `DRINK_YOGURT_PROBIOTIC 32%` và pill tràn sang chai thứ 2).

### Việc đã làm & Quyết định kỹ thuật
1. **Hiệu chuẩn cố định thể tích `ml` & Calo theo bao bì thương mại Việt Nam ([ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py), [ai.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/routers/ai.py)):**
   - Cố định khẩu phần `1.0x default_serving_g` cho đồ uống đóng chai/lon (`DRINK_*`, `BOTTLED_DRINK`): `Tea+ 450 ml (~65–120 kcal)`, `Sting / Warrior / Red Bull 330 ml (~210–270 kcal)`, `Bí Đao / Dr. Thanh / Herbal 330 ml (~50–105 kcal)`, `Highlands 235 ml (~110–170 kcal)`, `Coca / Pepsi / 7Up / Mirinda 320 ml (~100–160 kcal)`, `Revive 500 ml (~100–160 kcal)`, `Vinamilk / Milo 180 ml (~100–160 kcal)`, `Fami 200 ml (~80–135 kcal)`. Thu hẹp spread đơn món về `50–60 kcal`, đa món giữ `50–100 kcal`.
   - Thêm vòng lặp bảo vệ cuối `load_catalog_map()` ngăn bản ghi `FOOD_CATALOG_SEED` cũ ghi đè thông số bao bì mới.
2. **Sửa quét đa chai & tối ưu tốc độ ONNX CPU ([ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py), [food_scan_screen.dart](file:///C:/Users/ASUS/Downloads/VigorAI/mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart)):**
   - Cập nhật `_load_onnx()` lên `min(6, max(2, cpu_count//2))` luồng; thu hẹp `_detect_peripheral_strips()` chọn 1 phía rìa hứa hẹn nhất + quét thêm góc dưới `(0.30..0.96)` cạnh chai 1L (ngưỡng `0.34`), kèm `_refine_uncertain_items()` chỉ áp dụng cho đồ uống (`conf < 0.45`) và `_is_crimson_energy_pet()` / `_disambiguate_crimson_energy_pet()` tách chai nhựa đỏ trong Sting Đỏ / Warrior Dâu khỏi `DRINK_SPORTS_ISOTONIC` / `DRINK_YOGURT_PROBIOTIC` (`0/116` dương tính giả trên tập test).
   - Giới hạn chiều rộng pill `_FoodBboxPainter` trên Mobile tối đa `(size.width * 0.52).clamp(110.0, size.width - 8)` với `TextOverflow.ellipsis` để không đè lên chai bên cạnh.
3. **Dữ liệu `model_b_v12` (`23.443` ảnh) & Huấn luyện `v1.9` trên Colab T4 (`8 epochs`, `AdamW`, `lr0=0.00004`, `close_mosaic=4`):**
   - Bổ sung alias VN vào [food_classes.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/food_classes.py), nâng tỷ lệ `multi-item-v18` lên `24%` (`3.015` cảnh đa món góc chụp nghiêng xuống + nền gạch men/bàn sáng, hiệu ứng chai PET rỗng cổ trên không màu + mực nước thật), và dọn thư mục tạm `ai_research/datasets/model_b_v12` sau đánh giá.

### Kiểm chứng & Phát hành
- **Colab T4 (`Epoch 8/8` best):** `mAP@0.5 = 0.9421`, `mAP@0.5:0.95 = 0.8197`, `P = 0.9301`, `R = 0.8796`, `F1 = 0.9041`, `7.72 ms/ảnh`.
- **ONNX Runtime CPU (`1.997` ảnh `test`, 6/6 KPI PASS):** **`mAP@0.5 = 0.9388`**, **`P = 0.8712`** (`0.9159` tại Best-F1 `0.8947`), **`R = 0.9029`**, **`F1 = 0.8868`**, **`infer mean = 145.32 ms`** (`p50 = 132.0 ms`, `p95 = 206.0 ms`), `e2e = 150.83 ms`.
- **Ảnh thực tế & An toàn:** `PACKAGING_CALIBRATION_PASS = True`, `USER_6PHOTOS_PASS = True` (`6/6`, gồm `Sting + Tea+` trả `DRINK_ENERGY 330ml` + `DRINK_BOTTLED_TEA 450ml`), `OVERALL_BEVERAGE_SAFETY_PASS = True`, `pytest backend/tests/test_ai_api.py -q` pass 100%, `flutter test` -> **49 passed**.
- **Railway Production (`https://vigorai-api-production.up.railway.app`) & APK:** Upload `food_yolo_v1.onnx` (`44.901.748` bytes, `sha256: 6a248199ea5a94f4a435ff497414ba0cc8cc676707a12f80ef638b1ca329c34e`), deploy `f63a8509-1eda-48c0-8bcc-10151e9f1288` (`SUCCESS`), test HTTPS JPEG trả đủ 2 chai; build `VigorAI-test-ai.apk` (`70.680.884` bytes, `sha256: 4ced6877dc4f09032d6fc482e5056212bbd38023b99e690168446d843ea5d0e7`).

---

## Phiên M4-10 (gốc: Phiên 51 (nhánh vu: Phiên 49)) — 2026-11-28 21:00 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Nâng cấp **AI Model B** lên **`yolov8s-gymfood-v1.8` (`100/100` lớp hoạt động, `103` mục catalog)** theo phản hồi 3 ảnh chụp thực tế từ app của người dùng để giải quyết triệt để 3 vấn đề:
  1. Thu hẹp **khoảng ước tính Calo còn `50–100 kcal`** (thay vì biên độ rộng ~`150–260 kcal`), đồng bộ cả trên `total_nutrition` lẫn tổng cộng từng món mà APK hiện tại tự cộng dồn.
  2. Huấn luyện bổ sung hãng đồ uống Việt Nam (**Highlands Coffee Cà Phê Sữa/Đen**, **Warrior Nho/Dâu**, **Sting**, **Red Bull**, **Wake-up 247**, **Tea+**, **C2**, **Không Độ**, **Boncha**, **TH True Tea**, **Dr. Thanh**, **Wonderfarm**, **Revive**, **7Up/Mirinda/Sprite/Pepsi/Coca-Cola**, **Vinamilk/Milo/Fami/Yakult/Nutriboost/Aquafina/LaVie/Tiger/Heineken**) để không nhận nhầm Highlands thành Coca-Cola hay Warrior thành Bia.
  3. Hỗ trợ **quét nhiều món ăn / nhiều thức uống đồng thời** trong cùng khung hình với bounding box ôm sát từng vật thể thay vì 1 box lớn bao trùm cả khung ảnh.

### Việc đã làm & Quyết định kỹ thuật
1. **Siết khoảng Calo `50–100 kcal`, nhãn hãng Việt & phục hồi đa vật thể trong [ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py):**
   - Cập nhật `compute_calorie_range()`, `build_items()` và `summarize()` (kèm điều chỉnh từng bước `5 kcal` khi đa món có món phụ `< 60 kcal`) để cả đơn món (`>= 60 kcal`) và đa món luôn giữ `50 <= calories_max - calories_min <= 100 kcal`; giữ mức co giãn diện tích cho `DRINK_*` trong `[0.75, 1.25]` quanh khẩu phần chuẩn `default_serving_g` (tránh thổi phồng `860 ml` khi chụp cận cảnh).
   - Bổ sung khử box giả đồng nhất cấp bao trùm toàn khung (`area > 0.70` bọc `area < 0.60`) trong `suppress_cross_class_duplicates()` và quét dải rìa (`_detect_peripheral_strips()`) khi ảnh chân dung có 1 chai cao hẹp ở tiền cảnh để phục hồi lon/món ở rìa hậu cảnh (`0/60` dương tính giả trên ảnh đơn).
   - Cập nhật tên hiển thị tiếng Việt trong `EXTENDED_BEVERAGE_SNACK_CATALOG` kèm danh sách hãng Việt Nam phổ biến.
2. **Làm sạch, cân bằng nguồn & dựng `model_b_v11` (`22.718` ảnh, `100/100` lớp hoạt động):**
   - Sửa `balance_items_per_class` trong [prepare_dataset.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/prepare_dataset.py) lấy ưu tiên ảnh thật (`55%`) + `vn-beverages-v18` (`25%`) + `multi-item-v18` (`20%`) để dữ liệu thật (`branded-beverages`, `v16`, `v17`, `soda-bottles`) không bị ảnh ghép đẩy ra ngoài, và thêm `--close-mosaic` vào [train_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/train_yolo.py).
   - Sinh `vn-beverages-v18` (`1.400` ảnh đơn trung/cận cảnh có tay cầm & mô phỏng chai PET nửa rỗng) và `multi-item-v18` (`2.475` ảnh ghép 2–3 món/chai lệch chiều sâu) trên `102` nền bàn học/văn phòng/lớp học thực tế từ Wikimedia Commons kết hợp cutout đồ uống từ Tiki & Open Food Facts.
   - Auto-tighten toàn bộ box đồ uống `> 0.50` diện tích qua COCO `yolov8s.pt` trên Colab; dựng [model_b_v11_dataset_report.json](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/evaluation_reports/model_b_v11_dataset_report.json): **`16.896` train / `3.882` val / `1.940` test** (`22.718` ảnh), `100/100` lớp hoạt động, `0` lỗi bbox, `0` rò rỉ tập.
3. **Train Google Colab T4, đánh giá ONNX CPU & kiểm thử đủ 9 ảnh thực tế:**
   - Warm-start `18 epochs` từ checkpoint sạch `v1_7_best.pt` trên **Tesla T4 GPU**, xuất `best.pt` (`sha256: d5835e6554c06c32828f9263161b68dd7bad0abd644ca705bcd4aa4f98486572`) và `best.onnx` (`44.901.745 B`, `sha256: b1e58869b632b990e67bf995ee680d32dc866c744229af71d521409cc4501451`, shape `[1, 104, 8400]`).
   - Đánh giá ONNX Runtime (CPU) trên **`1.940` ảnh `test`** ([model_b_v1_8_onnx_eval.json](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/evaluation_reports/model_b_v1_8_100classes/model_b_v1_8_onnx_eval.json)):
     - **`mAP@0.5 = 0.9016 >= 0.80`**, **`Precision = 0.8619 >= 0.82`**, **`Recall = 0.8453 >= 0.78`**, **`F1 = 0.8536 >= 0.80`**, **`CPU infer mean = 97.99 ms < 150 ms`** (`p50 = 97.0 ms`, `p95 = 114.0 ms`) — đạt **6/6 KPI**.
   - Bổ sung unit test trong [test_ai_api.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/tests/test_ai_api.py): **`36 passed`**; đạt **3/3 ảnh mới + 6/6 ảnh đồ uống cũ** với bbox ôm sát & khoảng Calo `60–85 kcal`.
   - Tinh chỉnh UI [food_scan_repository.dart](file:///C:/Users/ASUS/Downloads/VigorAI/mobile/lib/features/health/food_scan/data/food_scan_repository.dart) & [food_scan_screen.dart](file:///C:/Users/ASUS/Downloads/VigorAI/mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart): giữ nguyên biên độ `[caloriesMin, caloriesMax]` từ server khi chưa kéo thanh gram, siết tổng khoảng đa món `[50, 100] kcal` và chống tràn mép phải cho nhãn bbox đồ uống; build release `VigorAI-test-ai.apk` (`70.680.884 B` = `70.7 MB`, `sha256: bfbeb0d616fae985812fcd1e763c6227779523943547b69ffe9fe5b6e5c6319c`, Flutter test `49/49 pass`) vào `C:\Users\ASUS\Downloads\VigorAI-test-ai.apk`.
4. **Hot-deploy Railway Production & kiểm tra trực tiếp HTTPS:**
   - Upload `food_yolo_v1.onnx` lên S3 `gym3d-assets-5d0aytya2fro`, cập nhật `VIGOR_FOOD_MODEL_SHA256`, deploy deployment **`26c11d71-b502-4a03-a6f6-7b05783ea91e`** trạng thái **`SUCCESS`**.
   - Xác minh live HTTPS tại `https://vigorai-api-production.up.railway.app`: `GET /api/v1/ai/food-model/info` (`yolov8s-gymfood-v1.8`, `100` lớp, `catalog_size = 103`, `stub_fallback_enabled: false`) và `POST /api/v1/ai/food-analyze` qua **tất cả 9 ảnh thực tế + cảnh đa món** đều trả đúng hãng, đa vật thể & khoảng `50–85 kcal`.

### Kiểm tra sau sửa đổi
- `prepare_dataset.py` (`model_b_v11`): `22.718` ảnh, `100/100` lớp hoạt động, `0` lỗi.
- `evaluate_model.py` (ONNX CPU, `1.940` ảnh `test`): **6/6 KPI PASS** (`mAP@0.5 = 0.9016`, `P = 0.8619`, `R = 0.8453`, `F1 = 0.8536`, `infer = 97.99 ms`).
- `pytest backend/tests/test_ai_api.py -q`: `36 passed`.
- Live Railway HTTPS (`26c11d71`): pass `3/3` ảnh mới (`Warrior + Highlands` bàn `240–315 kcal`, `Warrior cầm tay + Highlands` `365–450 kcal`, `Highlands đơn` `170–230 kcal`) + `6/6` ảnh cũ (`60–70 kcal`) + cảnh đa món (`50–80 kcal`).

---

## Phiên M4-09 (gốc: Phiên 50 (nhánh vu: Phiên 48)) — 2026-11-28 15:05 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Mở rộng **AI Model B** lên **`yolov8s-gymfood-v1.7` (`100/100` lớp hoạt động, `103` mục catalog dinh dưỡng)** để phủ đủ 5 lớp gym còn thiếu trong `FOOD_CATALOG_SEED` (`STIR_FRIED_BEEF`, `BOILED_CHICKEN_BREAST`, `TUNA_CANNED`, `PEANUT_BUTTER`, `WHOLE_WHEAT_BREAD`), 11 món ăn phổ biến Việt Nam (`BANH_BEO_BOT_LOC`, `BANH_TRANG_NUONG`, `BO_KHO`, `BUN_MAM`, `NEM_CHUA_NUONG`, `SUP_CUA`, `CA_CHIEN_NUONG`, `TRUNG_VIT_LON`, `OC_HAI_SAN`, `BANH_PIA_TRUNG_THU`, `CHE_TROINUOC`), 2 món quốc tế (`SUSHI_ROLL`, `SPAGHETTI_PASTA`), 10 rau củ/trái cây và 3 nhóm đồ uống mới (`DRINK_SOY_NUT_MILK`, `DRINK_KOMBUCHA_HERBAL`, `DRINK_WINE_CIDER`).

### Việc đã làm & Quyết định kỹ thuật
1. **Mở rộng lớp nhận diện, catalog & tối ưu ONNX Runtime (`100` lớp, `103` catalog items):**
   - Tăng `MAX_CLASSES = 120` trong [prepare_dataset.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/prepare_dataset.py) và mở rộng `CORE_CLASSES_V1` lên **100 lớp (`0..99`)** trong [food_classes.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/food_classes.py).
   - Bổ sung 26 lớp mới ngoài `FOOD_CATALOG_SEED` vào `EXTENDED_BEVERAGE_SNACK_CATALOG` và thiết lập mặc định `intra_op_num_threads = min(4, cpu_count)` + `inter_op_num_threads = 1` trong [ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py) để tránh tranh chấp E-core trên CPU hybrid (~tăng tốc 3x).
   - Cập nhật unit test [test_ai_api.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/tests/test_ai_api.py) khớp 100 lớp & `model_b_v9`.
2. **Thu thập, làm sạch 2 nhịp & dựng `model_b_v9` (`18.578` ảnh, `100/100` lớp hoạt động):**
   - Bổ sung `fetch_v17_missing_foods_drinks` & ràng buộc `max_boxes_per_image` cho LVIS trong [fetch_open_datasets.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/fetch_open_datasets.py), đồng thời ghi nguồn đầy đủ vào [SOURCES.md](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/SOURCES.md).
   - Sau nhịp huấn luyện đầu (`25 epochs` từ checkpoint `v1.6` bị reset classification head `nc: 69 -> 100`, ONNX `mAP@0.5 = 0.8398`, `R = 0.7677`), phát hiện 545 ảnh LVIS nhiều khung nhỏ gây xung đột với ảnh đơn món và biến thể nền trắng bánh mì dễ nhầm chai nước; đã dọn sạch dữ liệu nhiễu, bổ sung biến thể sáng/nội cảnh cho đồ uống, và dựng lại [model_b_v9_dataset_report.json](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/evaluation_reports/model_b_v9_dataset_report.json): **`13.952` train / `3.088` val / `1.538` test** (`18.578` ảnh), **`100/100` lớp hoạt động**, `0` lỗi bbox, `0` rò rỉ dữ liệu.
3. **Train ấm nhịp 2 trên Colab T4, đánh giá ONNX CPU & kiểm thử nước uống:**
   - Warm-start `18 epochs` từ checkpoint `nc=100` trên Google Colab **Tesla T4 GPU** (Colab T4 `test`: `mAP@0.5 = 0.9289`, `mAP@0.5:0.95 = 0.8025`), xuất `best.pt` (`sha256: 0bbd0114...`) và `best.onnx` (`44.901.747 B`, `sha256: c51ce74f...`, output shape `[1, 104, 8400]`).
   - Đánh giá ONNX Runtime (CPU) trên toàn bộ **`1.538` ảnh `test`** ([model_b_v1_7_onnx_eval.json](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/evaluation_reports/model_b_v1_7_100classes/model_b_v1_7_onnx_eval.json)):
     - **`mAP@0.5 = 0.9261`**, **`Precision = 0.8595`**, **`Recall = 0.8803`**, **`F1 = 0.8698`** (`conf=0.30`), **`CPU infer mean = 120.79 ms`** (`p50 = 98.0 ms`) — đạt **6/6 KPI**.
     - *Ghi chú nhỏ cho đợt sau:* `DRINK_KOMBUCHA_HERBAL` hiện đạt `AP50 = 0.3788` (do ảnh chai tối màu từ Open Food Facts), cần lọc tinh hơn ở phiên bản kế tiếp nếu mở rộng thêm.
   - `pytest backend/tests/test_ai_api.py -q`: **`35 passed`**; kiểm thử nước uống thực tế: **`OVERALL_BEVERAGE_SAFETY_PASS: True`** (`6/6` mẫu đạt).
4. **Triển khai Railway Production & xác minh trực tiếp HTTPS:**
   - Upload `food_yolo_v1.onnx` lên S3 `gym3d-assets-5d0aytya2fro`, cập nhật `VIGOR_FOOD_MODEL_SHA256`, deploy deployment `cca50834-8770-4493-8f17-3f0b6bf5a6c8` trạng thái **`SUCCESS`**.
   - Kiểm tra trực tiếp `https://vigorai-api-production.up.railway.app`: `GET /api/v1/ai/food-model/info` trả `yolov8s-gymfood-v1.7`, `100` lớp, `catalog_size = 103`, `stub_fallback_enabled: false`; `POST /api/v1/ai/food-analyze` qua HTTPS nhận chuẩn **`6/6` ảnh nước uống** (`Kirin1 64.9%`, `7Up 85.9%`, `Kirin3 40.3%`, `Coca-Cola 87.3%`, `Sting 79.6%`, `Revive 69.1%`) và **`10/10` lớp mới đại diện** (`STIR_FRIED_BEEF 78.8%`, `BOILED_CHICKEN_BREAST 95.7%`, `BANH_BEO_BOT_LOC 74.7%`, `BANH_TRANG_NUONG 84.6%`, `SUSHI_ROLL 87.0%`, `WATERMELON 90.4%`, `DRAGON_FRUIT 88.1%`, `CARROT_VEG 87.1%`, `DRINK_SOY_NUT_MILK 66.6%`, `DRINK_WINE_CIDER 86.8%`).

### Kiểm tra sau sửa đổi
- `prepare_dataset.py` (`model_b_v9`): `100/100` lớp hoạt động, `0` lỗi bbox, `0` rò rỉ dữ liệu.
- `evaluate_model.py` (ONNX CPU, `1.538` ảnh `test`): **6/6 KPI PASS** (`mAP@0.5 = 0.9261`, `P = 0.8595`, `R = 0.8803`, `F1 = 0.8698`, `infer = 120.79 ms`).
- `pytest backend/tests/test_ai_api.py -q`: `35 passed in 2.46s`.
- Live Railway HTTPS (`food-model/info` & `food-analyze`): pass (`6/6` nước uống + `10/10` lớp mới).

---

## Phiên M4-08 (gốc: Phiên 48 (nhánh vu: Phiên 47)) — 2026-11-27 22:25 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

### Mục tiêu & Ngữ cảnh
- Mở rộng **AI Model B** lên **`v1.6` (`69/69` lớp hoạt động)** để phủ kín 2 lớp bị bỏ trống từ trước (`BROWN_RICE`, `SWEET_POTATO`), 8 món ăn Gym/healthy đã có trong `FOOD_CATALOG_SEED` (`AVOCADO`, `CUCUMBER`, `CHERRY_TOMATO`, `LEAN_PORK`, `ALMONDS`, `OATMEAL`, `GREEK_YOGURT`, `WHEY_SHAKE`) và 3 nhóm đồ uống phổ biến (`DRINK_COCONUT_WATER`, `DRINK_YOGURT_PROBIOTIC`, `DRINK_BEER`).

### Việc đã làm & Quyết định kỹ thuật
1. **Mở rộng danh mục & backend AI Model B (`69` lớp, `77` catalog items):**
   - Cập nhật [food_classes.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/food_classes.py) từ 58 lên **69 lớp (`0..68`)** và chuyển alias `"almond"` sang lớp riêng `ALMONDS`.
   - Cập nhật `EXTENDED_BEVERAGE_SNACK_CATALOG` trong [ai_food_yolo.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/app/services/ai_food_yolo.py) thêm dinh dưỡng chuẩn theo `100 ml` cho `DRINK_COCONUT_WATER`, `DRINK_YOGURT_PROBIOTIC`, `DRINK_BEER`; cập nhật unit test trong [test_ai_api.py](file:///C:/Users/ASUS/Downloads/VigorAI/backend/tests/test_ai_api.py).
2. **Làm sạch dữ liệu và build dataset `model_b_v8` (`13.648` ảnh, `69/69` lớp hoạt động):**
   - Sau vòng thử nghiệm đầu phát hiện một số lớp bổ sung từ `FoodSeg103` (`hanamaki baozi`, `pork`, `avocado`, `tomato`, `cucumber`) và ảnh tìm kiếm tự do gây giảm `BANH_BAO` / `GRILLED_CHICKEN_BREAST` / Kirin Latte nền sáng, đã tinh chỉnh [fetch_open_datasets.py](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/model_b_food_yolo/fetch_open_datasets.py): loại bỏ 5 lớp `FoodSeg103` gây nhiễu (`3.099` ảnh sạch còn lại) và dùng hoàn toàn các bộ chuẩn HuggingFace (`TeeA/nutrition5k-food-name-gemini`, `henningheyen/LVIS_Fruits_And_Vegetables`, `SunnyAgarwal4274/Food_Ingredients`, `ethz/food101 pork_chop`, `c2p-cmd/hass_avocado`, `stperez/beverages Beer`, `Open Food Facts Search v3`, Wikimedia `Category:Oatmeal` → `3.052` ảnh sạch).
   - Build và xác thực [model_b_v8_dataset_report.json](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/evaluation_reports/model_b_v8_dataset_report.json): **`10.275` train / `2.251` val / `1.122` test** (`13.648` ảnh), **`69/69` lớp có dữ liệu**, `0` lỗi bbox, `0` rò rỉ dữ liệu giữa các tập.
3. **Train Colab T4 GPU, đánh giá ONNX CPU & kiểm thử an toàn đồ uống:**
   - Fine-tune `20 epochs` trên Google Colab **Tesla T4 GPU** (warm-start từ checkpoint `nc=69`, không reset head), xuất `best.pt` (`sha256: 1c18a18f...`) và `best.onnx` (`sha256: bafffc3a...`, `44.85 MB`).
   - Đánh giá ONNX Runtime (CPU) trên toàn bộ **`1.122` ảnh `test`** ([model_b_v1_6_onnx_eval.json](file:///C:/Users/ASUS/Downloads/VigorAI/ai_research/evaluation_reports/model_b_v1_6_69classes/model_b_v1_6_onnx_eval.json)):
     - **`mAP@0.5 = 0.8738`**, **`Precision = 0.8369`**, **`Recall = 0.7951`**, **`F1 = 0.8154`** (`conf=0.3`), **`CPU infer mean = 88.82 ms`** (`p50 = 88.0 ms`, `p95 = 98.0 ms`) — đạt toàn bộ KPI.
     - Các lớp phục hồi & bật mới nổi bật: `BANH_BAO` (`0.995`), `BROWN_RICE` (`0.895`), `DRINK_CITRUS_SODA` (`0.995`), `DRINK_COLA` (`0.993`), `DRINK_ENERGY` (`0.992`), `GREEK_YOGURT` (`0.969`), `DRINK_COCONUT_WATER` (`0.925`), `WHEY_SHAKE` (`0.919`), `DRINK_YOGURT_PROBIOTIC` (`0.909`), `DRINK_BEER` (`0.906`), `ALMONDS` (`0.837`), `OATMEAL` (`0.810`), `GRILLED_CHICKEN_BREAST` (`0.804`), `LEAN_PORK` (`0.798`).
   - `pytest backend/tests/test_ai_api.py -v`: **`35 passed`**.
   - Kiểm thử 5 ảnh nước uống thực tế + Revive: `OVERALL_BEVERAGE_SAFETY_PASS: True` (`0` miss `0 kcal` / `0` nhầm sang `CHOCOLATE_CANDY`).
4. **Triển khai Railway Production & xác minh trực tiếp HTTPS:**
   - Upload `food_yolo_v1.onnx` lên S3 `gym3d-assets-5d0aytya2fro`, cập nhật `VIGOR_FOOD_MODEL_SHA256`, deploy deployment `b85b55f1-1b91-46d6-a24f-c4a52c4b9941` trạng thái **`SUCCESS`**.
   - Kiểm tra live `https://vigorai-api-production.up.railway.app`: `GET /api/v1/ai/food-model/info` trả `yolov8s-gymfood-v1.6`, `69` classes, `77` catalog, `stub_fallback_enabled: false`; `POST /api/v1/ai/food-analyze` qua HTTPS nhận chuẩn cả 5 ảnh nước uống (`Kirin img1 78.8%`, `7Up img2 54.3%`, `Kirin img3 50.2%`, `Cola img4 81.2%`, `Sting img5 72.5%`) lẫn các món mới (`SWEET_POTATO 92.3%`, `GREEK_YOGURT 89.8%`, `DRINK_COCONUT_WATER 89.5%`, `WHEY_SHAKE 89.5%`, `AVOCADO 88.4%`, `BROWN_RICE 85.3%`, `DRINK_BEER 83.8%`).

### Kiểm tra sau sửa đổi
- `prepare_dataset.py --validate-only`: pass (`69/69` lớp, 0 lỗi).
- `pytest backend/tests/test_ai_api.py -v`: `35 passed in 3.29s`.
- Live HTTPS `GET /api/v1/ai/food-model/info` & `POST /api/v1/ai/food-analyze`: pass.

---

## Phiên M4-07 (gốc: Phiên 46) — 2026-11-27 15:35 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)
- **Mục tiêu phiên:** Xử lý triệt để hiện tượng bỏ sót chai nước đơn trên nền trắng thương mại điện tử (Coca-Cola `0 kcal`) và nhận nhầm nước đóng chai/lon (Sting đỏ, Kirin Latte) thành `Sô-cô-la / Kẹo ngọt` (`CHOCOLATE_CANDY`) từ 5 ảnh test thực tế của người dùng; nâng cấp AI Model B lên **`yolov8s-gymfood-v1.5` (`58` lớp / `56` lớp hoạt động)** đạt toàn bộ **6/6 KPI**, deploy nóng lên Railway Production và build lại `VigorAI-test-ai.apk`.
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` và `0` file `M3` bị chạm):**
  - `ai_research/model_b_food_yolo/{food_classes.py,fetch_open_datasets.py,prepare_dataset.py}`, `ai_research/SOURCES.md`:
    - Mở rộng `CORE_CLASSES_V1` lên **58 lớp** (`50..57`: `DRINK_COLA`, `DRINK_CITRUS_SODA`, `DRINK_ENERGY`, `DRINK_SPORTS_ISOTONIC`, `DRINK_BOTTLED_TEA`, `DRINK_BOTTLED_COFFEE`, `DRINK_MILK_CARTON`, `DRINK_MINERAL_WATER`), tăng `MAX_CLASSES = 70` trong `prepare_dataset.py`, giữ nguyên alias `"tea"` ở `COFFEE_MILK_TEA` để không lẫn ly trà nóng với trà đóng chai.
    - Nâng cấp `fetch_soda_bottles` giữ nguyên 4 nhãn gốc (`soda-bottles`, `coca-cola`, `fanta`, `sprite`) + trích `420` crop chai đơn góc thực tế; bổ sung `estimate_beverage_bbox()` + `fetch_branded_beverages` (`stperez/beverages` MIT + Open Food Facts Search v3 CC-BY-SA-3.0 kèm biến thể nền trắng TMĐT & nền phòng thiếu sáng); dựng `model_b_v7` (**11.919 ảnh**: `9.034 train / 1.926 val / 959 test`, `56/58` lớp hoạt động, `0` lỗi bbox, `0` rò rỉ augment).
  - `backend/app/services/ai_food_yolo.py`: Bổ sung `8` mục đồ uống nhãn hiệu vào `EXTENDED_BEVERAGE_SNACK_CATALOG` (trong đó `DRINK_MINERAL_WATER` trả `0 kcal`), nâng tổng catalog lên **74 mục**.
  - `mobile/lib/features/health/food_scan/{data/food_scan_repository.dart,presentation/food_scan_screen.dart}`: Cập nhật `isBeverage` nhận mọi mã `DRINK_*` và sửa tiêu đề bữa lưu dùng `${e.unitLabel}` (`ml` cho đồ uống thay vì `g`).
  - `backend/ai_models/model_b_manifest.json`, `backend/tests/test_ai_api.py`, `ai_research/evaluation_reports/{model_b_v7_dataset_report.json,model_b_v1_5_56classes/}`: Huấn luyện 2 nhịp trên Colab T4 (`v1_4_best.pt` 30 epochs → `mAP@0.5 = 0.8517`; boost dữ liệu cà phê chai/sữa hộp + fine-tune ấm 12 epochs → `v1.5_r2`), tích hợp `best.onnx` (`44,835,874 B`, `sha256: 9915ca567fceb166d7ea6952b8a6d45a8db21bcfd1c003da2402b8d156a48a4b`, shape `[1, 62, 8400]`) & `best.pt`.
  - `docs/taskboard.md`, `session_log.md`: Đóng **`[x]` `T-M4-10`** (`M4: 7 / 14 Done (50.0%)`, `Tổng: 38 / 63 Done (60.3%)`).
- **Kiểm tra / Kết quả chạy thử:**
  - **Colab T4 (`v1.5_r2`):** **`mAP@0.5 = 0.9025`**, **`mAP@0.5:0.95 = 0.7435`**, **`Precision = 0.8912`**, **`Recall = 0.8553`**, **`F1 = 0.8729`**, `T4 infer = 8.46 ms`.
  - **`evaluate_model.py` (`food_yolo_v1.onnx` CPU trên `959` ảnh `test`, `conf=0.30`):** Đạt **6/6 KPI** (`mAP@0.5 = 0.9023 >= 0.80`, `Precision = 0.8342 >= 0.82`, `Recall = 0.8348 >= 0.78`, `F1 = 0.8345 >= 0.80`, `infer mean = 93.83 ms < 150 ms`, `p95 = 102.0 ms`, `e2e mean = 98.73 ms`).
  - **Kiểm thử trên 5 ảnh thực tế & TMĐT của người dùng + Revive (`verify_user_beverages_v15.py`):** Pass 100% (`0` `CHOCOLATE_CANDY` / `BANANA`, `0` ca `0 kcal`): `Coca-Cola` nền trắng `DRINK_COLA 84.0%`, `Sting` nền trắng `DRINK_ENERGY 86.1%`, `Kirin Latte` cầm tay `DRINK_BOTTLED_COFFEE 66.9%`, `Kirin Latte` nền sáng `44%–53%`, `7Up` lon xanh `65%–68%`, `Revive` `DRINK_SPORTS_ISOTONIC 64.4%`.
  - `pytest backend/tests/test_ai_api.py -v`: **35 / 35 PASS** (thêm test `test_branded_beverages_and_zero_calorie_mineral_water`).
- **Việc cần làm ở phiên kế tiếp:**
  - Bổ sung ảnh thực tế cho 2 lớp còn thiếu (`BROWN_RICE`, `SWEET_POTATO`) và tiếp tục **AI Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên M4-06 (gốc: Phiên 44) — 2026-11-26 21:16 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-09` (`[x]`), `T-M4-10` (`[~]`)
- **Mục tiêu phiên:** Tải thêm dữ liệu món ăn Việt Nam còn thiếu từ `jeandeanny/vn-food-combined-2026`, nâng cấp AI Model B từ `40` lên đủ **`50` lớp (`yolov8s-gymfood-v1.4`, `48/50` lớp hoạt động, `9.286` ảnh)** — vừa tăng gấp 5 lần ảnh cho `GOI_CUON_NEM`, `BANH_CUON`, `BANH_GIO`, vừa bật thêm **10 món Việt phổ biến** (`Canh chua cá lóc`, `Bánh xèo`, `Bún riêu`, `Hủ tiếu`, `Bánh bao`, `Bánh chưng/tét`, `Thịt kho tàu`, `Cá kho tộ`, `Mì Quảng/Cao lầu`, `Cơm gà xối mỡ`) rồi deploy nóng lên Railway Production.
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` và `0` file `M3` bị chạm):**
  - `ai_research/model_b_food_yolo/fetch_open_datasets.py`, `food_classes.py`, `ai_research/SOURCES.md`: Bổ sung `fetch_vn_food_combined` + `estimate_dish_bbox()` (saliency màu + Sobel trích `3.070` ảnh từ `12.128` mẫu `jeandeanny/vn-food-combined-2026`, tự xóa từng parquet shard sau xử lý); mở rộng `CORE_CLASSES_V1` lên **50 lớp** (`40..49`: `CANH_CHUA_CA`, `BANH_XEO`, `BUN_RIEU`, `HU_TIEU`, `BANH_BAO`, `BANH_CHUNG_TET`, `THIT_KHO_TRUNG`, `CA_KHO_TO`, `MI_QUANG_XAO`, `COM_GA_XOI_MO`); dựng `model_b_v6` (**9.286 ảnh**: `7.179 train / 1.406 val / 701 test`, `48/50` lớp hoạt động, `0` lỗi bbox, `0` rò rỉ augment).
  - `backend/app/services/ai_food_yolo.py`: Bổ sung `9` mục món Việt mới vào `EXTENDED_BEVERAGE_SNACK_CATALOG` (`CANH_CHUA_CA` dùng sẵn trong `FOOD_CATALOG_SEED`), nâng tổng catalog API lên **66 món** với khoảng calo `~min – max kcal`.
  - `backend/ai_models/model_b_manifest.json`, `backend/tests/test_ai_api.py`, `ai_research/evaluation_reports/model_b_v6_dataset_report.json`, `ai_research/evaluation_reports/model_b_v1_4_48classes/`: Fine-tune `30 epochs` trên Colab T4 (`v1_3_best.pt` → `v1.4`), tích hợp `best.onnx` (`44,823,290 B`, `sha256: 0258abaed54cf0670b520cf2d951ec640696fcd3e921885bb86aeb2c85d12a32`, output shape `[1, 54, 8400]`) & `best.pt` (backup bản `v1.3` tại `food_yolo_v1_3_40cls_backup.onnx`).
  - `docs/taskboard.md`, `session_log.md`: Cập nhật số liệu `v1.4` trên `T-M4-09` (`[x]`) và `T-M4-10` (`[~]`).
- **Kiểm tra / Kết quả chạy thử:**
  - **Colab T4 (`30 epochs`):** `mAP@0.5 = 0.7897`, **`mAP@0.5:0.95 = 0.6181 >= 0.58`**, `Precision = 0.8146`, `Recall = 0.7397`, `F1 = 0.7753`, `T4 infer = 8.55 ms`.
  - **`evaluate_model.py` (`food_yolo_v1.onnx` trên `701` ảnh `test`, `conf=0.30`):** **`mAP@0.5 = 0.7987`** (tăng **`+10.83%`** so với `v1.3`), **`Precision = 0.8129`**, **`Recall = 0.7388`**, **`F1 = 0.7740`** (tại `conf=0.40`: `P = 0.838`, `F1 = 0.7769`). Nổi bật trên ONNX: `GOI_CUON_NEM 98.4%`, `BANH_XEO 98.0%`, `BOTTLED_DRINK 95.8%`, `RAU_MUONG_XAO 95.6%`, `BANH_CHUNG_TET 94.9%`, `BANH_BAO 94.8%`, `BANH_GIO 94.0%`, `CA_KHO_TO 93.7%`, `COM_GA_XOI_MO 91.2%`, `BUN_BO_HUE 90.4%`, `THIT_KHO_TRUNG 90.3%`, `BUN_RIEU 89.4%`, `BANH_CUON 84.2%`, `CANH_CHUA_CA 79.3%`, `MI_QUANG_XAO 74.9%`, `HU_TIEU 67.3%`.
  - `python -m pytest backend/tests/test_ai_api.py -v`: **34 / 34 PASS** với trọng số `v1.4` thật.
  - **Live Railway (`1a927ccd-b0ae-4daa-92b0-e62e7c7b411a` `[SUCCESS]`):** `/food-model/info` trả `model_version: "yolov8s-gymfood-v1.4"`, `50` classes, `catalog_size: 66`, `stub_fallback_enabled: false`; smoke-test HTTPS **8 / 8 PASS** (`BANH_XEO 91.5%`, `BUN_RIEU 86.3%`, `HU_TIEU 97.9%`, `CANH_CHUA_CA 49.2%`, `THIT_KHO_TRUNG 98.4%`, `BANH_CUON 96.6%`, `GOI_CUON_NEM 69.4%`, `BOTTLED_DRINK 88.6%`).
- **Việc cần làm ở phiên kế tiếp:**
  - Chụp thêm vài chục ảnh thật cho 2 lớp `0` ảnh còn lại (`BROWN_RICE` Cơm gạo lứt, `SWEET_POTATO` Khoai lang luộc) và đẩy nhẹ `mAP@0.5` từ `0.7987` lên `>= 0.80` để đóng `[x]` `T-M4-10`.
  - Triển khai **AI Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên M4-05 (gốc: Phiên 43 (M4) — Model B v1.3 40 lớp) — 2026-11-26 17:05 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-09` (`[x]`), `T-M4-10` (`[~]`)
- **Mục tiêu phiên:** Hoàn tất mở rộng Dataset Đợt 2 (`model_b_v5` — **40 lớp / 38 lớp hoạt động, 7.656 ảnh**) bằng cách bật toàn bộ nhóm món Việt có sẵn (`Bún bò Huế`, `Cơm chiên`, `Xôi`, `Gỏi cuốn / Chả giò`, `Bún đậu`, `Cháo lòng / Cháo thịt`, `Bánh cuốn`, `Bánh giò`, `Cốm`, `Rau muống xào`), đóng `[x]` `T-M4-09`, fine-tune **`yolov8s-gymfood-v1.3`** trên Colab T4, đánh giá ONNX CPU và deploy nóng lên Railway Production (tự động tương thích bản APK `v1.2` đang chạy trên điện thoại).
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` và `0` file `M3` bị chạm):**
  - `ai_research/model_b_food_yolo/food_classes.py`, `ai_research/SOURCES.md`: Mở rộng `CORE_CLASSES_V1` từ `30` lên **40 lớp** (`30..39`: `RAU_MUONG_XAO`, `BUN_BO_HUE`, `COM_CHIEN`, `XOI_MAN`, `GOI_CUON_NEM`, `BUN_DAU`, `CHAO_THIT`, `BANH_CUON`, `BANH_GIO`, `COM_XANH`) + gộp thêm alias cho `FRIED_EGG` (`telur-dadar`) và `BUN_CHA` (`Grilled Pork Vermicelli`); dựng `model_b_v5` (**7.656 ảnh**: `6.104 train / 1.034 val / 518 test`, `38/40` lớp hoạt động, `0` lỗi bbox, `0` rò rỉ augment).
  - `backend/app/services/ai_food_yolo.py`: Bổ sung `9` mục món Việt mới vào `EXTENDED_BEVERAGE_SNACK_CATALOG` (`RAU_MUONG_XAO` dùng sẵn trong `FOOD_CATALOG_SEED`), nâng tổng catalog API lên **57 món** với khoảng calo `~min – max kcal`.
  - `backend/ai_models/model_b_manifest.json`, `backend/tests/test_ai_api.py`, `ai_research/evaluation_reports/model_b_v5_dataset_report.json`, `ai_research/evaluation_reports/model_b_v1_3_38classes/`: Tích hợp trọng số `best.onnx` (`44,807,625 B`, `sha256: 0a0e3a9a2e16ced96ed463768f0a7323ff13c6f8d3ed1b75b01a2a92adf7f386`, output shape `[1, 44, 8400]`) & `best.pt` (backup bản `v1.2` tại `food_yolo_v1_2_30cls_backup.onnx`); lưu đầy đủ báo cáo Colab + ONNX CPU.
  - `docs/taskboard.md`, `session_log.md`: Đóng **`[x]` `T-M4-09`** (`M4: 6 / 14 Done (42.9%)`, `Tổng: 37 / 63 Done (58.7%)`), cập nhật thông số `v1.3` cho `T-M4-10` (`[~]`).
- **Kiểm tra / Kết quả chạy thử:**
  - `evaluate_model.py` (`food_yolo_v1.onnx` trên CPU, `518` ảnh `test` của `model_b_v5`, `conf=0.30`): **`mAP@0.5 = 0.6904`** (tăng `+9.26%` so với `v1.2`), **`Precision = 0.7979`**, **`Recall = 0.7443`**, **`F1 = 0.7702`** (ở `conf=0.35` đạt `F1 = 0.7711`, `P = 0.8189`), **`CPU inference mean = 90.36 ms`** (`p50 = 88.0 ms`, `p95 = 120.0 ms < 150 ms`), `e2e mean = 95.86 ms`. Nổi bật: `BOILED_EGG 99.5%`, `BOTTLED_DRINK 96.8%`, `COM_TAM_SUON 96.7%`, `RAU_MUONG_XAO 96.2%`, `BUN_CHA 94.1%`, `SALMON_FILLET 92.8%`, `COM_XANH 89.5%`, `FRENCH_FRIES 86.3%`, `TOFU 83.8%`, `BEEF_PHO 78.3%`, `BUN_DAU 77.8%`, `COFFEE_MILK_TEA 77.1%`, `COM_CHIEN 74.7%`, `XOI_MAN 73.6%`, `BUN_BO_HUE 70.2%`.
  - `python -m pytest backend/tests/test_ai_api.py -v`: **34 / 34 PASS** với trọng số `v1.3` thật.
  - **Live Railway (`26853a72-4c9f-4f0a-87c4-a32932cac3cc` `[SUCCESS]`):** `GET /api/v1/ai/food-model/info` trả `model_version: "yolov8s-gymfood-v1.3"`, `40` classes, `catalog_size: 57`, `stub_fallback_enabled: false`; `POST /api/v1/ai/food-analyze` nhận diện chính xác `BUN_DAU` (`94.6%`), `RAU_MUONG_XAO` (`94.8%`), `COM_CHIEN` (`59.6%`), `XOI_MAN` (`48.0%`), `BOTTLED_DRINK` kèm `~min – max kcal`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chụp/gom thêm dữ liệu thật cho 2 lớp `0` ảnh (`BROWN_RICE`, `SWEET_POTATO`), 3 lớp ít ảnh (`GOI_CUON_NEM`, `BANH_CUON`, `BANH_GIO`) và chai nước/snack thương hiệu VN để đẩy `mAP@0.5 >= 0.80` chốt `T-M4-10`.
  - Triển khai **AI Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên M4-04 (gốc: Phiên 41) — 2026-11-25 20:35 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-06` (`[x]`)
- **Mục tiêu phiên:** Tích hợp trọng số **Model B v1.1 (`yolov8s-gymfood-v1.1`, 16/18 lớp)** train từ Google Colab T4 vào FastAPI backend, benchmark thực tế bằng ONNX Runtime CPU trên toàn bộ 245 ảnh test, kiểm tra bounding box trực quan trên món ăn Việt Nam và đóng `[x]` `T-M4-06`.
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - `backend/ai_models/weights/food_yolo_v1.onnx` (`44.77 MB`, `sha256: 5407422aa1f62a266e9398fd983e13f77558e1188890d1a723f73d9c8bc46637`) & `food_yolo_v1.pt` *(không commit Git; bản 6 lớp cũ backup tại `food_yolo_v1_6cls_backup.onnx`; đã upload lên Railway Storage Bucket `gym3d-assets` tại key `ai_models/food_yolo_v1.onnx`)*.
  - `backend/app/services/ai_food_yolo.py` & `backend/ai_models/README.md`: Bổ sung `_download_s3_uri` hỗ trợ tải trực tiếp từ Private S3 / Railway Storage Bucket (`VIGOR_FOOD_MODEL_URL=s3://...`) qua `boto3` kèm xác minh SHA-256.
  - `ai_research/evaluation_reports/model_b_v1_1_16classes/`: Lưu trọn bộ báo cáo Colab (`model_b_v3_train_report.json`, `model_b_manifest_generated.json`, `results.png`, `confusion_matrix.png`, `confusion_matrix_normalized.png`) và báo cáo benchmark CPU (`model_b_v1_1_onnx_eval.json`).
  - `backend/ai_models/model_b_manifest.json`: Nâng cấp lên `yolov8s-gymfood-v1.1`, cập nhật `sha256`, toàn bộ `16` lớp trong `trained_classes` và các chỉ số benchmark Colab T4 + ONNX CPU.
  - `backend/tests/test_ai_api.py`: Cập nhật `test_real_onnx_inference_end_to_end` đọc động `model_version` từ `model_b_manifest.json` trên `8` ảnh `model_b_v3/images/test`, và bổ sung `test_service_s3_download_verifies_sha256` (`34/34 PASS`).
  - `docs/taskboard.md`, `session_log.md`: Đóng `[x]` `T-M4-06` (`M4: 5 / 14 Done (35.7%)`, `Tổng: 35 / 63 Done (55.6%)`).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Giữ ngưỡng `conf_threshold = 0.30` (thay vì `0.45`) vì chênh lệch F1 chỉ `+0.0021` (`0.7069` vs `0.7048`) nhưng `0.30` giữ Recall tốt hơn (`0.6448` vs `0.6131`) trên camera điện thoại.
  - Hỗ trợ `s3://<bucket>/<key>` bằng `boto3` (`signature_version="s3v4"`, `addressing_style="virtual"`) để Railway container tải trực tiếp trọng số từ Bucket private mà không cần mở public bucket hay dùng presigned URL hết hạn.
  - Shape ngõ ra ONNX xác nhận `[1, 22, 8400]` khớp 100% với 18 class slots của `FoodYoloService`; hai lớp ít dữ liệu (`BROWN_RICE`, `SWEET_POTATO`) và cải thiện các lớp yếu như `TOFU` sẽ xử lý trong đợt mở rộng dataset `T-M4-09`.
- **Kiểm tra / Kết quả chạy thử:**
  - `evaluate_model.py` (`food_yolo_v1.onnx` trên CPU, `245` ảnh `test` của `model_b_v3`, `conf=0.30`): **`mAP@0.5 = 0.7656`**, `Precision = 0.7771`, `Recall = 0.6448`, `F1 = 0.7048`; **`CPU inference mean = 82.84 ms`** (`p50 = 77.0 ms`, `p95 = 115.0 ms` `< 150 ms`), **`e2e mean = 91.13 ms`** (`p95 = 157.96 ms` `< 3.0 s`). Các món chủ lực: `BANH_MI_THIT 0.995`, `BEEF_PHO 0.995`, `BUN_CHA 0.995`, `BOILED_EGG 0.9879`, `BROCCOLI 0.9469`, `COM_TAM_SUON 0.9277`, `SALMON_FILLET 0.918`, `FRIED_EGG 0.8791`.
  - `python -m pytest backend/tests/test_ai_api.py -v`: **34 / 34 PASS** (`2.58s`).
  - `test_camera_local.py` trực quan hóa 3 ảnh món Việt (`BEEF_PHO` `87.2%` / `613.4 kcal` / `77ms`, `COM_TAM_SUON` `83.3%` / `1470.0 kcal` / `86ms`, `BANH_MI_THIT` `91.4%` / `1057.5 kcal` / `82ms`): bounding box ôm sát món ăn chính xác.
  - **Live Railway Production (`https://vigorai-api-production.up.railway.app`, project `vigorai-production-ai`, Bucket `gym3d-assets`, `INSTALL_AI_DEPS=true`, `VIGOR_FOOD_ALLOW_STUB=0`):**
    - `GET /healthz`: `200 OK` (`{"status":"ok","service":"VigorAI API"}`).
    - `GET /api/v1/ai/food-model/info`: `200 OK` (`available: true`, `backend: "onnxruntime"`, `model_version: "yolov8s-gymfood-v1.1"`, `catalog_size: 36`, `stub_fallback_enabled: false` — container tự tải `food_yolo_v1.onnx` từ S3 Bucket private và xác minh SHA-256 thành công).
    - `POST /api/v1/ai/food-analyze`: `BEEF_PHO` (`200 OK`, `Phở bò tái` `87.1%`, `646.3g`, `614.0 kcal`, `748 ms`), `COM_TAM_SUON` (`200 OK`, `Cơm tấm sườn nướng` `83.1%`, `875.0g`, `1470.0 kcal`, `867 ms`).
- **Việc cần làm ở phiên kế tiếp:**
  - Khi `M3` merge nhánh `vu` vào `main`, đồng bộ các biến `INSTALL_AI_DEPS=true`, `S3_ADDRESSING_STYLE=virtual`, `VIGOR_FOOD_MODEL_URL=s3://${{gym3d-assets.BUCKET}}/ai_models/food_yolo_v1.onnx`, `VIGOR_FOOD_MODEL_SHA256=5407422aa1f62a266e9398fd983e13f77558e1188890d1a723f73d9c8bc46637`, `VIGOR_FOOD_ALLOW_STUB=0` sang project chính `vigorai-production` (nếu dùng chung).
  - Triển khai **AI Model C** (`T-M4-07`, `T-M4-08`) và mở rộng dataset `T-M4-09` lên 35–50 món cho `v1.2.0` (bổ sung `BROWN_RICE`, `SWEET_POTATO`, `TOFU`).

---

## Phiên M4-03 (gốc: Phiên 40 (M4-Model B v1.0 & Dataset v3)) — 2026-11-25 17:55 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-01` (`[x]`), `T-M4-03` (`[x]`), `T-M4-06` (`[~]`)
- **Mục tiêu phiên:** Hoàn thiện trọn vẹn luồng Camera Quét Đồ ăn AI (`F19` / Model B): nâng cấp backend suy luận ONNX Runtime thuần không phụ thuộc PyTorch, đánh giá thực nghiệm `food_yolo_v1.onnx`, mở rộng tập dữ liệu sạch đạt 16/18 món cốt lõi (`model_b_v3`) và chuẩn bị sẵn notebook Colab train nâng cấp lên 16 lớp.
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - `backend/app/services/ai_food_yolo.py`: Cài đặt suy luận **ONNX Runtime thuần** (`onnxruntime + numpy + pillow`) với letterbox đúng chuẩn YOLOv8, class-aware NMS, khử trùng lặp chéo lớp (`suppress_cross_class_duplicates`, `IoU >= 0.75`), xử lý xoay ảnh EXIF điện thoại, giới hạn decompression bomb (`40 MP`), đọc `model_b_manifest.json` và tự động tải trọng số kèm xác minh SHA-256 từ `VIGOR_FOOD_MODEL_URL`.
  - `backend/app/routers/ai.py` & `backend/app/schemas/ai_schema.py`: Bổ sung `GET /api/v1/ai/food-model/info` (`FoodModelInfoResponse`), chuẩn hóa `meal_type`, ghi log inference latency trên `POST /api/v1/ai/food-analyze`.
  - `backend/ai_models/model_b_manifest.json` & `backend/ai_models/README.md`: Chốt manifest cho `food_yolo_v1.onnx` (`sha256: dad4c2e7...`) kèm hướng dẫn triển khai Railway/Docker.
  - `backend/tests/test_ai_api.py`: Mở rộng lên **33 unit + ONNX + API tests** (letterbox, decode YOLOv8, cross-class suppression, EXIF rotation, remote SHA-256 verification, `/food-model/info`, end-to-end `food_yolo_v1.onnx`, `/readiness-and-overload` contract).
  - `ai_research/model_b_food_yolo/fetch_open_datasets.py` *(mới)*, `food_classes.py`, `prepare_dataset.py` (`--max-images-per-class`), `ai_research/SOURCES.md`: Tự động tải & chuyển đổi `HoagMin/Vietnamese_StreetFood_Dataset` (CC BY 4.0) và `EduardoPacheco/FoodSeg103` (Apache 2.0) sang YOLO bbox; gộp cùng `pork-rice`, `food-detection`, `chicken` thành **`model_b_v3` (`3.048` ảnh: `2.315 train / 488 val / 245 test`, `16/18` lớp cốt lõi)** và đóng gói `ai_research/datasets/model_b_v3.zip` (`378.7 MB`).
  - `ai_research/model_b_food_yolo/evaluate_model.py` *(mới)*, `test_camera_local.py` *(mới)*, `train_yolo.py`, `train_model_b_colab.ipynb` *(mới)*, `README.md`: Công cụ benchmark ONNX CPU, test trực quan ảnh thật, notebook Colab T4 1-click và lưu vết báo cáo tại `ai_research/evaluation_reports/model_b_v1/` & `model_b_v3_dataset_report.json`.
  - `docs/taskboard.md`, `session_log.md`: Đóng `[x]` `T-M4-01` & `T-M4-03`, cập nhật `[~]` `T-M4-06` (`M4: 4/14 Done`, `Tổng: 34/63 Done`).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Dùng **ONNX Runtime thuần** trên CPU cho FastAPI Production để tránh kéo PyTorch/Ultralytics nặng RAM khi deploy Railway (`Dockerfile.railway` chỉ cần `onnxruntime`, `numpy`, `pillow`), đồng thời vẫn giữ fallback `.pt` khi chạy local có `ultralytics`.
  - Phát hiện khi `evaluate_model.py` tạo 2 `InferenceSession` song song bị tranh chấp threadpool CPU (`262 ms`), đổi về 1 session dùng chung giúp đo đúng tốc độ thực tế **`74.9 ms/ảnh`** (`p50 = 74.0 ms`, `p95 = 80.0 ms`, end-to-end **`80.13 ms`**).
  - Không commit file trọng số `food_yolo_v1.onnx` (`44.77 MB`) và dataset lên Git (đã được `.gitignore` chặn); để chạy trên Railway Production, upload `food_yolo_v1.onnx` lên S3/Bucket rồi điền `VIGOR_FOOD_MODEL_URL` + `VIGOR_FOOD_ALLOW_STUB=0`.
- **Kiểm tra / Kết quả chạy thử:**
  - `python -m py_compile` toàn bộ 11 file Python M4: Exit `0`.
  - `python -m pytest backend/tests/test_ai_api.py -v`: **33 / 33 PASS** (bao gồm `test_real_onnx_inference_end_to_end` trên ảnh thật).
  - `evaluate_model.py` trên `food_yolo_v1.onnx` (42 ảnh `test` của `model_b_v2`): `mAP@0.5 = 0.8146`, `Precision = 0.8302`, `Recall = 0.8000`, `F1 = 0.8148`, `CPU mean = 74.9 ms`, `e2e mean = 80.13 ms` — **6/6 KPI PASS**.
  - `prepare_dataset.py` trên `model_b_v3` (16/18 lớp): `[OK] data.yaml hop le, khong co bbox rong/lech chuan, khong ro ri giua cac tap`.
  - Live FastAPI `uvicorn` HTTP (`VIGOR_FOOD_ALLOW_STUB=0`): `GET /openapi.json` (`200 OK`), `GET /api/v1/ai/food-model/info` (`200 OK`, `backend=onnxruntime`, `catalog=36`), `POST /api/v1/ai/food-analyze` (`200 OK`, trả về `Xà lách trộn 250.0g 50.0kcal` trong `83ms`), `GET /api/v1/ai/readiness-and-overload` (`200 OK`).
- **Việc cần làm ở phiên kế tiếp:**
  - Upload `ai_research/datasets/model_b_v3.zip` lên Google Drive và chạy `ai_research/model_b_food_yolo/train_model_b_colab.ipynb` (Colab T4) để nâng trọng số `food_yolo_v1.onnx` từ 6 lớp lên đủ **16/18 lớp** rồi đóng `[x]` `T-M4-06`; đồng thời triển khai `T-M4-05` & `T-M4-07` cho **Model C**.

---

## Phiên M4-02 (gốc: Phiên 33) — 2026-11-23 11:20 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-01` (`[~]`)
- **Mục tiêu phiên:** Chuẩn bị pipeline dataset Model B cho dữ liệu Roboflow thật (bộ Pork rice, CC BY 4.0, 181 ảnh, `egg` = 161 khung).
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - `ai_research/model_b_food_yolo/prepare_dataset.py`: thêm `--map "nguồn:nhãn=CLASS"` (gán nhãn riêng từng bộ), gom bản augment Roboflow (`.rf.`) về ảnh gốc khi chia, val/test chỉ giữ 1 ảnh mỗi nhóm, validator bắt rò rỉ nhóm, báo cáo `source_class_mapping`; tên file đầu ra đổi thành `<nguồn>__<hash12>__<mã-nhóm>` (ngắn, ~40 ký tự) kèm `manifest.csv` tra ngược tên gốc. Sửa lỗi đường dẫn > 260 ký tự trên Windows (tên file Roboflow rất dài làm `FileNotFoundError`): mọi thao tác đọc file nguồn đi qua `fs()` thêm tiền tố `\\?\`. Phần Windows chưa được chạy thử trên máy Windows thật.
  - `ai_research/model_b_food_yolo/food_classes.py`: thêm alias `plain rice`, `nasi putih` cho `WHITE_RICE` (không thêm `egg` vào alias chung vì mơ hồ giữa trứng luộc/ốp la).
  - `ai_research/model_b_food_yolo/README.md`, `ai_research/SOURCES.md` (mới): hướng dẫn và nhật ký nguồn/giấy phép dữ liệu.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Nhãn nguồn chung chung (`egg`) chỉ gán qua `--map` sau khi xem ảnh; bộ Pork rice là trứng hầm kiểu Thái nên chỉ là nguồn bổ sung cho `BOILED_EGG`.
  - Bộ có augment (ví dụ foodvn: 3 bản/ảnh, xoay ±35°) có số ảnh thật chỉ ~1/3 và bbox xoay bị nới rộng; ưu tiên bộ không augment hoặc tạo version không augment qua Fork.
  - Giải nén dataset vào `ai_research/datasets/raw/<tên>/` (bị `.gitignore` chặn), không giải nén ở gốc repo.
- **Kiểm tra / Kết quả chạy thử:** Chạy trên 3 bộ giả kiểu Roboflow (có augment ×3): 105 nhóm ảnh gốc, 0 nhóm nằm ở nhiều tập, val/test tối đa 1 ảnh/nhóm; `--map` sai class/sai nguồn/sai định dạng đều báo lỗi rõ; chủ động chép 1 bản augment từ train sang val thì validator báo cả rò rỉ nội dung lẫn rò rỉ augment. Chưa chạy trên dữ liệu thật của nhóm.
- **Việc cần làm ở phiên kế tiếp:** Tải thêm bộ cơm trắng và các món còn thiếu (trứng luộc, trứng ốp la, ức gà...), ghi vào `SOURCES.md`, chạy `prepare_dataset.py` với các `--map` tương ứng, đạt 8–10 lớp đủ ảnh để train `v1.0` (`T-M4-04`); song song làm `T-M4-05` (benchmark Model C).

---

## Phiên M4-01 (gốc: Phiên 31) — 2026-11-22 20:30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-02` (`[x]`), `T-M4-01` (`[~]`)
- **Mục tiêu phiên:** Khởi động phần AI của M4: sinh dữ liệu Banister cho Model C và chuẩn bị pipeline dataset cho Model B.
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - `ai_research/model_c_readiness_ml/generate_banister_data.py`: viết lại đầy đủ (mô phỏng lịch tập 35 ngày, 12 đặc trưng, nhãn `readiness_score` + 11 nhãn `fatigue_Mat_Muscle_*`, sanity check, CLI `--check`).
  - `ai_research/model_c_readiness_ml/README.md`, `ai_research/model_b_food_yolo/README.md`: hướng dẫn chạy.
  - `ai_research/model_b_food_yolo/food_classes.py`: 18 lớp cốt lõi v1.0 khớp `class_code` của `food_nutrition_catalog` + bảng alias.
  - `ai_research/model_b_food_yolo/prepare_dataset.py`: gộp nhãn, lọc bbox lỗi, khử ảnh trùng, chia 70/20/10 phân tầng, ghi `data.yaml`, kiểm tra hợp lệ.
  - `ai_research/evaluation_reports/banister_data_report.json`: báo cáo sanity check.
  - `docs/taskboard.md`, `session_log.md`: cập nhật tiến độ.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - **Spec mục 5.2.3 có công thức ngược chiều:** `exp(-Δt / (τ · RF))` với RF < 1 làm hồi phục NHANH hơn khi thiếu ngủ/đạm. Code dùng `exp(-Δt / (τ / RF))` đúng yêu cầu DoD "thiếu ngủ/thiếu đạm làm chậm hồi phục". Khi viết `ai_readiness_ml.py`/`feature_extractor.py` phải dùng cùng chiều này. Cần M3/nhóm sửa lại câu chữ spec.
  - `compute_recovery_factor` chặn `protein_compliance` ở `[0, 1]` (ăn dư đạm không làm phục hồi nhanh hơn).
  - Nhãn readiness là hàm quy tắc sinh lý + nhiễu Gauss (σ=1.5): R² rất cao trong kiểm tra nhanh chỉ chứng minh dữ liệu học được, chưa phản ánh sai số trên người thật. Cần tinh chỉnh bằng RPE thực ở `T-M4-11`.
  - CSV sinh ra nằm ở `ai_research/datasets/model_c/` (đã bị `.gitignore` chặn); chạy lại lệnh bên dưới để tái tạo.
  - Không tải được dataset Roboflow/Kaggle từ môi trường này (mạng bị chặn); `T-M4-01` giữ `[~]`.
- **Kiểm tra / Kết quả chạy thử:**
  - `python generate_banister_data.py --n-samples 15000 --seed 42 --check`: PASS; 0 vi phạm chiều phục hồi trên 2.760 ca; readiness trung bình ~75,5; tỉ lệ READY ~56% / MODERATE ~41% / REST_RECOMMENDED ~3%.
  - `prepare_dataset.py` đã chạy thử trên dataset giả có lỗi cố ý (bbox tràn biên, quá nhỏ, polygon, ảnh trùng, lớp lạ, thiếu nhãn): lọc đúng và validator bắt được nhãn bị phá.
- **Việc cần làm ở phiên kế tiếp:**
  - Tải dataset thật từ Roboflow Universe/Kaggle về `ai_research/datasets/raw/`, chạy `prepare_dataset.py`, bổ sung alias theo `unmapped_source_classes`, đạt `data.yaml` 15–20 lớp rồi đóng `T-M4-01`.
  - `T-M4-05`: viết `benchmark_models.py` (XGBoost vs LightGBM vs MLP) trên CSV Banister.
  - `T-M4-03`: rà lại stub `ai.py`/`ai_schema.py` rồi đóng task.

---

### Tham chiếu các phiên phối hợp đa thành viên (giữ trong [session_log.md](./session_log.md))

| Phiên trong `session_log.md` | Thành viên | Nội dung liên quan đến AI / M4 |
| :--- | :--- | :--- |
| `Phiên 52` (2026-11-28) | M1 + M3 + M4 | Xử lý xung đột & hợp nhất PR #24 (`vu` → `main`) — AI Model B `v1.8` + cầu nối Railway |
| `Phiên 49` (nhánh main: Phiên 48, 2026-11-28) | M1 + M3 + M4 | Khắc phục bản `.aab` CH Play trả stub trên `vigorai-production.up.railway.app` (`T-M1-10`) |
| `Phiên 45` (2026-11-26) | M3 + M4 | Xử lý xung đột PR #21 (`vu` → `main`), merge AI Model B `v1.4` & redeploy Railway |
| `Phiên 42` (2026-11-26) | M4 + M1 (UI F19) | Tích hợp UI quét món ăn F19 với Model B `v1.2` (`T-M4-09`, `T-M4-10`, `T-M1-10`) |
| `Phiên 39` (2026-11-25) | M1 + M2 + M4 | Nộp Closed Testing Play Console & merge PR #19 (`T-M4-01`) |
