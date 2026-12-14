# Kế hoạch Nhịp 2 (`v1.2.0+5`): Giai đoạn 3 & Giai đoạn 4 (Không bao gồm M4)

> **Ngày lập:** 2026-12-13  
> **Phạm vi:** Các hạng mục hoãn từ bản Production `v1.1.0+4` dành cho bản cập nhật **`v1.2.0+5` (Full 26 chức năng)** thuộc **M1, M2, M3**.  
> **Loại trừ tuyệt đối:** Toàn bộ công việc & file `[OWNER: M4]` (`ai_research/**`, `backend/app/routers/ai.py`, `ai_food_yolo.py`, `ai_readiness_ml.py`, `feature_extractor.py`, `ai_schema.py`, `test_ai_api.py`).  
> **Quy tắc nhánh Git:** Triển khai Giai đoạn 3 trên nhánh riêng `feat/v1.2.0-health-timer`. **CHỈ merge & nộp `.aab` `v1.2.0+5`** lên Google Play sau khi `v1.1.0+4` đã duyệt **Production** công khai (để không kích hoạt kiểm duyệt Health Connect / Foreground Service Video làm kẹt bản Production đầu tiên).

---

## Tổng quan Điều kiện Tiên quyết trước khi Bắt đầu

1. Bản `v1.1.0+4` đã lên kệ Production trên Google Play Console.
2. **Giai đoạn 2 — ĐÃ HOÀN TẤT (2026-12-13, Phiên 59):** Đã chuyển toàn bộ 3D sang kiến trúc **Hybrid glTF-Native 100% Offline (`\$0` Server)**: `2` master mannequin Nam/Nữ morphable + `39` file `clips/*.glb` (chỉ giữ `Armature_GymHuman`, `Anim_GoodForm`/`Anim_BadForm`, `Equip_*`) + `Three.js 0.170.0` (`viewer.html`) phục vụ qua `Local3DAssetServer`. Tổng dung lượng 3D + engine chỉ còn **`6.22 MB` raw (`~2.86 MB` nén ZIP)**, vượt qua kiểm chứng `39/39` trên Node `GLTFLoader` & `73/73` `flutter test`.
3. Kiểm tra lại `[LOCKED STUB]` [mobile/pubspec.yaml](../mobile/pubspec.yaml): package `health: ^11.1.0` **đã cài sẵn** từ Sprint 1; `model_viewer_plus` đã được thay bằng `webview_flutter: ^4.14.1` cho lõi Hybrid 3D. Không cần sửa `pubspec.yaml` thêm cho Health Connect.

---

## Giai đoạn 3 — Tính năng Nhịp 2 cho `v1.2.0` (Nhánh `feat/v1.2.0-health-timer`)

### 3A. Android Health Connect, Đếm bước chân & Privacy Center (`[OWNER: M1]` — `T-M1-13`, `T-M1-14`)

1. **Triển khai thật [health_connect_bridge.dart](../mobile/lib/core/platform/health_connect_bridge.dart):**
   - Dùng `Health()` từ package `health: ^11.1.0`.
   - Kiểm tra trạng thái Health Connect trên máy (`getHealthConnectSdkStatus()`), hiển thị hộp thoại **Permission Rationale** giải thích lý do đọc dữ liệu trước khi xin đúng 3 quyền:
     - `HealthDataType.STEPS` (`READ`)
     - `HealthDataType.SLEEP_ASLEEP` / `HealthDataType.SLEEP_SESSION` (`READ`)
     - `HealthDataType.ACTIVE_ENERGY_BURNED` (`READ`)
   - Đọc snapshot hôm nay + lịch sử 7 ngày gần nhất, hợp nhất với `DailyHealthLog` SQLite theo nguyên tắc **`max(localSteps, healthConnectSteps)`** (tránh tụt số bước nếu đồng bộ nhiều nguồn), giữ fallback nhập tay đầy đủ khi thiết bị không cài Health Connect hoặc người dùng từ chối quyền.
   - Gắn `HealthConnectBridge` vào `HealthRepository` & `HealthDashboardScreen` khi `FeatureFlags.enableHealthConnect == true`.

2. **Giao diện Bước chân & Giấc ngủ đồng bộ (`M1`):**
   - Tạo `mobile/lib/features/health/steps/presentation/steps_screen.dart` (biểu đồ bước chân 7 ngày, mục tiêu bước chân, quãng đường `km`, calo vận động, nút đồng bộ Health Connect).
   - Đăng ký route `/health/steps` trong [health_routes.dart](../mobile/lib/core/router/health_routes.dart) và mở điều hướng từ thẻ Bước chân trên `HealthDashboardScreen`.
   - Gắn nút **"Đồng bộ Health Connect"** và hiển thị badge nguồn dữ liệu trong [sleep_screen.dart](../mobile/lib/features/health/sleep/presentation/sleep_screen.dart) khi `FeatureFlags.enableHealthConnect == true`.

