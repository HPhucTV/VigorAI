# Nhật ký Phiên làm việc (Session Log)

> File này ghi lại lịch sử các phiên làm việc để chống trôi ngữ cảnh khi chuyển ngày hoặc đổi người/AI Agent hỗ trợ.
> **Quy ước:** Mỗi khi kết thúc một phiên làm việc, thêm mục mới lên **trên cùng** (mới nhất ở trên) hoặc theo thứ tự thời gian rõ ràng kèm Mã Task (`T-Mx-xx`) đã thực hiện.

---

### Mẫu ghi chép cho Phiên tiếp theo (Copy mẫu này khi bắt đầu ghi)
```markdown
## Phiên XX — YYYY-MM-DD HH:mm | Thành viên: M? | Task: T-M?-??
- **Mục tiêu phiên:** ...
- **Những file đã tạo / chỉnh sửa:** ...
- **Quyết định kỹ thuật / Lưu ý quan trọng:** ...
- **Kiểm tra / Kết quả chạy thử:** ...
- **Việc cần làm ở phiên kế tiếp:** ...
```

---

## Phiên 66 — 2026-12-16 08:03 | Thành viên: M3 (Backend FastAPI, PostgreSQL & Cloud Deploy) | Task: Gia cố Production & Giám sát hiệu năng Sprint 3 (`T-M3-12` `[x]`, `T-M3-13` `[~]`)
- **Mục tiêu phiên:**
  1. Hoàn thiện các hạng mục còn thiếu của `T-M3-12`: bổ sung index tối ưu cho `sync/pull` và truy vấn PR, gắn rate limit cho `POST /api/v1/auth/refresh`, và thêm HTTP Security Headers.
  2. Hoàn thiện hạ tầng code cho `T-M3-13`: tinh chỉnh Connection Pool PostgreSQL cho đợt tải cao, bổ sung module giám sát latency / slow-request (`vigorai.perf`) + `GET /healthz?deep=true`, nâng cấp kiểm tra toàn vẹn `.sql.gz` trong `backup_postgres.py` và cập nhật `docs/production_ops_runbook.md`.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M3]` + Micro-PR `backend/app/main.py` đã được người dùng duyệt):**
  - `backend/app/models/entities.py` & `backend/alembic/versions/0002_sprint3_perf_indexes.py` *(mới)*: thêm 6 composite index `(user_id, updated_at)` trên `biometric_logs`, `daily_health_logs`, `supplement_schedules`, `meal_logs`, `workout_routines`, `workout_sessions` và 1 index `(exercise_id, is_pr)` trên `workout_sets` (`if_not_exists=True`).
  - `backend/app/routers/auth.py`: gắn `rate_limit_dependency("auth_refresh", max_requests=30, window_seconds=60)` cho `POST /api/v1/auth/refresh`.
  - `backend/app/core/config.py` & `backend/app/db/session.py`: thêm cấu hình pool (`DB_POOL_SIZE=10`, `DB_MAX_OVERFLOW=20`, `DB_POOL_TIMEOUT=30`, `DB_POOL_RECYCLE=1800`), `SLOW_REQUEST_THRESHOLD_MS=500.0`, `SECURITY_HEADERS_ENABLED=true`.
  - `backend/app/core/observability.py` *(mới)*: `RuntimeMetrics`, `record_request` (log `WARNING` trên `vigorai.perf` khi `duration_ms >= SLOW_REQUEST_THRESHOLD_MS` hoặc `status >= 500`), `SECURITY_HEADERS` (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`).
  - `backend/app/main.py` *(Micro-PR được M3 duyệt)*: gắn `observability_and_security_headers_middleware` (`X-Process-Time-Ms` + Security Headers + metrics) và mở rộng `GET /healthz?deep=true` (`SELECT 1` + snapshot metrics, giữ mặc định `deep=false` không chạm DB).
  - `backend/scripts/backup_postgres.py` & `docs/production_ops_runbook.md`: thêm `verify_backup_file()` (kiểm tra gzip stream & SQL markers tự động sau dump + `--verify-backup`), thêm `--deep-health` cho `--check-uptime`, và cập nhật hướng dẫn biến môi trường / restore.
  - `backend/tests/test_core_api.py`: thêm 4 unit/ASGI tests (`test_auth_refresh_rate_limit_returns_429`, `test_security_headers_and_observability_metrics`, `test_sprint3_perf_indexes_declared_in_models_and_migration`, `test_backup_postgres_verify_valid_and_corrupt_archive`).
- **Kiểm tra / Kết quả chạy thử:**
  - `python -m alembic heads`: `0002_sprint3_perf_indexes (head)`.
  - `uv run --isolated ... pytest tests/test_core_api.py -k "<11 unit/ASGI tests>" -v`: **`11 passed, 9 deselected`** (9 integration tests dùng `async_client` không chạy do container `gym3d_postgres` cục bộ đang tắt).
  - `uv run --isolated ... pytest tests/test_ai_api.py -v`: **`47 passed, 1 skipped`** (`0` lỗi hồi quy `M4`).
  - `python scripts/backup_postgres.py --check-uptime --base-url https://vigorai-production.up.railway.app`: **`all_ok: true`** (`/healthz`, `/delete-account`, `/api/v1/users/privacy-policy` đều `200 OK`).
  - `git status --short`: `0` file `[OWNER: M1]`, `[OWNER: M2]`, `[OWNER: M4]` bị chạm; `docs/taskboard.md` giữ nguyên trạng thái chờ Thành viên 3 xác nhận (`T-M3-13` giữ `[~]`).
- **Việc cần làm ở phiên kế tiếp:**
  - Thành viên 3 xác nhận nghiệm thu để chốt trạng thái `T-M3-12` (`[x]`) và giữ `T-M3-13` (`[~]`) cho tới khi bật Automated Daily Backups / UptimeRobot và theo dõi đợt 1.000 lượt tải (`T-M1-15`).

---

## Phiên 65 — 2026-12-15 15:38 | Thành viên: M3 (Backend FastAPI, PostgreSQL & Cloud Deploy) | Task: Đồng bộ danh mục 100/100 bài tập 3D phía Backend & cập nhật tài liệu bàn giao AI (`T-M3-09`)
- **Mục tiêu phiên:**
  1. Đồng bộ bảng `exercises` trong PostgreSQL từ `39` lên đủ **`100/100` bài tập 3D** khớp 1-1 với Mobile (`mobile/assets/mock_json/mock_m2_exercises.json`) để phục vụ `sync_service.py` và AI Model C (`M4`).
  2. Cập nhật `StorageService` phục vụ được cả `assets_3d/exported_glb/clips/<slug>.glb` (nơi chứa 61 clip mới) và kiểm tra `pytest` không chạm `[OWNER: M4]` hay `[LOCKED STUB]`.
- **File đã chỉnh sửa (`[OWNER: M3]`):**
  - `backend/app/db/seed_catalog_and_exercises.py`: bổ sung đủ `61` lệnh `_make_exercise(...)` mới (`39` → `100` bài tập; phủ đủ 8 `equipment_type` gồm `BAND` và `CARDIO`; 100% cơ thuộc 11 `CANONICAL_MUSCLE_MATERIALS`, parity `100/100` với Mobile).
  - `backend/app/services/storage_service.py`: cập nhật `get_local_glb_path` ưu tiên tìm trong `clips/<slug>.glb` khi `asset_path` trong `assets_manifest.json` trỏ vào `/clips/` (đảm bảo byte & `X-Asset-Sha256` khớp 100% manifest), đồng thời cập nhật `_sync_local_glbs_sync` gom cả `clips/*.glb` khi đẩy S3/MinIO.
  - `backend/app/routers/exercises.py`: bổ sung `BAND, CARDIO` vào mô tả query `equipment_type` trên Swagger `/docs`.
  - `backend/tests/test_core_api.py`: cập nhật assertion `39` → `100` bài (`GLUTE_BRIDGE`, `BURPEE`, `BAND_PALLOF_PRESS`, `CHEST_DIP`, `FRONT_SQUAT`, filter `BAND`/`CARDIO`, `sync/push` session bài mới) và thêm `test_storage_service_resolves_all_100_hybrid_clips`.
  - Ngoài repo: cập nhật đồng bộ tài liệu bàn giao `c:\Users\tranh\Downloads\dac_ta_ai_va_co_the_handover (1).md` (cả trạng thái `M3` đã xong 100/100 bài).
- **Kết quả kiểm định (`pytest` via `uv`):**
  - `tests/test_core_api.py` (Docker PostgreSQL 16 + MinIO đang chạy): **`16 / 16 PASSED`** (xác thực seed `100/100` bài tập, `StorageService` SHA-256 `100/100` clip, `GET /api/v1/exercises/GLUTE_BRIDGE/glb`, lọc `BAND`/`CARDIO`, và `POST /api/v1/sync/push` buổi tập `GLUTE_BRIDGE` + `BURPEE`).
  - `tests/test_ai_api.py` (hồi quy `M4`): **`47 passed, 1 skipped`** (`test_real_onnx_inference_end_to_end` skip do thiếu file trọng số `.onnx` cục bộ).
- **Việc cần làm ở phiên kế tiếp:**
  - Merge nhánh `HPhucTV` vào `main` để Railway Production (`app.db.startup`) tự động seed bổ sung `61` bài vào PostgreSQL live.

## Phiên 64 — 2026-12-15 00:32 | Thành viên: M2 (3D Blender MCP & WebGL Viewer) | Task: Rà soát 100/100 bài 3D, sửa dị dạng ngực/nách/xương đòn & kiểm chứng live trên Realme 9 (`T-M2-14`)
- **Mục tiêu phiên:**
  1. Xử lý triệt để lỗi dị dạng được phát hiện thêm trên máy thật (`GLUTE_BRIDGE` / `Nằm ngửa nâng hông siết mông`, avatar `Nam Gầy`, góc `Ngang`: gai nhọn vùng ngực/nách và khuỷu tay chĩa lên trần) và rà soát toàn bộ 100/100 bài tập 3D.
  2. Build lại `app-release.apk`, cài đặt qua Wi-Fi ADB lên Realme 9 (`RMX3521`), và kiểm chứng trực tiếp bằng mắt qua ảnh chụp màn hình GPU thật.
- **File đã chỉnh sửa (`[OWNER: M2]`):**
  - `assets_3d/scripts_blender_mcp/build_base_mannequin.py`: thay vách cắt `z = 1.28` bằng hàm chuyển mượt, chuyển trọng số dư `UpperArm`/`Clavicle` trên chest/lats (`sid == 1`) về `Spine_02`/`Spine_03`, và chạy 8 lượt Laplacian qua vùng vai/hông; xuất lại cả 8 Mannequin (`base_mannequin.glb` = `731,480 B`, nữ + 6 preset).
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: giới hạn xoắn trục `Clavicle` tối đa `±20°` (`0.25 * sh_ang`) và làm mượt góc xoay khi duỗi thẳng tay (`elbow_deg >= 145°`), loại bỏ vặn ngực/cầu vai.
  - `assets_3d/scripts_blender_mcp/build_new_calisthenics_18.py`: chỉnh `_pose_glute_bridge` với `elbow_pole = Vector((sx * 0.90, 0.35, -0.18)).normalized()` và bàn tay đặt xuôi xuống thảm.
  - `assets_3d/scripts_blender_mcp/build_new_gym_25.py`: chỉnh `_pose_cable_overhead_tricep_ext` (`roll_x = Vector((-1, 0, 0))` và đảo L/R chân tấn khớp hướng `+Y`), sửa dứt điểm lỗi gối/chân quay ngược.
  - `assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs`: thêm cổng kiểm tra `CLAV_ROLL <= 24°` (`maxClavRoll`) cho cả 100 clip.
  - Xuất lại 100/100 clip vào `assets_3d/exported_glb/clips/` và `mobile/assets/3d_bundled/clips/`.
- **Kết quả kiểm định & Thiết bị thật:**
  - `node assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs`: **`100 / 100 PASSED, 0 FAILED`**; rà soát trực quan 10 contact sheet Blender cho tất cả 100 bài.
  - `flutter test --no-pub test/workout/`: **`30 / 30 PASS`**.
  - Build `mobile/build/app/outputs/flutter-apk/app-release.apk` (`74,362,101 bytes`); dung lượng `mobile/assets/3d_bundled/` (`109` file): **`11.36 MB`** (`< 100 MB`).
  - Wi-Fi ADB Realme 9 (`192.168.1.192:43165`): cài đặt thành công bản APK `74,362,101 bytes`, chụp và đối chiếu trực tiếp `GLUTE_BRIDGE` (`Nam Gầy`, `Ngang`), `CABLE_OVERHEAD_TRICEP_EXT`, `OVERHEAD_DUMBBELL_TRICEP_EXT`, `HOLLOW_BODY_HOLD` cùng logcat WebGL/Chromium/FATAL (`0` lỗi).
- **Việc cần làm ở phiên kế tiếp:**
  - Nếu cần phát hành Google Play bản cập nhật mới, build lại `.aab` từ trạng thái 3D đã kiểm chứng này và đối chiếu `docs/chplay_submission_checklist.md`.

