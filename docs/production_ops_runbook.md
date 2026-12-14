# Sổ tay Vận hành & Bảo mật Production (`T-M3-12`, `T-M3-13`, `T-M3-14`, `T-M3-15`)

> **Mục tiêu:** Đảm bảo dịch vụ Backend Core (`https://vigorai-production.up.railway.app`) hoạt động ổn định 24/7 trong giai đoạn phát hành Google Play `v1.1.0+4` và chiến dịch 1.000 lượt tải.

---

## 1. Kiểm tra Uptime & Các URL Bắt buộc CH Play

Các endpoint bắt buộc phải luôn trả `200 OK` qua HTTPS:
- `GET /healthz` — Healthcheck hệ thống & Railway Restart Policy
- `GET /delete-account` — Trang Xóa tài khoản công khai (Data Safety)
- `GET /api/v1/users/privacy-policy` — Chính sách Quyền riêng tư

Chạy kiểm tra nhanh từ máy local/CI:
```powershell
python backend\scripts\backup_postgres.py --check-uptime --base-url https://vigorai-production.up.railway.app
```

**Khuyến nghị giám sát 24/7 (miễn phí):**
- Tạo monitor trên **UptimeRobot** hoặc **BetterStack** (chu kỳ 5 phút) trỏ vào:
  1. `https://vigorai-production.up.railway.app/healthz`
  2. `https://vigorai-production.up.railway.app/delete-account`
- Thiết lập email alert khi down > 2 phút.

---

## 2. Sao lưu PostgreSQL Định kỳ (`T-M3-13`)

### Trên Railway Cloud
1. Mở service **Postgres** trong project Railway → tab **Backups** → bật **Automated Daily Backups** (hoặc Scheduled Snapshots mỗi ngày).
2. Kiểm tra tab **Variables** của Core API đảm bảo đã đặt `JWT_SECRET_KEY` đủ mạnh (không giữ giá trị mặc định `change-me-in-production-via-env`; `config.py` sẽ ghi log `SECURITY CRITICAL` nếu thiếu).

### Backup thủ công / Cron ngoại tuyến bằng `backup_postgres.py`
```powershell
# Backup PostgreSQL qua DATABASE_URL (tạo file .sql.gz và tự dọn bản cũ > 7 ngày)
$env:DATABASE_URL="postgresql://..."
python backend\scripts\backup_postgres.py --backup-pg --output-dir backend\backups --keep-days 7
```
*(Nếu chạy cục bộ với container `gym3d_postgres` đang bật và chưa truyền `DATABASE_URL`, script tự fallback sang `docker exec gym3d_postgres pg_dump`.)*

---

## 3. Kiểm thử Chịu tải 50 CCU (`T-M3-14`)

Script [load_test_50ccu.py](../backend/tests/load_test_50ccu.py) giả lập 50 người dùng đồng thời đăng ký JWT thật, chạy vòng lặp `GET /healthz`, `GET /api/v1/exercises`, `POST /api/v1/sync/push`, `GET /api/v1/sync/pull`, `GET /api/v1/analytics/summary`, rồi tự xóa tài khoản test sau khi xong:

```powershell
# Khởi động Docker PostgreSQL + FastAPI local rồi chạy:
python backend\tests\load_test_50ccu.py --base-url http://127.0.0.1:8000 --ccu 50 --duration 15
```

Tiêu chí đạt: `status_5xx == 0` và `success_rate_pct >= 99.0%`.
