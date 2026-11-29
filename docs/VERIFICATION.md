# Kiểm chứng RescueLink — Ubuntu 2026-10-22

Đây là kết quả chạy trong phiên hiện tại; không lấy PASS từ tài liệu 2026-10-07.
Chi tiết tiêu chí trong `../ACCEPTANCE.md`, checkpoint/lệnh trong `../PROGRESS.md`.

| Lớp kiểm chứng | Bằng chứng thực tế |
|---|---|
| Python SQLite | 47 passed, 1 test PostgreSQL-only skipped; log /tmp/rescuelink-python-final.log |
| PostgreSQL16 | 48 passed qua scripts/verify_postgres.py; /tmp/rescuelink-postgres-final.log |
| Quota/dedup đồng thời | 40 ingest/8 workers:30 tạo/10 quota;12 retry: duplicate, không thêm audit |
| HTTP/Docker | nginx→API→PostgreSQL; health ok;3 dịch vụ healthy; seed retry3 duplicate sau recreate |
| Dashboard build | tsc/Vite PASS; /tmp/rescuelink-dashboard-final.log; warning bundle lớn |
| Chromium | auth/paging/search/filter/empty/map/heatmap/detail/conflict/workflow/priority/audit/CSV/AI/network;0 page errors |
| AI | Train162/validation54/test54; parity270; macro-F1 tổng hợp0.7592838196286472; fallback khi file hỏng được test |
| Simulator | 7 test trong Python suite; nodes30/seeds10 chạy2 lần, runs.csv trùng |
| Flutter | 3.47.7/Dart3.13.5; pub get PASS; analyze No issues;3 widget tests PASS |
| Kotlin | 4 JVM crypto/schema/hash/TTL/hop tests PASS, không dùng test radio giả |
| APK | Gradle9.3.1/AGP9.1/JDK21/SDK36/NDK28.2 build debug PASS |

Ảnh, report và CSV browser: `artifacts/private/browser/` (từ gốc repo, không commit).
AI output kiểm chứng: `/tmp/rescuelink-ai-validation-final/`.
Simulator: `/tmp/rescuelink-sim-a/`, `/tmp/rescuelink-sim-b/`.
APK và SHA256 trong README; log APK cuối `/tmp/rescuelink-apk-final.log`.
Log /tmp có thể mất sau reboot; source kiểm thử và checkpoint được commit.

## Bị chặn

`adb devices -l` có danh sách trống. Chưa thử GPS, quyền/Keystore/SQLite thật,
Nearby/so mã/ACK/relay nhiều điện thoại, gateway từ Android, pin/chạy nền và
E2E A→B→C→dashboard. Xem `DEVICE_ACCEPTANCE.md`, `FIELD_TEST.md`.
Không lấy build/unit tests/simulator làm PASS của các tiêu chí này.

## Giới hạn kết quả

- Browser chạy Chromium headless với WebGL phần mềm, không đại diện mọi trình duyệt/GPU.
- Widget tests giả MethodChannel chỉ kiểm hợp đồng Flutter UI. JVM tests không chạy Android framework/database/radio.
- `flutter doctor` còn cảnh báo Linux desktop/Chrome hệ thống và giấy phép SDK không dùng; các gói cần build Android đã cài, APK build thật PASS. Không đổi target sang Linux/Web.
- Test PostgreSQL dùng schema mới riêng cho từng test, giữ lại schema. Không drop/truncate DB hay xóa volume. SQLite restart test và recreate API thật đều giữ dữ liệu.
- AI/simulator dùng dữ liệu tổng hợp, không khẳng định độ tin cậy cứu hộ/radio/pin thật.
- Warning Starlette/AnyIO, Gradle deprecated và bundle Vite được ghi nhận, không tắt test để che.
- CI GitHub, push/merge/release/deploy công khai không được thực hiện.

## Cập nhật 2026-11-29

- Backend SQLite: **51 passed, 1 PostgreSQL-only skipped**. PostgreSQL16 trong `rescuelink-dev`, schema kiểm thử riêng: **52 passed**; bao gồm app-user registration/login/device binding, cách ly lịch sử SOS theo tài khoản và tìm/lọc trước phân trang.
- Dashboard TypeScript/Vite build PASS; Docker API rebuild PASS; APK debug build PASS; chưa cài/chạy APK trên Android thật trong lượt này. PostgreSQL volume được giữ nguyên.
- Flutter analyze PASS, widget tests **4 passed**; Kotlin JVM protocol **5 passed**. Dashboard account flow chưa chạy trong Chromium vì tài khoản cần do chủ dự án bootstrap; Playwright acceptance script đã cập nhật để đăng nhập bằng tài khoản, không còn dùng ADMIN_TOKEN.
- ADB chỉ phát hiện Linux, không có Android thật. Android Nearby/GPS/persistence/upload/pin/E2E vẫn chưa được kiểm thử trong lượt này. Kotlin JVM tests và APK debug build đã chạy thành công trong lượt này; chưa cài APK lên thiết bị.
- Cảnh báo còn lại: Vite JS bundle >500KB; Starlette/AnyIO deprecation. Không chạy seed, không tạo tài khoản, không commit/push.