## Phiên 63 — 2026-12-14 23:53 | Thành viên: M2 (3D Blender MCP & WebGL Viewer) | Task: Sửa triệt để lỗi Cầm nắm, Lật tay, Xuyên thiết bị & Bóp méo bắp tay toàn bộ 100 bài 3D (`T-M2-14`)
- **Mục tiêu phiên:**
  1. Khắc phục **toàn bộ 4 nhóm lỗi 3D thực địa** trên cả 100 bài tập (đặc biệt 61 bài mới + 6 bài người dùng chụp ảnh `PUSH_UP`, `HANGING_LEG_RAISE`, `WIDE_GRIP_PULLUP`, `CHEST_DIP`, `PIKE_PUSH_UP`, `CHIN_UP`):
     - Thiếu cầm nắm (`Morph_HandGrip` sống động theo từng bài tập thay vì bàn tay xòe phẳng).
     - Tay/cổ tay bị lật ngược biến dạng khi khuỷu gập ~90° hoặc nâng qua đầu (`Parallel Transport` + mở biên quay `Clavicle`).
     - Bắp tay/vùng nách bị bóp méo/lõm do `ARMATURE_AUTO` A-pose làm loang trọng số `Spine_02` vào `Biceps/Triceps` và `UpperArm` vào `Chest/Back_Lats/Abs_Core`.
     - Bộ phận đi xuyên thiết bị/sàn/đòn tạ (`DECLINE_BARBELL_BENCH_PRESS`, `HACK_SQUAT_MACHINE`, `PREACHER_CURL`, `T_BAR_ROW`, `BAND_PALLOF_PRESS`, `DUMBBELL_LATERAL_RAISE`, `GLUTE_BRIDGE`, `BURPEE`, `DEAD_BUG`).
  2. Kiểm định 100% tự động bằng Three.js 0.170.0 + render Blender 5.3 đối chiếu trực quan, kiểm tra Flutter tests & đóng gói `app-release.apk`.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M2]` + `viewer.html`, `0` file `[OWNER: M4]`, `[OWNER: M1]`, hay `[LOCKED STUB]` bị chạm):**
  - `assets_3d/scripts_blender_mcp/build_base_mannequin.py`: Giữ nguyên đỉnh ngón tay (`Decimate_Body`), thêm Shape Key #4 **`Morph_HandGrip`** (`index = 3`, giữ `Basis` mở phẳng khi chống sàn) trên cả Nam/Nữ; bổ sung `_sanitize_vertex_weights` & tách vùng làm mượt Laplacian không cho loang qua nách (`nz < 1.28`) hay bẹn/bụng (giảm `Spine_02` trên `Biceps` từ `0.49` xuống `<= 0.09` chỉ tại đường viền khớp vai, `0.00` suốt thân bắp tay & khử `UpperArm` khỏi `Abs_Core`).
  - `assets_3d/scripts_blender_mcp/hybrid_rig_core.py`: Thêm `get_hand_grip_weight(code)` (`0.0` chống sàn, `0.35` mép ghế bench-dip, `0.45` nắm nhẹ, `1.0` nắm chặt tạ/xà/cáp) xuất vào `scene["hand_grip"]`; sửa con lăn cổ chân `Equip_Bench_Decline` (`-0.68, 0.62`), trục `Bone_HackSled` (`HACK_SQUAT_MACHINE`), hạ đệm `Equip_PreacherBench` (`Z=0.89`), đưa bánh tạ `Equip_TBar` ra phía trước bàn tay (`Y_local=0.82..0.88`).
  - `mobile/assets/3d_viewer/viewer.html`: Đọc `scene.userData.hand_grip` từ clip `.glb` hiện tại và truyền trực tiếp vào morph target `Morph_HandGrip` qua `applyMorphInternal`.
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Nâng cấp `_aim_bone_world` (dùng **Geodesic Parallel Transport** `ua_y.rotation_difference(fore_y)` thay phép chiếu phẳng bị suy biến tại góc khuỷu 90° + nội suy `hand_z_on_fore -> tgt_y`), nâng cấp `_solve_two_bone_ik_world` (chia tải xoắn lên `Clavicle` tới `58%` / `±90°` + sửa kẹp dấu khi `|sh_ang| > 172°`), chỉnh `elbow_pole` bài `OVERHEAD_DUMBBELL_TRICEP_EXT`.
  - `assets_3d/scripts_blender_mcp/build_new_gym_25.py`, `build_fixed_39_exercises.py`, `build_new_calisthenics_18.py`, `build_new_core_band_cardio_18.py`: Tinh chỉnh tư thế `T_BAR_ROW`, `PREACHER_CURL`, `HACK_SQUAT_MACHINE`, `DECLINE_BARBELL_BENCH_PRESS`, `FRONT_SQUAT`, `DUMBBELL_LATERAL_RAISE`, `GLUTE_BRIDGE`, `BAND_PALLOF_PRESS`, `DEAD_BUG`, `BURPEE`.
  - `assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs`: Dùng `transportedTwistDeg` (Geodesic Parallel Transport) kiểm tra khớp vai/khuỷu/cổ tay và bổ sung kiểm tra va chạm thiết bị + độ hở nắm tay (`GRIP_GAP`).
  - Xuất mới toàn bộ `8` mannequin (Nam/Nữ + 6 preset) + `100` clip `.glb` tại `mobile/assets/3d_bundled/` (tổng `11.36 MB`, `< 100 MB`) và `assets_3d/exported_glb/`.
- **Kiểm tra / Kết quả chạy thử:**
  - `node assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs`: **`100 / 100 PASSED, 0 FAILED`** (từ `47/100` lên `100/100`: `0 ELB_FLIP`, `0 KNEE_FLIP`, `0 LOW_ELB`, `0 EQUIP_PIERCE`, `0 GRIP_GAP`, `0` C1 elbow/knee jumps).
  - Render Blender 5.3 Workbench kiểm định trực quan (`sheet1_user_reported.png`, `sheet1_user_reported__PUSH_UP.png`, `sheet2_calisthenics_core.png`, `sheet3_gym_pierce_fixes.png`): xác nhận `PUSH_UP` góc ngang bắp tay/vai/nách mượt đều không bóp méo, `HANGING_LEG_RAISE`/`WIDE_GRIP_PULLUP`/`CHIN_UP` ngón tay nắm chặt thanh xà, không bài nào xuyên thiết bị.
  - `flutter test --no-pub test/workout/`: **30 / 30 PASS**.
  - `flutter build apk --release --dart-define=MVP_CLOSED_TESTING=false`: Thành công, xuất `mobile/build/app/outputs/flutter-apk/app-release.apk` (`70.9 MB`).
  - `adb` Wi-Fi (`192.168.1.192:39183` — **Realme 9 `RMX3521`**): Đã cài bản APK mới (`74,372,329 bytes`), chạy nghiệm thu trực tiếp `PUSH_UP` (góc `Ngang`, hết bóp méo bắp tay/nách), `WIDE_GRIP_PULLUP` (ngón tay co ôm xà), `CHEST_DIP` (nắm xà kép chuẩn, không xuyên vật thể) với **0** lỗi WebGL/JS trong logcat Chromium.
- **Việc cần làm ở phiên kế tiếp:**
  - Người dùng tự nghiệm thu thêm các bài tập ưa thích trên điện thoại Realme 9 đã cài sẵn bản mới; khi sẵn sàng có thể đóng gói `.aab` hoặc push Git theo từng PR sạch `[OWNER: M2]`.

---

## Phiên 62 — 2026-12-14 23:05 | Thành viên: M1 + M2 (Design System 8pt Grid & Anti-AI-Slop UI Architecture) | Task: Chuẩn hóa Design Tokens 8pt Grid & Loại bỏ Magic Numbers / AI Slop toàn App
- **Mục tiêu phiên:** Thiết lập hệ thống **Design Tokens** cố định theo **lưới 8pt (`8, 16, 24, 32, 40, 48, 56, 64, 96`) + nửa lưới `4pt`** (`AppSpacing.xs`) trước khi thiết kế/mở rộng UI, loại bỏ toàn bộ Magic Numbers (khoảng cách, bo góc, cỡ chữ `.5` / số lẻ) và khử các dấu hiệu **"AI Slop"** (icon lấp lánh `Icons.auto_awesome*` / `psychology_outlined`, mã màu `Color(0x...)` rải rác ngoài Theme, và nhãn ALL-CAPS `10.5px` micro-kicker trên AppBar) trên toàn bộ 22 file màn hình/widget trong `mobile/lib/features/` + khóa hồi quy bằng test tự động.
- **Những file đã tạo / chỉnh sửa:**
  - **Tạo mới (`[OWNER: M1]`):**
    - `mobile/lib/core/theme/app_tokens.dart`: Single Source of Truth định nghĩa `AppSpacing` (`zero, xs=4, sm=8, md=16, lg=24, xl=32, xl2=40, xxl=48, xxl2=56, xxxl=64, navClearance=96`), `AppInsets`, `AppGaps`, `AppRadius` (`sm=8, md=16, lg=24, pill=999`), `AppTypography` (thang 7 cấp số nguyên `11, 12, 14, 16, 18, 24, 32`) và `AppSizes` (`minTouchTarget=48, toolbarHeight=64, avatarMd=40, avatarLg=48, iconSm/Md/Lg`).
    - `mobile/test/theme/design_system_guard_test.dart`: Bộ test tự động quét toàn bộ 58 file `.dart` trong `mobile/lib/` đảm bảo không còn `EdgeInsets`/`SizedBox` lệch lưới 8pt/4pt, không còn `BorderRadius.circular` / `fontSize` ngoài bảng token, không còn `Color(0x...)` ngoài `lib/core/theme/` và không còn `Icons.auto_awesome*`.
  - **Cập nhật (`[OWNER: M1]` & `[OWNER: M2]`):**
    - `mobile/lib/core/theme/app_theme.dart`: Re-export `app_tokens.dart`, tập trung toàn bộ màu semantic/stage/plate/bbox (`heroDarkStart/End`, `darkTrack`, `darkMutedText`, `mutedSlate`, `slateLight/Medium/Dark`, `stageCanvas`, `stageGradientTop/Bottom`, `loginGradientTop/Bottom`, `voltLight/Deep`, `innerPlateCyan`, `plate*`, `barbell*`, `bboxPalette`) vào `AppColors`, token hóa `lightTheme` & `darkTheme`.
    - `mobile/lib/features/**` (**22 files**): Chuẩn hóa toàn bộ spacing (`741` tham chiếu `AppSpacing/Insets/Gaps`), radii (`77` tham chiếu `AppRadius`), typography (`214` tham chiếu `AppTypography`), sizes (`10` tham chiếu `AppSizes`); gom `37` `Color(0x...)` về `AppColors.*`; thay `9` `Icons.auto_awesome*` + `1` `Icons.psychology_outlined` bằng icon chuyên ngành (`insights_*`, `monitor_heart_rounded`, `tune_rounded`, `center_focus_strong_rounded`, `trending_up_rounded`, `track_changes_rounded`); xóa `_appBarKickerForTab` ALL-CAPS ở `health_dashboard_screen.dart` và tinh chỉnh padding dọc `food_scan_screen.dart` theo lưới 8pt/4pt để vừa viewport.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Chọn **Phương án 1A + 2A**: lưới 8pt + đúng 1 mức nửa lưới `4pt` cho micro-gap, khóa cứng 4 bán kính bo góc (`8/16/24/999`) và thang chữ 7 cấp số nguyên (`11/12/14/16/18/24/32`).
  - Tuân thủ nghiêm ngặt Ownership & CH Play Guardrails: **0** thay đổi với `[OWNER: M4]` và **0** thay đổi với `[LOCKED STUB]` (`pubspec.yaml`, `main.dart`, `app_router.dart`, `app_database.dart`); giữ nguyên Miễn trừ Y tế, `Mifflin-St Jeor (1990)`, `Epley/Brzycki`, Xóa tài khoản và 5 màu cơ bắp 3D.
- **Kiểm tra / Kết quả chạy thử:**
  - Kiểm toán tĩnh trên `58` file trong `mobile/lib/`: **0** `EdgeInsets` lệch lưới 8pt/4pt, **0** `BorderRadius.circular` ngoài bảng token, **0** `fontSize` thô/lẻ `.5`, **0** `Color(0x...)` ngoài `core/theme/`, **0** `Icons.auto_awesome*` / `Icons.psychology_outlined`.
  - `flutter analyze --no-pub --no-fatal-infos`: Exit `0` (**0 errors · 0 warnings**, chỉ còn 32 `info` `deprecated_member_use` sẵn có từ `flutter/material.dart`).
  - `flutter test --no-pub`: **82 / 82 PASS** (bao gồm `design_system_guard_test.dart`, `m1_auth_food_fix_test.dart`, và toàn bộ test màn hẹp `360dp + fontScale 1.3x` ở `ui_layout_and_copy_test.dart`).
- **Việc cần làm ở phiên kế tiếp:**
  - Mọi component/màn hình UI mới đều dùng `AppSpacing`/`AppInsets`/`AppGaps`/`AppRadius`/`AppTypography`/`AppColors`; chạy `flutter test test/theme/design_system_guard_test.dart` trước mỗi commit để khóa chuẩn Design System.

---

## Phiên 61 — 2026-12-14 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)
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

## Phiên 60 — 2026-12-13 22:05 | Thành viên: M2 | Task: Mở rộng Thư viện 3D lên 100 Bài tập Offline + Sửa Cơ sinh học BadForm (`T-M2-14` `[~]`, `T-M2-17`)

### Mục tiêu phiên
- Mở rộng thư viện bài tập 3D offline từ **39 lên 100 bài tập** (bổ sung **61** bài mới: `25` Gym Strength/Hypertrophy, `18` Calisthenics/Bodyweight, `18` Core/Band/Cardio-HIIT).
- Nghiên cứu cơ chế chấn thương thực tế (NSCA/ExRx/Squat University/NASM/Physiopedia) và sửa triệt để toàn bộ lỗi `Anim_BadForm` phi logic trên **39 bài tập hiện có** (loại bỏ bay khỏi ghế khi Bench Press, thẳng khuỷu `114–132°` ở 4 bài Bicep Curl, nhảy hông `30 cm` ở Plank, nhảy/bay bàn chân ở Standing Calf Raise, gấp khuỷu `69°` ở RDL, tạ bay ngang ở Walking Lunge, snap khuỷu `26–29°` ở Incline DB Press/KB Swing).
- Không chạm bất kỳ file `[OWNER: M4]` hoặc `[LOCKED STUB]` nào.

### Những file đã tạo / chỉnh sửa
- **Pipeline Blender 5.3 & Cơ sinh học (`assets_3d/scripts_blender_mcp/`):**
  - `hybrid_rig_core.py`, `build_fixed_39_exercises.py`, `build_new_gym_25.py`, `build_new_calisthenics_18.py`, `build_new_core_band_cardio_18.py`: Xây dựng trọn bộ 100 builder xuất trực tiếp chuẩn Hybrid glTF-Native (loại bỏ human mesh trùng lặp, chỉ giữ 21 xương `Armature_GymHuman` + 2 clip `Anim_GoodForm`/`Anim_BadForm` + `Equip_*`), chuẩn hóa helper `_add_ctrl_bone_ht` và chuyển `BURPEE` arm swing sang angular FK để giữ mượt C¹.
  - `catalog_existing_39.json`, `exercise_catalog_100.py`, `build_all_100_hybrid.py`: Quản lý Single Source of Truth 100 bài tập (kiểm tra đủ 11 `Mat_Muscle_*`), xuất đồng loạt 100 `clips/*.glb`, nâng cấp `assets_3d/exported_glb/assets_manifest.json` (`schema_version: "2.1.0"`, `total_exercises: 100`), sinh `mock_m2_exercises.json` và `exercise_coaching_guide.dart` (`100/100` bộ hướng dẫn 4 phần tiếng Việt).
  - `verify_hybrid_threejs.mjs`: Nâng cấp cổng kiểm tra Three.js `0.170.0` cho 100 clip (Male `1.0` & Female `1.66/1.78`) bổ sung **Biomechanical Physics Gate** lấy mẫu 50 điểm/clip (bước C¹ `<= 28°`, `minFootY >= -0.06m`, `minElbow >= 18°`, `minKnee >= 22°`, chênh lệch Good/Bad `>= 0.025m`, và các cổng hồi quy riêng cho `PLANK`, 4 Bicep Curls, `ROMANIAN_DEADLIFT`, `BARBELL_BENCH_PRESS`, `CLOSE_GRIP_BENCH_PRESS`, `STANDING_CALF_RAISE`).
- **Ứng dụng Flutter & Test (`mobile/` — `[OWNER: M2]`):**
  - `mobile/assets/3d_bundled/clips/*.glb` (`100` files) & `mobile/assets/mock_json/mock_m2_exercises.json` (`161,839` bytes / `158.0 KB`).
  - `mobile/lib/features/gym3d/data/exercise_coaching_guide.dart`: Đầy đủ `100/100` bài với cảnh báo `badFormDetails` đồng bộ 1-1 với animation 3D.
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Hỗ trợ nhãn `'CARDIO': 'Cardio / HIIT'`, `categoryOf()` (`GYM`/`CALISTHENICS`/`CARDIO`/`BAND`), danh sách `_bundledExerciseCodes` gồm 100 mã offline và tự nâng cấp cache SQLite cũ `39 -> 100` khi offline.
  - `mobile/lib/features/gym3d/presentation/gym3d_library_screen.dart`: Thêm thanh chip danh mục (`Tất cả`, `Gym`, `Calisthenics`, `Cardio / HIIT`, `Dây kháng lực`), nhóm cơ `Bắp chân`, lọc dụng cụ `BAND`/`CARDIO` bằng `SingleChildScrollView` ngang an toàn trên màn hình 360dp + font 1.3x.
  - `mobile/test/workout/workout_sprint2_test.dart`: Nâng kiểm chứng `mock_m2_exercises.json` & `ExerciseCoachingGuide.hasCuratedGuide` lên `100/100` bài + kiểm tra 4 nhóm danh mục.

### Kiểm tra & Kết quả thực tế
- **Three.js 0.170.0 + Biomechanical Physics Gate:** `node assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs` -> **`100/100 PASSED, 0 FAILED`** (exit 0).
- **Dung lượng đóng gói offline:**
  - `mobile/assets/3d_bundled/` (`103` files gồm `base_mannequin.glb`, `base_mannequin_female.glb`, `100` `clips/*.glb`, `.gitkeep`): Raw **`11,025,853` bytes (`10.52 MB`)**, ZIP **`5,370,967` bytes (`5.12 MB`)**.
  - `mobile/assets/3d_viewer/` (`6` files Three.js `0.170.0`): Raw **`902,337` bytes (`0.86 MB`)**, ZIP **`217,543` bytes (`0.21 MB`)**.
  - Tổng phần 3D + Three.js khi nén APK/AAB = **`5.33 MB` ZIP** (nằm rất xa dưới trần 100 MB).
- **Flutter Static & Tests:** `flutter analyze --no-pub --no-fatal-infos` -> `0` errors / `0` warnings; `flutter test --no-pub` -> **`+73: All tests passed!`** (`exit 0`).
- **Quyền sở hữu Git:** `git status --short` xác nhận `0` file `[OWNER: M4]` và `0` file `[LOCKED STUB]` mới bị sửa đổi.

### Việc cần làm ở phiên kế tiếp
- Chuyển sang Giai đoạn 3–4 theo kế hoạch (`docs/v1_2_0_phase3_4_plan.md`): Tích hợp AI/offline hoặc hoàn thiện build `.aab` kiểm thử thiết bị Android thực địa (đo DevTools FPS/RAM `T-M2-14` và `16 KB` alignment).

---

## Phiên 59 — 2026-12-13 21:16 | Thành viên: M2 | Task: Giai đoạn 2 — Kiến trúc 3D Hybrid glTF-Native 100% Offline (`T-M2-14` `[~]`, `T-M2-17` cập nhật trần `< 100 MB`)

### Mục tiêu phiên
- Triển khai trọn vẹn **Giai đoạn 2** theo hướng **Phương án B (Hybrid glTF-Native Offline, `\$0` Server)** mà người dùng chọn (và nâng trần `.aab` lên `< 100 MB`): loại bỏ hoàn toàn tải `.glb` từ server & `model_viewer_plus`, đóng gói toàn bộ **39/39** bài tập 3D + **8** cấu hình cơ thể Nam/Nữ chạy thuần offline ngay trong app.
- Không chạm bất kỳ file `[OWNER: M4]` nào; không sửa `onboarding_disclaimer_screen.dart` hay `readiness_recovery_3d_view.dart`.

### Những file đã tạo / chỉnh sửa / dọn dẹp
- **Pipeline 3D Blender/glTF (`assets_3d/`):**
  - `assets_3d/scripts_blender_mcp/extract_hybrid_clips.py` *(mới)*: Pure-Python glTF 2.0 binary stripper tách sạch 39 file `.glb` bài tập gốc thành 39 file `clips/*.glb` siêu nhẹ (giữ 100% xương `Armature_GymHuman`, `Anim_GoodForm`, `Anim_BadForm` và toàn bộ lưới dụng cụ/máy/dây cáp `Equip_*`; loại bỏ 100% mesh thân người).
  - `assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs` *(mới)*: Kiểm chứng đọc thực tế bằng `three.module.min.js` + `GLTFLoader.js` cho cả 2 master mannequin (`base_mannequin.glb`, `base_mannequin_female.glb`) và toàn bộ 39/39 clips ở cả Male (`1.0`) và Female (`1.66/1.78`).
  - `assets_3d/exported_glb/clips/*.glb` *(39 file mới)* & `assets_3d/exported_glb/assets_manifest.json` (nâng lên schema `"2.0.0"`, `hybrid_mode: "gltf_native"`).
- **Three.js Engine & Bundled 3D Assets (`mobile/assets/`):**
  - `mobile/assets/3d_viewer/` *(mới, 6 file)*: `viewer.html`, `three.module.min.js` (`0.170.0`), `GLTFLoader.js`, `BufferGeometryUtils.js`, `OrbitControls.js`, `RoomEnvironment.js` (rewritten imports sang relative `./`, 100% không CDN/importmap).
  - `mobile/assets/3d_bundled/clips/*.glb` *(39 file mới)* + giữ 2 master morphable `base_mannequin.glb` & `base_mannequin_female.glb`; **đã xóa 9 file cũ dư thừa** (6 preset Draco tĩnh & 3 bài full-mesh cũ).
  - `mobile/assets/mock_json/mock_m2_exercises.json`: Cập nhật toàn bộ `39/39` bài `"bundled": true`, trỏ `assets/3d_bundled/clips/<code_lower>.glb` kèm SHA-256 mới.
- **Flutter Core & Viewer (`mobile/lib/`, `mobile/pubspec.yaml` `[LOCKED STUB]`):**
  - `mobile/pubspec.yaml` & `mobile/pubspec.lock`: Đổi `model_viewer_plus` sang `webview_flutter: ^4.14.1` + khai báo assets `assets/3d_bundled/clips/` và `assets/3d_viewer/`.
  - `mobile/lib/features/gym3d/data/local_3d_asset_server.dart` *(mới)*: Loopback HTTP server `127.0.0.1` phục vụ `viewer.html`, module Three.js và file `.glb` (chặn directory traversal `..`/`%2e`, chặn truy cập ngoài `assets/3d_bundled/` hoặc `3d_assets/`).
  - `mobile/lib/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart`: Thay lõi `<model-viewer>` sang `WebViewWidget` + `Local3DAssetServer` + Three.js Hybrid Dual-Mixer (`mannequinMixer` + `equipMixer`, scale Nữ `1.66/1.78`, `frustumCulled = false`, auto-framing từ world bone positions, raycast chọn cơ, 3 live morph targets, `vigorDispose()`). Giữ nguyên 100% public API.
  - `mobile/lib/features/gym3d/data/exercise_repository.dart` & `mobile/lib/core/database/workout_tables.drift.dart`: Map đủ 39/39 bài sang `assets/3d_bundled/clips/*.glb` (`isBundled = true`) và tự chữa SQLite cũ (`_hasStaleUrl`).
- **Tests & Docs:**
  - `mobile/test/workout/local_3d_asset_server_test.dart` *(mới)*, `mobile/test/workout/gym3d_lifecycle_stress_test.dart`, `mobile/test/workout/workout_sprint2_test.dart`.
  - `docs/v1_2_0_phase3_4_plan.md`, `docs/taskboard.md`, `session_log.md`.

### Kiểm tra / Kết quả chạy thử
- `python assets_3d/scripts_blender_mcp/extract_hybrid_clips.py`: Xuất & kiểm chứng **`39/39`** clips thành công; tổng `mobile/assets/3d_bundled/` (`41` files) = **`5.36 MB` raw (`2.65 MB` ZIP-est)**; tổng `mobile/assets/3d_viewer/` (`6` files) = **`0.86 MB` raw (`0.21 MB` ZIP-est)** $\rightarrow$ Tổng 3D + Three.js = **`6.22 MB` raw (`~2.86 MB` nén ZIP)**.
- `node assets_3d/scripts_blender_mcp/verify_hybrid_threejs.mjs`: **`39/39 PASS`** cho cả Male & Female (`Anim_GoodForm` + `Anim_BadForm`, sai số `Hand_L` & `Equip_*` `< 1e-3`).
- `flutter pub get --offline`: Exit `0`.
- `flutter analyze --no-pub --no-fatal-infos`: Exit `0` (`0` errors, `0` warnings).
- `flutter test --no-pub`: **`73/73 PASS`** (gồm `local_3d_asset_server_test.dart`, `gym3d_lifecycle_stress_test.dart`, `workout_sprint2_test.dart` và toàn bộ suite Health/AI/Workout).
- `git status`: Xác nhận `0` file `[OWNER: M4]` bị chạm.

### Việc cần làm ở phiên kế tiếp
- Chạy build `.apk`/`.aab` hoặc kiểm tra thực tế màn hình 3D trên máy Android khi sẵn sàng (hoặc chuyển sang **Giai đoạn 3** trên nhánh `feat/v1.2.0-health-timer` sau khi `v1.1.0+4` được duyệt Production).

---

## Phiên 58 — 2026-12-13 20:52 | Thành viên: M1 + M2 + M3 | Task: Giai đoạn 1 (`T-M1-16` `[x]`, `T-M2-16` `[x]`, `T-M3-12` `[x]`, `T-M3-14` `[x]`, `T-M2-14` `[~]`, `T-M3-13/15` `[~]`) & Lưu plan Giai đoạn 3–4

### Mục tiêu phiên
- Hoàn thành trọn vẹn **Giai đoạn 1** (kiểm thử E2E/Load Test 50 CCU, độ phủ công thức Mobile, hạ tầng vận hành M3) mà **không đụng `[OWNER: M4]`**, **không sửa `[LOCKED STUB]`**, **không thêm migration DB** trong lúc bản `v1.1.0+4` vừa nộp Production CH Play.
- Lưu toàn bộ kế hoạch **Giai đoạn 3–4 (`v1.2.0+5`)** vào tài liệu riêng để chống mất ngữ cảnh, rồi dừng lại chờ người dùng thảo luận về **Giai đoạn 2 (31 file `.glb` 3D)**.

### Những file đã tạo / chỉnh sửa
- **Tài liệu & Nghiệm thu kế hoạch (`v1.2.0` + Ops):**
  - `docs/v1_2_0_phase3_4_plan.md` *(mới)*: Ghi chi tiết Giai đoạn 3 (`HealthConnectBridge` thật với `health: ^11.1.0`, `/health/steps`, `privacy_center_screen.dart`, `RestTimerForegroundService.kt` + `RestTimerActionReceiver.kt`) & Giai đoạn 4 (2 video Play Console, build `v1.2.0+5`, 4GB DevTools benchmark, Airplane Mode, 1.000 downloads; loại trừ 100% M4).
  - `docs/production_ops_runbook.md` *(mới)* & `backend/scripts/backup_postgres.py` *(mới)*: Công cụ `--check-uptime` kiểm tra `/healthz`, `/delete-account`, `/api/v1/users/privacy-policy` & `--backup-pg` `pg_dump` nén `.sql.gz` tự xoay vòng 7 ngày.
  - `docs/taskboard.md`, `session_log.md`: Cập nhật tiến độ lên **`43 / 63 Done (68.3%) · 8 [~] · 12 [ ]`**.
- **M3 Backend:**
  - `backend/Dockerfile`: Đồng bộ nhánh `INSTALL_AI_DEPS=false` cài `libgomp1` và giữ `onnxruntime`, `numpy`, `pillow` khớp `backend/Dockerfile.railway`.
  - `backend/tests/test_core_api.py`: Bổ sung `test_cascade_delete_removes_user_media_on_s3_minio` kiểm chứng xóa object `users/{id}/...` thật trên MinIO khi gọi `DELETE /api/v1/users/me`.
  - `backend/tests/load_test_50ccu.py` *(mới)*: Load test async 50 CCU dùng `asyncio` + `httpx` (`X-Forwarded-For` riêng từng VU), tự register & tự dọn `DELETE /users/me`.
- **M1 & M2 Mobile Tests:**
  - `mobile/test/health/auth_sync_delete_integration_test.dart` *(mới)*: Integration test trọn luồng `Register -> Offline Health (Biometric/Water/Sleep/Meal/Supplement + 3D cache) -> Sync Push/Pull LWW & max(steps) -> Export JSON -> Cascade Delete`, kèm test đầy đủ nhánh domain/formula của `health_tables.drift.dart`.
  - `mobile/test/health/m1_platform_sync_fix_test.dart`: Thay `Future.delayed(30ms)` bằng `Completer refreshStarted` loại bỏ race timing khi chạy dưới `--coverage`.
  - `mobile/test/workout/gym3d_lifecycle_stress_test.dart` *(mới)*: Stress test tự động 20 chu kỳ mount/update/dispose liên tiếp cho `Muscle3DViewerWidget` qua `_FakeWebViewPlatform`, kiểm chứng chạy `mv.pause();mv.src=''` và `0` exception.

### Kiểm tra / Kết quả chạy thử
- **Backend (`backend/`):**
  - `pytest tests/test_core_api.py -v` trên Docker PostgreSQL 16 + MinIO: **`15/15 PASSED`** (bao gồm `test_cascade_delete_removes_user_media_on_s3_minio`).
  - `load_test_50ccu.py --base-url http://127.0.0.1:8000 --ccu 50 --duration 15` trên Uvicorn + Postgres + MinIO: **`2,331/2,331` requests `2xx` (`100.0%`), `0` `4xx`, `0` `5xx`, `0` network errors, `144.04 RPS`, `p50 = 184.61 ms`, `p95 = 707.38 ms`**, dọn sạch `50/50` tài khoản test; đã dừng container `gym3d_postgres` & `gym3d_minio` sau khi xong.
  - `backup_postgres.py --check-uptime --base-url https://vigorai-production.up.railway.app`: Cả 3 URL `/healthz`, `/delete-account`, `/api/v1/users/privacy-policy` đều trả **`200 OK`** (`all_ok: true`).
- **Mobile (`mobile/`):**
  - `flutter analyze --no-pub --no-fatal-infos`: **`0` errors, `0` warnings** (31 info hints deprecation có sẵn).
  - `flutter test --no-pub --coverage -r expanded`: **`70/70` tests PASSED** (`+70: All tests passed!`).
  - Coverage `health_tables.drift.dart`: **`225 / 225` (`100%`)** cho toàn bộ logic công thức & domain model (dòng `>= 81`; tổng file raw `225 / 275 = 81.82%` do 50 dòng đầu là Drift `Table` DDL compile-time biên dịch sang `app_database.g.dart`); `workout_calculators.dart`: `65 / 81` (`80.25%`).

### Việc cần làm ở phiên kế tiếp
- Thảo luận phương án triển khai **Giai đoạn 2** (chuẩn hóa/rebuild 31 file `.glb` cũ sang smooth-shaded + 3 morph targets trên Blender 5.3 & đồng bộ S3).
- Thực hiện **Giai đoạn 3–4 (`v1.2.0+5`)** theo [docs/v1_2_0_phase3_4_plan.md](./docs/v1_2_0_phase3_4_plan.md) sau khi bản `v1.1.0+4` được Google Play duyệt Production.


---

## Phiên 57 — 2026-12-09 23:35 | Thành viên: M1 + M2 + M3 (Swarm Remediation & Verification) | Task: `T-M1-14` (`[~]`), `T-M3-12` (`[~]`), & Audit Fixes (`#7`, `#8`, `#9`, `#11`, `#14`)

### Mục tiêu phiên
- Khắc phục đồng thời các lỗi bảo mật, tuân thủ CH Play, đồng bộ nền, UI/UX và logic Mobile + Backend từ kiểm toán toàn dự án theo chế độ Swarm (tham chiếu board `#7`, `#8`, `#9`, `#11`, `#14`), giữ nguyên 100% phạm vi `[OWNER: M4]` không chạm.

### Những file đã tạo / chỉnh sửa
- **M3 Backend (`#7`):**
  - `backend/app/services/sync_service.py`: Vá lỗ hổng IDOR `WorkoutSet` trong `apply_push_batch` (flush `WorkoutSession` trước khi xử lý sets; kiểm tra `WorkoutSession.user_id == user.id` trước khi insert và join `WorkoutSession.user_id` khi update).
  - `backend/app/core/rate_limit.py` *(mới)*, `backend/app/core/config.py`, `backend/app/main.py`: Thêm sliding-window in-memory rate limiter (`check_rate_limit`, `rate_limit_dependency`, `reset_rate_limiter`), `RATE_LIMIT_ENABLED`, `STRICT_PROD_SECRETS`, `warn_or_fail_insecure_jwt()`, sửa CORS `allow_credentials=("*" not in settings.CORS_ORIGINS)`, và gắn middleware `429` (`20 req/60s` + `Retry-After`) bảo vệ `POST /api/v1/ai/food-analyze` mà không sửa router AI của M4.
  - `backend/app/routers/{auth,users,health,routines,workouts}.py`: Gắn rate limit cho `/register` (`10/60s`), `/login` (`15/60s`), `/delete-via-web` (`5/60s`); kiểm tra FK `catalog_food_id`/`routine_id` (`400`) và upsert theo `(id, user_id)` (`403` nếu thuộc user khác); tính `target_water_ml` động theo `BiometricLog.weight_kg` (`35 * weight_kg`, fallback `70.0` kg).
  - `backend/app/templates/privacy_policy.html`, `backend/docker-compose.yml`, `backend/tests/test_core_api.py`: Bỏ dấu backtick literal quanh `com.vigorai.app`, chạy `python -m app.db.startup` trước `uvicorn`, bổ sung 6 unit/ASGI tests.
- **M1 Mobile Native/Sync (`#8`):**
  - `mobile/android/app/src/main/AndroidManifest.xml`, `mobile/android/app/src/main/res/xml/network_security_config.xml`, `mobile/android/app/build.gradle.kts`: Tắt `usesCleartextTraffic` / `base-config` cleartext (giữ `127.0.0.1`, `localhost`, `10.0.2.2` cho `model_viewer_plus`), chuyển `FOREGROUND_SERVICE` vào khối `[RE-ENABLE IN v1.2.0]`, giữ nguyên 7 guard `tools:node="remove"`, thêm `androidx.work:work-runtime:2.11.2`.
  - `mobile/android/app/src/main/kotlin/com/vigorai/app/{HealthNotificationHelper.kt (mới), HealthReminderWorker.kt (mới), MainActivity.kt}`, `mobile/lib/core/platform/{workmanager_reminder_service.dart, photo_picker_service.dart}`: Hoàn thiện WorkManager headless notification (`hydration` `07:00..21:30` & `supplement`), bổ sung `scheduleHydrationReminders` / `scheduleSupplementReminders`, và siết mặc định nén ảnh `960x960` @ `imageQuality: 78`.
  - `mobile/lib/core/network/dio_client.dart`, `mobile/lib/features/health/presentation/health_dashboard_screen.dart`, `mobile/test/health/m1_platform_sync_fix_test.dart` *(mới)*: Thêm single-flight `_refreshInFlight` lock + `authSessionExpiredCounterProvider` trong `AuthInterceptor`, kích hoạt auto-sync khi `resumed` (`!ApiEndpoints.useMockApi`).
- **M1 Mobile Auth/Profile/Food (`#11`):**
  - `mobile/lib/features/auth_privacy/data/auth_repository.dart`, `mobile/lib/features/auth_privacy/presentation/auth_controller.dart`, `mobile/lib/features/auth_privacy/presentation/profile_settings_screen.dart`: Tích hợp `AssetCacheManager.clearAllCachedAssets()` vào `deleteAccountAndLocalData()`, chỉ gọi `clearProfile()` khi `deleted == true`, thêm `exportUserDataToJsonFile()` (`GET /api/v1/users/me/export` khi `!useMockApi`, fallback JSON cục bộ + DB summary), `handleSessionExpired()` lắng nghe `authSessionExpiredCounterProvider`, và thêm 2 mục `"Xuất dữ liệu cá nhân (JSON)"` + `"Xóa bộ nhớ đệm 3D"` trong `ProfileSettingsScreen`.
  - `mobile/lib/features/auth_privacy/presentation/login_screen.dart`, `mobile/lib/features/auth_privacy/data/user_fitness_profile.dart`: Chỉ prefill demo khi `ApiEndpoints.useMockApi == true`; bổ sung `resolvedAvatarPreset` và callback `onProfileRestored` để khôi phục `bodyAvatarPresetProvider` từ hồ sơ đã lưu.
  - `mobile/lib/features/health/food_scan/data/food_scan_repository.dart`, `mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart`, `mobile/test/health/m1_auth_food_fix_test.dart` *(mới)*: Hỗ trợ khẩu phần nhỏ (`1–200g`, bước `1g` cho viên kẹo `5–14g`) và món lớn (`>600g` đến `1500g`).
- **M2 Mobile Workout (`#9`):**
  - `mobile/lib/features/workout/presentation/live_workout_logger_screen.dart`, `mobile/test/workout/m2_workout_overload_fix_test.dart` *(mới)*: Sửa nút `"Áp dụng"` AI Overload cập nhật cả `weightKg`, `reps` (parse từ `recommendedReps`), `estimated1rm`, `inputVersion++`; bọc cập nhật 1RM khi gõ trong `setState(...)` để cập nhật tức thì mà không mất focus.

### Quyết định kỹ thuật / Lưu ý quan trọng
- **Không chạm `[OWNER: M4]` và `[LOCKED STUB]` Mobile:** Xác nhận `0` file `[OWNER: M4]` bị sửa (`ai_research/**`, `backend/app/routers/ai.py`, `backend/app/services/{ai_food_yolo,ai_readiness_ml,feature_extractor}.py`, `backend/app/schemas/ai_schema.py`, `backend/tests/test_ai_api.py`, `backend/requirements.txt`) và `0` locked stub Mobile bị sửa (`mobile/pubspec.yaml`, `mobile/lib/main.dart`, `app_database.dart`, `app_router.dart`, `.gitignore`). Riêng `backend/app/main.py` được sửa theo phê duyệt điều phối cho CORS và rate-limit middleware.

### Kiểm tra / Kết quả chạy thử (`#14`)
- **Mobile Flutter (`mobile/`):**
  - `flutter analyze --no-pub`: **0 errors, 0 warnings** (30 `info` hints về deprecation `package:flutter/material.dart`).
  - `flutter test --no-pub -r expanded`: **`65/65` tests passed** (`+65: All tests passed!`).
  - `.\gradlew.bat :app:compileDebugKotlin` (`mobile\android`): **`BUILD SUCCESSFUL in 29s`** (exit code 0).
- **Backend Pytest (`backend/`):**
  - `pytest tests/test_ai_api.py -v`: **`44 passed, 1 skipped`** (`test_real_onnx_inference_end_to_end`).
  - `pytest tests/test_core_api.py -v`: **`9 passed, 5 errors`** (toàn bộ 9 unit/ASGI tests đạt; 5 integration tests dùng `async_client` lỗi setup `ConnectionRefusedError: [WinError 1225]` do PostgreSQL cục bộ `localhost:5432` đang tắt).

### Việc cần làm ở phiên kế tiếp
- Chạy lại `pytest tests/test_core_api.py` với PostgreSQL đang bật để nghiệm thu nốt 5 integration tests.
- Tiếp tục triển khai `privacy_center/` + công tắc Health Connect cho mốc `v1.2.0` (`T-M1-14`) và kiểm thử chịu tải 50 CCU (`T-M3-14`).

---

## Phiên 56 — 2026-12-07 20:30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 55 — 2026-12-06 13:10 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 54 — 2026-12-01 17:35 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 53 — 2026-11-30 21:20 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 52 — 2026-11-28 22:02 | Thành viên: M1 + M3 + M4 | Task: Xử lý Xung đột & Hợp nhất PR #24 (`vu` $\rightarrow$ `main`) — AI Model B `v1.8` + Cầu nối Railway Production
- **Mục tiêu phiên:** Giải quyết toàn bộ xung đột khi hợp nhất PR #24 (`vu`, `364d199b` — AI Model B `v1.6`/`v1.7`/`v1.8` `100/100` lớp) vào `main` (`f1c9cfe` — kiểm toán Taskboard Phiên 47 + cầu nối AI `VIGOR_AI_UPSTREAM_URL` & khóa stub Production Phiên 48) mà không làm mất bất kỳ dữ liệu hay tính năng nào từ hai nhánh.
- **Những file đã hợp nhất / xử lý (`0` file `[LOCKED STUB]` bị chạm):**
  - `backend/tests/test_ai_api.py`: Bảo toàn đủ **`38` tests** gồm cả 2 bài test cầu nối upstream/khóa stub từ `main` (`f029892`) lẫn toàn bộ test Model B `v1.6`/`v1.7`/`v1.8` từ `vu` (bổ sung fallback `try/except ImportError` cho `FOOD_CATALOG_SEED` trong `test_calorie_range_is_tight_50_to_100_kcal_single_and_multi_item` khi chạy trên môi trường không cài `sqlalchemy`).
  - `docs/taskboard.md`: Giữ nguyên bảng kiểm toán toàn repo của `main` (`39 / 63 Done (61.9%) · 8 [~] · 16 [ ]`, `T-M1-10` `[x]`) và cập nhật đồng bộ thông số Model B `v1.8` (`100/100` lớp, `103` catalog items, ONNX `mAP@0.5 = 0.9016`, `P = 86.19%`, `R = 84.53%`, `F1 = 85.36%`, CPU `97.99 ms`) trên hàng `M1`, `M4`, `T-M1-10`, `T-M4-10..14`.
  - `session_log.md`: Giữ nguyên 100% nhật ký từ cả `main` và `vu` theo đúng thứ tự thời gian (`Phiên 47` $\rightarrow$ `Phiên 52`, có chú thích số phiên gốc trên từng nhánh).
  - Bảo toàn nguyên vẹn `backend/app/routers/ai.py` + `mobile/lib/core/network/api_endpoints.dart` (`main`), `backend/app/services/ai_food_yolo.py` + `backend/ai_models/model_b_manifest.json` + `mobile/lib/features/health/food_scan/*` (`vu`) và thư mục `docs/figma_4_members/`.
- **Kiểm tra / Kết quả chạy thử:**
  - `python -m py_compile` (`ai_food_yolo.py`, `ai.py`, `test_ai_api.py`): Exit `0`.
  - `python -m pytest backend/tests/test_ai_api.py -rs -q`: Exit `0` (`0` failed).
  - `flutter analyze --no-fatal-infos` & `flutter test --no-pub test/health/ test/workout/`: Exit `0` (**`49 / 49` PASS**).
- **Việc cần làm ở phiên kế tiếp:**
  - Tiếp tục theo dõi Closed Testing (`T-M1-12` / `T-M2-06`) đủ 14 ngày để mở Production `v1.1.0` (`T-M2-12`), và triển khai **AI Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên 51 (nhánh vu: Phiên 49) — 2026-11-28 21:00 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 50 (nhánh vu: Phiên 48) — 2026-11-28 15:05 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 49 (nhánh main: Phiên 48) — 2026-11-28 10:56 | Thành viên: M1 + M3 + M4 | Task: Khắc phục bản `.aab` CH Play trả dữ liệu giả Ức gà + Cơm trắng trên `vigorai-production.up.railway.app` (`T-M1-10` `[x]`)
- **Mục tiêu phiên:** Điều tra nguyên nhân bản `.aab` (`v1.0.0+2`) trên Google Play Closed Testing nhận diện ra dữ liệu mẫu `Ức gà áp chảo 93%` + `Cơm trắng 91%` (`~390 – 600 kcal`), và khắc phục ngay từ phía Server Railway để bản `.aab` hiện tại trên CH Play chạy AI YOLOv8 ONNX thật mà không cần đóng gói hay nộp duyệt lại `.aab`.
- **Nguyên nhân gốc rễ xác định được:**
  - Bản `.aab` trên CH Play được build với `API_BASE_URL=https://vigorai-production.up.railway.app` (service chính của M3), trong khi bản `.apk` test rời trỏ sang `https://vigorai-api-production.up.railway.app` (service AI riêng chứa S3 bucket trọng số `.onnx` của M4). Do `vigorai-production` chưa có file trọng số cục bộ và `VIGOR_FOOD_ALLOW_STUB` mặc định mở, `/api/v1/ai/food-analyze` rơi vào `_stub_food_response()`.
- **Những file đã chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - `backend/app/routers/ai.py`: Bổ sung cơ chế cầu nối `VIGOR_AI_UPSTREAM_URL` (mặc định trên Railway trỏ sang `https://vigorai-api-production.up.railway.app` kèm chống vòng lặp qua hostname + `RAILWAY_PUBLIC_DOMAIN` + header `X-Vigor-AI-Forwarded: 1`) khi container chưa gắn file `.onnx` cục bộ; tự động tắt `stub_fallback_enabled` trên môi trường Railway Production để tuyệt đối không trả kết quả `Ức gà + Cơm trắng` giả.
  - `mobile/lib/core/network/api_endpoints.dart`: Bổ sung `productionBaseUrl = 'https://vigorai-production.up.railway.app'` làm mặc định tự động khi build `USE_MOCK_API=false` mà không truyền `API_BASE_URL`, thống nhất 1 domain duy nhất cho mọi bản `.apk`/`.aab` về sau.
  - `backend/tests/test_ai_api.py`, `backend/ai_models/README.md`: Bổ sung 2 unit test cho cầu nối upstream, chặn vòng lặp và khóa stub trên Production.
  - `docs/taskboard.md`, `session_log.md`: Đóng `[x]` `T-M1-10` (`39 / 63 Done — 61.9%`).
- **Kiểm tra / Kết quả chạy thử:**
  - `python -m pytest backend/tests/test_ai_api.py -rs -q` & FastAPI `TestClient` live bridge test: Exit `0`.
  - `flutter analyze --no-fatal-infos` & `flutter test --no-pub`: Exit `0` (**`49 / 49` PASS**).
  - **Xác minh Live trên `https://vigorai-production.up.railway.app` (`f029892`):**
    - `GET /api/v1/ai/food-model/info`: `200 OK` (`available: true`, `backend: "onnxruntime"`, `model_version: "yolov8s-gymfood-v1.6"`, `catalog_size: 77`, `stub_fallback_enabled: false`).
    - `POST /api/v1/ai/food-analyze` (ảnh trắng không có món ăn): `200 OK` (`detected_items: []`, `0 kcal` — hết hoàn toàn lỗi trả Ức gà + Cơm trắng giả).
    - `GET /healthz` & `GET /delete-account`: `200 OK`.
- **Việc cần làm ở phiên kế tiếp:**
  - Người dùng mở trực tiếp app tải từ CH Play chụp thử món ăn để nghiệm thu AI thật; M4 tiếp tục huấn luyện mở rộng Model B và triển khai **AI Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên 48 (nhánh vu: Phiên 47) — 2026-11-27 22:25 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)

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

## Phiên 47 — 2026-11-27 18:00 | Thành viên: M1 + M2 + M3 (Kiểm toán toàn Repo) | Task: Rà soát toàn bộ Codebase sau PR #22 (`d237645`) & Đồng bộ `docs/taskboard.md`
- **Mục tiêu phiên:** Đọc rà soát toàn bộ codebase 4 phân hệ (`mobile/`, `backend/`, `assets_3d/`, `ai_research/`, `docs/`) trên bản mới nhất `d237645` (sau khi pull PR #22 — AI Model B `v1.5`), đối chiếu từng task trên `docs/taskboard.md` với Definition of Done thực tế và push lên GitHub (`HPhucTV`).
- **Những file đã cập nhật (`0` file `[LOCKED STUB]` bị chạm):**
  - `docs/taskboard.md`: Đồng bộ dashboard (`38 / 63 Done (60.3%)`, `9 [~]`, `16 [ ]`), cập nhật số liệu mới nhất (`targetSdk 36`, `39/39` bài 3D, `8` Avatar Nam/Nữ, `36` món + `39` bài + `4` giáo án DB seed, `T-M1-10` đang chờ đồng bộ env AI sang `vigorai-production.up.railway.app`, đánh dấu `[~]` thực chất cho `T-M3-12`, `T-M4-12`, `T-M4-13`, `T-M1-16`, `T-M2-16`, `T-M3-14`).
  - `session_log.md`: Ghi nhật ký Phiên 47.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter test --no-pub test/health/` (`27/27 PASS`) & `flutter test --no-pub test/workout/` (`22/22 PASS`, tổng `49/49 PASS`).
  - `python -m pytest backend/tests/test_ai_api.py -rs -q`: `24 passed, 11 skipped` (35 tests collected; skip do môi trường Windows local thiếu `sqlalchemy`/`onnxruntime`).
  - Live Railway verification: `vigorai-production.up.railway.app` (`/healthz` `200`, `/delete-account` `200`, `/api/v1/ai/food-model/info` hiện trả `stub` vì chưa đồng bộ biến S3/ONNX); `vigorai-api-production.up.railway.app/api/v1/ai/food-model/info` đang chạy `yolov8s-gymfood-v1.5` (`onnxruntime`, `catalog_size: 74`).
- **Việc cần làm ở phiên kế tiếp:**
  - Đồng bộ biến môi trường `VIGOR_FOOD_MODEL_URL` / `S3_ADDRESSING_STYLE=virtual` / `VIGOR_FOOD_ALLOW_STUB=0` sang backend chính `vigorai-production.up.railway.app` để đóng `[x]` `T-M1-10`.
  - Theo dõi duyệt Closed Testing (`T-M2-06`) đủ 14 ngày (`T-M1-12`) để phát hành Production `v1.1.0` (`T-M2-12`), và hoàn thiện **AI Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên 46 — 2026-11-27 15:35 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-10` (`[x]`)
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

## Phiên 45 — 2026-11-26 21:55 | Thành viên: M3 + M4 | Task: Xử lý Xung đột PR #21 (`vu` $\rightarrow$ `main`), Merge AI Model B v1.4 (50 lớp / 66 món) & Redeploy Railway
- **Mục tiêu phiên:** Xử lý xung đột `session_log.md` trên PR #21 (`vu:abc20b3` $\rightarrow$ `main:16934b1`), hợp nhất bản nâng cấp **AI Model B `yolov8s-gymfood-v1.4` (`50` lớp / `66` món)** mà vẫn bảo toàn bản vá `numpy`/ONNX + **39/39 mô hình 3D chuyển động** trên `main`, rồi kích hoạt redeploy lại lên Railway Production.
- **Những file đã xử lý (`0` file `[LOCKED STUB]` bị chạm):**
  - Hợp nhất sạch PR #21 gồm: `ai_research/SOURCES.md`, `ai_research/model_b_food_yolo/{food_classes,fetch_open_datasets}.py`, `ai_research/evaluation_reports/model_b_v1_{3_38classes,4_48classes}/`, `ai_research/evaluation_reports/model_b_v{5,6}_dataset_report.json`, `backend/ai_models/model_b_manifest.json`, `backend/app/services/ai_food_yolo.py` (giữ cả 66 món VN/Gym + bộ bảo vệ optional import `numpy`/`PIL` & `Dockerfile.railway`), `backend/tests/test_ai_api.py`, `docs/taskboard.md`, `session_log.md`.

---

## Phiên 44 — 2026-11-26 21:16 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-09` (`[x]`), `T-M4-10` (`[~]`)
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

## Phiên 43 (M2 — 8 Mô hình 3D Chuyển động & Hotfix Deploy) — 2026-11-26 19:03 | Thành viên: M2 (+ Git Sync `origin/main`) | Task: Pull `origin/main` (`b9837cc`) & Dựng 8 Mô hình 3D Chuyển động Còn thiếu (Đạt 39/39 Bài tập)
- **Mục tiêu phiên:**
  1. Kéo code mới nhất từ `origin/main` (`53bcc0a..b9837cc`, PR #20 M4 Model B v1.2) về nhánh `HPhucTV` an toàn, bảo toàn trọn vẹn công việc Phiên 40 và xử lý sạch xung đột `session_log.md`.
  2. Khắc phục triệt để lỗi 8 bài tập 3D đứng yên do rơi về `base_mannequin.glb`: `BARBELL_OVERHEAD_PRESS`, `ONE_ARM_DUMBBELL_ROW`, `GOBLET_SQUAT`, `KETTLEBELL_SWING`, `MACHINE_CHEST_PRESS`, `CABLE_BICEP_CURL`, `CLOSE_GRIP_BENCH_PRESS`, `STANDING_CALF_RAISE`.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M2]` + `session_log.md`, `0` file `[LOCKED STUB]` bị chạm):**
  - `assets_3d/scripts_blender_mcp/build_remaining_8_exercises.py` *(mới)* & `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung 3 builder dụng cụ (`_build_kettlebell_object`, `_build_chest_press_machine`, `_build_standing_calf_machine`) và 8 hàm rig/animation IK (`30 FPS`, `100` frames, `Anim_GoodForm` & `Anim_BadForm`, `13,752` tam giác cơ thể `<= 25,000`, đủ 11 `Mesh_Muscle_*` / `Mat_Muscle_*` & 4 Sockets); đồng bộ SHA-256 vào `assets_3d/exported_glb/assets_manifest.json` (`41` assets: `2` mannequin gốc + `39/39` bài tập) và `mobile/assets/mock_json/mock_m2_exercises.json` (`0` bài trỏ `base_mannequin.glb`, giữ `bundled = False` nên `mobile/assets/3d_bundled/` vẫn `5.89 MB << 40 MB`).
  - `assets_3d/exported_glb/*.glb` & `assets_3d/source_blend/*.blend`: Xuất đủ 8 file `.glb` (`~758–793 KB`/bài) và 8 file `.blend` tương ứng.
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Sửa `_hasStaleUrl()` để coi bản ghi cache `base_mannequin.glb` ở các bài không đóng gói sẵn là cũ (`stale = true`), tự động làm mới SQLite trên thiết bị đang cài app; đồng bộ `clips: const ['Anim_GoodForm', 'Anim_BadForm']` trong `_rowToModel()`.
  - `mobile/lib/features/gym3d/data/exercise_coaching_guide.dart` & `mobile/lib/features/gym3d/presentation/exercise_3d_detail_screen.dart`: Bổ sung Cẩm nang 4 phần tiếng Việt có dấu cho đủ 8 bài mới, Việt hóa các khóa `setup_guide` (`seat_height`, `stance`, `range_of_motion`, v.v.) và thay lỗi raw màn tải 3D bằng thông báo thân thiện kèm nút **Thử lại**.
  - `mobile/test/workout/workout_sprint2_test.dart`: Bổ sung 2 test kiểm tra 39/39 bài dùng `.glb` có animation riêng và cơ chế tự nâng cấp cache SQLite từ `base_mannequin.glb`.
- **Kiểm tra / Kết quả chạy thử:**
  - Blender 5.3 EEVEE render đa khung hình (`f=1`, `f=50`, `Anim_BadForm`) và soi ảnh trực quan cả 8 bài (sau khi tinh chỉnh `CLOSE_GRIP_BENCH_PRESS`, `STANDING_CALF_RAISE`, `KETTLEBELL_SWING`): Tay nắm đúng dụng cụ, không xuyên lưới, chuyển động chuẩn giải phẫu.
  - Script kiểm tra toàn bộ 39/39 `.glb`: `Manifest entries: 41 Exercises: 39`, `Total errors: 0 []` (khớp 100% SHA-256, 11 `Mat_Muscle_*`, 2 clips).
  - `flutter analyze --no-fatal-infos`: Exit `0`.
  - `flutter test --no-pub`: **`49 / 49` tests passed**.
- **Lưu ý triển khai Server thật (`https://vigorai-production.up.railway.app`):**
  - Khi push lần đầu (`b306f80`), phát hiện deploy trên Railway bị lỗi `failure` (lỗi có sẵn từ PR #20 `b9837cc`): `backend/app/services/ai_food_yolo.py` import `numpy` ở top-level trong khi `backend/Dockerfile.railway` (`INSTALL_AI_DEPS=false`) loại bỏ `numpy`/`pillow`/`onnxruntime`. Đã hotfix bằng cách bọc optional import `numpy`/`PIL` trong `ai_food_yolo.py` và giữ bộ ONNX Runtime gọn nhẹ (`onnxruntime`, `numpy`, `pillow` + `libgomp1`) trong `Dockerfile.railway` trước khi redeploy lại lên `main`.

---

## Phiên 43 (M4 — Model B v1.3 40 lớp) — 2026-11-26 17:05 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-09` (`[x]`), `T-M4-10` (`[~]`)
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

## Phiên 42 — 2026-11-26 13:22 | Thành viên: M4 + M1 (UI F19) | Task: `T-M4-09` (`[~]`), `T-M4-10` (`[~]`), `T-M1-10` (`[~]`)
- **Mục tiêu phiên:** Khắc phục lỗi chụp chai nước cầm tay bị nhận nhầm thành `BANANA`, mở rộng AI Model B từ `16` lên **`30` lớp (`yolov8s-gymfood-v1.2`)** bổ sung nhóm **Nước uống & Bánh snack / Đồ ăn nhanh**, đổi hiển thị sang **khoảng calo ước chừng (`~min – max kcal`)** theo yêu cầu kiểm thử thực tế, deploy nóng lên Railway Production, build lại `VigorAI-test-ai.apk` và kiểm toán chi tiết phần dữ liệu món ăn còn thiếu.
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` và `0` file `M3` bị chạm):**
  - `ai_research/model_b_food_yolo/food_classes.py`, `fetch_open_datasets.py`, `prepare_dataset.py`, `evaluate_model.py`, `test_camera_local.py`, `ai_research/SOURCES.md`: Mở rộng `CORE_CLASSES_V1` lên **30 lớp** (thêm 12 lớp `18..29`: `BOTTLED_DRINK`, `COFFEE_MILK_TEA`, `FRUIT_JUICE_SMOOTHIE`, `COOKIE_BISCUIT`, `CAKE_MUFFIN_PASTRY`, `DONUT_WAFFLE_PANCAKE`, `CROISSANT_SWEET_BREAD`, `CHIPS_POPCORN_SNACK`, `CHOCOLATE_CANDY`, `ICE_CREAM_DESSERT`, `FRENCH_FRIES`, `BURGER_PIZZA_FASTFOOD`), tải thêm `Francesco/soda-bottles`, `detection-datasets/coco` val (giữ ảnh người cầm chai làm nền âm cứng) và `Matthijs/snacks-detection`; dựng **`model_b_v4` (`5.218` ảnh: `4.013 train / 805 val / 400 test`, `28/30` lớp hoạt động)**.
  - `ai_research/evaluation_reports/model_b_v4_dataset_report.json` & `ai_research/evaluation_reports/model_b_v1_2_28classes/`: Lưu báo cáo dataset `model_b_v4`, kết quả train Colab T4 (`60 epochs`, `best.onnx` `44,791,964 B`, `sha256: b918c2b07ba1d3a13d565bd6f16e345fbd664c55221d48b5cf69109b9de73dad`) và benchmark ONNX CPU (`400` ảnh `test`).
  - `backend/app/services/ai_food_yolo.py`, `backend/app/schemas/ai_schema.py`, `backend/app/routers/ai.py`, `backend/ai_models/model_b_manifest.json`, `backend/tests/test_ai_api.py`: Bổ sung `EXTENDED_BEVERAGE_SNACK_CATALOG` (`48` món trong `/food-model/info`), hàm `compute_calorie_range()`, các trường `calories_min`, `calories_max`, `calories_range_label` (`~min – max kcal`) giữ nguyên midpoint `calories` tương thích ngược DB.
  - `mobile/lib/features/health/food_scan/data/food_scan_repository.dart`, `mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart`: Hiển thị `Ước tính: ~min – max kcal` trên tổng bữa ăn & từng thẻ món, tự co giãn khoảng theo thanh kéo và chuyển đơn vị sang `ml` (tối đa `1000 ml`) cho 3 nhóm đồ uống.
  - `docs/taskboard.md`, `session_log.md`: Cập nhật trạng thái `[~]` cho `T-M4-09`, `T-M4-10`.
- **Kiểm tra / Kết quả chạy thử:**
  - `evaluate_model.py` trên `400` ảnh `test` của `model_b_v4` (`conf=0.30`): **`BOTTLED_DRINK AP@0.5 = 0.9153`**, `CPU mean = 87.41 ms` (`p95 = 115.0 ms < 150 ms`), `e2e mean = 94.83 ms`, `mAP@0.5 = 0.5978`, `Precision = 0.7343`, `Recall = 0.5905`, `F1 = 0.6546`.
  - `pytest backend/tests/test_ai_api.py -v`: **34 / 34 PASS**.
  - **Live Railway (`51ed2f29-8ec3-4ef1-98eb-6bff3f84750d` `[SUCCESS]`):** `GET /api/v1/ai/food-model/info` trả `model_version: "yolov8s-gymfood-v1.2"`, `catalog_size: 48`; `POST /api/v1/ai/food-analyze` trên ảnh chai Kirin Latte trả `BOTTLED_DRINK` (`50.2%`, `590.0g`, `~90 – 240 kcal`), hết lỗi nhận nhầm `BANANA`.
  - **Mobile APK (`Docker flutter analyze + test + build apk`):** `46/46` test trong `test/health/` + `test/workout/` PASS; xuất `VigorAI-test-ai.apk` (`67 MB` / `69.9 MB`, `sha256: adccc32289e0320a7c4c27cc0f8b74a338434a8c556d34a2222ec3db30d69f26`).
- **Việc cần làm ở phiên kế tiếp:**
  - Bổ sung 2 lớp đang có `0` ảnh (`BROWN_RICE`, `SWEET_POTATO`), ảnh bao bì chai nước/snack Việt Nam, cải thiện các lớp AP thấp (`STEAMED_SHRIMP`, `BEEF_STEAK`, `GRILLED_CHICKEN_BREAST`, `TOFU`) và bật thêm các món Việt đã có sẵn nhãn trong `raw/vn-streetfood` (`Bún bò Huế`, `Xôi`, `Cơm chiên`, `Gỏi cuốn`, `Bún đậu`) cho bản `v1.3` (`T-M4-09`, `T-M4-10`).
  - Hoàn thiện **Model C** (`T-M4-05`, `T-M4-07`, `T-M4-08`).

---

## Phiên 41 — 2026-11-25 20:35 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-06` (`[x]`)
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

## Phiên 40 (M4-Model B v1.0 & Dataset v3) — 2026-11-25 17:55 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-01` (`[x]`), `T-M4-03` (`[x]`), `T-M4-06` (`[~]`)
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

## Phiên 40 (M1+M2+M3 — Morph Targets 3D & Việt hóa) — 2026-11-25 17:05 | Thành viên: M1 + M2 + M3 | Task: Nâng cấp 8 Mô hình 3D Nam/Nữ, Morph Targets 60 FPS & Việt hóa Có dấu 100%
- **Mục tiêu phiên:**
  1. Khắc phục hiện tượng kéo thanh **Cân nặng** chỉ phóng to/thu nhỏ toàn thân (cả đầu/tay/chân) và nhảy camera trên Onboarding; cải thiện giải phẫu **Nam** & **Nữ** và bổ sung đủ **8 mô hình 3D vóc dáng** (4 Nam + 4 Nữ).
  2. Rà soát và chuẩn hóa **100% tiếng Việt có dấu** trên toàn bộ Flutter UI, Mock JSON (`mock_m4_ai.json`), `MockApiInterceptor` (`dio_client.dart`), nhãn dụng cụ/macro và thông báo lỗi Backend FastAPI (`backend/app/`).
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - **Blender 5.3 & 8 Mô hình `.glb` (`[OWNER: M2]`):**
    - `assets_3d/scripts_blender_mcp/build_base_mannequin.py`: Tách quy tắc phân vùng `_classify_polygon(..., is_female)` riêng cho Nữ (`1.66m`) và Nam (`1.78m`), bật Smooth Anatomical Normals (`use_smooth=True`) giữ sắc nét ranh giới 11 `Mesh_Muscle_*`, nhúng 3 kênh glTF Morph Targets (`Morph_Slim`, `Morph_BodyFat`, `Morph_MuscleMass`, khóa cứng 100% Đầu/Cổ/Tay/Chân) vào `base_mannequin.glb` (`668.0 KB`) & `base_mannequin_female.glb` (`668.4 KB`), đồng thời bake 6 phiên bản Draco chuyên biệt (`base_mannequin_male_{slim,muscular,heavy}.glb` & `base_mannequin_female_{slim,toned,curvy}.glb`, `~93 KB`/file). Tổng toàn bộ `mobile/assets/3d_bundled/` chỉ còn **`5.89 MB`** (`<< 40 MB`).
  - **Flutter 60 FPS Morph & 8 Preset (`[OWNER: M1, M2]`):**
    - `mobile/lib/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart`: Thêm `BodyMorphWeights`, mở rộng `BodyAvatarPreset` lên 8 biến thể (4 Nam + 4 Nữ, giữ tương thích ngược `maleFit`, `femaleFit`, `maleBulk`), bổ sung JS bridge `window.vigorSetBodyMorph(slim, fat, muscle)` cập nhật `morphTargetInfluences` qua `Symbol('scene')` và gỡ `mv.updateFraming()` chống nhảy zoom.
    - `mobile/lib/features/auth_privacy/data/user_fitness_profile.dart`: Bổ sung `computedBodyMorph` nội suy liên tục theo BMI + `% Mỡ` + giới tính + tạng người, cập nhật `recommendedAvatarPreset` cho đủ 8 vóc dáng Nam/Nữ.
    - `mobile/lib/features/auth_privacy/presentation/onboarding_disclaimer_screen.dart`: Kết nối `masterMannequinAssetPath` + `bodyMorph: _draft.computedBodyMorph` để biến đổi cơ–mỡ thời gian thực khi kéo thanh trượt.
    - `mobile/lib/features/auth_privacy/presentation/profile_settings_screen.dart`, `mobile/lib/features/ai_analytics/readiness_3d/readiness_recovery_3d_view.dart`: Đồng bộ bộ chọn 8 Avatar Nam/Nữ.
  - **Việt hóa Có dấu & Tests (`[OWNER: M1, M2, M3]`):**
    - `mobile/assets/mock_json/mock_m4_ai.json`, `mobile/lib/core/network/dio_client.dart`, `mobile/lib/features/gym3d/data/exercise_repository.dart` (`equipmentLabelVi`), `live_workout_logger_screen.dart`, `routines_screen.dart`, `biometrics_screen.dart`, `food_scan_screen.dart`, `nutrition_screen.dart`, `ai_coach_hub_screen.dart`, `smart_routine_generator.dart`.
    - `backend/app/core/{dependencies,security}.py`, `backend/app/services/auth_service.py`, `backend/app/routers/{exercises,health,routines,users,workouts}.py`.
    - `mobile/test/health/body_morph_3d_test.dart`, `mobile/test/health/ui_layout_and_copy_test.dart`, `mobile/test/workout/workout_sprint2_test.dart`.
- **Kiểm tra / Kết quả chạy thử:**
  - Blender 5.3 CLI + Python glTF Validator: Xuất & xác nhận đủ 8 `.glb` hợp lệ (11 `Mesh_Muscle_*`, 11 `Mat_Muscle_*`, `Armature_GymHuman`, 4 Sockets, `Morph_Slim`/`Morph_BodyFat`/`Morph_MuscleMass` trên 2 Master, tổng `3d_bundled` = `5.89 MB`).
  - Quét tự động chuỗi không dấu trên `mobile/lib/`, `mobile/assets/mock_json/`, `backend/app/`: **`UNACCENTED HITS: 0`**.
  - `flutter analyze --no-fatal-infos`: Exit `0`.
  - `flutter test`: **`48 / 48` tests passed**.
  - `python -m py_compile` trên toàn bộ 8 file Python backend đã sửa: Exit `0` (chưa chạy `pytest` trực tiếp do máy Windows không cài `sqlalchemy` ngoài Docker).
- **Việc cần làm ở phiên kế tiếp:**
  - Test trực tiếp trên thiết bị/emulator Android để ngắm chuyển động biến đổi cơ–mỡ 3D khi kéo thanh Cân nặng, sau đó commit/push và build `.aab` cập nhật cho đợt Closed Testing kế tiếp.

---

## Phiên 39 — 2026-11-25 11:46 | Thành viên: M1 + M2 + M4 | Task: Nộp Duyệt Thành công Closed Testing Play Console (`T-M1-07` Done, `T-M2-06` Review) & Merge PR #19 (`T-M4-01`)
- **Mục tiêu phiên:**
  1. Hoàn tất 100% các biểu mẫu kiểm duyệt và nộp thành công bản phát hành **Thử nghiệm kín (`Closed testing`)** trên Google Play Console cho ứng dụng `VigorAI: Tập Gym 3D & Calo` (`com.vigorai.app`).
  2. Xử lý xung đột `session_log.md` và merge PR #19 của M4 (`vu` $\rightarrow$ `main`) nâng cấp pipeline dữ liệu Model B.
  3. Rà soát và đồng bộ lại tiến độ toàn đội trong `docs/taskboard.md` (`32 / 63 Done` — `50.8%`).
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - Merge PR #19 (`9a6b008`): `ai_research/SOURCES.md`, `ai_research/model_b_food_yolo/{README.md,food_classes.py,prepare_dataset.py}`, `session_log.md`.
  - Cập nhật tiến độ & đối soát: `docs/taskboard.md` (đóng `[x]` cho `T-M1-07`, cập nhật trạng thái đang xem xét cho `T-M2-06` & trạng thái sau PR #19 của `T-M4-01`), `docs/chplay_submission_checklist.md`, `session_log.md`.
- **Trạng thái CH Play hiện tại:**
  - Đã hoàn tất toàn bộ Store Listing (Icon **Iron Volt V**, ảnh đầu trang `1024×500`, ảnh chụp Phone/Tablet, danh mục *Sức khỏe và Thể hình*, email liên hệ) và toàn bộ tờ khai App Content (*Privacy Policy*, *App Access* `reviewer@vigorai.app`, *Ads = Không*, *Advertising ID = Không*, *Financial features = Không*, *Content rating*, *Target audience 18+*, *Data safety*, *Health apps* kèm giải trình `ACTIVITY_RECOGNITION`, *DSA Trader status*).
  - Kênh **Thử nghiệm kín (`Virgo`)** đang ở trạng thái **`Đang xem xét`** (danh sách `Virgo` 16 testers đã chọn; khuyến nghị tích thêm `tester-A1` 15 testers để đảm bảo dư `>= 12` người opt-in liên tục 14 ngày).
- **Kiểm tra / Kết quả chạy thử:**
  - `python ai_research/model_b_food_yolo/prepare_dataset.py --help` trên Windows: Exit `0`.
  - PR #19: `MERGED` sạch lên `main`, nhánh `HPhucTV` & `main` đã đồng bộ tại `9a6b008`/`92cbf37`.
- **Việc cần làm ở phiên kế tiếp:**
  - Theo dõi Play Console 24–72 giờ tới khi **Thử nghiệm kín** chuyển sang **`Có sẵn cho người thử nghiệm`**, copy link `Tham gia trên web` (`https://play.google.com/apps/testing/com.vigorai.app`) gửi cho 20–25 Gmail cài giữ liên tục **14 ngày** (`T-M1-12` / `T-M2-06`).
  - Trong 14 ngày chờ: `M4` hoàn thành Model B YOLOv8 (`T-M4-06`) & Model C (`T-M4-07..08`) đẩy lên Railway (trước khi `M1`/`M2` bấm Apply Production `v1.1.0`), còn `M1`/`M2`/`M3` triển khai song song các hạng mục **Sprint 3** (`T-M1-13..14`, `T-M2-13..14`, `T-M3-12..13`).

---

## Phiên 38 — 2026-11-25 10:17 | Thành viên: M1 | Task: Nâng `targetSdk = 36` theo yêu cầu Google Play & Đóng gói `.aab` `v1.0.0+2` (`T-M1-07`)
- **Mục tiêu phiên:** Xử lý thông báo bắt buộc API cấp 36 từ Google Play Console và đóng gói lại `.aab` mới (`versionCode = 2`) phục vụ phát hành Closed Testing.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M1]`, `0` file `[LOCKED STUB]` bị chạm):**
  - `mobile/android/app/build.gradle.kts`: Nâng `targetSdk` từ `35` lên `36` (Android 16), giữ `minSdk = 26`, 64-bit và 16KB page size alignment.
  - `docs/chplay_submission_checklist.md`: Cập nhật chuẩn `targetSdk = 36`.
  - Cập nhật ngoài Git trong `mobile/build/play_store_kit/`: thay thế bản `.aab` cũ bằng `VigorAI-v1.0.0+2-release.aab` (`versionCode = 2`) và bổ sung hướng dẫn mục **Tính năng tài chính (Financial features)** trong `HUONG_DAN_NOP_CH_PLAY_A_Z.md`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter build appbundle --release --build-name=1.0.0 --build-number=2 --dart-define=USE_MOCK_API=false --dart-define=API_BASE_URL=https://vigorai-production.up.railway.app --dart-define=MVP_CLOSED_TESTING=false --dart-define=ENABLE_HEALTH_CONNECT=false`: Exit `0`, ký bằng Upload Keystore `CN=VigorAI`, Merged `AndroidManifest.xml` xác nhận `targetSdkVersion="36"` với `0` quyền cấm và `0` quyền Health Connect / Foreground Service Health.
- **Việc cần làm ở phiên kế tiếp:**
  - Người dùng upload `VigorAI-v1.0.0+2-release.aab` lên Closed Testing, hoàn tất 5 đầu mục trên Play Console và bấm Gửi xem xét để bắt đầu 14 ngày thử nghiệm.

---

## Phiên 37 — 2026-11-25 09:38 | Thành viên: M1 + M3 | Task: Chuẩn bị Trọn bộ Hồ sơ, Trang Privacy Policy, Signed `.aab` & Tài khoản Reviewer Nộp Google Play Console (`T-M1-07`)
- **Mục tiêu phiên:** Hoàn thiện toàn bộ tài nguyên kỹ thuật, pháp lý và Store Listing để người dùng đẩy bản `v1.0.0+1` lên Closed Testing trên Google Play Console.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M1]` + `[OWNER: M3]`, `0` file `[LOCKED STUB]` bị chạm):**
  - Backend Privacy Policy: Tạo mới `backend/app/templates/privacy_policy.html`, thêm endpoint `GET /api/v1/users/privacy-policy` trong `backend/app/routers/users.py`, gắn liên kết từ `backend/app/templates/delete_account.html`, và đẩy lên nhánh `main` (`ab3ca14`).
  - Tài liệu kiểm soát: Cập nhật `docs/chplay_submission_checklist.md`.
  - Bộ tài nguyên nộp Store tại `mobile/build/play_store_kit/` (ngoài Git): `VigorAI-v1.0.0+1-release.aab` (`68,794,214` bytes), `01_app_icon_512x512.png`, `02_feature_graphic_1024x500.png`, 5 ảnh `phone_01..05` (`1080×1920`), 4 ảnh `tablet_7in/10in` (`1920×1080`), `testers_25_gmail_template.csv` và `HUONG_DAN_NOP_CH_PLAY_A_Z.md`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter build appbundle --release --dart-define=USE_MOCK_API=false --dart-define=API_BASE_URL=https://vigorai-production.up.railway.app --dart-define=MVP_CLOSED_TESTING=false --dart-define=ENABLE_HEALTH_CONNECT=false`: Exit `0`, ký bằng Upload Keystore `CN=VigorAI` (`SHA384withRSA, 2048-bit RSA`), Merged `AndroidManifest.xml` có `0` quyền cấm và `0` quyền Health Connect / Foreground Service Health.
  - Kiểm tra HTTP trực tiếp Railway: `/api/v1/users/privacy-policy` trả `200 OK`, `/delete-account` trả `200 OK`.
  - Tạo sẵn tài khoản Reviewer Demo `reviewer@vigorai.app` kèm dữ liệu sinh trắc học & nhật ký ngày trên server live.
- **Việc cần làm ở phiên kế tiếp:**
  - Người dùng tạo app (`VigorAI: Tập Gym 3D & Calo`, package `com.vigorai.app`) và upload bộ `mobile/build/play_store_kit/` lên Google Play Console Closed Testing (20–25 Gmail chạy 14 ngày).

---

## Phiên 36 — 2026-11-24 15:30 | Thành viên: M1 | Task: Thiết kế & Cài đặt App Icon "Iron Volt V", Sửa lỗi 2 Icon khi Khởi động & Build Release APK
- **Mục tiêu phiên:**
  1. Thiết kế 3 mẫu App Icon (Favicon) cho VigorAI trên Figma (`VigorAI — 3 App Icon (Favicon) Concepts`); người dùng chốt **Mẫu 01 — Iron Volt V**.
  2. Thay thế icon chữ `"V"` nền xanh cũ bằng **Mẫu 01 — Iron Volt V** cho toàn bộ Android Adaptive Icon Vector (`ic_launcher_background.xml`, `ic_launcher_foreground.xml`, `mipmap-anydpi-v26/ic_launcher.xml`), xuất bộ PNG đa độ phân giải (`mdpi` 48px → `xxxhdpi` 192px) và icon Play Store `512×512` (`vigorai_playstore_512.png`).
  3. Khắc phục triệt để lỗi hiện **2 icon liên tiếp** khi mở app (Android 12+ system SplashScreen + `_VigorLaunchSplash` của Flutter) bằng cách đồng bộ nền `LaunchTheme` (`values/colors.xml` `#F4F6F9`, `values-night/colors.xml` `#090B0F`, `drawable-v21/launch_background.xml`) và bỏ icon/text trùng lặp khỏi `_VigorLaunchSplash`.
  4. Thay biểu tượng tạ chung trên `LoginScreen` bằng huy hiệu `CustomPaint` mini **Iron Volt V** và build Release APK kiểm thử máy thật.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M1]`, `0` file `[LOCKED STUB]` bị chạm):**
  - Tạo mới (2 file): `mobile/android/app/src/main/res/drawable/ic_launcher_background.xml`, `mobile/android/app/src/main/res/values-night/colors.xml`.
  - Cập nhật Android resources: `mobile/android/app/src/main/res/drawable/ic_launcher_foreground.xml`, `mobile/android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml`, `mobile/android/app/src/main/res/values/colors.xml`, `mobile/android/app/src/main/res/drawable-v21/launch_background.xml`, `mobile/android/app/src/main/res/mipmap-{mdpi,hdpi,xhdpi,xxhdpi,xxxhdpi}/ic_launcher.png`.
  - Cập nhật Flutter UI & Test: `mobile/lib/features/auth_privacy/presentation/app_launch_gate.dart`, `mobile/lib/features/auth_privacy/presentation/login_screen.dart`, `mobile/test/health/ui_layout_and_copy_test.dart`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter analyze --no-fatal-infos`: Exit `0` (**0** errors, **0** warnings).
  - `flutter test test/health/ test/workout/`: **46 / 46 PASS**.
  - `flutter build apk --release --dart-define=MVP_CLOSED_TESTING=false`: Thành công, xuất `mobile/build/app/outputs/flutter-apk/app-release.apk` (`69,899,597` bytes / `66.7 MB`).
  - `git status -s`: Chỉ chạm các file thuộc `[OWNER: M1]` + `session_log.md`; `0` file `[LOCKED STUB]` bị sửa.
- **Việc cần làm ở phiên kế tiếp:**
  - Cài `app-release.apk` lên máy Android thật để kiểm tra icon **Iron Volt V** trên launcher, luồng mở app chỉ còn 1 splash duy nhất và logo mới trên `LoginScreen`.

---

## Phiên 35 — 2026-11-24 14:08 | Thành viên: M1 + M2 | Task: Thiết kế Figma 3 Mẫu UI + Triển khai Mẫu 01 Dual Theme, Sửa Nhảy Màn hình Khởi động & Giật Chuyển Tab
- **Mục tiêu phiên:**
  1. Kết nối Figma MCP tạo file `VigorAI — 3 Premium UI Design Concepts` gồm 3 mẫu UI cao cấp (9 màn hình + Variable Collection + Reusable Components) để người dùng chọn; người dùng chốt **Mẫu 01 — Obsidian Performance Lab** kèm hỗ trợ **Light Mode**.
  2. Triển khai Mẫu 01 Dual Theme (`Obsidian Performance Lab` Dark `#090B0F` / Volt `#CCFF00` / Cyan `#38BDF8` & `Alabaster Performance Lab` Light `#F4F6F9` / Porcelain `#FFFFFF` / Ink `#0F172A`), nới biên `20–24px`, giảm mật độ card bằng Dual Hero Card + Bento Grid 2×2 và sân khấu 3D tràn viền với Floating HUD.
  3. Khắc phục triệt để tình trạng nhảy màn hình lúc khởi động (`Onboarding -> Login -> Dashboard`) bằng `AppLaunchGate` + đọc song song `Future.wait` trong `AuthController.restoreSession()`.
  4. Khắc phục giật lag khi chuyển 5 tab trong `MainNavigationShell` bằng cách tách `select(...)` trên Riverpod providers, pre-warm provider sau 350ms, bọc `RepaintBoundary` + `_SmoothTabViewport` (`180ms`), và trì hoãn/ngủ đông `Muscle3DViewerWidget` khi Tab 4 không active.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M1]` + `[OWNER: M2]`, `0` file `[LOCKED STUB]` bị chạm):**
  - Tạo mới (1 file `[OWNER: M1]`): `mobile/lib/features/auth_privacy/presentation/app_launch_gate.dart`.
  - `[OWNER: M1]`: `mobile/lib/core/theme/app_theme.dart`, `mobile/lib/core/router/health_routes.dart`, `mobile/lib/features/auth_privacy/presentation/auth_controller.dart`, `mobile/lib/features/auth_privacy/presentation/login_screen.dart`, `mobile/lib/features/auth_privacy/presentation/register_screen.dart`, `mobile/lib/features/health/presentation/health_dashboard_screen.dart`, `mobile/lib/features/health/{biometrics,food_scan,hydration,nutrition,progress_photos,sleep,supplements}/presentation/*.dart`, `mobile/test/health/ui_layout_and_copy_test.dart`.
  - `[OWNER: M2]`: `mobile/lib/features/ai_analytics/presentation/ai_coach_hub_screen.dart`, `mobile/lib/features/ai_analytics/readiness_3d/readiness_recovery_3d_view.dart`, `mobile/lib/features/ai_analytics/volume_analytics/volume_analytics_view.dart`, `mobile/lib/features/ai_analytics/muscle_balance/muscle_radar_view.dart`, `mobile/lib/features/gym3d/presentation/{gym3d_library_screen,exercise_3d_detail_screen}.dart`, `mobile/lib/features/workout/presentation/{routines_screen,live_workout_logger_screen}.dart`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter analyze --no-fatal-infos`: Exit `0` (**0** errors, **0** warnings).
  - `flutter test test/health/ test/workout/`: **46 / 46 PASS** (bao gồm test `AppLaunchGate` không nháy Onboarding/Login khi đã đăng nhập hoặc đã chấp nhận miễn trừ, và test chuyển cả 5 tab ở `360dp + 1.3x` cả Light & Dark Mode).
- **Việc cần làm ở phiên kế tiếp:**
  - Cài thử lên máy Android thật / emulator để nghiệm thu trực quan Mẫu 01 Dual Theme, tốc độ chuyển tab và luồng khởi động mới.

---

## Phiên 34 — 2026-11-23 12:09 | Thành viên: M1 + M2 | Task: Nâng cấp UI/UX Dual Theme, Onboarding 3D 6 bước, Smart Routine Generator, 3D Coaching Guide & 5-Tab Shell
- **Mục tiêu phiên:** Triển khai trọn bộ 3 chặng nâng cấp trải nghiệm VigorAI:
  - Chặng 1 (`[OWNER: M1]`): Dual Theme Sáng (`Athletic Clean`) / Tối (`Dark Sporty Carbon`), `UserFitnessProfile` offline-first và Onboarding Wizard 3D 6 bước có tương tác trực tiếp với mô hình 3D + Medical Disclaimer.
  - Chặng 2 (`[OWNER: M2]`): Bộ sinh lịch tập thông minh `SmartRoutineGenerator` (thích ứng theo địa điểm/dụng cụ, tạng người, thời lượng, nhóm cơ ưu tiên), 5 Chương trình VĐV chuyên sâu, thư viện `ExerciseCoachingGuide` 4 phần tiếng Việt cho toàn bộ 39 bài tập gắn scrubber 3D `Chuẩn / Lỗi sai`, và `RoutinesScreen` 3 phân đoạn.
  - Chặng 3 (`[OWNER: M1]` + `[OWNER: M2]`): Khung điều hướng `MainNavigationShell` 5 tab tại `/health`, Avatar `36×36 dp` mở `/profile` (`ProfileSettingsScreen`) tái tính toán Realtime BMI/BMR/TDEE/Macros/Nước & đồng bộ gợi ý đổi lịch, cùng đồng bộ Dark Mode toàn bộ các màn hình.
- **Những file đã tạo / chỉnh sửa (`[OWNER: M1]` + `[OWNER: M2]`, `0` file `[LOCKED STUB]` bị chạm):**
  - Tạo mới (4 file): `mobile/lib/features/auth_privacy/data/user_fitness_profile.dart`, `mobile/lib/features/auth_privacy/presentation/profile_settings_screen.dart`, `mobile/lib/features/workout/domain/smart_routine_generator.dart`, `mobile/lib/features/gym3d/data/exercise_coaching_guide.dart`.
  - Chặng 1 & Core (`[OWNER: M1]`): `mobile/lib/core/network/dio_client.dart`, `mobile/lib/core/theme/app_theme.dart`, `mobile/lib/features/auth_privacy/data/auth_repository.dart`, `mobile/lib/features/auth_privacy/presentation/auth_controller.dart`, `mobile/lib/features/auth_privacy/presentation/onboarding_disclaimer_screen.dart`, `mobile/lib/features/auth_privacy/presentation/register_screen.dart`, `mobile/lib/features/auth_privacy/presentation/login_screen.dart`, `mobile/lib/features/health/data/health_repository.dart`.
  - Chặng 2 (`[OWNER: M2]`): `mobile/lib/features/workout/data/workout_repository.dart`, `mobile/lib/features/workout/presentation/routines_screen.dart`, `mobile/lib/features/workout/presentation/live_workout_logger_screen.dart`, `mobile/lib/features/workout/presentation/widgets/plate_calculator_sheet.dart`, `mobile/lib/features/gym3d/presentation/exercise_3d_detail_screen.dart`, `mobile/lib/features/gym3d/presentation/gym3d_library_screen.dart`.
  - Chặng 3 Shell, Router & Dark Mode Sweep (`[OWNER: M1]` + `[OWNER: M2]`): `mobile/lib/core/router/{health_routes,gym3d_workout_routes,ai_analytics_routes}.dart`, `mobile/lib/features/health/presentation/health_dashboard_screen.dart`, `mobile/lib/features/health/{biometrics,food_scan,hydration,nutrition,progress_photos,sleep,supplements}/presentation/*.dart`, `mobile/lib/features/ai_analytics/{presentation/ai_coach_hub_screen,muscle_balance/muscle_radar_view,readiness_3d/readiness_recovery_3d_view,volume_analytics/volume_analytics_view}.dart`.
  - Kiểm thử (2 file): `mobile/test/health/ui_layout_and_copy_test.dart`, `mobile/test/workout/workout_sprint2_test.dart`.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Lưu `UserFitnessProfile` và `AppThemePreference` qua `FlutterSecureStorage` (`dio_client.dart`), tránh thêm gói ngoài nên `0` chạm `mobile/pubspec.yaml`; tự động xóa sạch khi chạy `deleteAccountAndLocalData()`.
  - Tạo `VigorAdaptiveTheme` trong `app_theme.dart` bọc các route/dialog/sheet để hỗ trợ chuyển 3 chế độ `Theo máy` / `Sáng` / `Tối` mượt `250ms` mà không đụng `mobile/lib/main.dart`.
  - Tạo `_SafeOnboarding3DStage` kiểm tra `FLUTTER_TEST` để giữ nguyên `Muscle3DViewerWidget` thật trên thiết bị Android và an toàn khi chạy `flutter test` headless không có `WebViewPlatform`.
  - Giữ 100% ràng buộc CH Play: không thêm quyền Android bị cấm, giữ nguyên văn `medicalDisclaimerText`, trích dẫn `Mifflin-St Jeor (1990)`, `Epley (1985) & Brzycki (1993)`, `WHO Asia-Pacific BMI`, và xóa tài khoản 2 kênh tại `/profile`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter analyze --no-fatal-infos`: Exit `0` (`0` errors, `0` warnings).
  - `flutter test test/health/ test/workout/`: **45/45 PASS** (gồm test `360dp + 1.3x` Light & Dark Mode cho 5-Tab Shell, Profile Hub, Onboarding 6 bước + modal Đăng nhập nhanh; unit test `SmartRoutineGenerator`, 5 Pro Programs trên Drift SQLite và `ExerciseCoachingGuide` cho cả 39 bài tập).
  - `flutter build apk --release --dart-define=MVP_CLOSED_TESTING=false`: Thành công, xuất `mobile/build/app/outputs/flutter-apk/app-release.apk` (`69,689,361` bytes / `66.5 MB`).
- **Việc cần làm ở phiên kế tiếp:**
  - Kiểm thử trực quan trên thiết bị Android thật (`Sáng`/`Tối`, Onboarding 3D 6 bước, `/profile` tái tính toán Realtime, 5 chương trình VĐV và 3D Coaching Guide) rồi đóng gói/commit khi người dùng xác nhận.

---

## Phiên 33 — 2026-11-23 11:20 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-01` (`[~]`)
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

## Phiên 32 — 2026-11-23 11:04 | Thành viên: M2 | Task: Sửa hình học 3D Mannequin (nắm tay, khớp vai/cổ tay), khử xoay 360° Quaternion & va chạm thiết bị/sàn
- **Mục tiêu phiên:** Khắc phục tình trạng bàn tay đơ/cổ tay lật ngược, sụp cấu trúc vùng vai trên (`Mesh_Muscle_Shoulders`, `Mesh_Muscle_Traps`), lỗi xoay 360° Quaternion khi nội suy giữa các keyframe, và các điểm va chạm/xuyên địa hình/chân trên bộ tài nguyên 3D (`hanging_leg_raise`, `barbell_deadlift`, `cable_crunch`, `cable_face_pull`, `push_up`, `plank`, v.v.), sau đó xuất lại `.blend`/`.glb` và đồng bộ SHA-256 theo cấu trúc slim-bundle (`T-M3-09`).
- **Những file đã tạo / chỉnh sửa (`[OWNER: M2]`, `0` file `[LOCKED STUB]` bị chạm):**
  - `assets_3d/scripts_blender_mcp/build_base_mannequin.py`: Thêm `_curl_fingers_into_grip_pose` (`grip_hands=True` cho 29 bài cầm nắm, giữ xòe phẳng `grip_hands=False` cho `push_up`, `plank`, `base_mannequin`, `base_mannequin_female`); mở rộng vùng tam giác `Mesh_Muscle_Shoulders` phần delta chữ V; thêm `_smooth_and_lock_skin_weights` khóa 100% trọng số ngón tay/lòng bàn tay vào `Hand_L`/`Hand_R` + làm mượt Laplacian 4 vòng vùng vai-đòn và cổ tay; bật `use_deform_preserve_volume = True` (Dual Quaternion Skinning).
  - `assets_3d/scripts_blender_mcp/build_mvp_exercises.py`: Cập nhật nhịp xương đòn `Clavicle`, kẹp cổ tay `<= 14°` trên sàn `> 0.12m`, đồng bộ dấu quaternion `_LAST_KEYED_QUAT` trong `_key_all_pose_bones` / `_begin_action`, loại bỏ điểm kỳ dị `atan2`/`swing_z` trong `_aim_bone_world`, và sửa `_pose_push_up` (IK 2 xương cho chân giữ mũi chân trên thảm `min_z = +0.004..+0.005 m` + lòng bàn tay úp phẳng `n_palm = (0, 0, -1)`).
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Đồng bộ nhịp xương đòn `Clavicle`, `_LAST_KEYED_QUAT`, khử kỳ dị `atan2`/`swing_z` trong `_aim_bone_world`, bổ sung `_get_posed_fist_center` & `_solve_arm_grip_ik`, sửa va chạm dây qua đầu/nệm ghế (`cable_crunch`, `dumbbell_shoulder_press`, `barbell_hip_thrust`), sửa roll/pole 6 bài (`cable_face_pull`, `cable_crunch`, `straight_arm_cable_pulldown`, `dumbbell_shoulder_press`, `skull_crusher`, `barbell_bicep_curl`), sửa hướng bàn chân theo trục cẳng chân trong `_pose_hanging_leg_raise`, chỉnh khoảng trống trước gối/ống đồng trong `_pose_barbell_deadlift`, và cập nhật `EXERCISE_SPECS` + `sync_manifest_and_mock_json` giữ đúng slim bundle 5 file lõi / 28 bài CDN Railway.
  - Tài nguyên đã xuất: `assets_3d/source_blend/*.blend` (32 file), `assets_3d/exported_glb/*.glb` (33 file; lượt chỉnh cuối xuất lại 2 bài `HANGING_LEG_RAISE` và `BARBELL_DEADLIFT` theo `--only`), `mobile/assets/3d_bundled/*.glb` (giữ đúng 5 file lõi: `base_mannequin.glb`, `base_mannequin_female.glb`, `barbell_squat.glb`, `push_up.glb`, `barbell_bench_press.glb`, tổng `6,867,500` bytes / ~`6.55 MiB` `< 40 MB`), và đồng bộ SHA-256 trong `assets_3d/exported_glb/assets_manifest.json` + `mobile/assets/mock_json/mock_m2_exercises.json`.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Giữ toàn bộ 33 `.glb` không bật nén Draco (`KHR_draco_mesh_compression = False`, max `12,796 triangles <= 25,000`) để `model_viewer_plus` dựng 100% offline không cần WASM CDN; 28 bài mở rộng tiếp tục phục vụ qua Railway CDN (`assets_3d/exported_glb/`) giữ gói APK/AAB nhẹ `< 40 MB`.
  - Chuẩn hóa dấu quaternion (`prev_q.dot(q) < 0.0 -> -q`) ngay trước `keyframe_insert` và căn trực tiếp trục `Z` của `Forearm_L/R` không qua `atan2` giúp triệt tiêu hoàn toàn hiện tượng nhảy xoay 360° khi nội suy frame.
- **Kiểm tra / Kết quả chạy thử:**
  - Kiểm định 100 frame (`f = 1..100`) toàn bộ **30/30** file `.blend`: mọi xương trên cả `Anim_GoodForm` & `Anim_BadForm` đều mượt `< 12 deg/frame` và `0` lần đảo dấu quaternion (`ZERO q_flips`).
  - Kiểm định riêng sau lượt sửa 2 bài (`abs_hanging_leg_raise.blend`, `back_barbell_deadlift.blend`):
    - `abs_hanging_leg_raise.blend`: `min_fwd = +0.552`, `min_zdot >= +0.995`, `max_step <= 3.9 deg/frame`, `q_flips = 0`.
    - `back_barbell_deadlift.blend` (World-space `BVHTree.overlap` thanh đòn với gối/ống đồng/bàn chân/cơ/đầu): `hits = []`, `min_z >= +0.003 m`, `max_grip <= 0.31 cm`, `max_step <= 3.3 deg/frame`, `q_flips = 0`.
  - `flutter test test/workout/` trong `mobile/`: **19/19 PASS** (`All tests passed!`).
- **Việc cần làm ở phiên kế tiếp:**
  - Người dùng kiểm tra trực quan cuối `abs_hanging_leg_raise.blend` và `back_barbell_deadlift.blend` trong ứng dụng/Blender và kiểm thử đồng bộ CDN các bài `.glb` vừa cập nhật SHA-256 trên môi trường thật.

---

## Phiên 31 — 2026-11-22 20:30 | Thành viên: M4 (Pure AI Engineer) | Task: `T-M4-02` (`[x]`), `T-M4-01` (`[~]`)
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

## Phiên 30 — 2026-11-22 18:40 | Thành viên: M1 + M2 | Task: Kiểm thử toàn diện & Bugfix theo `note.md` + Build Release APK
- **Mục tiêu phiên:** Thực hiện toàn bộ checklist trong `note.md` (Mục 0–5): kiểm tra tĩnh & unit/widget tests, khắc phục các lỗi UI copy/responsive `360dp + font_scale 1.3x` và self-healing SQLite Gym 3D phát hiện thêm, build & xác minh Release APK chuẩn CH Play, chạy E2E trên máy ảo Android 15 (`VigorAI_Pixel6_API35`) kết nối live Railway (`https://vigorai-production.up.railway.app`).
- **Những file đã tạo / chỉnh sửa (`0` file `[LOCKED STUB]` bị chạm):**
  - **Sửa lỗi M1 (`[OWNER: M1]`):**
    - `mobile/lib/features/auth_privacy/presentation/register_screen.dart`: Gỡ `(Bulk)`, `(Cut)`, `(Maintain)` khỏi 3 lựa chọn mục tiêu tập luyện, chuẩn hóa tiếng Việt (`Tăng cơ`, `Giảm mỡ`, `Giữ dáng`).
    - `mobile/lib/features/health/biometrics/presentation/biometrics_screen.dart`: Bọc `weightKg` trong `Flexible(flex: 5, child: FittedBox(...))` cạnh `Expanded(flex: 6)` badge BMI tránh tràn; đổi legend `Row` sang `Wrap`.
    - `mobile/lib/features/health/presentation/health_dashboard_screen.dart`: Bọc `Expanded` + `ellipsis` cho tiêu đề `Bước chân` và `Giấc ngủ`; đổi nhóm nút `+250 ml` / `+500 ml` / `Chi tiết` sang `Wrap`.
    - `mobile/lib/features/health/nutrition/presentation/nutrition_screen.dart`: Gỡ `Row` đơn thừa và bọc `Expanded`/`Flexible(FittedBox)` cho `_MacroBar`.
    - `mobile/lib/features/health/progress_photos/presentation/progress_photos_screen.dart`: Đưa 3 chip tư thế `Trước` / `Nghiêng` / `Sau` vào `Row` 3 cột `Expanded` (`FittedBox`) để luôn nằm trên 1 hàng ở `360dp + 1.3x`.
    - `mobile/lib/features/health/sleep/presentation/sleep_screen.dart`: Chuyển hàng đánh giá sao sang `Wrap` với nút `36x36`, tránh tràn ở `360dp + 1.3x`.
    - `mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart`: Chuyển khung ảnh giữ chỗ sang `BoxConstraints(minHeight: 160)` tránh bóp/tràn ở cỡ chữ lớn.
    - `mobile/test/health/ui_layout_and_copy_test.dart` *(mới)*: 10 widget tests kiểm tra layout tại `360x780` + `TextScaler.linear(1.3)` và bảo toàn trích dẫn y tế/bỏ chuỗi CNTT cấm.
    - `mobile/test/health/health_sprint2_test.dart`: Bổ sung unit test hồi quy self-healing trùng `DailyHealthLogs` trên `addWaterMl` & `pullServerUpdates`.
  - **Sửa lỗi M2 (`[OWNER: M2]`):**
    - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Thêm tham số `useMockApi` tiêm qua constructor và nhận diện dòng `ex-*` trong `loadExercises()` để tự động làm mới từ `/api/v1/exercises` ngay khi có mạng.
    - `mobile/lib/features/gym3d/presentation/gym3d_library_screen.dart`: Bọc danh sách (và trạng thái rỗng) trong `RefreshIndicator` gọi `loadExercises(forceRefresh: true)`.
    - `mobile/lib/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart`: Tăng `_loadTimeoutTimer` từ `8s` lên `15s` giúp máy yếu/khởi tạo WebView lạnh không báo nhầm lỗi timeout khi đang dựng WebGL (lỗi thật từ `<model-viewer>` vẫn bắt tức thì qua event `error`).
    - `mobile/test/workout/workout_sprint2_test.dart`: Bổ sung test SQLite trong bộ nhớ cho `deduplicateByCode` và quá trình chuyển `ex-*` offline -> UUID server online.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Tất cả 33 file `.glb` trong `assets_3d/exported_glb/` đều không dùng nén Draco (`KHR_draco_mesh_compression = False`) và `model_viewer_plus` phục vụ `model-viewer.min.js` + asset cục bộ hoàn toàn offline. Tuy nhiên ở kịch bản máy ảo chạy headless `-gpu swiftshader_indirect`, lần khởi tạo Chromium WebView đầu tiên ngay sau `pm clear` khi offline có thể vượt ngưỡng 15s do biên dịch shader WebGL bằng CPU; sau khi WebView ấm, cả bài Bundled lẫn Cloud đã cache trong `3d_assets/` đều dựng và chạy animation 100% offline.
  - Ghi nhận thẩm mỹ nhỏ ở tab `Radar Cơ` (`AiCoachHubScreen`): chữ `Ngực (0)` hơi sát dòng phụ đề ngay phía trên tại mật độ mặc định, chưa gây `RenderFlex overflowed`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter analyze --no-fatal-infos`: Exit `0` (**0 errors · 0 warnings**; 26 info `deprecated_member_use` của `package:flutter/material.dart`).
  - `flutter test test/health/ test/workout/`: **41 / 41 PASS** (`12` test trong `health_sprint2_test.dart`, `10` test trong `ui_layout_and_copy_test.dart`, `19` test trong `workout_sprint2_test.dart`).
  - Quét tĩnh 34 file trong `mobile/lib/features/**/*.dart`: **0** chuỗi CNTT/mã nội bộ cấm; bảo toàn `Mifflin-St Jeor`, `Epley`, `Brzycki`, Miễn trừ Y tế Onboarding & AI disclaimer.
  - Build & Kiểm tra APK Release: `mobile/build/app/outputs/flutter-apk/app-release.apk` (`68,760,617` bytes / `65.58 MB`); ký `CN=VigorAI, OU=Mobile, O=VigorAI Team, L=Ho Chi Minh, ST=HCM, C=VN` (SHA-256 `0629aa11216b6bf38aa06475c4e0e9436d39eca21ddca143a94aef6a82eac321`); merged `AndroidManifest.xml` chứa **0** quyền CH Play bị cấm (chỉ giữ 10 quyền hợp lệ).
  - E2E Emulator Android 15 (`VigorAI_Pixel6_API35`) bản Release với live Railway: Onboarding, Login (`demo@vigorai.app` -> `Nguyễn Văn An`), Register, `360dp / 480dpi + font_scale 1.3` (Dashboard & Biometrics cân đối), toàn bộ màn hình chi tiết Health, `Gym3DLibraryScreen` + Bundled & Cloud 3D (`Deadlift đòn tạ` tải CDN, kiểm tra SHA-256 & dựng 3D), `AiCoachHubScreen` (`Phục hồi 3D` 79 điểm + `Volume & PR` + `Radar Cơ`), `LiveWorkoutLoggerScreen`, Đồng bộ live (`Đồng bộ hoàn tất (1 mục).`, badge về `0`), và kịch bản `pm clear` offline -> online (`ex-*` được thay sạch bằng UUID PostgreSQL khi kéo làm mới, mở tuần tự 5 bài tập). Logcat: **0** `Bad state: Too many elements`, **0** `RenderFlex overflowed`, **0** `FATAL EXCEPTION`.
- **Việc cần làm ở phiên kế tiếp:**
  - Cài `app-release.apk` lên máy Android thật có GPU phần cứng để kiểm tra thêm thao tác xoay/zoom 3D bằng tay, chụp/chọn ảnh thật (`FoodScan` / `ProgressPhotos`), rồi tách 2 PR sạch (`[OWNER: M1]`, `[OWNER: M2]`) và push sau khi người dùng xác nhận (không tự ý push Git trong phiên này).

---

## Phiên 29 — 2026-11-22 10:05 | Thành viên: M1 + M2 (Fix 3 lỗi UI Copy, Layout Biometrics & Gym 3D Duplicate SQLite) | Task: Bugfix Pre-Test Release
- **Mục tiêu phiên:** Xử lý triệt để 3 lỗi thực tế phát hiện khi test máy thật: (1) lược bỏ chữ kỹ thuật CNTT/mã nội bộ và tiếng Anh thừa gây bể layout trên toàn bộ màn hình Mobile trong khi vẫn giữ đầy đủ CH Play Guardrails, (2) sửa lỗi tràn viền thẻ BMI & lệch kích thước 3 khung chỉ số ở `BiometricsScreen`, (3) sửa triệt để lỗi `Bad state: Too many elements` khi mở chi tiết bài tập trong Phòng tập 3D, đồng thời tạo `note.md` (chặn qua `.gitignore`) lưu checklist test trên máy có Android Studio.
- **Những file đã tạo / chỉnh sửa:**
  - **Phòng tập 3D & Chống trùng SQLite (`[OWNER: M2]` + phòng ngừa `[OWNER: M1]`):**
    - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Bổ sung `pickPreferredByCode`, `deduplicateByCode`, `_cleanupDuplicateRows` tự chữa lành dòng trùng `code` (giữa ID `ex-*` mock và UUID server); bỏ `.getSingleOrNull()` ở `getExerciseByCode` thay bằng `.get()` + tự xóa dòng thừa; bọc `_upsertExercises` trong transaction dọn sạch ID cũ trùng `code` trước khi chèn.
    - `mobile/lib/features/gym3d/presentation/exercise_3d_detail_screen.dart`: Thay màn hình báo lỗi raw exception thành thông báo thân thiện kèm nút **Thử lại**; sửa thanh tua pha chống tràn ngang và bỏ `(30 FPS)`.
    - `mobile/lib/features/health/data/health_repository.dart`, `mobile/lib/core/sync/sync_queue_manager.dart`, `mobile/lib/features/workout/data/workout_repository.dart`: Gia cố phòng ngừa cùng lỗi `Bad state: Too many elements` cho các truy vấn `dailyHealthLogsTable` theo `logDateIso` (đổi sang `.get()` sắp theo `updatedAt desc` + tự dọn trùng).
    - `mobile/test/workout/workout_sprint2_test.dart`: Bổ sung unit test hồi quy kiểm chứng `ExerciseRepository.deduplicateByCode` ưu tiên UUID server + URL hợp lệ.
  - **Layout Hình 3 & Dashboard (`[OWNER: M1]`):**
    - `mobile/lib/features/health/biometrics/presentation/biometrics_screen.dart`: Đưa `weightKg` + badge `BMI` (`FittedBox` bên trong `Expanded`) lên hàng riêng, chuyển dòng `Cập nhật` xuống dưới để hết văng ra ngoài khung; bọc 3 `_MetricTile` (`Tỷ lệ mỡ`, `Khối cơ`, `TB 7 ngày`) bằng `IntrinsicHeight` + `CrossAxisAlignment.stretch` và bỏ `margin` lệch phải để 3 khung cân đối tuyệt đối.
    - `mobile/lib/features/health/presentation/health_dashboard_screen.dart`: Bọc `Expanded` cho tiêu đề thẻ Nước & Thực phẩm bổ sung tránh đè số; chuyển 2 thẻ `Quét món AI` / `Ảnh tiến độ` sang `IntrinsicHeight` + bố cục gọn để không bẻ 4 dòng.
  - **Lược bỏ chữ kỹ thuật CNTT & mã nội bộ (`[OWNER: M1]` & `[OWNER: M2]`):**
    - `[OWNER: M1]`: `health_dashboard_screen.dart` (gỡ unused import `api_endpoints.dart`), `biometrics_screen.dart`, `nutrition_screen.dart`, `food_scan_screen.dart`, `progress_photos_screen.dart`, `hydration_screen.dart`, `sleep_screen.dart`, `supplements_screen.dart`, `onboarding_disclaimer_screen.dart`, `login_screen.dart` (gỡ unused import `api_endpoints.dart`), `register_screen.dart`, `auth_controller.dart`, `health_repository.dart`.
    - `[OWNER: M2]`: `gym3d_library_screen.dart`, `exercise_3d_detail_screen.dart`, `live_workout_logger_screen.dart`, `routines_screen.dart`, `exercise_swapper_sheet.dart`, `plate_calculator_sheet.dart`, `ai_coach_hub_screen.dart`, `readiness_recovery_3d_view.dart`, `ai_analytics_repository.dart`.
  - **Ghi chú kiểm thử cục bộ & `.gitignore` (`[LOCKED STUB]` theo chỉ định trực tiếp của người dùng):**
    - Tạo `note.md` (checklist chạy `flutter analyze`, `flutter test`, test cài đè chữa lành dữ liệu 3D, test layout 360dp/font 1.3x, soát text UI) và thêm `note.md` vào `.gitignore` *(lưu ý tách commit `.gitignore` thành Micro-PR riêng khi push Git)*.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Bảo toàn 100% CH Play Policy Guardrails: giữ nguyên Miễn trừ Y tế ở Onboarding, trích dẫn `Mifflin-St Jeor (1990)` ở `NutritionScreen`, trích dẫn `Epley/Brzycki` ở `LiveWorkoutLoggerScreen`/`VolumeAnalyticsView` và thẻ `disclaimer` ở `FoodScanScreen` + `ReadinessRecovery3DView`.
  - Chỉ xóa chữ kỹ thuật CNTT/mã nội bộ (`F01`–`F26`, `M2`/`M4`, `Model B/C`, `SQLite`, `Offline-First`, `WorkManager`, `Photo Picker`, `Blender MCP`, `YOLOv8`, `MVP`, `Cloud 3D`, `3D Offline Ready`, `modelVersion`, `useMockApi`...) và chỉ rút gọn tiếng Anh ở những nơi làm bể layout.
- **Kiểm tra / Kết quả chạy thử:**
  - Đã chạy kiểm chứng trên **Flutter 3.50.1 / Dart 3.14.0**: `flutter pub get` & `dart run build_runner build` OK, `flutter analyze --no-fatal-infos` Exit `0` (**0 errors · 0 warnings**), `flutter test test/health/ test/workout/` **28 / 28 PASS** (gồm unit test hồi quy mới `deduplicates duplicate exercise codes and prefers server UUID with non-stale URL`).
  - Đã gỡ lại Android Studio/SDK/Flutter trên máy phụ do máy yếu; còn phần test UI trực quan & cài đè máy thật/emulator sẽ chạy trên máy chính theo `note.md`.
- **Việc cần làm ở phiên kế tiếp:**
  - Khi về máy có Android Studio & Flutter SDK, chạy toàn bộ checklist trong `note.md` (`flutter analyze`, `flutter test`, cài đè APK test self-healing Phòng tập 3D & layout `BiometricsScreen`).

---

## Phiên 28 — 2026-11-21 22:34 | Thành viên: M3 + M2 (CDN 3D Cloud Offload & Release APK Test) | Task: `T-M3-09` (`[x]` Hoàn tất) & Gỡ 28 `.glb` mở rộng khỏi Bundle Mobile
- **Mục tiêu phiên:** Hoàn tất `T-M3-09` (tách 28/31 bài tập `.glb` mở rộng lên Cloud/Railway S3 Bucket + FastAPI CDN endpoint), thu gọn `mobile/assets/3d_bundled/` từ `44.38 MB` xuống `6.53 MiB` (`6.85 MB`), deploy live lên Railway và build file `app-release.apk` trỏ thẳng Server Production để test máy thật.
- **Những thay đổi đã thực hiện:**
  - **Backend (`[OWNER: M3]`):**
    - `backend/app/core/config.py`: Bổ sung `API_PUBLIC_BASE_URL`, `LOCAL_GLB_ASSETS_DIR`, `S3_ADDRESSING_STYLE` và property `resolved_api_public_base_url`.
    - `backend/app/db/seed_catalog_and_exercises.py`: Nâng danh mục từ `30` lên đủ **`39` bài tập** (bổ sung 9 bài Sprint 2 còn thiếu từ `mock_m2_exercises.json`), cập nhật SHA-256 chuẩn từ `assets_manifest.json` cho 3 bài bundled + 28 bài CDN và fallback `base_mannequin.glb` cho 8 bài chưa có `.glb` riêng.
    - `backend/app/services/storage_service.py`: Nạp `assets_manifest.json`, bổ sung `sync_local_glb_assets_to_s3()` (upload idempotent toàn bộ `.glb` lên Railway Storage Bucket `gym3d-assets` dùng virtual-host addressing style), `get_presigned_glb_url()`, `get_local_glb_path()`.
    - `backend/app/routers/exercises.py`: Mở endpoint `GET /api/v1/exercises/{code}/glb` (trả `307` presigned S3 URL hoặc fallback `FileResponse` HTTPS kèm header `X-Asset-Sha256`) và trả full URL HTTPS thực tế theo `request` / `API_PUBLIC_BASE_URL`.
    - `backend/Dockerfile.railway`, `railway.json`, `backend/docker-compose.yml`, `backend/app/db/startup.py`, `backend/tests/test_core_api.py`: Đóng gói `assets_3d/exported_glb/` vào image Railway (`/app/assets_3d_glb`), đồng bộ `.glb` lên S3 lúc khởi động và cập nhật test contract `39` bài + tải `.glb`.
  - **Mobile (`[OWNER: M2]`):**
    - Giữ nguyên **33 file `.glb`** gốc tại `assets_3d/exported_glb/`; xóa **28 file `.glb` mở rộng** khỏi `mobile/assets/3d_bundled/` (chỉ giữ 5 file lõi: `base_mannequin.glb`, `base_mannequin_female.glb`, `barbell_squat.glb`, `push_up.glb`, `barbell_bench_press.glb` = `6,849,660 B` ≈ `6.53 MiB`).
    - Cập nhật `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json` đồng bộ `bundled: false` và URL HTTPS `/api/v1/exercises/{CODE}/glb` + SHA-256 thật cho 28 bài CDN.
    - `mobile/lib/features/gym3d/data/asset_cache_manager.dart`: Dùng `Dio` sạch độc lập cho `AssetCacheManager` (không gắn `AuthInterceptor` tránh lỗi `400` khi redirect presigned URL S3, tăng `receiveTimeout = 60s`).
    - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Thu gọn `_localBundledGlbs` về 3 bài MVP, tự làm mới URL cũ (`localhost:9000`/`cdn.vigorai.app`/`assets/3d_bundled/` cũ) khi sync offline/SQLite và phân biệt chính xác `isBundled` vs 8 bài fallback.
    - `mobile/lib/features/gym3d/presentation/gym3d_library_screen.dart`: Gắn nhãn chip `Cloud 3D` cho 28 bài tải lười từ Server CDN.
  - **Tiến độ:** `docs/taskboard.md` đóng `[x]` **`T-M3-09`** (`M3: 11/15 Done`, `Tổng: 30/63 Done`).
- **Kiểm tra & Triển khai:**
  - `python -m py_compile` 6 file Python sửa: Exit `0`.
  - `flutter analyze --no-fatal-infos`: Exit `0` (**0 errors · 0 warnings**).
  - `flutter test test/workout/ test/health/`: **27 / 27 PASS**.
  - Railway Storage Bucket `gym3d-assets` (`8414403c`, `sjc`, virtual-host) & Deployment `f1a0afff-30cf-4370-a45f-de07c881b733` (`[SUCCESS]`): đồng bộ **33/33 file `.glb`** (`uploaded=33, skipped=0, failed=0`), `seed=39 exercises`; xác minh live `GET /healthz` (`200 OK`), `GET /api/v1/exercises` (`39` bài), và tải `GET /api/v1/exercises/LAT_PULLDOWN/glb` chuyển hướng `307` sang `https://gym3d-assets-hzz2h5xxtlks.t3.storageapi.dev/exercises/lat_pulldown.glb` (`1,432,108 B`, SHA-256 `5fe27fe31087...` khớp `100%` `assets_manifest.json`).
  - Release APK test máy thật: build sạch tại `mobile/build/app/outputs/flutter-apk/app-release.apk` (`68,645,929 B` / `65.47 MB` universal fat APK gồm 3 ABI `arm64-v8a` + `x86_64` + `armeabi-v7a`; `assets/flutter_assets/assets` chỉ còn `6.59 MB` sau tách CDN), xác minh chữ ký v2 `CN=VigorAI, O=VigorAI Team` qua `apksigner.bat` và `0` quyền cấm CH Play trong Merged Manifest.
