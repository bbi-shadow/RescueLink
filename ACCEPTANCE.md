# Nghiệm thu RescueLink MVP

Ngày bắt đầu kiểm chứng: 2026-10-22. Nhánh làm việc: `binh`.
Phạm vi theo README, docs/BACKLOG.md và mã hiện có; không bao gồm mục Could/Won't.
Kết quả tài liệu cũ không được tính là bằng chứng phiên này. “Đạt” chỉ áp dụng đúng lớp kiểm tra mô tả.

| Mã / chức năng | Hành vi mong đợi | Cách kiểm tra / điều kiện đạt | Trạng thái | Bằng chứng phiên này |
|---|---|---|---|---|
| ENV-01 Môi trường | Dependencies đúng khai báo, cấu hình riêng, không lộ bí mật | Cài theo requirements/lock; kiểm tra cấu hình và phiên bản | đạt | Python3.12.15 venv riêng, requirements và npm ci; Flutter3.47.7/JDK21/SDK36/NDK28.2 cục bộ; .env0600 gitignored; không sửa Python hệ thống |
| API-01 Health/persistence | Health truy vấn DB; dữ liệu còn sau restart | Test và HTTP thật, khởi động lại | đạt | 43 PASS PostgreSQL suite; SQLite restart test; HTTP health thật; recreate API/dashboard vẫn nhận seed duplicate=true |
| API-02 Auth | Operator/gateway tách quyền, token sai bị từ chối | Test token đúng/sai/chéo quyền | đạt | test_auth_boundaries và hồi quy token non-ASCII: PASS; full suite 40 passed/1 PG-only skipped |
| API-03 Protocol | Kiểm schema, ECDSA P-256, hash, TTL, hop | Test dữ liệu hợp lệ và sửa đổi, hết hạn, vượt hop | đạt | API test sửa hash/signature/body/schema/TTL/hop đều PASS trên SQLite và PostgreSQL |
| API-04 Ingest | Dedup/retry bền vững, quota 30/khóa/giờ | Test duplicate, collision, quota và persistence | đạt | PostgreSQL: 40 ingest đồng thời →30×201/10×429; 12 duplicate retry →200, đúng 1 audit; suite 43 PASS |
| API-05 Truy vấn | Danh sách/phân trang/thống kê/CSV đúng | Test order, offset, stats và formula guard | đạt | test_queries paging/order/empty/limit/stats và CSV guard PASS trên PG; Chromium paging và CSV download thật PASS |
| API-06 Điều phối | NEW → VERIFIED → ASSIGNED → RESOLVED; đội bắt buộc | Test đường thành công và chuyển sai | đạt | test workflow/reject/conflict PASS PG; Chromium VERIFIED → ASSIGNED (đội bắt buộc) → RESOLVED, DB xác nhận |
| API-07 Priority/audit/conflict | Lý do bắt buộc, nguồn bất biến, version chống ghi đè | Test version cũ, audit, cập nhật cạnh tranh | đạt | PG version/reason/nguồn bất biến/audit PASS; Chromium conflict thật giữ thông báo qua polling; audit hiển thị lý do/đội |
| AI-01 Inference | Model thật được tải; fallback; chỉ gợi ý | Test model version, score, fallback và tích hợp SOS | đạt | test_model_preview/rules/fallback và artifact hỏng/dimension sai PASS (47 test SQLite đạt); Chromium AI preview + SOS lưu model_version=tfidf-logreg-demo-v0.2 |
| AI-02 Train/export | Tách group; JSON parity; báo số liệu thật | Train riêng, parity toàn dataset; lưu kết quả | đạt | train --out /tmp/rescuelink-ai-validation: 162/54/54 mẫu, parity 270, macro-F1 test tổng hợp 0.7592838196286472 |
| SIM-01 DTN | TTL/hop/dedup/token/buffer/priority đúng | Test simulator và chạy cùng seed hai lần, so sánh | đạt | 7 simulator tests PASS; nodes30/seeds10 chạy hai lần /tmp/rescuelink-sim-a,b; runs.csv giống nhau |
| WEB-01 Build | TypeScript và Vite build thành công | npm ci; npm run build | đạt | npm ci; npm run build: TypeScript/Vite PASS; cảnh báo bundle >500KB |
| WEB-02 Truy vấn/UI | Auth, paging, tìm/lọc, map/heatmap, stats, detail | Browser thật trên API; loading/empty/error | đạt | Chromium API thật: auth sai/đúng, 100 tin/trang, trang2/quay lại, search/filter/empty, pins/map/heatmap/detail; 0 page errors |
| WEB-03 Điều phối/UI | Workflow, priority/reason, audit, CSV, AI, thông báo đúng | Browser thật, thành công và lỗi/conflict | đạt | Chromium thật: conflict từ operator thứ2, polling không xóa lỗi; workflow, priority/reason/audit, CSV, AI; DB đối chiếu PASS; mất mạng/khôi phục Chromium PASS sau sửa fixture có tên duy nhất |
| OPS-01 Docker/Postgres | Compose build/chạy; health; web → API → PG | Stack riêng, HTTP và test nghiệp vụ trên PG thật | đạt | Compose build/up:3 healthy; nginx→API→PG; suite cuối48 PASS; restart db/api/dashboard giữ nguyên hash toàn bộ rows và tổng số |
| DEMO-01 Seed | Chạy lại không tạo trùng | Chạy seed hai lần, so ID/count | đạt | test_seed_demo: replay sau partial upload và restart; HTTP/PostgreSQL seed lần 1: 3×201, lần 2: 3×200 duplicate=true |
| AND-01 Toolchain/APK | Bootstrap bảo toàn overrides; pub/analyze/test/APK đạt | Chạy Flutter và build debug APK | đạt | Flutter3.47.7/Dart3.13.5, AGP9.1/Gradle9.3.1/JDK21/SDK36/NDK28.2; pub get/analyze PASS; 3 widget +4 JVM PASS; APK debug build PASS, SHA256 c431debcf3999cfe1c8244faac0010160a5044fb67eeee0067ee5f4bb08fb45a |
| AND-02 SOS/GPS/SQLite | Tạo SOS đủ trường, quyền/GPS, mở lại còn dữ liệu | Thử Android thật, ghi ID/GPS/restart | bị chặn | adb devices -l: danh sách trống; APK/build/unit tests không thay kết quả điện thoại. Kịch bản docs/FIELD_TEST.md và docs/DEVICE_ACCEPTANCE.md |
| AND-03 Nearby/DTN | Pair/code/inventory/dedup/ACK sau lưu/TTL/hop/buffer/5:3:1 | Thử ít nhất 3 điện thoại, log và đối chiếu FIELD_TEST | bị chặn | adb devices -l: danh sách trống; APK/build/unit tests không thay kết quả điện thoại. Kịch bản docs/FIELD_TEST.md và docs/DEVICE_ACCEPTANCE.md |
| AND-04 Gateway/nền/pin | Retry khi mất mạng, receipt đúng ID, service và pin được đo | Thử điện thoại/mất mạng/mở lại/log và đo pin | bị chặn | adb devices -l: danh sách trống; APK/build/unit tests không thay kết quả điện thoại. Kịch bản docs/FIELD_TEST.md và docs/DEVICE_ACCEPTANCE.md |
| E2E-01 A → B → C → trung tâm | Offline local → Nearby → relay → gateway → DB → AI/dashboard → workflow/audit | Thử 3 máy thật, restart/mất mạng/dedup/lỗi; lưu ID và log | bị chặn | adb devices -l: danh sách trống; APK/build/unit tests không thay kết quả điện thoại. Kịch bản docs/FIELD_TEST.md và docs/DEVICE_ACCEPTANCE.md |
| DOC-01 Bàn giao | Hướng dẫn chạy/dừng/demo/giới hạn đúng phiên bản | Đối chiếu lệnh thực chạy và checkpoint cuối | đạt | README/START_HERE/ANDROID/VERIFICATION/AI README cập nhật theo log cuối; local links PASS; script môi trường và verify_postgres đã chạy; phiếu thiết bị chưa thử rõ ràng |

Ưu tiên: môi trường → API/AI/simulator → seed → Docker/PG → dashboard → Android → E2E thiết bị → tổng kiểm tra/tài liệu.
