# AI Model C — Readiness, 11-Muscle Banister Fatigue & Overload Predictor (`[OWNER: M4]`)

- **Nhiệm vụ:** `T-M4-02`, `T-M4-05`, `T-M4-07`, `T-M4-08`, `T-M4-12`, `T-M4-13`
- **Kiến trúc so sánh:** `XGBoost Regressor` vs `LightGBM Regressor` vs `PyTorch MLP (128-64-32)`
- **Dữ liệu:** Sinh `15,000` mẫu chuỗi 35 ngày (28 ngày lịch sử + 7 ngày gần nhất) theo **Mô hình Thể lực – Mệt mỏi Banister v1.1** (`REST_RECOMMENDED = 13.10%`, `MODERATE = 37.61%`, `READY = 49.29%`, `0` vi phạm chiều hồi phục trên `2,823` ca).
- **KPI bắt buộc:** `MAE <= 4.5` (thang 0–100), `RMSE <= 6.2`, `R² >= 0.88`.

## 1. Sinh dữ liệu (`T-M4-02`)

```bash
cd ai_research/model_c_readiness_ml
python generate_banister_data.py --n-samples 15000 --seed 42 --check
```

- Đầu ra CSV: `ai_research/datasets/model_c/banister_readiness_v1.csv` (bị `.gitignore` chặn, không commit).
- Báo cáo sanity check: `ai_research/evaluation_reports/banister_data_report.json`.

## 2. Benchmark 3 thuật toán (`T-M4-05`, `T-M4-12`)

```bash
python benchmark_models.py
```

| Mô hình | Val RMSE | Test MAE | Test RMSE | Test R² |
| :--- | :---: | :---: | :---: | :---: |
| XGBoost Regressor | `2.4100` | `1.7741` | `2.3285` | `0.98946` |
| LightGBM Regressor | `2.3896` | `1.7535` | `2.2919` | `0.98978` |
| **PyTorch MLP (128-64-32)** *(Winner)* | **`2.2948`** | **`1.7217`** | **`2.2526`** | **`0.99013`** |

Biểu đồ và báo cáo: `ai_research/evaluation_reports/model_c_readiness_ml/{benchmark_report.json,model_comparison.png,feature_importance.png,pred_vs_actual.png}`.

## 3. Huấn luyện & Xuất ONNX (`T-M4-07`)

```bash
python train_readiness.py --model auto
```

- Trọng số ONNX: `backend/ai_models/weights/readiness_model_c.onnx` (`49,617` bytes, `ir_version = 9`, tương thích `onnxruntime==1.20.1`, nhúng sẵn `StandardScaler`).
- Manifest: `backend/ai_models/model_c_manifest.json` (`model_version = mlp-readiness-v1.0-onnx`, `sha256 = ec850003ee225f32f32d6b3a7d9b15641ff9c7f0bc5091540a3566d9012dfe40`, `download_url = s3://gym3d-assets-5d0aytya2fro/ai_models/readiness_model_c.onnx`).
- Kiểm tra parity ONNX vs PyTorch: `max |diff| = 2.29e-05`, latency CPU `0.0135 ms` mean (`0.0124 ms` median, `0.0158 ms` p95), `level_accuracy = 95.30%`.

## 4. Tích hợp Backend FastAPI (`T-M4-08`)

- `backend/app/services/feature_extractor.py`: Trích xuất 12 đặc trưng + độ mỏi 11 nhóm cơ `Mat_Muscle_*` trong 72h từ PostgreSQL (lọc `deleted_at IS NULL`, đọc động bảng `exercises`, fallback an toàn cho user mới `< 3 ngày` hoặc bài chưa seed).
- `backend/app/services/ai_readiness_ml.py`: Suy luận ONNX Runtime (tự tải S3/HTTPS kèm SHA-256 + fallback Banister tất định), sinh `insights` tiếng Việt & `weight_recommendations` (`INCREASE` / `MAINTAIN` / `DELOAD`).
- `GET /api/v1/ai/readiness-and-overload`: Yêu cầu JWT (`get_current_user`), **PostgreSQL `UPSERT`** vào `ai_readiness_logs` theo ràng buộc `uq_ai_readiness_user_date`.

## Lưu ý công thức

Spec viết `exp(-Δt / (τ · RecoveryFactor))`, nhưng với `RecoveryFactor < 1` công thức đó làm cơ hồi phục **nhanh hơn** khi thiếu ngủ/thiếu đạm. Code dùng `exp(-Δt / (τ / RecoveryFactor))` để thiếu ngủ/đạm làm hồi phục **chậm hơn**. `--check` kiểm tra chiều này tự động. Nhãn là hàm quy tắc + nhiễu nên R² cao chứng minh dữ liệu học được; cần hiệu chỉnh thêm bằng RPE thực tế (`T-M4-11`).