- **Việc cần làm ở phiên kế tiếp:**
  - Cài `app-release.apk` lên máy Android thật test Full luồng 3D Cloud Lazy-Loading (`--dart-define=MVP_CLOSED_TESTING=false`), Health/Workout Offline-First và chuẩn bị đóng gói `.aab` `v1.1.0` (`T-M2-12`).

---

## Phiên 27 — 2026-11-21 22:18 | Thành viên: M2 (Rà soát & Nghiệm thu Sprint 2) | Task: `T-M2-08`, `T-M2-09`, `T-M2-10`, `T-M2-11` (`[x]` Đóng hoàn tất)
- **Mục tiêu phiên:** Sau khi merge PR #11 (`1458ab3`), chạy `flutter analyze` & `flutter test`, rà soát và sửa triệt để toàn bộ cảnh báo biên dịch và lỗi logic trên 4 tasks Sprint 2 của M2 (`T-M2-08`–`T-M2-11`), tuân thủ chặt `[OWNER: M2]` và không chạm `[LOCKED STUB]`.
- **Những file đã sửa (`[OWNER: M2]`):**
  - `mobile/lib/features/workout/domain/workout_calculators.dart`: Bổ sung hàm thuần Dart `calculateWorkoutHydrationBonusMl` mặc định `avgRpe = 0.0` khi không có set ghi RPE (tránh cộng nhầm `+750ml` cho buổi tập ngắn chưa nhập RPE).
  - `mobile/lib/features/workout/data/workout_repository.dart`: Sửa `_applyHydrationWorkoutBonus` dùng ngày **Local** (`localDateIso()`), ID `'daily-$todayIso'` đồng nhất với M1 và đọc cân nặng mới nhất từ `biometricLogsTable` (`35ml × kg`); cập nhật `syncStatus = 'SYNCED'` cho cả `workout_sets` sau khi `POST /workouts/sessions` thành công; bổ sung `_loadValidSessionIds()` lọc bỏ buổi `ABANDONED`/`CANCELLED` hoặc đã xóa mềm khỏi `getHistoricalBest1Rm` & `getLastPerformanceForExercise`.
  - `mobile/lib/features/workout/presentation/live_workout_logger_screen.dart`: Tách `ValueKey` ô Tạ/Reps sang `rowKey` + `inputVersion` cố định để hết lỗi mất focus/reset mỗi 1s do timer buổi tập; khóa sửa các hiệp đã tick hoàn thành; lưu `lockedExerciseCode`/`lockedExerciseNameVi` tránh `_swapExercise` ghi đè mã bài của hiệp cũ; sửa khôi phục Crash-safe `IN_PROGRESS` giữ nguyên phần còn lại của giáo án trong `routineId`; invalidate đủ `analyticsSummaryProvider(7, 30, 90, 365)` sau khi kết thúc buổi tập.
  - `mobile/lib/features/workout/presentation/routines_screen.dart`: Thay key theo `$index` bằng `_EditableRoutineItem(uid)` bền vững, chuẩn hóa `orderIndex` và dọn `supersetGroupId` mồ côi khi xóa/ghép bài, chuyển `onReorder` sang `onReorderItem`.
  - `mobile/lib/features/ai_analytics/data/ai_analytics_repository.dart`: Thêm `await` trước `_overlayLocal72hFatigue` ở `fetchReadinessAndOverload` (diệt warning `unawaited_return_in_try_block`), bật `unsyncedOnly: true` tránh cộng đôi mỏi cơ 72h từ các buổi đã sync với Server, đồng bộ ngày mock/local date cho cache offline, loại bỏ fallback sang `mock_m4_ai.json` trong build production offline; ở `aggregateAnalyticsFromData` lọc buổi `COMPLETED` hợp lệ trước khi tính PR/streak/volume/radar, dùng key tuần đủ năm `YYYY-MM-DD`, và sửa `pullPushRatio` (`0.0` khi rỗng, `pullSets.toDouble()` khi chưa có đẩy).
  - `mobile/lib/features/ai_analytics/muscle_balance/muscle_radar_view.dart` & `mobile/lib/features/ai_analytics/presentation/ai_coach_hub_screen.dart`: Cập nhật thông báo khi Radar trống hoặc chỉ có bài Kéo, và invalidate đủ 4 mốc (`7, 30, 90, 365`) khi làm mới.
  - `mobile/lib/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart`, `exercise_3d_detail_screen.dart`, `gym3d_library_screen.dart`, `exercise_repository.dart`: Bổ sung `effectiveScaleFor` chống thu nhỏ 2 lần trên `base_mannequin_female.glb`, đồng bộ `_phaseTimer` chỉ chạy sau khi `onModelLoaded`, cập nhật text banner thư viện 3D (`đủ 10 nhóm cơ`), và làm mới cache metadata bài tập khi mock JSON cập nhật checksum/URL.
  - `mobile/test/workout/workout_sprint2_test.dart`, `docs/taskboard.md`: Bổ sung 3 unit test hồi quy mới và đóng `[x]` cho `T-M2-08`, `T-M2-09`, `T-M2-10`, `T-M2-11` (`M2: 10/17 Done`, `Tổng: 29/63 Done`).
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter analyze --no-fatal-infos`: Exit `0` (**0 errors · 0 warnings**; hết warning `unawaited_return_in_try_block` và hết info `onReorder`).
  - `flutter test test/workout/ test/health/`: **27 / 27 PASS** (`asset_cache_manager_test.dart` `5/5`, `workout_sprint2_test.dart` `11/11` gồm benchmark 1.000 hiệp `< 300ms`, `health_sprint2_test.dart` `11/11`).
  - `git status -s`: Chỉ chạm các file thuộc `[OWNER: M2]` + `docs/taskboard.md` + `session_log.md`; `0` file `[LOCKED STUB]` bị sửa.
- **Việc cần làm ở phiên kế tiếp:**
  - Trước mốc đóng gói `T-M2-12` (`.aab` `v1.1.0 < 40 MB`), phối hợp `M3` (`T-M3-09`) upload 27–30 file `.glb` mở rộng lên MinIO/CDN để tách khỏi `mobile/assets/3d_bundled/` (hiện tại `34` file = `44.38 MB`), chỉ giữ gói lõi trong APK/AAB.

---

## Phiên 26 — 2026-11-21 21:42 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[x]` Hoàn tất 100% — Nhóm 10 Bụng & Lõi / Abs & Core — 3 bài, tổng **30/30** bài `gym.txt`)
- **Phạm vi thực hiện (Strict `[OWNER: M2]`):**
  - Hoàn thiện **3 bài Nhóm 10 Cơ Bụng & Lõi (`Abs & Core`)** trong `gym.txt` qua Blender 5.3 headless script (`build_sprint2_exercises.py`), nâng tổng tiến độ `T-M2-07` lên **30/30 bài (100%)** và tổng asset `.glb` đồng bộ lên **33/33 file** (gồm 2 Mannequin Nam/Nữ + `PUSH_UP` MVP + 30/30 bài `gym.txt`):
    1. `HANGING_LEG_RAISE` (*Treo người nâng chân*): `hanging_leg_raise.glb` (`1,412,008 B`, `12,176 tris`, SHA-256 `f55ba36ec0de...`) & `abs_hanging_leg_raise.blend` (`Anim_GoodForm` kiểm soát cuộn xương chậu nâng chân song song/cao không đung đưa vs `Anim_BadForm` đánh lăng hông kipping lấy đà; dùng giàn Pull-Up `Equip_PullUpRig`).
    2. `CABLE_CRUNCH` (*Quỳ gối gập bụng với dây cáp*): `cable_crunch.glb` (`1,462,356 B`, `12,292 tris`, SHA-256 `3fa1f8256071...`) & `abs_cable_crunch.blend` (`Anim_GoodForm` khóa hông quỳ trên thảm `Equip_KneelingMat` & cuộn tròn cột sống ngực `24° -> 96°`, giữ đầu dây thừng cạnh thái dương vs `Anim_BadForm` giữ lưng thẳng đơ & ngồi lùi hông về gót; tinh chỉnh độ cao gối để không xuyên đáy thảm).
    3. `PLANK` (*Chống khuỷu tay giữ thẳng người*): `plank.glb` (`1,395,112 B`, `11,860 tris`, SHA-256 `6001ec404432...`) & `abs_plank.blend` (`Anim_GoodForm` giữ đường thẳng vai–hông–cổ chân trên thảm `Equip_Mat` với nhịp thở siết core vs `Anim_BadForm` lỗi kép đẩy hông chữ V ở `f=1` rồi sụp võng thắt lưng ở `f=50`; tinh chỉnh góc cổ chân/bàn chân chống chuẩn trên mặt thảm `Z >= 0.018`).