3. **Trung tâm Quyền riêng tư chuyên biệt (`T-M1-14`):**
   - Tạo `mobile/lib/features/auth_privacy/privacy_center/privacy_center_screen.dart` và đăng ký route `/profile/privacy` trong [health_routes.dart](../mobile/lib/core/router/health_routes.dart) (liên kết từ `ProfileSettingsScreen`):
     - Công tắc bật/ngắt kết nối **Android Health Connect** + hướng dẫn thu hồi quyền hệ thống.
     - Nút **Xuất dữ liệu cá nhân (JSON)** (`GET /api/v1/users/me/export`).
     - Nút **Xóa bộ nhớ đệm 3D** (`AssetCacheManager.clearAllCachedAssets()`).
     - Nút xem **Miễn trừ Y tế** (`Mifflin-St Jeor`, `Epley/Brzycki`, `WHO Asia-Pacific`) & link chính sách quyền riêng tư.
     - Nút **Xóa tài khoản & Toàn bộ dữ liệu cục bộ + Server**.

4. **Mở lại cấu hình Health Connect trong [AndroidManifest.xml](../mobile/android/app/src/main/AndroidManifest.xml):**
   - Bỏ comment các khối `[RE-ENABLE IN v1.2.0]` dành cho Health Connect:
     - `android.permission.health.READ_STEPS`
     - `android.permission.health.READ_SLEEP`
     - `android.permission.health.READ_ACTIVE_CALORIES_BURNED`
     - Khối `<queries>` (`com.google.android.apps.healthdata`, `androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE`)
     - `<intent-filter>` rationale trên `.MainActivity` & `<activity-alias android:name="ViewPermissionUsageActivity" ... />`
   - **Tuyệt đối giữ nguyên** 7 dòng `tools:node="remove"` chặn quyền cấm CH Play.

5. **Kiểm chứng `3A`:**
   - Unit test `HealthConnectBridge` (mock platform channel / health plugin), widget test `StepsScreen` & `PrivacyCenterScreen`.

---

### 3B. Smart Rest Timer chạy Android Foreground Service (`[OWNER: M2]` — `T-M2-13`)

1. **Android Native Service (`mobile/android/app/src/main/kotlin/com/vigorai/app/`):**
   - Tạo `RestTimerForegroundService.kt`:
     - Chạy `Service` với `foregroundServiceType = ServiceInfo.FOREGROUND_SERVICE_TYPE_HEALTH` (Android 14+ / SDK 36).
     - Tính thời gian còn lại theo **`SystemClock.elapsedRealtime()`** (`endElapsedRealtimeMs`) để đếm ngược chuẩn xác kể cả khi khóa màn hình 3 phút hoặc máy vào Doze mode.
     - Hiển thị Ongoing Notification đếm ngược (`01:30`…) kèm **3 nút action trực tiếp trên notification**: `-15s`, `+15s`, `Bỏ qua`.
     - Khi về `00:00`, phát rung/chuông báo hết giờ (tôn trọng kênh thông báo không ép bật DND), gửi event về Flutter rồi tự gọi `stopSelf()`.
   - Tạo `RestTimerActionReceiver.kt` (xử lý `ACTION_ADJUST_REST`, `ACTION_SKIP_REST` và truyền intent về Service).
   - Cập nhật [MainActivity.kt](../mobile/android/app/src/main/kotlin/com/vigorai/app/MainActivity.kt) thêm `MethodChannel` (`com.vigorai.app/rest_timer`: `start`, `adjust`, `skip`, `getRemaining`) và `EventChannel` đẩy tick/hoàn tất về Dart.
   - Bỏ comment `FOREGROUND_SERVICE` + `FOREGROUND_SERVICE_HEALTH` và khai báo `<service android:name=".RestTimerForegroundService" android:foregroundServiceType="health" android:exported="false" />` + `<receiver android:name=".RestTimerActionReceiver" android:exported="false" />` trong [AndroidManifest.xml](../mobile/android/app/src/main/AndroidManifest.xml).

