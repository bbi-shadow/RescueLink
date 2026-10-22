# Checkpoint RescueLink

## Mục tiêu và ràng buộc
Hoàn thiện MVP theo ACCEPTANCE.md; giữ Flutter/Kotlin, FastAPI/Python, React, AI và simulator hiện có.
Chỉ làm việc/commit trên `binh`, không push/merge/main, không xóa dữ liệu/volume, không công bố.

## Khảo sát 2026-10-22
- Git ban đầu sạch tại d16f57f; nhánh hiện tại `binh` cùng commit; không có checkpoint cũ.
- Đã đọc README, START_HERE, BACKLOG, VERIFICATION, ANDROID, backend, dashboard, Flutter/Kotlin, AI train và scripts setup/bootstrap/update/seed.
- Không tìm thấy AGENTS.md trong workspace.
- Python 3.14.4, Node 24.22.0, Docker Compose 2.40.3. Thiếu pip/ensurepip, Flutter/JDK/adb/sdkmanager trong PATH.
- `python3 -m venv .venv`: thiếu ensurepip. `sudo -n apt-get install ...`: cần xác thực sudo, chưa cài gói hệ thống.
- Docker sandbox bị từ chối socket; kiểm tra qua quyền được cấp cho thấy daemon hoạt động. Không thay đổi container khác. 8080 đang bị chiếm, phải dùng cổng riêng.
- Đang tải npm dependencies và bootstrap pip vào .venv cục bộ.
- Chưa có dịch vụ RescueLink đang chạy. Chưa có APK; chưa kiểm chứng thiết bị/UI/PostgreSQL.

## Tiếp theo
1. Chuẩn bị Python 3.12 đúng môi trường dự án; chạy test hiện có.
2. Sửa seed không idempotent; thêm kiểm thử replay.
3. Kiểm chứng Docker với project/volume phát triển riêng và cổng 18080.
4. Tiếp tục các tiêu chí chưa đạt theo ACCEPTANCE.md.

Không có kết quả cũ nào được coi là PASS của phiên này. Chưa tạo commit mới.

## Mốc DEMO-01: seed có thể chạy lại
- Sửa scripts/seed_demo.py thành module có main, lưu batch bất biến ở artifacts/private/demo-packets.json (gitignored, mode 0600). --state chọn batch; --output không ghi đè. Kiểm tra receipt đúng ID/trạng thái.
- scripts/test_seed_demo.py kiểm thử ký, replay, partial upload, API restart và audit không trùng: PASS (trong bộ 38 test đạt).
- HTTP thật http://localhost:18080 qua nginx → API → PostgreSQL: health ok; seed lần 1 ba 201, lần 2 ba 200 duplicate=true.
- Docker project rescuelink-dev đã khởi động, DB volume riêng rescuelink-dev_rescue_db. Dừng: DASHBOARD_PORT=18080 docker compose -p rescuelink-dev stop (không xóa volume).
- Dashboard npm ci/build PASS. AI train riêng /tmp/rescuelink-ai-validation: macro-F1 tổng hợp 0.7592838196286472, parity 270 mẫu.
- Bộ kiểm thử đầu: 38 passed, 2 failed ở kiểm thử hồi quy mới: token non-ASCII gây TypeError trong hmac.compare_digest. Chức năng seed đạt độc lập; sửa auth tiếp theo.
- Python dùng .tools/venv312/bin/python (3.12.15), cài đúng requirements. Flutter đang tải Dart.

## Mốc API-02: token sai không gây lỗi server
- Tái hiện 2 FAILED với header non-ASCII: hmac.compare_digest(str,str) ném TypeError.
- Sửa so sánh UTF-8 bytes trong require_admin/require_gateway; vẫn constant-time và không thay đổi token đúng.
- Bộ test sau sửa: 40 passed, 1 skipped (quota đồng thời PG riêng), 1 deprecation warning của Starlette/AnyIO.
- Đã tạo d19eb1e cho DEMO-01. PostgreSQL suite đang được chuẩn bị trong /tmp/rescuelink của container, schema test độc lập không xóa dữ liệu.
- Flutter cài từ stable chính thức: 3.47.7 / Dart 3.13.5; đang bootstrap scaffold theo script.