- **Files đã tạo / cập nhật:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py` (cập nhật & tinh chỉnh pose `_pose_cable_crunch`, `_pose_plank`)
  - `assets_3d/exported_glb/{hanging_leg_raise,cable_crunch,plank}.glb` & `mobile/assets/3d_bundled/{hanging_leg_raise,cable_crunch,plank}.glb` (bit-for-bit giống nhau)
  - `assets_3d/source_blend/abs_{hanging_leg_raise,cable_crunch,plank}.blend`
  - `assets_3d/exported_glb/assets_manifest.json` (đồng bộ đủ `33` assets) & `mobile/assets/mock_json/mock_m2_exercises.json` (cập nhật `bundled: true`, SHA-256, `name_vi` cho `PLANK`)
  - `mobile/lib/features/gym3d/data/exercise_repository.dart` (thêm mapping `HANGING_LEG_RAISE`, `CABLE_CRUNCH`, `PLANK` vào `_localBundledGlbs`)
  - `docs/taskboard.md` (chuyển trạng thái `T-M2-07` sang `[x]`)
- **Kiểm chứng & Kết quả:**
  - Kiểm tra trực quan bằng Blender 5.3 EEVEE (`render_previews.py` đa góc & đa khung hình `f=1, 25, 50, 75, 100`), phát hiện & sửa dứt điểm lỗi mũi chân `PLANK` xuyên đáy thảm và lỗi gối `CABLE_CRUNCH` (`Anim_BadForm`) sát đáy thảm, sau đó render & kiểm tra lại sạch 100%.
  - Chạy script kiểm chứng headless `verify_sprint2_abs_all30.py` trên Blender 5.3 (`exit 0`): toàn bộ `33/33` file `.glb` đạt `GLB_OK` (`11,848 – 12,796 tris <= 25,000`, `1,315,064 – 1,462,356 B` trong ngưỡng `800KB–2.5MB`, đủ 11 `Mat_Muscle_*`, `clips=['Anim_GoodForm', 'Anim_BadForm']`), `REPO_AND_MOCK_ALL30_OK`, 3 file `abs_*.blend` đạt `BLEND_OK`, `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`.
  - `git status -s` xác nhận mọi thay đổi nằm đúng phạm vi `[OWNER: M2]` + `docs/taskboard.md` + `session_log.md`; không chạm file `[LOCKED STUB]` hay code M1/M3/M4. *(Lưu ý: máy Windows hiện tại chưa cài Flutter SDK nên chưa chạy `flutter analyze`/`flutter test` cục bộ.)*
- **Bước tiếp theo:**
  - Sẵn sàng để `M3` upload toàn bộ gói `.glb` lên MinIO/CDN (`T-M3-09`) và chạy CI `flutter analyze` / `flutter test` kiểm tra màn hình Gym 3D trên thiết bị/emulator.

---

## Phiên 25 — 2026-11-21 21:29 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 9 Cơ Mông / Glutes — 3 bài, tổng **27/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng, kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 9: Cơ Mông (Glutes)** theo `gym.txt` (`BARBELL_HIP_THRUST`, `WALKING_LUNGE`, `CABLE_GLUTE_KICKBACK`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung `Phase 9` với `_build_hip_thrust_bench_object`, `_build_cable_kickback_station`, cài đặt `_pose_barbell_hip_thrust`/`build_barbell_hip_thrust`, `_pose_walking_lunge`/`build_walking_lunge`, `_pose_cable_glute_kickback`/`build_cable_glute_kickback` (`30 FPS`, `100 frames`) và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `barbell_hip_thrust.glb` (`1,427,712 B`, `12,368 tris`, SHA-256 `2f6ef45ead36...`) + `assets_3d/source_blend/glutes_barbell_hip_thrust.blend`
    - `walking_lunge.glb` (`1,404,556 B`, `12,256 tris`, SHA-256 `874373cedaf6...`) + `assets_3d/source_blend/glutes_walking_lunge.blend`
    - `cable_glute_kickback.glb` (`1,410,336 B`, `12,148 tris`, SHA-256 `6d689cbd62ad...`) + `assets_3d/source_blend/glutes_cable_glute_kickback.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`30` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 9 (`"Đẩy hông với tạ đòn"`, `"Bước chùng chân với tạ đơn"`, `"Đá chân ra sau với dây cáp"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `BARBELL_HIP_THRUST`, `WALKING_LUNGE`, `CABLE_GLUTE_KICKBACK` vào `_localBundledGlbs`.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **27/30** bài (**90%**).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Đẩy hông với tạ đòn (`BARBELL_HIP_THRUST`):* Bục ghế ngang (`Y=+0.39..+0.75, Z_top=0.405`) đỡ đúng vùng bả vai trong suốt cung `30° -> 2°`, hai cẳng chân vuông góc `90°` với sàn (`Y=-0.40`), thanh đòn đặt trên nếp gấp hông; `Anim_BadForm` đặt chân gần mông (`Y=-0.22`), ưỡn vồng thắt lưng quá mức (`Pelvis Z=0.54`) và ngửa cổ ra sau ghế.
  - *Bước chùng chân với tạ đơn (`WALKING_LUNGE`):* Bước tách rộng chuẩn (`L` `Y=-0.34`, `R` `Y=+0.34`), hạ thẳng hông xuống `Z=0.51` tạo hai góc gối `90°–90°` giữ hai tạ đơn dọc hai bên hông không chạm đùi; `Anim_BadForm` bước ngắn (`-0.22`), lao gối trước quá mũi chân + chụm gối (Knee Valgus), nhấc gót và đổ lưng `34°`.
  - *Đá chân ra sau với dây cáp (`CABLE_GLUTE_KICKBACK`):* Ròng rọc thấp lệch phải `X=-0.14` thẳng hàng chân đá `R`, tay vịn ngực `Z=1.18`, sửa hướng khoen đai cổ chân `+Y` và giữ đường chân đá thẳng hợp lý (`GoodForm` `Y=+0.52, Z=0.44`; `BadForm` `Y=+0.66, Z=0.50` kèm võng lưng dưới rõ rệt) giúp dây cáp luôn đi dưới gối không cắt chân hay khớp gối.
- **Kiểm tra / Kết quả chạy thử:**
  - Render EEVEE đa góc & các mốc khung hình (`f=1, 25, 50, 75, 100`) qua Blender 5.3 CLI (`render_previews.py`) và kiểm tra ảnh trực quan sau lần chỉnh cuối xác nhận sạch xuyên thấu cho cả 3 bài.
  - Headless Blender 5.3 (`verify_sprint2_glutes.py`, exit 0): **30/30** `.glb` khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, kích thước hợp lệ (`1,315,064 B – 1,446,388 B`), đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,796 tris` (`< 25,000`), đủ `['Anim_GoodForm', 'Anim_BadForm']`; **3/3** file `.blend` mới và `mock_m2_exercises.json` / `exercise_repository.dart` hợp lệ; `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`; `git status -s` giữ nguyên biên `[OWNER: M2]`.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Mông; tiếp theo dựng **Nhóm 10 (nhóm cuối): Cơ Bụng & Lõi (Abs & Core)** gồm 3 bài trong `gym.txt` (`Treo người nâng chân`, `Quỳ gối gập bụng với dây cáp`, `Chống khuỷu tay giữ thẳng người`).

---

## Phiên 24 — 2026-11-21 21:18 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 8 Cơ Đùi sau / Hamstrings — 3 bài, tổng **24/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng, kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 8: Cơ Đùi sau (Hamstrings)** theo `gym.txt` (`ROMANIAN_DEADLIFT`, `LEG_CURL_MACHINE`, `SEATED_LEG_CURL`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung `Phase 8` với `_build_lying_leg_curl_machine`, `_build_seated_leg_curl_machine`, cài đặt `_pose_romanian_deadlift`/`build_romanian_deadlift`, `_pose_leg_curl_machine`/`build_leg_curl_machine`, `_pose_seated_leg_curl`/`build_seated_leg_curl` (`30 FPS`, `100 frames`) và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `romanian_deadlift.glb` (`1,417,600 B`, `12,284 tris`, SHA-256 `1792c1eca5d8...`) + `assets_3d/source_blend/hamstrings_romanian_deadlift.blend`
    - `leg_curl_machine.glb` (`1,417,128 B`, `12,520 tris`, SHA-256 `9b981f5936df...`) + `assets_3d/source_blend/hamstrings_leg_curl_machine.blend`
    - `seated_leg_curl.glb` (`1,428,052 B`, `12,796 tris`, SHA-256 `e6c35a0db5dc...`) + `assets_3d/source_blend/hamstrings_seated_leg_curl.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`27` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 8 (`"Kéo tạ đòn kiểu Romania"`, `"Nằm sấp móc đùi sau với máy"`, `"Ngồi móc đùi sau với máy"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `ROMANIAN_DEADLIFT`, `LEG_CURL_MACHINE`, `SEATED_LEG_CURL` vào `_localBundledGlbs`.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **24/30** bài (**80%**).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Kéo tạ đòn kiểu Romania (`ROMANIAN_DEADLIFT`):* Gối giữ độ chùng cố định `~15°`, đẩy mạnh hông ra sau (Hip Hinge `Pelvis Y = +0.30, Z = 0.77`), lưng phẳng nghiêng `~72°`, thanh đòn trượt sát đùi/ống đồng xuống giữa ống đồng (`Z = 0.42`, không chạm sàn); `Anim_BadForm` gập gối thành Squat (`Z = 0.57`), cuộn cong lưng chữ C (`95°`) và để thanh đòn trôi xa ống đồng.
  - *Nằm sấp móc đùi sau (`LEG_CURL_MACHINE`):* Đặt tháp tạ về phía trước-phải (`X = -0.46, Y = -0.78`) giữ thoáng hoàn toàn vùng hông/đùi sau khi nhìn ngang; con lăn đồng tâm khớp gối `(0, 0.47, 0.49)` cuốn đều qua cung `8° -> 102°` với hướng bàn chân giữ liên tục theo `calf_dir.cross((1,0,0))` không lật cổ chân; `Anim_BadForm` nhổm hông lên `+10.5 cm` tách khỏi mặt đệm.
  - *Ngồi móc đùi sau (`SEATED_LEG_CURL`):* Lùi khung chân ghế về `Y = +0.10` giữ thoáng gầm ghế khi cẳng chân cuốn tới `96°`, bổ sung đệm khóa trên đầu gối (`Thigh Lockdown Pad`) kèm tay cầm phía trên đệm đùi, đặt con lăn sau gót Achilles (`Z_local = +0.088`); `Anim_BadForm` nhổm lưng & vai lao về trước (`80° -> 114°`) rời khỏi đệm tựa lưng.
- **Kiểm tra / Kết quả chạy thử:**
  - Render EEVEE đa góc & các mốc khung hình (`f=1, 25, 50, 75, 100`) qua Blender 5.3 CLI (`render_previews.py`) và kiểm tra ảnh trực quan sau lần chỉnh cuối xác nhận sạch xuyên thấu cho cả 3 bài.
  - Headless Blender 5.3 (`verify_sprint2_hamstrings.py`, exit 0): **27/27** `.glb` khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, kích thước hợp lệ (`1,315,064 B – 1,446,388 B`), đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,796 tris` (`< 25,000`), đủ `['Anim_GoodForm', 'Anim_BadForm']`; **3/3** file `.blend` mới và `mock_m2_exercises.json` / `exercise_repository.dart` hợp lệ; `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`; `git status -s` giữ nguyên biên `[OWNER: M2]`.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Đùi sau; tiếp theo dựng **Nhóm 9: Cơ Mông (Glutes)** gồm 3 bài trong `gym.txt` (`Đẩy hông với tạ đòn`, `Bước chùng chân với tạ đơn`, `Đá chân ra sau với dây cáp`).

---

## Phiên 23 — 2026-11-21 21:05 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 7 Cơ Đùi trước / Quadriceps — 3 bài, tổng **21/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng, kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 7: Cơ Đùi trước (Quadriceps)** theo `gym.txt` (`BARBELL_SQUAT`, `LEG_PRESS`, `LEG_EXTENSION`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung `Phase 7` với `_build_squat_rack_object`, `_build_leg_press_machine`, `_build_leg_extension_machine`, cài đặt `_pose_barbell_squat`/`build_barbell_squat`, `_pose_leg_press`/`build_leg_press`, `_pose_leg_extension`/`build_leg_extension` (`30 FPS`, `100 frames`) và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới / nâng cấp:**
    - `barbell_squat.glb` (`1,434,464 B`, `12,484 tris`, SHA-256 `6933137d1885...`) + `assets_3d/source_blend/quads_barbell_squat.blend`
    - `leg_press.glb` (`1,427,468 B`, `12,696 tris`, SHA-256 `d3c20380fe7c...`) + `assets_3d/source_blend/quads_leg_press.blend`
    - `leg_extension.glb` (`1,415,264 B`, `12,524 tris`, SHA-256 `15d09cc138d6...`) + `assets_3d/source_blend/quads_leg_extension.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`24` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, chuẩn hóa `phase_keyframes` `[0, 45]`/`[45, 55]`/`[55, 100]` cho `BARBELL_SQUAT` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 7 (`"Gánh tạ đòn"`, `"Đạp đùi trên máy"`, `"Ngồi đá đùi trước với máy"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `LEG_PRESS`, `LEG_EXTENSION` vào `_localBundledGlbs` (`BARBELL_SQUAT` đã có sẵn).
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **21/30** bài (**70%**).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Gánh tạ đòn (`BARBELL_SQUAT`):* Nâng cấp từ bản MVP 110 frames lên chuẩn Sprint 2 `100 frames` kèm `Equip_SquatRack` (`X = ±0.58`, J-cups & thanh bảo hiểm `Z = 0.68`) và gắn `Equip_Barbell` trực tiếp vào `Bone_Barbell` trên cầu vai `Spine_03`/`Neck`; `Anim_GoodForm` xuống song song/dưới song song (`Pelvis Z: 0.90 -> 0.46`) giữ bàn chân áp sàn và lòng bàn tay vòng qua thanh đòn, `Anim_BadForm` thể hiện rõ chụm gối (Knee Valgus), nhấc gót và gập lưng chu C.
  - *Đạp đùi trên máy (`LEG_PRESS`):* Dựng máy đạp đùi ray trượt đôi `40°` (`X = ±0.34` ngoài chân), lưng tựa ghế `35°`, bàn chân ép phẳng mặt bàn đạp (`track_dir`); đã tinh chỉnh `Anim_BadForm` để phần lưng trên vẫn tựa đệm trong khi vùng thắt lưng/xương cụt cuộn nhấc khỏi đệm ghế (Butt Wink), chụm gối, khóa cứng khớp gối ở đỉnh và buông tay đẩy gối.
  - *Ngồi đá đùi trước (`LEG_EXTENSION`):* Đặt tháp tạ lệch phía sau-phải (`X = -0.44, Y = 0.54`) giữ thoáng góc nhìn bên phải, trục cần đá `Bone_LegExtArm` đồng tâm khớp gối `(0, -0.37, 0.56)` giúp con lăn cổ chân tiếp xúc đều dọc cung `84° -> 4°`; đã tinh chỉnh `Anim_BadForm` trượt hông về trước khi nhấc mông `+10 cm` tránh xuyên tựa lưng và ghim cổ chân dưới con lăn không xuyên mesh.
- **Kiểm tra / Kết quả chạy thử:**
  - Render EEVEE đa góc & các mốc khung hình (`f=1, 25, 50, 75, 100`) qua Blender 5.3 CLI (`render_previews.py`) và kiểm tra trực quan xác nhận sạch xuyên thấu cho cả `GoodForm` và `BadForm`.
  - Headless Blender 5.3 (`verify_sprint2_quads.py`, exit 0): **24/24** `.glb` khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, kích thước hợp lệ (`1,315,064 B – 1,446,388 B`), đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,696 tris` (`< 25,000`), đủ `['Anim_GoodForm', 'Anim_BadForm']`; **3/3** file `.blend` mới và `mock_m2_exercises.json` / `exercise_repository.dart` hợp lệ; `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`; `git status -s` giữ nguyên biên `[OWNER: M2]`.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Đùi trước; tiếp theo dựng **Nhóm 8: Cơ Đùi sau (Hamstrings)** gồm 3 bài trong `gym.txt` (`Kéo tạ đòn kiểu Romania`, `Nằm sấp móc đùi sau với máy`, `Ngồi móc đùi sau với máy`).

---

## Phiên 22 — 2026-11-21 20:51 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 6 Cơ Tay sau / Triceps — 3 bài, tổng **18/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng, kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 6: Cơ Tay sau (Triceps)** theo `gym.txt` (`CABLE_TRICEP_PUSHDOWN`, `SKULL_CRUSHER`, `OVERHEAD_DUMBBELL_TRICEP_EXT`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Cài đặt `_pose_cable_tricep_pushdown`/`build_cable_tricep_pushdown`, `_pose_skull_crusher`/`build_skull_crusher`, `_pose_overhead_dumbbell_tricep_ext`/`build_overhead_dumbbell_tricep_ext` với đủ 2 clip `Anim_GoodForm` & `Anim_BadForm` (`30 FPS`, `100 frames`) và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `cable_tricep_pushdown.glb` (`1,440,944 B`, `12,280 tris`, SHA-256 `ea04f1897288...`) + `assets_3d/source_blend/triceps_cable_tricep_pushdown.blend`
    - `skull_crusher.glb` (`1,389,472 B`, `12,356 tris`, SHA-256 `ebf84f929465...`) + `assets_3d/source_blend/triceps_skull_crusher.blend`
    - `overhead_dumbbell_tricep_ext.glb` (`1,391,508 B`, `12,052 tris`, SHA-256 `ded0225eec17...`) + `assets_3d/source_blend/triceps_overhead_dumbbell_tricep_ext.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`22` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 6 (`"Đẩy cáp dây thừng xuống"`, `"Nằm hạ tạ đòn qua trán"`, `"Duỗi tạ đơn qua đầu"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `CABLE_TRICEP_PUSHDOWN`, `SKULL_CRUSHER`, `OVERHEAD_DUMBBELL_TRICEP_EXT` vào `_localBundledGlbs`.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **18/30** bài (**60%**).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Blender MCP Fallback:* Kết nối MCP tới Blender GUI bị ngắt (`WinError 10053`), nên toàn bộ quy trình build, xuất `.glb`/`.blend` và kiểm tra trực quan được thực hiện bằng Blender 5.3 CLI (`--background --python-exit-code 1`) + script render EEVEE đa góc (`front`, `right`, `back`, `three_quarter`, `back_three_quarter`) và các mốc `f=1, 25, 50, 75, 100`.
  - *Đẩy cáp dây thừng xuống (`CABLE_TRICEP_PUSHDOWN`):* Dựng cụm ròng rọc cao (`CablePulleyHigh`) + dây thừng nylon chữ V hai nhánh có núm đầu dây (`RopeHandle`); `Anim_GoodForm` khóa hai khuỷu sát sườn và tách cổ tay nhẹ lúc duỗi hết tầm, `Anim_BadForm` ngả người lao vai về trước và xoè khuỷu sang hai bên.
  - *Nằm hạ tạ đòn qua trán (`SKULL_CRUSHER`):* Nằm ngửa trên ghế phẳng (`BenchFlat`), hạ thanh tạ đòn gọn phía trên trán (`"qua trán"`) mà không xuyên hộp sọ; `Anim_BadForm` mở góc khuỷu rộng sang hai bên và thả rơi thiếu kiểm soát.
  - *Duỗi tạ đơn qua đầu (`OVERHEAD_DUMBBELL_TRICEP_EXT`):* Phát hiện và sửa triệt để lỗi bánh tạ dưới chạm nhẹ chỏm sau hộp sọ ở `f=1`: chỉnh độ ngả core `GoodForm` (`torso_dir=(0, -0.15, 0.988)`), đưa tạ lùi về `Y=0.13..0.24, Z=1.90..1.48` (`GoodForm`) và `Y=0.20..0.28, Z=1.91..1.58` (`BadForm` kèm ngả lưng `16°` và xoè khuỷu `90°`), render kiểm chứng lại hoàn toàn sạch.
- **Kiểm tra / Kết quả chạy thử:**
  - Headless Blender 5.3 (`verify_sprint2_triceps.py`, exit 0): **22/22** `.glb` khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, kích thước hợp lệ (`1,315,064 B – 1,446,388 B`), đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,416 tris`, đủ `['Anim_GoodForm', 'Anim_BadForm']`; **3/3** file `.blend` mới và `mock_m2_exercises.json` / `exercise_repository.dart` hợp lệ; `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`; `git status -s` giữ nguyên biên `[OWNER: M2]`.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Tay sau; tiếp theo dựng **Nhóm 7: Cơ Đùi trước (Quadriceps)** gồm 3 bài trong `gym.txt` (`Gánh tạ đòn`, `Đạp đùi trên máy`, `Ngồi đá đùi trước với máy`).

---

## Phiên 21 — 2026-11-21 20:37 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 5 Cơ Tay trước / Biceps — 3 bài, tổng **15/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng qua **Blender 5.3 MCP** (`execute_blender_code` + `look`), kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 5: Cơ Tay trước (Biceps)** theo `gym.txt` (`BARBELL_BICEP_CURL`, `DUMBBELL_HAMMER_CURL`, `INCLINE_DUMBBELL_CURL`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Tái sử dụng `Equip_Barbell`, `Equip_Dumbbell_L/R` và ghế nghiêng `45°` (`Equip_Bench_Incline45`), cài đặt `build_barbell_bicep_curl`, `build_dumbbell_hammer_curl`, `build_incline_dumbbell_curl` với đủ 2 clip `Anim_GoodForm` & `Anim_BadForm` (`30 FPS`, `100 frames`) và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `barbell_bicep_curl.glb` (`1,402,584 B`, `12,284 tris`, SHA-256 `b8f14393fb4b...`) + `assets_3d/source_blend/biceps_barbell_bicep_curl.blend`
    - `dumbbell_hammer_curl.glb` (`1,409,460 B`, `12,256 tris`, SHA-256 `01ff7c521e65...`) + `assets_3d/source_blend/biceps_dumbbell_hammer_curl.blend`
    - `incline_dumbbell_curl.glb` (`1,397,824 B`, `12,396 tris`, SHA-256 `520c80123b50...`) + `assets_3d/source_blend/biceps_incline_dumbbell_curl.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`19` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 5 (`"Đứng cuốn tạ đòn"`, `"Cuốn tạ đơn kiểu búa"`, `"Cuốn tạ đơn trên ghế nghiêng"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `BARBELL_BICEP_CURL`, `DUMBBELL_HAMMER_CURL`, `INCLINE_DUMBBELL_CURL` vào `_localBundledGlbs`.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **15/30** bài (mốc **50%**).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Đứng cuốn tạ đòn (`BARBELL_BICEP_CURL`):* Khóa khuỷu cố định hai bên sườn (`elbow_y = -0.03, elbow_z = 1.145`, cung `R = 0.295 m`) kết hợp tay nắm ngửa đối xứng (`thumb_dir = Vector((sx, 0, 0))`) không xoắn cổ tay/khuỷu; `Anim_BadForm` mô phỏng lỗi lắc lưng (`-22°` → `+16°`) và đẩy khuỷu lên cao lấy đà.
  - *Cuốn búa tạ đơn (`DUMBBELL_HAMMER_CURL`):* Căn tạ ở `X = ±0.245..0.265` tránh va chạm đùi và giữ thân tạ dựng đứng theo hướng `thumb_dir = hinge_inside`; `Anim_BadForm` dùng `depth ** 0.42` ở pha hạ (`f < 45`) để tạo chuyển động thả rơi tự do và vung tạ ra sau hông (`-18°`).
  - *Cuốn tạ đơn trên ghế nghiêng `45°` (`INCLINE_DUMBBELL_CURL`):* Lưng tựa khít mặt đệm `45°` (`Pelvis = (0.0, -0.06, 0.61)`), hai cánh tay trên thả thẳng đứng ngoài cạnh ghế (`X = ±0.265`, `elbow_y = +0.285`) kéo giãn tối đa đầu dài tay trước mà không chạm khung ghế; `Anim_BadForm` lao mạnh khuỷu về phía trước ngực khi cuốn lên.
- **Kiểm tra / Kết quả chạy thử:**
  - Kiểm tra trực quan bằng Blender MCP `look` (`angles`: `front`, `right`, `back`, `three_quarter` + `frames`: `[1, 25, 50, 75, 100]`, shading `material`) đạt yêu cầu ngay lần đầu cho cả `Anim_GoodForm` & `Anim_BadForm` của 3 bài; để sẵn `INCLINE_DUMBBELL_CURL` `Anim_GoodForm` tại `f=1` trong viewport Blender.
  - Headless Blender 5.3 kiểm tra toàn bộ **19/19** `.glb` (`verify_sprint2_biceps.py`, exit 0): khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,416 tris` (`< 25,000`), JSON hợp lệ, `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`, `git status -s` xác nhận không chạm `[LOCKED STUB]` hay file của M1/M3/M4.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Tay trước; tiếp theo dựng **Nhóm 6: Cơ Tay sau (Triceps)** gồm 3 bài trong `gym.txt` (`Đẩy cáp dây thừng xuống`, `Nằm hạ tạ đòn qua trán`, `Đứng đẩy tạ đơn qua đầu 1 hoặc 2 tay`).

---

## Phiên 20 — 2026-11-21 19:16 | Thành viên: M1 (Mobile Core, Health, Food/Photo UI & CH Play) | Task: `T-M1-08`, `T-M1-09`, `T-M1-11` (`[x]`), `T-M1-10`, `T-M1-12` (`[~]`)
- **Mục tiêu phiên:** Rà soát chéo toàn bộ code Phiên 15 trên Flutter SDK, sửa toàn bộ 4 lỗi biên dịch, 1 warning và các lỗi logic phát hiện được, giữ nguyên 100% `[LOCKED STUB]` và phạm vi `[OWNER: M1]`.
- **Những file đã tạo / chỉnh sửa:**
  - `mobile/lib/features/auth_privacy/data/auth_repository.dart`: Bổ sung `birthDateIso` (`birth_date`) + `calculateAgeYears()` (fallback `24`), đồng thời gọi `deleteAllPrivateMealPhotos()` khi xóa tài khoản (`F26`).
  - `mobile/lib/features/health/data/health_repository.dart`: Sửa lỗi thiếu import `AuthUserProfile` và 3 lỗi `unchecked_use_of_nullable_value` trong `_bootstrapInitialData`; giữ mức bù nước buổi tập (`workoutBonusWaterMl`) qua các lần `load()` và đánh dấu `PENDING_UPDATE` khi tự cộng bù nước; giữ `_fitnessGoalOverride`/`_activityLevelOverride` trong `HealthDashboardController` và truyền `_ageYears` thật vào `calculateBmrMifflinStJeor`.
  - `mobile/lib/features/health/nutrition/presentation/nutrition_screen.dart`: Xóa unused import `health_tables.drift.dart`.
  - `mobile/lib/core/sync/sync_queue_manager.dart`: Bổ sung Pull cho 3 bảng `workout_routines`, `workout_sessions`, `workout_sets` (đủ 7 bảng Drift), xử lý `legacyMockId` (`bio-{logged_date}`) tránh nhân đôi khi đổi sang UUID v5, và giữ `PENDING_UPDATE` khi `mergedSteps > serverSteps`.
  - `mobile/android/app/src/main/kotlin/com/vigorai/app/SupplementTakenReceiver.kt` & `mobile/lib/features/health/presentation/health_dashboard_screen.dart`: Đánh dấu `sync_status = 'PENDING_UPDATE'` khi bấm nút *"Đã uống"* trên notification và lắng nghe `AppLifecycleState.resumed` trên `HealthDashboardScreen` để tự refresh UI.
  - `mobile/lib/core/platform/photo_picker_service.dart` & `mobile/lib/features/health/food_scan/presentation/food_scan_screen.dart`: Lưu bền vững ảnh món ăn vào thư mục riêng tư `meal_photos/` khi lưu bữa, dùng `decodeImageFromList` + `AspectRatio` + `BoxFit.fill` để khớp 100% tọa độ `_FoodBboxPainter`.
  - `mobile/test/health/health_sprint2_test.dart`, `docs/taskboard.md` (`T-M1-08`, `T-M1-09`, `T-M1-11` đạt `[x]` $\rightarrow$ `M1: 9 / 17 Done`, `Tổng cộng: 24 / 63 Done (38.1%)`).
- **Lưu ý kỹ thuật còn mở (từ rà soát Phiên 15):**
  - `WorkManager` background isolate khi app tắt hẳn chưa có native handler riêng cho `com.vigorai.app/health_reminders` và `kBackgroundSyncTaskName` đang để stub `return true`; cần lưu ý hoặc hoàn thiện thêm nếu test notification chạy ngầm khi app killed.
  - Dữ liệu mock `meal-*` / `supp-*` nếu đẩy lên backend `M3` (chuyển sang UUID v5) vẫn cần chú ý ở giai đoạn tích hợp Sync thật (`T-M1-12`), trong khi `biometric_logs` đã có xử lý fallback `bio-{logged_date}`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter analyze --no-fatal-infos`: Exit `0` (**0 errors, 0 warnings**; chỉ còn 18 info deprecation `package:flutter/material.dart` trên Flutter 3.50.0).
  - `flutter test test/health/health_sprint2_test.dart`: **Pass 11 / 11**.
  - `flutter test test/workout/`: **Pass 5 / 5**.
- **Việc cần làm ở phiên kế tiếp:**
  - Theo dõi `T-M4-06` (`M4` deploy Model B thật) để chốt `T-M1-10`, hoàn tất `T-M1-07` & tích hợp Sync Offline $\leftrightarrow$ Online với `M3` để chốt `T-M1-12`.

---

## Phiên 19 — 2026-11-21 11:00 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 4 Cơ Vai / Shoulders — 3 bài, tổng **12/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng qua **Blender 5.3 MCP** (`execute_blender_code` + `look`), kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 4: Cơ Vai (Shoulders)** theo `gym.txt` (`DUMBBELL_SHOULDER_PRESS`, `DUMBBELL_LATERAL_RAISE`, `CABLE_FACE_PULL`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung trạm cáp dây thừng `_build_cable_rope_station` (`Equip_CableTower_FacePull`, `Equip_RopeHub`, `Equip_Cable_FacePull`, 2 nhánh dây thừng co giãn `Equip_RopeBranch_L/R` & 2 nút chặn `Equip_RopeKnob_L/R`), tái sử dụng ghế nghiêng `80°` (`Equip_Bench_Upright80`) và tạ đơn (`Equip_Dumbbell_L/R`), cài đặt `build_dumbbell_shoulder_press`, `build_dumbbell_lateral_raise`, `build_cable_face_pull` với đủ 2 clip `Anim_GoodForm` & `Anim_BadForm` (`30 FPS`, `100 frames`) và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `dumbbell_shoulder_press.glb` (`1,411,936 B`, `12,396 tris`, SHA-256 `a70b92aadae5...`) + `assets_3d/source_blend/shoulders_dumbbell_shoulder_press.blend`
    - `dumbbell_lateral_raise.glb` (`1,412,476 B`, `12,256 tris`, SHA-256 `f52e2a0f7a81...`) + `assets_3d/source_blend/shoulders_dumbbell_lateral_raise.blend`
    - `cable_face_pull.glb` (`1,441,360 B`, `12,280 tris`, SHA-256 `958111166abf...`) + `assets_3d/source_blend/shoulders_cable_face_pull.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`16` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 4 (`"Ngồi đẩy vai qua đầu với tạ đơn"`, `"Dang tạ đơn sang ngang cho vai giữa"`, `"Kéo cáp hướng mặt cho vai sau"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `DUMBBELL_SHOULDER_PRESS`, `DUMBBELL_LATERAL_RAISE`, `CABLE_FACE_PULL` vào `_localBundledGlbs`.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **12/30** bài hoàn thành.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Ngồi đẩy vai (`DUMBBELL_SHOULDER_PRESS`):* Căn `Pelvis = (0.0, -0.165, 0.58)` khớp mặt đệm tựa `80°` để lưng áp sát ghế không xuyên mesh khi `GoodForm`, đối lập với `BadForm` ưỡn lưng dưới rời đệm và hạ tạ quá sâu dưới vai (`Z = 1.02 m`).
  - *Dang tạ ngang (`DUMBBELL_LATERAL_RAISE`):* Dùng hướng ngón cái tiến về trước `thumb_dir = Vector((0.0, -1.0, 0.0))` kết hợp mặt phẳng xương bả vai `20°` để hai lòng bàn tay xoay mượt từ áp đùi sang úp sàn ở đỉnh `85°`.
  - *Kéo cáp hướng mặt (`CABLE_FACE_PULL`):* Giải hình học bảo toàn chiều dài dây thừng cố định `L_rope = 0.42 m` từ nút chia `Equip_RopeHub` tới hai bàn tay; sau kiểm tra bằng Blender MCP `look`, đã kéo sâu điểm kết thúc ở `f=1` về ngang thái dương (`hand_y = +0.07`, `elbow_pole = (sx*0.92, 0.48, 0.12)`) giúp khuỷu tay rút gọn về ngang vai, đối lập rõ với `BadForm` tụt khuỷu dưới cổ tay.
- **Kiểm tra / Kết quả chạy thử:**
  - Kiểm tra trực quan bằng Blender MCP `look` (`angles`: `front`, `right`, `back`, `three_quarter` + `frames`: `[1, 25, 50, 75, 100]`, shading `material`) đạt yêu cầu cho cả `Anim_GoodForm` & `Anim_BadForm` của 3 bài; để sẵn `CABLE_FACE_PULL` `Anim_GoodForm` tại `f=1` trong viewport Blender.
  - Headless Blender 5.3 kiểm tra toàn bộ **16/16** `.glb` (`verify_sprint2_shoulders.py`, exit 0): khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,416 tris` (`< 25,000`), JSON hợp lệ, `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`, `git status -s` xác nhận không chạm `[LOCKED STUB]` hay file của M1/M3/M4.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Vai; tiếp theo dựng **Nhóm 5: Cơ Tay trước (Biceps)** gồm 3 bài trong `gym.txt` (`Đứng cuốn tạ đòn`, `Cuốn tạ đơn kiểu búa`, `Cuốn tạ đơn trên ghế nghiêng`).

---

## Phiên 18 — 2026-11-20 15:55 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 3 Cơ Lưng giữa & Lưng dưới — 3 bài, tổng **9/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng qua **Blender 5.3 MCP** (`execute_blender_code` + `look`), kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm 3: Lưng giữa & Lưng dưới (Mid & Lower Back)** theo `gym.txt` (`BARBELL_BENT_OVER_ROW`, `SEATED_CABLE_ROW`, `BARBELL_DEADLIFT`) trong phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung dụng cụ máy ngồi kéo cáp `_build_seated_row_machine` (`Equip_SeatedRowMachine`, `Equip_VHandle`, dây cáp co giãn `Equip_Cable_Row`), 3 hàm dựng/animation (`build_barbell_bent_over_row`, `build_seated_cable_row`, `build_barbell_deadlift`) với đủ 2 clip `Anim_GoodForm` & `Anim_BadForm` (`30 FPS`, `100 frames`, lỗi `giật thân + gù lưng trên` / `cong lưng dưới + ngả sau` / `hông cao + lưng cong chữ C + tạ trôi xa ống đồng`), và đăng ký vào `EXERCISE_SPECS` + `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `barbell_bent_over_row.glb` (`1,405,872 B`, `12,284 tris`, SHA-256 `1415727e5ae4...`) + `assets_3d/source_blend/back_barbell_bent_over_row.blend`
    - `seated_cable_row.glb` (`1,438,352 B`, `12,416 tris`, SHA-256 `c434576897e3...`) + `assets_3d/source_blend/back_seated_cable_row.blend`
    - `barbell_deadlift.glb` (`1,416,356 B`, `12,284 tris`, SHA-256 `b4fa80771a34...`) + `assets_3d/source_blend/back_barbell_deadlift.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256 (`13` assets trong manifest, `39` bài trong mock JSON), `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` khớp `gym.txt` Phần 3 (`"Gập người kéo tạ đòn"`, `"Ngồi kéo cáp hẹp tay"`, `"Kéo tạ đòn từ sàn"`).
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `BARBELL_BENT_OVER_ROW`, `SEATED_CABLE_ROW`, `BARBELL_DEADLIFT` vào `_localBundledGlbs`.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **9/30** bài hoàn thành.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Kết nối trực tiếp Blender MCP:* Khi kiểm tra `SEATED_CABLE_ROW` qua `look`, phát hiện mũi/lòng bàn chân chạm nhẹ vào mặt thép bàn đạp nghiêng `22°`; đã tịnh tiến bàn đạp về trước `6 cm` (`Y = -0.84, Z = 0.47`) và xác minh lại qua `look` cho thấy hai lòng bàn chân áp khít lên bàn đạp không xuyên mesh.
  - *Conventional Deadlift (`BARBELL_DEADLIFT`):* Đồng bộ bánh tạ ngoài `R = 0.215 m` với `bar_z = 0.215 m` tại đáy (`f=45..55`) để bánh tạ chạm chuẩn mặt sàn `Z = 0.000 m`, `Pelvis` hạ xuống `Z = 0.53 m` giữ lưng phẳng `62°` và hai bàn tay nắm sấp đối xứng (`X = ±0.27`) khóa chặt thanh đòn bên ngoài ống đồng.
- **Kiểm tra / Kết quả chạy thử:**
  - Kiểm tra trực quan bằng Blender MCP `look` (`angles`: `front`, `right`, `back`, `three_quarter` + `frames`: `[1, 25, 50, 75, 100]`, shading `material`) đạt yêu cầu cho cả `Anim_GoodForm` & `Anim_BadForm` của 3 bài.
  - Headless Blender 5.3 kiểm tra toàn bộ **13/13** `.glb` (`verify_sprint2_back.py`, exit 0): khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,416 tris` (`< 25,000`), JSON hợp lệ, `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`, `git status -s` không chạm `[LOCKED STUB]` hay file của M1/M3/M4.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Lưng giữa & Lưng dưới; tiếp theo dựng **Nhóm 4: Cơ Vai (Shoulders)** gồm 3 bài trong `gym.txt` (`Ngồi đẩy vai qua đầu với tạ đơn`, `Dang tạ đơn sang ngang cho vai giữa`, `Kéo cáp hướng mặt cho vai sau`).

---

## Phiên 17 — 2026-11-20 15:30 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Nhóm 2 Cơ Xô / Lats — 3 bài, tổng **6/30** bài `gym.txt`)
- **Mục tiêu phiên:** Tiếp tục dựng, kiểm tra trực quan đa góc/đa khung hình và đồng bộ SHA-256 cho **3 bài Nhóm cơ Xô (Lats)** trong `gym.txt` (`WIDE_GRIP_PULLUP`, `LAT_PULLDOWN`, `STRAIGHT_ARM_CABLE_PULLDOWN`) theo phạm vi `[OWNER: M2]`.
- **Những file đã tạo / chỉnh sửa:**
  - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Bổ sung 3 bộ dụng cụ rời (`_build_pullup_rack_object`, `_build_lat_pulldown_machine`, `_build_single_cable_tower`), 3 hàm dựng/animation (`build_wide_grip_pullup`, `build_lat_pulldown`, `build_straight_arm_cable_pulldown`) với đủ 2 clip `Anim_GoodForm` & `Anim_BadForm` (`30 FPS`, `100 frames`, chuyển động chuẩn cơ Xô vs lỗi `Kipping swing` / `ngả lưng >44°` / `gập khuỷu >95° thành Tricep Pushdown`), cùng cập nhật `EXERCISE_SPECS` & `ordered_specs`.
  - **File 3D & `.blend` mới:**
    - `wide_grip_pullup.glb` (`1,406,808 B`, `12,176 tris`, SHA-256 `c6de82378213...`) + `assets_3d/source_blend/lats_wide_grip_pullup.blend`
    - `lat_pulldown.glb` (`1,432,108 B`, `12,380 tris`, SHA-256 `5fe27fe31087...`) + `assets_3d/source_blend/lats_lat_pulldown.blend`
    - `straight_arm_cable_pulldown.glb` (`1,408,692 B`, `12,120 tris`, SHA-256 `5d536bbfccde...`) + `assets_3d/source_blend/lats_straight_arm_cable_pulldown.blend`
    - Sao chép đồng nhất từng byte giữa `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/`.
  - `assets_3d/exported_glb/assets_manifest.json` & `mobile/assets/mock_json/mock_m2_exercises.json`: Đồng bộ SHA-256, `bundled: true`, `clips: ["Anim_GoodForm", "Anim_BadForm"]` và chuẩn hóa `name_vi` của `LAT_PULLDOWN` thành `"Kéo xô trước ngực với máy cáp"`.
  - `mobile/lib/features/gym3d/data/exercise_repository.dart`: Đăng ký thêm `WIDE_GRIP_PULLUP`, `LAT_PULLDOWN`, `STRAIGHT_ARM_CABLE_PULLDOWN` vào `_localBundledGlbs` để load offline ngay trên Android WebView.
  - `docs/taskboard.md`: Cập nhật tiến độ `T-M2-07` lên **6/30** bài hoàn thành (Nhóm 1 Ngực + Nhóm 2 Xô).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - *Kết nối Blender:* Blender GUI đang đóng khi bắt đầu phiên nên Blender MCP báo `Not connected to Blender`; đã dựng & render kiểm tra trực quan đa góc (`front`, `right`, `back`, `three_quarter`, `back_three_quarter`) và đa khung hình (`1, 25, 50, 75, 100`) qua **Blender 5.3 CLI EEVEE** (`--background --python-exit-code 1`).
  - *Chuẩn hóa tay nắm sấp đối xứng (Symmetric Pronated Grip):* Xác định trục cục bộ của `Hand_L` / `Hand_R` trong `Armature_GymHuman` (`+Z` = ngón cái, `+X` là lòng bàn tay trái, `-X` là lòng bàn tay phải), truyền `thumb_dir = Vector((-sx, 0, 0))` cho `_aim_bone_world` để loại bỏ hoàn toàn lỗi xoắn một bên tay ngửa / một bên sấp và triệt tiêu xoắn khớp khuỷu trên bài hít xà.
  - *Tinh chỉnh biomechanics qua kiểm tra ảnh render:* Hạ tầm với `LatBar` (`1.18–1.60 m` dọc trục `Y = 0.08`) và nâng đệm đùi/mặt sàn đứng (`ankle Z = 0.140`) để tay luôn khóa chặt vào thanh kéo ở `f=50`, bàn chân đặt chuẩn trên sàn thép; mở bán kính cung vung thẳng tay `arm_arc = 0.565` cho `STRAIGHT_ARM_CABLE_PULLDOWN` giữ tay duỗi thẳng tự nhiên (~20° mềm khuỷu) đối lập rõ với lỗi gập khuỷu ở `Anim_BadForm`.
- **Kiểm tra / Kết quả chạy thử:**
  - Headless Blender 5.3 kiểm tra đồng bộ cả 10 `.glb` (`base_mannequin`, `base_mannequin_female`, 2 bài MVP, 3 bài Ngực, 3 bài Xô): 100% khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, đủ 11 `Mat_Muscle_*`, `extensionsUsed=[]`, `<= 12,396 tris` (`< 25,000`), JSON hợp lệ (`39` bài), `ALL_DART_RELATIVE_IMPORTS_OK (checked=70)`, `git status -s` xác nhận không chạm file `[LOCKED STUB]` hay của M1/M3/M4.
  - *Lưu ý:* Máy chưa cài Flutter SDK nên chưa chạy trực tiếp `flutter analyze` / `flutter test`.
- **Việc cần làm ở phiên kế tiếp:**
  - Chờ người dùng kiểm thử 3 bài Nhóm cơ Xô; nếu đạt yêu cầu, tiếp tục dựng **Nhóm 3: Cơ Tay trước (Biceps)** gồm 3 bài trong `gym.txt`.

---

## Phiên 16 — 2026-11-20 15:05 | Thành viên: M2 (3D Blender MCP, Workout, Recovery 3D & Charts) | Task: `T-M2-07` (`[~]` Pilot Ngực 3 bài), `T-M2-08`..`T-M2-11` (`[~]`)
- **Mục tiêu phiên:** Triển khai hạ tầng Sprint 2 của Thành viên M2 theo `[OWNER: M2]`, trong đó phần 3D Blender MCP ưu tiên làm trước **3 bài Nhóm cơ Ngực (Chest)** từ `gym.txt` (`BARBELL_BENCH_PRESS`, `INCLINE_DUMBBELL_PRESS`, `CABLE_CHEST_FLY`) sử dụng bộ mesh `D:\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend` để người dùng kiểm thử trước khi mở rộng 27 bài còn lại.
- **Những file đã tạo / chỉnh sửa:**
  - **3D Blender MCP (`T-M2-07` Pilot 3 bài Ngực + Mannequin Nam/Nữ):**
    - `assets_3d/scripts_blender_mcp/build_base_mannequin.py`: Cập nhật `resolve_bundle_path()` hỗ trợ `D:\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend`, tìm Principled BSDF theo node type, hỗ trợ xuất cả `base_mannequin.glb` (`GEO-body_male_realistic`, `1.78 m`, `1,315,064 B`) và `base_mannequin_female.glb` (`GEO-body_female_realistic`, `1.66 m`, `1,320,320 B`, `11,848 tris`).
    - `assets_3d/scripts_blender_mcp/build_sprint2_exercises.py`: Dựng dụng cụ rời (`Equip_Barbell`, `Equip_Bench`, `Equip_Bench_Incline` `30°`, `Equip_Dumbbell_L/R`, `Equip_CableMachine` kèm `Equip_Handle_L/R` & dây cáp co giãn động `Equip_Cable_L/R`) và xuất đủ 2 clip `Anim_GoodForm` + `Anim_BadForm` (`30 FPS`, `100 frames`) cho 3 bài Ngực: `barbell_bench_press.glb` (`1,404,416 B`), `incline_dumbbell_press.glb` (`1,411,316 B`), `cable_chest_fly.glb` (`1,446,388 B`), kèm `.blend` kiểm tra tại `assets_3d/source_blend/chest_*.blend`. Đồng bộ SHA-256 sang `assets_3d/exported_glb/assets_manifest.json` và `mobile/assets/mock_json/mock_m2_exercises.json` (bổ sung đủ 39 bài gồm 30 bài `gym.txt` + 9 bài `EXERCISES_SEED`).
  - **Phòng tập 3D Nâng cao (`T-M2-08`):** `muscle_3d_viewer_widget.dart` (`normalizedProgress`, `BodyAvatarPreset` Nam/Nữ/Cơ bắp), `exercise_repository.dart`, `gym3d_library_screen.dart` (bộ lọc 10 nhóm cơ + dụng cụ + tìm kiếm + chọn Avatar), `exercise_3d_detail_screen.dart` (Overlay nhịp thở 3 pha + cảnh báo `Anim_BadForm` + Timeline Scrubber + 3 nút nhảy pha + Avatar selector).
  - **Giáo án & Live Workout Logger (`T-M2-09`):** `workout_calculators.dart` (1RM Epley/Brzycki, Progressive Overload, Greedy Plate Calculator, Streak), `workout_repository.dart` (4 mẫu giáo án, khôi phục phiên `IN_PROGRESS` crash-safe, pre-fill, PR, bù nước `+500/+750 ml`, Exercise Swapper top 5), `routines_screen.dart` (kéo thả & Superset), `plate_calculator_sheet.dart`, `exercise_swapper_sheet.dart`, `live_workout_logger_screen.dart`, `gym3d_workout_routes.dart`.
  - **AI Readiness 3D & Biểu đồ (`T-M2-10`, `T-M2-11`):** `ai_analytics_repository.dart` (tổng hợp thuần Dart `< 300ms`, Banister decay cục bộ 72h, fallback user mới `85.0`), `readiness_recovery_3d_view.dart`, `volume_analytics_view.dart` (`fl_chart` `BarChart` + PR Wall), `muscle_radar_view.dart` (`fl_chart` 6-axis `RadarChart`), `ai_coach_hub_screen.dart`.
  - **Unit Tests (`T-M2-12` prep):** `mobile/test/workout/workout_sprint2_test.dart`.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Giữ nguyên 100% các file `[LOCKED STUB]` và chỉ chạm file `[OWNER: M2]`.
  - Máy hiện tại (`ĐĂNG KHOA`) chưa cài Flutter SDK nên các file Dart mới kiểm tra cấu trúc import tương đối & logic; cần chạy `flutter pub get`, `dart run build_runner build --delete-conflicting-outputs`, `flutter analyze --no-fatal-infos` và `flutter test test/workout/` trên máy có Flutter SDK.
- **Kiểm tra / Kết quả chạy thử:**
  - Blender MCP `look` (`angles` & `frames` cho cả `Anim_GoodForm` và `Anim_BadForm`): Đã tinh chỉnh vị trí cổ tay/lòng bàn tay ôm sát thanh đòn, tạ đơn và tay cầm cáp, kiểm tra lưng tựa ghế `30°` và dây cáp căng mượt không clipping.
  - Blender 5.3 Headless Verification (`--python-exit-code 1`): Pass 100% (7 `.glb` khớp SHA-256 bit-for-bit giữa `exported_glb/` và `3d_bundled/`, đủ 11 `Mat_Muscle_*`, đủ `Anim_GoodForm`/`Anim_BadForm`, `MOCK_EXERCISES = 39`, `ALL_DART_RELATIVE_IMPORTS_OK`).
- **Việc cần làm ở phiên kế tiếp:**
  - Người dùng kiểm thử 3 bài Nhóm cơ Ngực (`chest_*.blend` & app 3D); sau khi duyệt, chạy mở rộng `build_sprint2_exercises.py` cho 9 nhóm cơ còn lại (`27+` bài) để chốt `T-M2-07`, chạy `flutter analyze` + `flutter test test/workout/` để chốt `T-M2-08`..`T-M2-11`, và build `.aab` `v1.1.0+2` (`T-M2-12`).

---

## Phiên 15 — 2026-11-20 14:38 | Thành viên: M1 (Mobile Core, Health, Food/Photo UI & CH Play) | Task: `T-M1-08`, `T-M1-09`, `T-M1-10`, `T-M1-11`, `T-M1-12` (`[~]`)
- **Mục tiêu phiên:** Triển khai đầy đủ 5 tasks Sprint 2 của Thành viên M1 (`T-M1-08` đến `T-M1-12`) theo đúng `[OWNER: M1]`, giữ nguyên 100% file `[LOCKED STUB]` (`pubspec.yaml`, `main.dart`, `app_database.dart`, `app_router.dart`) và chuẩn tuân thủ Google Play Store.
- **Những file đã tạo / chỉnh sửa:**
  - **Core Network, DB Models & WorkManager (`T-M1-08`, `T-M1-09`, `T-M1-12`):**
    - `mobile/lib/core/network/{api_endpoints,dio_client}.dart`: Bổ sung endpoint `/api/v1/health/catalog`, `DELETE /supplements/{id}`, mở rộng `MockApiInterceptor` cho `/api/v1/sync/*`, `/api/v1/ai/food-analyze` và CRUD Health.
    - `mobile/lib/core/database/health_tables.drift.dart`: Giữ nguyên 4 Drift `Table` (tương thích `schemaVersion = 1`), bổ sung `calculateMovingAverage7Day`, `calculateMacroTargets`, `classifySleepStatus`, `MealLogModel.extractTitleFromDetectedItems` và `toJson`/`copyWith`.
    - `mobile/lib/core/platform/workmanager_reminder_service.dart`: Nhắc uống nước (`07:00–21:30`, chu kỳ 2h) & Supplement bằng `WorkManager` (`ExistingPeriodicWorkPolicy.update`), `SupplementIntakeStore` lưu trạng thái `"Đã uống"` và tính % tuân thủ 7 ngày.
    - `mobile/android/app/src/main/kotlin/com/vigorai/app/{MainActivity,SupplementTakenReceiver}.kt` & `AndroidManifest.xml`: Kênh thông báo Android API 26+ với nút hành động **"Đã uống"** xử lý ngầm qua `BroadcastReceiver` (0 quyền cấm CH Play, giữ nguyên khối `[RE-ENABLE IN v1.2.0]`).
    - `mobile/lib/core/sync/sync_queue_manager.dart`: Push/Pull hai chiều với `M3` (7 bảng Drift, `SyncConflictResolver` LWW theo `updated_at` UTC & `max(steps_count)`, auto-sync khi `connectivity_plus` báo có mạng).
    - `mobile/lib/features/auth_privacy/data/auth_repository.dart`: Dọn sạch `SupplementIntakeStore` khi xóa tài khoản (`F26`).
  - **Health Offline-First & 7 Màn hình Sprint 2 (`T-M1-08`..`11`):**
    - `mobile/lib/features/health/data/health_repository.dart`: Đọc/ghi trực tiếp Drift SQLite cho Cân nặng, Nước bù tập (`+500/+750ml`), Calo/Macro, Giấc ngủ, Supplement & Sync.
    - `mobile/lib/features/health/biometrics/presentation/biometrics_screen.dart` (`F01`: `fl_chart` Moving Average 7 ngày + 5 vòng đo + WHO Châu Á BMI).
    - `mobile/lib/features/health/hydration/presentation/hydration_screen.dart` (`F03`: nước nền + bù buổi tập + `WorkManager`).
    - `mobile/lib/features/health/nutrition/{data/offline_food_catalog,presentation/nutrition_screen}.dart` (`F04`: Mifflin-St Jeor, 4 bữa, từ điển 27+ món offline).
    - `mobile/lib/features/health/sleep/presentation/sleep_screen.dart` (`F05`: `fl_chart` 7 ngày + nhập tay 2 chạm).
    - `mobile/lib/features/health/supplements/presentation/supplements_screen.dart` (`F06`: lịch nhắc + `"Đã uống"` + % tuân thủ).
    - `mobile/lib/features/health/food_scan/{data/food_scan_repository,presentation/food_scan_screen}.dart` (`F19`: Photo Picker + vẽ BBox `CustomPainter` + thanh kéo gram + disclaimer + lưu thẳng vào `MealLogsTable`).
    - `mobile/lib/features/health/progress_photos/{data/progress_photos_repository,presentation/progress_photos_screen}.dart` (`F24`: lưu 100% cục bộ `progress_photos/`, Slider so sánh Before/After).
    - `mobile/lib/core/router/health_routes.dart` & `mobile/lib/features/health/presentation/health_dashboard_screen.dart`: Kết nối toàn bộ 7 route mới & nút Sync thật.
  - **CH Play Checklist, Tests & Tiến độ:**
    - `docs/chplay_submission_checklist.md`, `mobile/test/health/health_sprint2_test.dart`, `docs/taskboard.md` (`T-M1-08`..`12` đánh dấu `[~]` chờ nghiệm thu trên Flutter SDK & phụ thuộc `M4` / Closed Testing 14 ngày).
- **Kiểm tra / Kết quả chạy thử:**
  - Máy hiện tại chưa cài `flutter`/`dart` SDK trong `PATH` nên chưa chạy `flutter analyze` & `flutter test`; đã kiểm tra tĩnh toàn bộ import nội bộ, API gói (`workmanager ^0.10.10`, `connectivity_plus ^6.1.0`, `fl_chart ^0.69.2`) và `AndroidManifest.xml` sạch 0 quyền cấm.
- **Việc cần làm ở phiên kế tiếp:**
  - Trên máy có cài Flutter SDK: chạy `cd mobile && dart run build_runner build --delete-conflicting-outputs && flutter analyze --no-fatal-infos && flutter test test/health/` để nghiệm thu đóng `[x]` cho `T-M1-08`, `T-M1-09`, `T-M1-11`.
  - Theo dõi `T-M4-06` (`M4` deploy Model B thật) để chốt `T-M1-10`, và đủ 14 ngày Closed Testing (`T-M1-07` / `T-M2-06`) để chốt `T-M1-12`.

---

## Phiên 14 — 2026-11-20 09:09 | Thành viên: M1 + M2 + M3 (Hotfix Điện thoại thật: 3D Load < 0.8s & Lỗi Auth Thân thiện) | Task: `T-M2-02`, `T-M2-03`, `T-M1-04`, `T-M2-06`, `T-M3-06`
- **Mục tiêu phiên:** Xử lý 2 lỗi phát hiện khi test `app-release.apk` trên điện thoại thật: (1) Màn hình 3D treo mãi *"Đang dựng mô hình 3D..."* do Android Release chặn HTTP local proxy `127.0.0.1` của `model_viewer_plus` (`net::ERR_CLEARTEXT_NOT_PERMITTED`) và tránh tải Draco WASM từ `gstatic.com`; (2) Màn hình Đăng nhập hiển thị cả chuỗi `DioException` kỹ thuật dài dòng thay vì thông báo ngắn gọn tiếng Việt + thiếu tài khoản `demo@vigorai.app` trên Railway.
- **Những file đã tạo / chỉnh sửa:**
  - **Fix 3D (`ERR_CLEARTEXT_NOT_PERMITTED` + Fast-Load Binary glTF):**
    - `mobile/android/app/src/main/res/xml/network_security_config.xml` & `mobile/android/app/src/main/AndroidManifest.xml`: Cấu hình `android:networkSecurityConfig` & `android:usesCleartextTraffic="true"` (kèm `domain-config` cho `127.0.0.1`, `localhost`, `10.0.2.2`) để WebView cho phép nạp trang/model từ local HTTP proxy `http://127.0.0.1:<port>/`.
    - `assets_3d/scripts_blender_mcp/build_base_mannequin.py` & `build_mvp_exercises.py`: Chuyển xuất 4 file bundled (`base_mannequin.glb`, `barbell_squat.glb`, `push_up.glb`, `barbell_bench_press.glb`) sang chuẩn **Binary glTF 2.0 (`export_draco_mesh_compression_enable=False`)** để mở tức thì cả khi offline mà không cần fetch Draco decoder WASM từ `gstatic.com`; đồng bộ SHA-256 sang `assets_3d/exported_glb/assets_manifest.json` và `mobile/assets/mock_json/mock_m2_exercises.json` (`extensionsUsed = []`, tổng 4 `.glb` trước nén Zip `5,513,360 B`, sau nén vào APK gần như không tăng `+0.1 MB`).
    - `mobile/lib/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart`: Bật `loading: Loading.eager`, gửi tín hiệu `'loaded'` trước khi tô màu, thêm bắt sự kiện `error` + watchdog timeout 8 giây hiển thị nút **"Thử tải lại"** trên nền đặc `0xFF12161F`.
  - **Fix Auth UI & Seed tài khoản Demo trên Railway:**
    - `mobile/lib/features/auth_privacy/presentation/auth_controller.dart`: Bổ sung `AuthController.mapAuthErrorMessage(...)` biến lỗi `DioException` (`400`/`401`/`404`) khi đăng nhập thành `"Tài khoản hoặc mật khẩu không chính xác."`, `409` khi đăng ký thành thông báo trùng email rõ ràng, và lỗi kết nối thành hướng dẫn kiểm tra mạng.
    - `backend/app/db/startup.py`: Gọi thêm `await seed_demo_history(db)` (idempotent) khi container khởi động để tự tạo tài khoản `demo@vigorai.app` (`VigorAI@2026`) cùng 30 ngày lịch sử mẫu. Đã seed và kiểm tra trực tiếp login/sai mật khẩu trên `https://vigorai-production.up.railway.app`.
- **Kiểm tra / Kết quả chạy thử:**
  - Headless Blender 5.3 (`--python-exit-code 1`): Xuất sạch 4 `.glb` chuẩn Binary glTF 2.0, kiểm tra binary header xác nhận `extensionsUsed = []`.
  - Live Railway `https://vigorai-production.up.railway.app`: `demo@vigorai.app` / `VigorAI@2026` login `200 OK`; sai mật khẩu trả `401` (`RAILWAY_DEMO_USER_OK`).
  - `flutter analyze --no-fatal-infos`: Exit `0`.
  - `flutter test test/workout/`: Pass `5 / 5`.
  - `flutter build apk --release --target-platform android-arm64` (`USE_MOCK_API=false`, `API_BASE_URL=https://vigorai-production.up.railway.app`): Exit `0`, `26,430,584 B` (`25.2 MB`).
  - `flutter build appbundle --release` + `jarsigner -verify`: Exit `0`, `44,850,488 B` (`42.8 MB`), `jar verified.` (`CN=VigorAI`).
  - Merged Release `AndroidManifest.xml`: Xác nhận có `networkSecurityConfig` + `usesCleartextTraffic="true"`, **0 quyền cấm CH Play**.
- **Việc cần làm ở phiên kế tiếp:**
  - Cài lại `app-release.apk` mới lên điện thoại thật để test lại tốc độ mở 3D và thông báo đăng nhập sai; xong thực hiện `T-M1-07` nộp `app-release.aab` lên Google Play Console Closed Testing.

---

## Phiên 13 — 2026-11-20 01:10 | Thành viên: M3 (Backend & DB) | Task: `T-M3-07`, `T-M3-08`, `T-M3-10`, `T-M3-11` (`[x]`), `T-M3-09` (`[~]`)
- **Mục tiêu phiên:** Triển khai và nghiệm thu toàn bộ 5 tasks Sprint 2 của Thành viên M3 (`T-M3-07` đến `T-M3-11`) theo đúng `[OWNER: M3]`, bảo đảm 100% tương thích với app Mobile `M1`/`M2` và không đụng `feature_extractor.py` (`M4`) hay `[LOCKED STUB]`.
- **Những file đã tạo / chỉnh sửa:**
  - Schemas & Sync (`T-M3-07`): `backend/app/schemas/core_schemas.py`, `backend/app/services/sync_service.py`, `backend/app/routers/sync.py` (`POST /api/v1/sync/push` LWW theo `updated_at` UTC + `max(steps_count)` + tính `total_volume_kg`/`is_pr`, `GET /api/v1/sync/pull?since=`).
  - Health (`T-M3-08`): `backend/app/routers/health.py` (`/biometrics` kèm BMI Châu Á & 7-Day Moving Average, `/daily/{date}` trả `200 OK` mặc định nếu user mới + Smart Hydration, `/catalog`, `/meals`, `/supplements`).
  - 3D Exercises & Storage (`T-M3-09`): `backend/app/db/seed_catalog_and_exercises.py`, `backend/app/services/storage_service.py`, `backend/app/routers/exercises.py` (3 bài MVP giữ đường dẫn `assets/3d_bundled/*.glb` + SHA-256 khớp `assets_manifest.json` của `M2`; `/exercises/{code}/alternatives` trả top 5 bài cùng nhóm cơ chính).
  - Routines & Workouts (`T-M3-10`): `backend/app/routers/routines.py`, `backend/app/routers/workouts.py` (trả kèm `exercise_code` cho `M2`, tính `total_volume_kg`, `estimated_1rm` Epley/Brzycki, cờ `is_pr` & tự cộng bù nước ngày tập).
  - Analytics (`T-M3-11`): `backend/app/services/analytics_service.py`, `backend/app/routers/analytics.py` (`GET /api/v1/analytics/summary` trả Weekly Volume Load, 6-Axis Muscle Radar & PR Wall + Streak).
  - Test & Tiến độ: `backend/tests/test_core_api.py` (bổ sung test E2E Sprint 2), `docs/taskboard.md` (`T-M3-07`, `08`, `10`, `11` `[x]`; `T-M3-09` `[~]` chờ 27 `.glb` của `M2`).
- **Kiểm tra / Kết quả chạy thử:**
  - `docker compose exec api python -m app.db.seed_catalog_and_exercises`: Thành công (`total_foods: 36`, `total_exercises: 30`).
  - `docker compose exec api pytest tests/test_core_api.py -v`: **`8 passed in 3.56s`** (Pass 100% cả Sprint 1 + Sprint 2 E2E trên PostgreSQL 16 thật).
- **Việc cần làm ở phiên kế tiếp:**
  - Commit & tạo Pull Request từ nhánh `role/backend-architect` vào `main`; khi `M2` hoàn thành `T-M2-07` thì upload 27 file `.glb` mở rộng lên MinIO/CDN để chốt `[x]` cho `T-M3-09`.

---

## Phiên 12 — 2026-11-20 00:11 | Thành viên: M3 + M2 (Hoàn tất Cloud Deploy & Final Signed AAB Sprint 1) | Task: `T-M3-06` (`[x]`), `T-M2-06` (`[~]`)
- **Mục tiêu phiên:** Sử dụng **Railway MCP** để triển khai live Backend FastAPI + PostgreSQL lên `unique-grace / production`, xác minh HTTPS E2E cho **`T-M3-06`**, và build lại file `.aab` Release đã ký (`USE_MOCK_API=false`) trỏ thẳng server thật cho **`T-M2-06`**.
- **Hạ tầng Railway & Thao tác đã thực hiện:**
  - Gỡ bỏ service nháp trùng lặp `secure-kindness` (`10d57bff-4b16-438d-910c-fb466343e6ba`) khỏi staged changes.
  - Khởi tạo template chính thức **`Postgres`** (`01352b25-a306-4e8a-872d-0cf73db91991`, `ghcr.io/railwayapp-templates/postgres-ssl:18`, deployment `7ae25a4f-1b1c-4ce8-b83b-903b19adc691` `[SUCCESS]`).
  - Cấu hình service **`VigorAI`** (`3d16d190-58a9-4ada-b451-1b407b5dcc7f`): `builder=DOCKERFILE`, `dockerfilePath=backend/Dockerfile.railway`, `healthcheckPath=/healthz`, `healthcheckTimeout=120`, `watchPatterns=["backend/**", "railway.json"]`, gán biến `DATABASE_URL=${{Postgres.DATABASE_URL}}`, `JWT_SECRET_KEY`, `S3_ENDPOINT_URL=""`, tạo domain HTTPS **`https://vigorai-production.up.railway.app`**.
  - Sửa lỗi `ImportError: cannot import name 'NoDecode' from 'pydantic_settings'` trên `pydantic-settings==2.6.1` trong `backend/app/core/config.py` (commit `bef0d9c`, merge PR #5 `323ab90`), gắn lại nguồn `HPhucTV/VigorAI@main` và theo dõi deployment **`51958d75-17b1-44a1-accb-b5d611faaa77`** đạt **`[SUCCESS]`**.
- **File cập nhật phiên này:**
  - `docs/taskboard.md` (`T-M3-06` `[x]` $\rightarrow$ `M3: 6 / 15 Done (40.0%)`, `Tổng cộng: 17 / 63 Done (27.0%)`; cập nhật trạng thái `.aab` trỏ server thật ở `T-M2-06`).
  - `session_log.md` (Phiên 12).
- **Kiểm tra / Kết quả chạy thử:**
  - **Railway Deploy Logs (`51958d75`):** `alembic upgrade head` chạy `0001_initial_schema` thành công, seed hoàn tất `36` món ăn / `30` bài tập / `4` giáo án mẫu, Uvicorn chạy trên `:8080`, healthcheck `/healthz` trả `200 OK`.
  - **10/10 Live HTTPS E2E Smoke Checks (`https://vigorai-production.up.railway.app`):** `GET /healthz` (`200`), `GET /delete-account` (`200`), `GET /docs` (`200`), `POST /api/v1/auth/register` thiếu disclaimer (`400`), Register hợp lệ (`201`), `POST /api/v1/auth/refresh` (`200`), `GET /api/v1/users/me/export` (`200`), `DELETE /api/v1/users/me` (`200`), token cũ gọi lại sau xóa (`401`), và kênh Web `POST /api/v1/users/delete-via-web` (`200`) + login lại (`401`). Không để lại user test trong DB production.
  - **Final Signed Release `.aab` (`USE_MOCK_API=false`, `API_BASE_URL=https://vigorai-production.up.railway.app`):** Exit `0`, xuất `mobile/build/app/outputs/bundle/release/app-release.aab` (`44,689,240 B`), xác minh bởi `jarsigner -verify -verbose -certs` (`jar verified.`, `CN=VigorAI`).
- **Việc cần làm ở phiên kế tiếp:**
  - Bạn thực hiện **`T-M1-07`** (đăng ký Google Play Console \$25, xác minh danh tính, gom 20–25 email testers) và tải `mobile/build/app/outputs/bundle/release/app-release.aab` lên **Closed Testing** cùng URL chính sách xóa tài khoản `https://vigorai-production.up.railway.app/delete-account` để chốt **`T-M2-06`** và kích hoạt đồng hồ 14 ngày.

---

## Phiên 11 — 2026-11-19 23:52 | Thành viên: M3 + M2 (Chốt Sprint 1) | Task: `T-M3-06` (`[~]`), `T-M2-06` (`[~]`)
- **Mục tiêu phiên:** Xử lý lỗi build Railpack trên Railway (`T-M3-06`), hoàn thiện cấu hình ký Release `.aab` với Upload Keystore thật (`T-M2-06`), trừ `T-M1-07` làm cuối cùng theo yêu cầu người dùng; chuẩn bị commit sạch sẽ theo phạm vi và push/mở PR lên GitHub.
- **Những file đã tạo / chỉnh sửa:**
  - **Backend & Railway Cloud Deploy (`T-M3-06`):**
    - `railway.json` & `.dockerignore`: Khai báo builder `DOCKERFILE` trỏ thẳng `backend/Dockerfile.railway`, healthcheck `/healthz` (`120s`), loại bỏ `mobile/`, `assets_3d/`, `ai_research/`, `docs/` khỏi Docker build context khi Railway build từ root `/`.
    - `backend/railway.json`, `backend/Dockerfile.railway`, `backend/Dockerfile`, `backend/.dockerignore`: Hỗ trợ build từ cả root `/` lẫn `backend/`; thêm `ARG INSTALL_AI_DEPS=false` bỏ qua wheel AI nặng (`ultralytics`/`torch`/`xgboost`...) ở Sprint 1 khi `app/routers/ai.py` chạy stub (không đụng `[LOCKED STUB]` `backend/requirements.txt`), bind động `${PORT:-8000}` với `--proxy-headers`, chạy `python -m app.db.startup` trước `uvicorn`.
    - `backend/app/core/config.py`: Chuẩn hóa `DATABASE_URL` (`postgres://`, `postgresql://`, `postgresql+psycopg2://` $\rightarrow$ `postgresql+asyncpg://`, quy đổi `sslmode=` sang `ssl=` hoặc bỏ khi `disable`), parse linh hoạt `CORS_ORIGINS` (`NoDecode` hỗ trợ CSV hoặc JSON), thêm cờ `RUN_MIGRATIONS_ON_STARTUP` & `RUN_SEED_ON_STARTUP`.
    - `backend/app/db/session.py`: Bật `pool_pre_ping=True` cho kết nối PostgreSQL managed trên cloud.
    - `backend/app/db/startup.py`: Startup runner bằng Python (tránh lỗi CRLF trên Windows) chạy `alembic upgrade head` tối đa 5 lần retry khi DB cold-start, rồi chạy idempotent `seed_catalog_and_exercises`.
    - `backend/app/services/storage_service.py`: Xử lý an toàn khi `S3_ENDPOINT_URL` rỗng hoặc chưa triển khai MinIO/S3 trên Railway (`retries={"max_attempts": 1}`) để `DELETE /api/v1/users/me` hoạt động tức thì.
    - `backend/tests/test_core_api.py`: Bổ sung unit test cho `Settings.normalize_database_url` và `Settings.parse_cors_origins`.
  - **Upload Keystore & Signed `.aab` (`T-M2-06`):**
    - Sinh cặp khóa RSA 2048-bit (`vigorai-upload`, hiệu lực `10,000` ngày) lưu tại `mobile/android/app/vigorai-upload-keystore.jks` và cấu hình `mobile/android/key.properties` (cả hai đều bị `.gitignore` chặn tuyệt đối, không commit lên Git).
  - **Tài liệu tiến độ:** `docs/taskboard.md` (`T-M3-06` `[~]`, cập nhật ghi chú `T-M2-06` `[~]`).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Dùng `INSTALL_AI_DEPS=false` mặc định cho bản Sprint 1 giúp image Docker gọn (~vài trăm MB thay vì vài GB CUDA/PyTorch) và build nhanh trên Railway mà vẫn giữ nguyên `backend/requirements.txt` (`[LOCKED STUB]`). Sang Sprint 2 (`M4`) chỉ cần đặt Build Arg `INSTALL_AI_DEPS=true`.
  - Toàn bộ `[LOCKED STUB]` (`mobile/pubspec.yaml`, `mobile/lib/main.dart`, `mobile/lib/core/database/app_database.dart`, `mobile/lib/core/router/app_router.dart`, `backend/requirements.txt`, `backend/app/main.py`, `.gitignore`) được giữ nguyên 100%.
- **Kiểm tra / Kết quả chạy thử:**
  - `python -m py_compile` (5 file Python backend chỉnh sửa/mới): Exit `0`.
  - Kiểm tra cú pháp `railway.json` & `backend/railway.json` + unit logic `Settings.normalize_database_url` & `Settings.parse_cors_origins`: Pass (`UNIT_LOGIC_OK`, `JSON_OK`).
  - `git check-ignore -v mobile/android/key.properties mobile/android/app/vigorai-upload-keystore.jks`: Xác nhận match rule `.gitignore`.
  - `flutter analyze --no-fatal-infos`: Exit `0` (0 lỗi, 0 cảnh báo).
  - `flutter test test/workout/`: Pass `5 / 5`.
  - `flutter build appbundle --release --target-platform android-arm64,android-x64 --dart-define=USE_MOCK_API=true --dart-define=MVP_CLOSED_TESTING=true --dart-define=ENABLE_HEALTH_CONNECT=false`: Exit `0` (`44,703,677 B` $\approx 42.63\text{ MB}$ gồm debug symbols).
  - `jarsigner -verify -verbose -certs mobile/build/app/outputs/bundle/release/app-release.aab`: Exit `0` (`jar verified.`, `Signed by "CN=VigorAI, OU=Mobile, O=VigorAI Team, L=Ho Chi Minh, ST=HCM, C=VN"`).
- **Việc cần làm ở phiên kế tiếp:**
  - Trên Railway UI: thêm **PostgreSQL** service vào project `unique-grace`, cấu hình `DATABASE_URL=${{Postgres.DATABASE_URL}}` & `JWT_SECRET_KEY`, bật **Generate Domain** ở Settings > Networking, rồi merge PR trên GitHub vào `main` để Railway build & deploy tự động.
  - Kiểm tra `https://<domain>/healthz` và `https://<domain>/delete-account` trả `200 OK`, sau đó build lại `.aab` trỏ `--dart-define=API_BASE_URL=https://<domain> --dart-define=USE_MOCK_API=false` và thực hiện `T-M1-07` để nộp Closed Testing.

---

## Phiên 10 — 2026-11-19 23:28 | Thành viên: M2 (phối hợp M1 Sprint 1) | Task: `T-M2-01`, `T-M2-02`, `T-M2-03`, `T-M2-04`, `T-M2-05` (`[x]`), `T-M2-06` (`[~]`)
- **Mục tiêu phiên:** Hoàn thiện toàn bộ phần việc Sprint 1 của Thành viên M2 (Blender MCP 3D pipeline `base_mannequin.glb` + 3 bài mẫu MVP, Drift tables/routes/30-exercise Mock JSON, `AssetCacheManager` SHA-256 + LRU 250 MB, `Muscle3DViewerWidget` + màn hình Phòng tập 3D MVP, thẻ mở 3D trên Dashboard và kiểm thử build `.aab` Release `v1.0.0+1`) rồi dừng đúng phạm vi Sprint 1 (không đụng `[LOCKED STUB]`, chưa commit/push).
- **Những file đã tạo / chỉnh sửa:**
  - **3D Blender MCP (`T-M2-01`, `T-M2-02`):**
    - `assets_3d/scripts_blender_mcp/build_base_mannequin.py`: Dựng Mannequin **Low-Poly Anatomical Faceted** từ bộ **Blender Studio Human Base Meshes v1.4.1 (CC0)** (`GEO-body_male_realistic`), chuẩn hóa chiều cao `1.78 m`, Decimate đối xứng `11,848 triangles`, gắn xương `Armature_GymHuman` bằng `ARMATURE_AUTO` trước khi tách thành đúng **11 Mesh/Material cơ bắp** (`Mesh_Muscle_*` / `Mat_Muscle_*`) + `Body_Head_Neck` + `Body_Joints_Hands_Feet` (`Mat_Body_Neutral`) + 4 Empty Sockets (`Socket_Hand_L/R`, `Socket_Back_Barbell`, `Floor_Origin`), lưu `assets_3d/source_blend/base_mannequin.blend` và xuất Draco `.glb` (`322,160 B`).
    - `assets_3d/scripts_blender_mcp/build_mvp_exercises.py`: Dựng dụng cụ rời (`Equip_Barbell`, `Equip_Bench`, `Equip_Mat`) + 2 clip `Anim_GoodForm` & `Anim_BadForm` (NLA Tracks, 30 FPS) cho 3 bài mẫu MVP (`barbell_squat.glb` `408,360 B` / `12,284 tris`; `push_up.glb` `381,872 B` / `11,860 tris`; `barbell_bench_press.glb` `391,312 B` / `12,356 tris`), xuất đồng thời sang `assets_3d/exported_glb/` và `mobile/assets/3d_bundled/` (tổng 4 file = `1,503,704 B` $\approx 1.43\text{ MB}$), cập nhật SHA-256 thật vào `assets_3d/exported_glb/assets_manifest.json`.
  - **Drift, Routes & Mock JSON (`T-M2-04`):**
    - `mobile/lib/core/database/workout_tables.drift.dart` (thêm `nameEn`, `setupGuideJson`, `exercisesJson` và Domain Models chuẩn hóa cả 2 định dạng `phase_keyframes`), `mobile/lib/core/database/ai_cache_tables.drift.dart` (cập nhật header `[OWNER: M2]`, giữ nguyên `LocalProgressPhotosTable` cho M1, thêm Domain Models Readiness), `mobile/assets/mock_json/mock_m2_exercises.json` (đủ 30 bài tập khớp `seed_catalog_and_exercises.py` của M3 + SHA-256 thật cho 3 bài MVP), `mobile/lib/core/router/gym3d_workout_routes.dart` (`/gym3d`, `/gym3d/exercise/:code`, `/workout/live`), `mobile/lib/core/router/ai_analytics_routes.dart`, `mobile/lib/features/ai_analytics/presentation/ai_coach_hub_screen.dart` và `mobile/lib/core/database/app_database.g.dart` (sinh lại qua `build_runner`, giữ nguyên `app_database.dart`).
  - **Cache 3D & Pure-Dart SHA-256 (`T-M2-05`):**
    - `mobile/lib/features/gym3d/data/sha256_util.dart` (FIPS 180-4 thuần Dart không mở khóa `pubspec.yaml`), `mobile/lib/features/gym3d/data/asset_cache_manager.dart` (lazy download qua `.tmp`, verify SHA-256, LRU `250 MB` với `cache_index.json`, `clearAllCachedAssets()`), `mobile/test/workout/asset_cache_manager_test.dart`.
  - **3D Viewer, Màn hình MVP & Dashboard (`T-M2-03`):**
    - `mobile/lib/features/gym3d/presentation/widgets/muscle_3d_viewer_widget.dart` (`StatefulWidget` bọc `ModelViewer` giữ key duy nhất `glbAssetOrUrl`, JS Bridge qua `relatedJs` + `onWebViewCreated` + `didUpdateWidget` đổi màu 11 `Mat_Muscle_*`, 4 góc nhìn `front/side/back/top`, chuyển clip Đúng/Sai, tốc độ `0.25x–1.0x`, `VigorMuscleChannel` cho `onMuscleTap`), `mobile/lib/features/gym3d/data/exercise_repository.dart`, `mobile/lib/features/gym3d/presentation/gym3d_library_screen.dart` (hiển thị đúng 3 bài mẫu MVP khi `isMvpClosedTesting = true`), `mobile/lib/features/gym3d/presentation/exercise_3d_detail_screen.dart`, `mobile/lib/features/health/presentation/health_dashboard_screen.dart` (gắn thẻ **"Phòng tập 3D Tương tác (3 bài mẫu MVP)"** ngay dưới thẻ Dinh dưỡng).
  - **Build `.aab` Release Prep (`T-M2-06`):**
    - `mobile/android/app/build.gradle.kts` (thêm hook đọc tùy chọn `mobile/android/key.properties` cho `signingConfigs.release`, fallback `debug` nếu chưa tạo keystore), `mobile/android/app/proguard-rules.pro` (thêm `-dontwarn com.google.android.play.core.**` cho R8 Release).
  - **Tiến độ:** `docs/taskboard.md` (`T-M2-01`..`T-M2-05` `[x]`, `T-M2-06` `[~]` $\rightarrow$ `M2: 5 / 17 Done (29.4%)`, `Tổng cộng: 16 / 63 Done (25.4%)`).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Dùng `clear_scene_safely()` (xóa qua `bpy.data.*`) trong toàn bộ script Blender MCP thay cho `bpy.ops.wm.read_factory_settings` để không làm reset add-on/socket Blender MCP.
  - Vì `model_viewer_plus 1.10.0` chỉ dựng HTML ở `initState` (và có lỗi typo ở attribute `shadowIntensity`/`shadowSoftness`), `Muscle3DViewerWidget` bỏ qua 2 prop đó và điều khiển toàn bộ cập nhật màu/camera/animation qua `runJavaScript(...)` trong `didUpdateWidget`.
  - Toàn bộ `[LOCKED STUB]` (`pubspec.yaml`, `main.dart`, `app_database.dart`, `app_router.dart`, `.gitignore`) được giữ nguyên 100%.
- **Kiểm tra / Kết quả chạy thử:**
  - Blender MCP `look` xác nhận ranh giới 11 bó cơ giải phẫu và chuỗi khung hình `barbell_squat`, `push_up`, `barbell_bench_press` không clipping; kiểm tra header nhị phân glTF cả 4 `.glb` đạt Draco level 6, đủ 11 `Mat_Muscle_*`, đủ `Anim_GoodForm` + `Anim_BadForm`.
  - `dart run build_runner build --delete-conflicting-outputs`: Exit `0` (57 outputs).
  - `flutter analyze --no-fatal-infos`: Exit `0` (0 lỗi, 0 cảnh báo; chỉ còn 11 info deprecation `package:flutter/material.dart` trên Flutter 3.50.0).
  - `flutter test test/workout/`: Pass `5 / 5` tests (`Sha256Util` NIST vectors, bundled passthrough, cache hit, SHA-256 mismatch rejection, LRU eviction & `clearAllCachedAssets`).
  - `flutter build appbundle --release --target-platform android-arm64,android-x64 --dart-define=USE_MOCK_API=true --dart-define=MVP_CLOSED_TESTING=true --dart-define=ENABLE_HEALTH_CONNECT=false`: Exit `0` (`app-release.aab` thô `42.63 MB` gồm `21.63 MB` `BUNDLE-METADATA/debugsymbols`; không tính debug symbols = `21.00 MB`, tải cài đặt ước tính trên máy `arm64-v8a` $\approx 11.28\text{ MB} < 40\text{ MB}$). Merged Release `AndroidManifest.xml` đạt `minSdkVersion="26"`, `targetSdkVersion="35"`, `extractNativeLibs="false"`, **0 quyền cấm CH Play**, **0 quyền Health Connect / `FOREGROUND_SERVICE_HEALTH`**.
- **Việc cần làm ở phiên kế tiếp:**
  - Hoàn tất `T-M1-07` (Play Console \$25 + 20–25 Gmail testers) và `T-M3-06` (URL HTTPS Server thật của M3).
  - Sinh Upload Keystore (`keytool`) + tạo `mobile/android/key.properties` (ngoài Git), chạy app trên emulator `VigorAI_Pixel6_API35` kiểm tra hiển thị WebGL `<model-viewer>` cho cả 3 bài 3D (lưu ý kiểm tra tải Draco decoder ở chế độ offline), build `.aab` ký thật truyền `--dart-define=API_BASE_URL=https://<domain-m3> --dart-define=USE_MOCK_API=false` để chốt `T-M2-06` lên Closed Testing.

---

## Phiên 09 — 2026-11-19 15:26 | Thành viên: M1 | Task: `T-M1-01`, `T-M1-02`, `T-M1-03`, `T-M1-04`, `T-M1-05`, `T-M1-06`
- **Mục tiêu phiên:** Hoàn thiện 3 nhóm việc còn lại của M1 trong Sprint 1 (`FeatureFlags` + Xóa tài khoản + Manifest MVP `T-M1-06`, Android native scaffolding `T-M1-01`/`02`, Drift `app_database.g.dart` & JWT Auto-Refresh `401` `T-M1-03`/`04`/`05`), kết nối Android Studio/SDK và chạy kiểm thử E2E trên máy ảo Android 15 (chưa commit/push theo yêu cầu).
- **Những file đã tạo / chỉnh sửa:**
  - MVP & FeatureFlags (`T-M1-06`): `mobile/lib/core/config/feature_flags.dart` (`isMvpClosedTesting = true`, `enableHealthConnect = false`), `mobile/android/app/src/main/AndroidManifest.xml` (tạm comment quyền `health.READ_*`, `FOREGROUND_SERVICE_HEALTH`, `<queries>`, `<activity-alias>` với ghi chú `[RE-ENABLE IN v1.2.0]` và bổ sung `tools:node="remove"` đủ 7 quyền cấm gồm `QUERY_ALL_PACKAGES`), `mobile/lib/features/health/presentation/health_dashboard_screen.dart` (ẩn nút stub M2/M4 khi MVP, thêm thẻ & hộp thoại Xóa tài khoản `F26`).
  - Android Native Scaffolding (`T-M1-01`, `T-M1-02`): `mobile/android/build.gradle.kts`, `mobile/android/settings.gradle.kts` (`AGP 9.3.1`, `KGP 2.4.20`), `mobile/android/app/build.gradle.kts` (`compileSdk 36`, `ndkVersion 28.2.13676358`, `minSdk 26`, `targetSdk 35`, `arm64-v8a`/`x86_64`, cờ ELF 16 KB page size, R8 minify), `mobile/android/gradle.properties` (gỡ cờ deprecated `android.bundle.enableUncompressedNativeLibs`), `mobile/android/app/proguard-rules.pro`, `mobile/android/gradle/wrapper/gradle-wrapper.properties` (`gradle-9.5.0-all.zip`), `mobile/android/app/src/main/kotlin/com/vigorai/app/MainActivity.kt`, bộ `res/` (`styles.xml`, `colors.xml`, `launch_background.xml`, `ic_launcher*`, mipmap PNG), `src/{debug,profile}/AndroidManifest.xml`, cùng Gradle wrapper binaries (`.gitignored`).
  - Drift & JWT (`T-M1-03`..`05`): Mở khóa `[LOCKED STUB]` `mobile/lib/core/database/app_database.dart` (đã được user duyệt) & sinh `mobile/lib/core/database/app_database.g.dart`, cập nhật `mobile/lib/core/network/dio_client.dart` (tự refresh JWT khi gặp `401` + retry 1 lần), `mobile/lib/features/auth_privacy/data/auth_repository.dart` (`refreshToken()`, `deleteAccountAndLocalData()`), `mobile/lib/features/auth_privacy/presentation/auth_controller.dart` (`deleteAccount()`, sửa `logout()` xóa sạch `state.user` qua `clearUser: true`).
  - Nâng cấp dependency (Micro-PR cần tách riêng khi commit): Mở khóa `[LOCKED STUB]` `mobile/pubspec.yaml` theo xác nhận của user để nâng `workmanager: ^0.5.2` $\rightarrow$ `^0.10.10` (`workmanager_android 0.10.9`) vì bản `0.5.2` gọi Flutter Android v1 embedding đã bị gỡ khỏi Flutter `3.50.0`.
  - Tiến độ: `docs/taskboard.md` (đánh dấu `[x]` `T-M1-01`, `T-M1-03`, `T-M1-04`, `T-M1-05`, `T-M1-06` $\rightarrow$ `M1: 6 / 17 Done`, `Tổng cộng: 11 / 63 Done`).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Khi commit lên nhánh `HPhucTV`, **tách riêng 1 Micro-PR** cho `[LOCKED STUB]` (`mobile/pubspec.yaml` & `mobile/lib/core/database/app_database.dart`) đúng luật [AGENTS.md](./AGENTS.md).
  - Cài đặt Android SDK (`platforms;android-35/36`, `build-tools;35.0.0`, `ndk;28.2.13676358`, `cmake;3.22.1`, `system-images;android-35;google_apis_playstore;x86_64`) + AVD **`VigorAI_Pixel6_API35`** (`pixel_6`, 3 GB RAM, 4 cores, WHPX) chạy mượt trên i7-13700H / 16 GB RAM.
- **Kiểm tra / Kết quả chạy thử:**
  - `dart run build_runner build` & `flutter pub get`: Thành công (`app_database.g.dart` sinh sạch, `workmanager 0.10.10` khớp hoàn toàn).
  - `flutter analyze --no-fatal-infos`: Exit `0` (0 lỗi, 0 cảnh báo).
  - `flutter build apk --debug --dart-define=USE_MOCK_API=true`: Thành công (`build/app/outputs/flutter-apk/app-debug.apk`).
  - Kiểm tra `Merged AndroidManifest.xml` (`processDebugMainManifest`): Đạt `minSdkVersion="26"`, `targetSdkVersion="35"`, `extractNativeLibs="false"`, **0 quyền cấm CH Play** và **0 quyền Health Connect/FGS Health** đang kích hoạt ở bản MVP.
  - Chạy thực tế trên `VigorAI_Pixel6_API35` (`emulator-5554`): Khởi chạy `COLD` không crash; Onboarding chặn nút tiếp tục cho tới khi tick Medical Disclaimer; Đăng nhập tài khoản demo mở Health Dashboard (`BMI 23.7`, `Bước chân`, `Giấc ngủ`, `+250 ml` cập nhật `2000 / 2950 ml` & hiện nút `Sync (1)`, `Mifflin-St Jeor`, `F06 Supplements`); xác nhận nút stub M2/M4 bị ẩn; chạy trọn luồng **Xóa tài khoản** gọi `DELETE /api/v1/users/me` + `clearAllLocalData()` quay về `/onboarding` kèm SnackBar xác nhận; `adb logcat` sạch lỗi.
- **Việc cần làm ở phiên kế tiếp:**
  - M1 commit/push thay đổi (tách riêng Micro-PR cho `[LOCKED STUB]`) khi sẵn sàng, đồng thời thực hiện `T-M1-07` (đăng ký Google Play Console \$25 & gom 20–25 Gmail testers) và bắt đầu Sprint 2 (`T-M1-08`..`12`).

---

## Phiên 08 — 2026-11-19 14:04 | Thành viên: Toàn nhóm (Điều chỉnh Lộ trình) | Task: Tách `M4` Pure AI & Áp dụng Lộ trình CH Play 2 Nhịp
- **Mục tiêu phiên:** Tách toàn bộ công việc Flutter ra khỏi Dev AI (`M4`) để tập trung thu thập dữ liệu & train model, đồng thời tích hợp chiến lược phát hành CH Play 2 nhịp ("Vừa code vừa chạy đồng hồ Closed Testing 14 ngày").
- **Những file đã cập nhật:**
  - `AGENTS.md`: Cập nhật bảng `[OWNER]` mới (`M4` chỉ làm Python AI; `M1` nhận UI `F19` + Ảnh `F24`; `M2` nhận UI `F20`–`F23` + Radar `F24`), bổ sung quy tắc CH Play 2 nhịp.
  - `docs/roadmap.md`: Vẽ lại lộ trình 3 Mốc CH Play (`v1.0.0+1` Closed Testing cuối Sprint 1 $\rightarrow$ `v1.1.0` Production & Chiến dịch 1.000 lượt tải cuối Sprint 2 $\rightarrow$ `v1.2.0` Full 26 chức năng gồm Health Connect & AI `v1.2` ở Sprint 3).
  - `docs/taskboard.md`: Tái cấu trúc thành **63 tasks** (`M1`: 17, `M2`: 17, `M3`: 15, `M4`: 14), giữ nguyên tiến độ đã đạt của M1 (`1/17 Done`, `4/17 Code Ready`) và M3 (`5/15 Done` — hoàn tất `T-M3-01`..`05`), kéo sớm `T-M1-06`/`07`, `T-M2-06`, `T-M3-06` lên Sprint 1 và chia Model B thành 2 đợt (`v1.0` 15–20 món từ Roboflow/Kaggle $\rightarrow$ `v1.2` 35–50 món).
  - `docs/system-design-spec.md` & `README.md`: Đồng bộ phân công 4 thành viên và lộ trình Sprint 1–4.
- **Lưu ý cho phiên tiếp theo:**
  - `M1` ưu tiên hoàn thiện `T-M1-06` (nút Xóa tài khoản + `FeatureFlags` ẩn stub cho bản MVP `v1.0.0+1`) và `T-M1-07` (Play Console \$25 + gom 20–25 Gmail).
  - `M3` thực hiện `T-M3-06` (deploy Backend vừa hoàn thành ở Phiên 07 lên host HTTPS công khai với `/delete-account`).
  - Nhắc `M2` khi mở các file stub cũ trong `mobile/lib/features/ai_analytics/`, `ai_cache_tables.drift.dart`, `ai_analytics_routes.dart` lưu ý quyền sở hữu đã chuyển từ `M4` sang `M2`.

---

## Phiên 07 — 2026-11-18 19:25 | Thành viên: M3 (Backend & DB) | Task: `T-M3-01`, `T-M3-02`, `T-M3-03`, `T-M3-04`, `T-M3-05`
- **Mục tiêu phiên:** Triển khai và nghiệm thu hoàn tất toàn bộ 5 tasks Sprint 1 của Thành viên M3 (`T-M3-01` đến `T-M3-05`), giữ nguyên các file `[LOCKED STUB]` (`requirements.txt`, `app/main.py`, `.gitignore`).
- **Những file đã tạo / chỉnh sửa:**
  - Hạ tầng & Auth (`T-M3-01`, `T-M3-03`): `backend/docker-compose.yml` (cập nhật image MinIO sang `cgr.dev/chainguard/minio:latest`), `backend/app/core/config.py`, `backend/app/core/security.py`, `backend/app/core/dependencies.py`, `backend/app/schemas/core_schemas.py` (dùng `StringConstraints` kiểm tra email không phụ thuộc `email-validator`), `backend/app/services/auth_service.py`, `backend/app/routers/auth.py`.
  - Migration & Seed (`T-M3-02`, `T-M3-05`): `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako`, `backend/alembic/versions/0001_initial_schema.py`, `backend/app/db/seed_catalog_and_exercises.py` (36 món VNFood/USDA + 30 bài tập 3D chuẩn 11 `Mat_Muscle_*` + 4 giáo án mẫu), `backend/app/db/seed_demo_history.py` (30 ngày lịch sử cho M4).
  - Privacy & CH Play (`T-M3-04`): `backend/app/services/storage_service.py`, `backend/app/routers/users.py` (`GET /me`, `GET /me/export`, `DELETE /me`, `POST /delete-via-web`).
  - Kiểm thử & Tiến độ: `backend/tests/test_core_api.py`, `docs/taskboard.md` (đánh dấu `[x]` toàn bộ 5 tasks Sprint 1 của M3 sau khi người dùng xác nhận nghiệm thu).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Chuyển image MinIO sang `cgr.dev/chainguard/minio:latest` do `minio/minio` và `quay.io/minio/minio` đã khóa anonymous pull.
  - Dùng `StringConstraints` của Pydantic v2 cho kiểu `EmailAddress` để không phải sửa file `[LOCKED STUB]` `requirements.txt`.
  - `TokenResponse` trả kèm object `user` (`UserProfileResponse`) khớp 100% với `AuthRepository` của M1.
  - `get_current_user` truy vấn lại `User` trong DB trên mỗi request để bảo đảm sau khi `DELETE /api/v1/users/me`, token cũ lập tức trả về `401 Unauthorized`.
- **Kiểm tra / Kết quả chạy thử:**
  - `docker compose up -d --build`: Thành công (PostgreSQL 16 + Chainguard MinIO + FastAPI).
  - `docker compose exec api alembic upgrade head`: Thành công (tạo đủ 12 bảng + Indexes).
  - `docker compose exec api python -m app.db.seed_demo_history`: Thành công (seed 36 món ăn, 30 bài tập 3D, 4 giáo án mẫu và 30 ngày lịch sử cho `demo@vigorai.app`).
  - `docker compose exec api pytest tests/test_core_api.py -v`: Pass toàn bộ test cases.
- **Việc cần làm ở phiên kế tiếp:**
  - M3 chuyển sang triển khai Sprint 2 (`T-M3-06` đến `T-M3-10`: Sync Engine Push/Pull LWW, API Health, API Exercises CDN, API Routines/Workouts và Analytics Summary).

---

## Phiên 06 — 2026-11-18 16:04 | Thành viên: M1 | Task: Cài đặt Flutter SDK & Kiểm tra `flutter pub get` / `flutter analyze`
- **Mục tiêu phiên:** Cài đặt Flutter SDK (`stable`) vào máy và chạy kiểm chứng mã nguồn `mobile/`.
- **Những thay đổi đã thực hiện:**
  - Cài đặt **Flutter 3.50.0 (channel stable)** & **Dart 3.14.0** tại `C:\Users\tranh\flutter` và thêm `C:\Users\tranh\flutter\bin` vào User `PATH`.
  - Sửa lỗi cú pháp `_ = source;` trong `mobile/lib/core/platform/photo_picker_service.dart` và cập nhật `value:` $\rightarrow$ `initialValue:` trong `mobile/lib/features/auth_privacy/presentation/register_screen.dart` do `flutter analyze` phát hiện.
  - Cập nhật trạng thái kiểm chứng trong `docs/taskboard.md`.
- **Kiểm tra / Kết quả chạy thử:**
  - `flutter pub get`: Thành công (tải 152 packages).
  - `dart run build_runner build --delete-conflicting-outputs`: Chạy xong trong 64s (49 outputs); ghi nhận cảnh báo cần bỏ comment `part 'app_database.g.dart';` trong `[LOCKED STUB]` `app_database.dart` khi nhóm kích hoạt Drift generated class.
  - `flutter analyze --no-fatal-infos`: Exit code `0` (0 error, 0 warning; chỉ còn 9 info deprecation của `package:flutter/material.dart` trên Flutter 3.50.0).
  - `flutter doctor`: Flutter & Chrome OK; máy chưa cài Android Studio / Android SDK (`Unable to locate Android SDK`).
- **Việc cần làm ở phiên kế tiếp:**
  - Cài đặt **Android Studio + Android SDK (API 35 & NDK 27)** để chạy `flutter run --dart-define=USE_MOCK_API=true` trên máy ảo Android.

---

## Phiên 05 — 2026-11-18 15:52 | Thành viên: M1 (Mobile Core & Health) | Task: `T-M1-01`, `T-M1-02`, `T-M1-03`, `T-M1-04`, `T-M1-05`
- **Mục tiêu phiên:** Triển khai toàn bộ 5 tasks của Thành viên M1 trong Sprint 1 (`T-M1-01` đến `T-M1-05`) tuân thủ ranh giới `[OWNER: M1]` và không chỉnh sửa `[LOCKED STUB]`.
- **Những file đã tạo / chỉnh sửa:**
  - Core (`T-M1-01`): `mobile/lib/core/theme/app_theme.dart`, `mobile/lib/core/network/dio_client.dart` (tích hợp `AuthInterceptor` + `MockApiInterceptor` + `FlutterSecureStorage`), `mobile/lib/core/router/health_routes.dart` (`/onboarding`, `/login`, `/register`, `/health`).
  - Android & CH Play (`T-M1-02`): `mobile/android/app/src/main/AndroidManifest.xml` (bổ sung `ViewPermissionUsageActivity`), `mobile/android/app/build.gradle.kts` (`com.vigorai.app`, `minSdk = 26`, `targetSdk = 35`, NDK `27.0.12077973`, `arm64-v8a` & `x86_64`, `max-page-size=16384`, `useLegacyPackaging = false`, R8 minify), `mobile/android/settings.gradle.kts`, `mobile/android/gradle.properties`.
  - DB & Platform (`T-M1-03`): `mobile/lib/core/database/health_tables.drift.dart` (bổ sung Domain Models, công thức BMI WHO Châu Á, nước thông minh, Mifflin-St Jeor), `mobile/lib/core/platform/photo_picker_service.dart` (kiểm tra `< 300 KB`, lưu riêng tư tại `getApplicationDocumentsDirectory()/progress_photos/`, hàm xóa sạch).
  - Auth & Medical Disclaimer (`T-M1-04` / `F26`): `mobile/lib/features/auth_privacy/data/auth_repository.dart`, `mobile/lib/features/auth_privacy/presentation/auth_controller.dart`, `onboarding_disclaimer_screen.dart`, `login_screen.dart`, `register_screen.dart`.
  - Mock Data & Health Dashboard (`T-M1-05`): `mobile/assets/mock_json/mock_m1_health.json`, `mobile/assets/mock_json/mock_m1.json`, `mobile/lib/features/health/data/health_repository.dart`, `mobile/lib/features/health/presentation/health_dashboard_screen.dart`.
  - Quản lý tiến độ: `docs/taskboard.md` (`T-M1-02` đạt `[x]`, `T-M1-01`/`03`/`04`/`05` ở trạng thái `[~]` code xong chờ Flutter SDK chạy build/run).
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Giữ nguyên `[LOCKED STUB]` (`pubspec.yaml`, `main.dart`, `app_database.dart`, `app_router.dart`) để tránh conflict với `M2`/`M3`/`M4`.
  - Sửa tên kiểu cột `FloatColumn` thành `RealColumn` (kiểu chuẩn của Drift) trong `health_tables.drift.dart`.
- **Kiểm tra / Kết quả chạy thử:**
  - Đã kiểm tra JSON hợp lệ (`mock_m1_health.json`, `mock_m1.json`), kiểm tra XML `AndroidManifest.xml` (đủ Health Connect & chặn 6 quyền cấm bằng `tools:node="remove"`), và kiểm tra `build.gradle.kts` (`minSdk=26`, `targetSdk=35`, 16KB page size, 64-bit).
  - Máy hiện tại chưa có `flutter`/`dart` trong `PATH` nên chưa chạy `flutter pub get`, `build_runner`, `flutter analyze` và `flutter run`.
- **Việc cần làm ở phiên kế tiếp:**
  - Trên máy có cài Flutter SDK: chạy `cd mobile && flutter pub get && dart run build_runner build && flutter analyze && flutter run --dart-define=USE_MOCK_API=true` để nghiệm thu đóng `[x]` cho `T-M1-01`, `T-M1-03`, `T-M1-04`, `T-M1-05`.
  - Sau khi xong Sprint 1, M1 chuyển sang Sprint 2 (`T-M1-06` – `T-M1-11`).

---

## Phiên 04 — 2026-11-18 15:16 | Thành viên: Toàn nhóm (Tài liệu gốc) | Task: Tạo `README.md` dự án VigorAI
- **Mục tiêu phiên:** Thiết kế file `README.md` tại thư mục gốc cho dự án **VigorAI** chuẩn GitHub Showcase.
- **Những file đã tạo / chỉnh sửa:**
  - `README.md`: Header badges, 3 trụ cột công nghệ, sơ đồ kiến trúc Mermaid & vòng lặp AI khép kín, bảng 26 chức năng, cấu trúc Monorepo Team 4 người, Quick Start và bảng tuân thủ CH Play.
  - `session_log.md`: Ghi nhận Phiên 04.
- **Việc cần làm ở phiên kế tiếp:**
  - Chạy `git init`, tạo nhánh `develop` và bắt đầu triển khai các task Sprint 1 trong `docs/taskboard.md`.

---

## Phiên 03 — 2026-11-18 15:12 | Thành viên: Toàn nhóm (Đồng bộ thương hiệu) | Task: Chốt tên dự án chính thức `VigorAI`
- **Mục tiêu phiên:** Chốt tên dự án chính thức thành **VigorAI** (`VigorAI: 3D Gym & Health Log`) và đồng bộ toàn bộ tài liệu + file khai báo ứng dụng.
- **Những file đã chỉnh sửa:**
  - Tài liệu & Điều phối: `docs/system-design-spec.md`, `docs/roadmap.md`, `docs/taskboard.md`, `AGENTS.md`, `session_log.md`
  - Khai báo Mobile & Backend: `mobile/pubspec.yaml`, `mobile/android/app/src/main/AndroidManifest.xml`, `mobile/lib/main.dart`, `mobile/lib/features/auth_privacy/presentation/onboarding_disclaimer_screen.dart`, `backend/app/core/config.py`, `backend/app/main.py`, `backend/app/templates/delete_account.html`, `backend/app/__init__.py`
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Giữ nguyên tên các thư mục phân quyền (`features/gym3d/`, `gym3d_workout_routes.dart`) và cấu hình Docker/DB local (`gym3d_user`, `gym3d_db`, `gym3d-assets`) để không phá vỡ cấu trúc Monorepo đã chốt ở `roadmap.md`.
- **Việc cần làm ở phiên kế tiếp:**
  - Khởi tạo Git repository (`git init`), tạo nhánh `develop`, và bắt đầu triển khai Sprint 1 theo từng vai trò (`M1`–`M4`).

---

## Phiên 02 — 2026-11-18 15:05 | Thành viên: Toàn nhóm (Khởi tạo) | Task: `T-M1-01`, `T-M1-02`, `T-M1-03`, `T-M2-01` (stub), `T-M3-01` (stub), `T-M4-03` (stub)
- **Mục tiêu phiên:** Khởi tạo toàn bộ khung thư mục Monorepo (Project Scaffolding) chống xung đột Git và 2 file điều phối gốc (`AGENTS.md`, `session_log.md`).
- **Những file đã tạo / chỉnh sửa:**
  - Thư mục gốc: `AGENTS.md`, `session_log.md`, `.gitignore`
  - Khung Flutter (`mobile/`): `pubspec.yaml`, `AndroidManifest.xml`, `lib/main.dart`, các file `[LOCKED STUB]` (`app_router.dart`, `app_database.dart`), 3 file route/drift tách riêng (`health_*`, `gym3d_workout_*`, `ai_analytics_*`), core services (`app_theme.dart`, `api_endpoints.dart`, `dio_client.dart`, `photo_picker_service.dart`, `health_connect_bridge.dart`, `sync_queue_manager.dart`), giao diện widget dùng chung `Muscle3DViewerWidget`, các stub màn hình theo từng feature và 3 file Mock JSON (`mock_m1_health.json`, `mock_m2_exercises.json`, `mock_m4_ai.json`).
  - Khung Backend (`backend/`): `requirements.txt`, `docker-compose.yml`, `app/main.py`, `app/core/{config,security}.py`, `app/db/{base,session}.py`, `app/models/entities.py`, `app/schemas/{core_schemas,ai_schema}.py`, đầy đủ các stub routers của M3 & M4 (`routers/ai.py` trả Mock JSON đúng chuẩn), các stub services và trang HTML công khai `app/templates/delete_account.html`, `ai_models/README.md`.
  - Khung AI Research (`ai_research/`): `model_b_food_yolo/{README.md,portion_estimator.py}`, `model_c_readiness_ml/{README.md,generate_banister_data.py}`.
  - Khung 3D Blender MCP (`assets_3d/`): `scripts_blender_mcp/build_base_mannequin.py`, `exported_glb/assets_manifest.json`.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Đặt `AGENTS.md` và `session_log.md` ngay tại thư mục gốc để mọi công cụ AI tự động nhận diện.
  - Khóa danh sách package và quyền Android chuẩn CH Play trong `pubspec.yaml`, `requirements.txt`, `AndroidManifest.xml`.
  - Chưa đánh dấu `[x]` hoàn thành hẳn các task Sprint 1 trong `docs/taskboard.md` vì đây mới là khung stub khởi tạo; từng thành viên sẽ hoàn thiện logic, chạy build/test thật và đánh dấu `[x]` khi nghiệm thu xong.
- **Việc cần làm ở phiên kế tiếp:**
  - Chạy `git init` & đẩy khung dự án lên repository chung của nhóm, tạo nhánh `develop` và 4 nhánh `feat/m1-*`, `feat/m2-*`, `feat/m3-*`, `feat/m4-*`.
  - M3 chạy `docker compose up` kiểm tra PostgreSQL + FastAPI `/docs`; M2 chạy script `build_base_mannequin.py` qua **Blender MCP** để sinh file `base_mannequin.glb` thật; M1 khởi tạo Flutter Android Gradle wrapper & Drift `build_runner`; M4 bắt đầu chuẩn bị dataset Model B & sinh dữ liệu Banister Model C.

---

## Phiên 01 — 2026-11-18 14:20 – 14:50 | Thành viên: Toàn nhóm (Thiết kế) | Task: Brainstorming & Tài liệu Đặc tả
- **Mục tiêu phiên:** Brainstorming ý tưởng app Sức khỏe + Gym 3D Blender MCP + AI cho team 4 người, đáp ứng tiêu chuẩn phát hành Google Play (CH Play), lên Roadmap & Taskboard chống xung đột Git.
- **Những file đã tạo:**
  - `docs/system-design-spec.md`: Đặc tả 26 chức năng (`F01`–`F26`), Kiến trúc Hybrid Offline-First + Cloud AI & Dynamic 3D, ERD 11 bảng nghiệp vụ + `food_nutrition_catalog`, Đặc tả AI Model B (YOLOv8) & Model C (XGBoost/LightGBM/MLP), Chuẩn 3D Blender MCP (11 Mesh/Material cơ bắp, Draco compression), Danh mục FastAPI Endpoints, Hồ sơ Tuân thủ CH Play (`targetSdk 35`, 16KB page size, Photo Picker, Health Connect, `/delete-account`, Medical Disclaimer).
  - `docs/roadmap.md`: Cây thư mục phân quyền `[OWNER: M1/M2/M3/M4]`, 5 Quy tắc vàng chống conflict, lộ trình 10 tuần (4 Sprints).
  - `docs/taskboard.md`: Phân chia 64 tasks cụ thể qua 4 Sprints, ánh xạ đầy đủ `F01`–`F26`, chiến lược Mock/Unblock và Pre-Release Checklist.
- **Quyết định kỹ thuật / Lưu ý quan trọng:**
  - Chốt Stack: **Flutter + Drift (SQLite) + Blender MCP (.glb) + Python FastAPI + PostgreSQL 16 + YOLOv8 (Model B) + XGBoost/LightGBM/MLP (Model C)**.
  - Toàn bộ tài liệu đặt trực tiếp trong `docs/`, không tạo `superpowers/specs`.