2. **Tích hợp Flutter (`mobile/lib/features/workout/timer/rest_timer_service.dart`):**
   - Tạo `RestTimerService` bọc `MethodChannel` / `EventChannel`, tự fallback sang `Timer.periodic` trong unit/widget test hoặc khi chưa có plugin native.
   - Nối vào `_startRestTimer`, `_adjustRest`, `_skipRest` và lifecycle `AppLifecycleState.resumed` của [live_workout_logger_screen.dart](../mobile/lib/features/workout/presentation/live_workout_logger_screen.dart) để mở lại app sau khi tắt màn hình luôn đồng bộ đúng số giây đang chạy.

3. **Kiểm chứng `3B`:**
   - Chạy `./gradlew.bat :app:compileDebugKotlin` & unit test `RestTimerService` (cộng/trừ `+15s`/`-15s`, clamp `0..600s`, skip).

---

### 3C. Mở rộng Backend M3 tùy chọn (chỉ làm ở nhịp `v1.2.0`)
- Tạo Alembic Migration `0002` thêm cột `target_steps` vào bảng `daily_health_logs` (hiện API trả cố định `8000`) và bổ sung endpoint `PUT /api/v1/users/me` để đồng bộ cập nhật tên/chiều cao/mục tiêu từ Profile lên PostgreSQL.

---

## Giai đoạn 4 — Phát hành `v1.2.0+5` & Nghiệm thu Cuối (`T-M1-15`, `T-M1-17`, `T-M2-14`, `T-M2-15`, `T-M2-17`)

1. **Benchmark RAM/FPS 3D thực tế trên thiết bị 4GB RAM (`T-M2-14`):**
   - Chạy app `profile`/`release` trên máy Android 4GB RAM (hoặc emulator 4GB RAM), mở/đóng màn hình 3D 20 lần liên tiếp, chụp Flutter DevTools Memory & Frame Chart (`>= 45 FPS`, không tăng heap/WebView OOM).

2. **Quay 2 Video chứng minh bắt buộc cho Google Play Console:**
   - **Video 1 — Health Connect Declaration:** Mở app → vào Đếm bước chân / Giấc ngủ → xem Rationale → cấp quyền trên hệ thống Health Connect → app hiển thị số bước/giấc ngủ thật → vào Privacy Center tắt kết nối Health Connect.
   - **Video 2 — Foreground Service Health (`FOREGROUND_SERVICE_HEALTH`):** Mở buổi tập → tick hoàn thành hiệp → banner Rest Timer hiện + notification đếm ngược xuất hiện → khóa màn hình 15–30s → mở khóa thấy notification tiếp tục chạy & thử bấm `+15s` / `Bỏ qua` / chuông báo hết giờ.

3. **Build & Kiểm định `.aab` cuối cùng (`v1.2.0+5`):**
   ```powershell
   Push-Location mobile
   flutter build appbundle --release --no-pub `
     --build-name=1.2.0 --build-number=5 `
     --dart-define=USE_MOCK_API=false `
     --dart-define=API_BASE_URL=https://vigorai-production.up.railway.app `
     --dart-define=MVP_CLOSED_TESTING=false `
     --dart-define=ENABLE_HEALTH_CONNECT=true
   Pop-Location
   ```
   - Kiểm tra `manifest-merger-release-report.txt`: xác nhận `0` quyền cấm (`READ_MEDIA_IMAGES`, `READ_EXTERNAL_STORAGE`, `WRITE_EXTERNAL_STORAGE`, `SCHEDULE_EXACT_ALARM`, `USE_EXACT_ALARM`, `ACCESS_BACKGROUND_LOCATION`, `QUERY_ALL_PACKAGES`).
   - Kiểm tra dung lượng cài đặt từng ABI `< 100 MB` (mức giới hạn mới do người dùng duyệt nâng từ `40 MB` lên `< 100 MB`, chuẩn bị không gian cho AI on-device sau này; hiện phần 3D Hybrid chỉ tốn `~2.86 MB` nén ZIP) + xác minh `extractNativeLibs="false"` (16 KB page size ELF alignment) + `jarsigner -verify`.
   - Cập nhật [chplay_submission_checklist.md](../docs/chplay_submission_checklist.md) khớp **Data Safety** & **Health Apps Declaration**.

4. **Kiểm thử thực địa & Chiến dịch 1.000 lượt tải (`T-M1-15`, `T-M2-17`):**
   - Test **Airplane Mode tại phòng gym**: bật máy bay → mở app → tập 1 buổi hoàn chỉnh (1RM/PR/Rest Timer) → tắt hẳn app mở lại (crash-safe resume) → bật 4G → kiểm tra đồng bộ lên Railway PostgreSQL sạch sẽ.
   - Quay Video Demo 26 chức năng bảo vệ đồ án.
   - Điều phối chiến dịch 1.000 lượt tải trên link Production (`v1.1.0` → update đè `v1.2.0+5`).
