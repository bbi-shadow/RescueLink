# Nghiệm thu RescueLink MVP

Ngày bắt đầu kiểm chứng: 2026-10-22. Nhánh làm việc: `binh`.
Phạm vi theo README, docs/BACKLOG.md và mã hiện có; không bao gồm mục Could/Won't.
Kết quả tài liệu cũ không được tính là bằng chứng phiên này. “Đạt” chỉ áp dụng đúng lớp kiểm tra mô tả.

| Mã / chức năng | Hành vi mong đợi | Cách kiểm tra / điều kiện đạt | Trạng thái | Bằng chứng phiên này |
|---|---|---|---|---|
| ENV-01 Môi trường | Dependencies đúng khai báo, cấu hình riêng, không lộ bí mật | Cài theo requirements/lock; kiểm tra cấu hình và phiên bản | đạt | Python3.12.15 venv riêng, requirements và npm ci; Flutter3.47.7/JDK21/SDK36/NDK28.2 cục bộ; .env0600 gitignored; không sửa Python hệ thống |
| API-01 Health/persistence | Health truy vấn DB; dữ liệu còn sau restart | Test và HTTP thật, khởi động lại | đạt | 43 PASS PostgreSQL suite; SQLite restart test; HTTP health thật; recreate API/dashboard vẫn nhận seed duplicate=true |
| API-02 Auth | Tài khoản dashboard, phân quyền tạo tài khoản, gateway tách quyền, token sai bị từ chối | Test bootstrap một lần, đăng nhập đúng/sai, hết quyền ADMIN_TOKEN sau bootstrap | đạt ở API | Thêm test bootstrap/login/admin-token retirement/operator permission/audit: PASS; chưa kiểm thử browser account flow. Gateway/API boundary tests vẫn PASS. |
| API-03 Protocol | Kiểm schema, ECDSA P-256, hash, TTL, hop, liên kết account với khóa nguồn | Test dữ liệu hợp lệ và sửa đổi, hết hạn, vượt hop, khóa chưa liên kết | đạt | Test protocol/account binding PASS trên SQLite và PostgreSQL; account ID được ràng buộc trong chữ ký packet. |
| API-04 Ingest | Dedup/retry bền vững, quota 30/khóa/giờ | Test duplicate, collision, quota và persistence | đạt | PostgreSQL: 40 ingest đồng thời →30×201/10×429; 12 duplicate retry →200, đúng 1 audit; suite hiện tại 51 PASS |
| API-05 Truy vấn | Danh sách/phân trang/thống kê/CSV đúng | Test order, offset, stats và formula guard | đạt | test_queries paging/order/empty/limit/stats và CSV guard PASS trên PG; Chromium paging và CSV download thật PASS |
| API-06 Điều phối | NEW → VERIFIED → ASSIGNED → RESOLVED; đội bắt buộc | Test đường thành công và chuyển sai | đạt | test workflow/reject/conflict PASS PG; Chromium VERIFIED → ASSIGNED (đội bắt buộc) → RESOLVED, DB xác nhận |
| API-07 Priority/audit/conflict | Lý do bắt buộc, nguồn bất biến, version chống ghi đè | Test version cũ, audit, cập nhật cạnh tranh | đạt | PG version/reason/nguồn bất biến/audit PASS; Chromium conflict thật giữ thông báo qua polling; audit hiển thị lý do/đội |
| AI-01 Inference | Model thật được tải; fallback; chỉ gợi ý | Test model version, score, fallback và tích hợp SOS | đạt | test fallback/preview trước đây PASS; API live `/triage/preview` trả lớp và điểm P1/P2/P3; dashboard hiển thị ưu tiên sau luật an toàn, nguồn, lý do và ngưỡng rà soát |
| AI-02 Train/export | Tách group; JSON parity; báo số liệu thật | Train riêng, parity toàn dataset; lưu kết quả | đạt | Train tái lập riêng: 162/54/54 mẫu, parity 270; macro-F1 test tổng hợp 0.7592838196286472; info API so sánh baseline và recall P1 |
| SIM-01 DTN | TTL/hop/dedup/token/buffer/priority đúng | Test simulator và chạy cùng seed hai lần, so sánh | đạt | 7 simulator tests PASS; nodes30/seeds10 chạy hai lần /tmp/rescuelink-sim-a,b; runs.csv giống nhau |
| WEB-01 Build | TypeScript và Vite build thành công | npm ci; npm run build | đạt | npm ci; npm run build: TypeScript/Vite PASS; cảnh báo bundle >500KB |
| WEB-02 Truy vấn/UI | Auth, paging, tìm/lọc toàn bộ dữ liệu, map/heatmap, stats, detail | Browser thật trên API; loading/empty/error | đạt một phần | Chromium API thật trước đó đã PASS auth token, paging, search/filter/empty, pins/map/heatmap/detail. Tìm/lọc chuyển sang server-side và tài khoản mới đã build/test API; browser account flow mới chưa chạy. |
| WEB-03 Điều phối/UI | Workflow, priority/reason, audit, CSV, AI, thông báo đúng | Browser thật, thành công và lỗi/conflict | đạt | Chromium thật: conflict từ operator thứ2, polling không xóa lỗi; workflow, priority/reason/audit, CSV, AI; DB đối chiếu PASS; mất mạng/khôi phục Chromium PASS sau sửa fixture có tên duy nhất |
| OPS-01 Docker/Postgres | Compose build/chạy; health; web → API → PG | Stack riêng, HTTP và test nghiệp vụ trên PG thật | đạt | Ngày 2026-11-29 rebuild API/dashboard riêng của `rescuelink-dev`; 3 service healthy, `/api/health` trả `DRILL_ONLY`; suite PostgreSQL 51 PASS bằng schema test riêng. Không seed; không xóa volume. |
| DEMO-01 Seed | Chạy lại không tạo trùng | Chạy seed hai lần, so ID/count | đạt | test_seed_demo: replay sau partial upload và restart; HTTP/PostgreSQL seed lần 1: 3×201, lần 2: 3×200 duplicate=true |
| AND-01 Toolchain/APK | Bootstrap bảo toàn overrides; pub/analyze/test/APK đạt | Chạy Flutter và build debug APK | đạt | Flutter3.47.7/Dart3.13.5, AGP9.1/Gradle9.3.1/JDK21/SDK36/NDK28.2; pub get/analyze PASS; 4 widget +5 JVM PASS; APK debug build PASS, SHA256 `07b1408934d7e87d157bf89a7b379d5fa4496ed2b3113ee6ba9a44c4cf7f540a` |
| APP-01 Tài khoản người gửi | Bắt buộc đăng ký/đăng nhập, phiên mã hóa cục bộ, khóa thiết bị liên kết; SOS ngoại tuyến trong phiên còn hạn | API auth/key binding; widget gate; test packet | đạt ở unit/API/UI tests | Flutter widget xác nhận gate chặn form SOS khi chưa đăng nhập và đăng ký mở app PASS; SQLite/PostgreSQL auth + key binding PASS; Kotlin Protocol **5 PASS**; APK cài/mở trên Xiaomi 2201117TG. Chưa đăng ký tài khoản qua điện thoại trong lượt này. |
| APP-02 Lịch sử/trạng thái người gửi | Người dùng xem trạng thái SOS của mình, không xem SOS của tài khoản khác | API auth/isolation/paging test, UI hiển thị trạng thái | đạt ở API/UI tests | GET app requests kiểm tra trạng thái NEW và cách ly hai tài khoản: SQLite + PostgreSQL PASS; widget hiển thị ASSIGNED và đội phụ trách PASS. API phân trang tối đa 100; app tải từng 50. Endpoint live yêu cầu đăng nhập (401 nếu thiếu bearer). Chưa thử bằng tài khoản trên điện thoại thật. |
| AND-02 SOS/GPS/SQLite | Tạo SOS đủ trường, quyền/GPS, mở lại còn dữ liệu | Thử Android thật, ghi ID/GPS/restart | chưa kiểm tra | Xiaomi 2201117TG: quyền vị trí đã cấp, GPS thật trả fix (sai số hiển thị 100 m); app sau đó hiển thị một SOS lưu cục bộ nhưng không đối chiếu ID/restart. Chưa nghiệm thu persistence. Xem `docs/DEVICE_ACCEPTANCE.md` |
| AND-03 Nearby/DTN | Pair/code/inventory/dedup/ACK sau lưu/TTL/hop/buffer/5:3:1 | Thử ít nhất 3 điện thoại, log và đối chiếu FIELD_TEST | bị chặn | Hiện có 1 điện thoại; cần thêm 2 máy cho relay nhiều hop. Chưa có ca Nearby nào được thử; xem `docs/DEVICE_ACCEPTANCE.md` |
| AND-04 Gateway/nền/pin | Retry khi mất mạng, receipt đúng ID, service và pin được đo | Thử điện thoại/mất mạng/mở lại/log và đo pin | chưa kiểm tra | Điện thoại thật ping VM và gọi `/api/health` thành công; chưa thử upload SOS, retry khi mất mạng, chạy nền hoặc đo pin. Xem `docs/DEVICE_ACCEPTANCE.md` |
| E2E-01 A → B → C → trung tâm | Offline local → Nearby → relay → gateway → DB → AI/dashboard → workflow/audit | Thử 3 máy thật, restart/mất mạng/dedup/lỗi; lưu ID và log | bị chặn | Chỉ có 1 điện thoại; cần 3 máy và bằng chứng đầy đủ theo `docs/DEVICE_ACCEPTANCE.md` |
| DOC-01 Bàn giao | Hướng dẫn chạy/dừng/demo/giới hạn đúng phiên bản | Đối chiếu lệnh thực chạy và checkpoint cuối | đạt | README/START_HERE/ANDROID/VERIFICATION/AI README cập nhật theo log cuối; local links PASS; script môi trường và verify_postgres đã chạy; phiếu thiết bị chưa thử rõ ràng |

Ưu tiên: môi trường → API/AI/simulator → seed → Docker/PG → dashboard → Android → E2E thiết bị → tổng kiểm tra/tài liệu.

### Đối chiếu phiên thiết bị 2026-10-22 09:30 UTC

Giữ nguyên18 tiêu chí đã đạt từ phiên trước; không chạy lại suite khi không có thay đổi.
APK khớp checksum AND-01 và aapt xác nhận version0.2.0/code2. ADB đã kiểm tra ngoài sandbox: không có thiết bị; AND-02/03/04/E2E-01 tiếp tục **bị chặn**, chưa có ca thiết bị được thực hiện.
Backend host healthy tại cổng18080; LAN hiện tại192.168.1.54, chưa chứng minh gateway truy cập được.
Bằng chứng chuẩn bị và phiếu trống: `artifacts/private/field/20261022T093021Z/`.
Chưa cài app/chưa xóa dữ liệu/chưa tạo commit mới. Đang chờ người dùng kết nối và cấp quyền USB trên điện thoại.

### Cập nhật thiết bị 2026-11-28

Một Xiaomi 2201117TG đã kết nối, cài APK mới và mở RescueLink. Ping từ điện thoại tới VM `192.168.1.54` thành công; nút health trong app trả `Kết nối máy chủ OK · v0.2.0 · DRILL_ONLY`. Quyền vị trí đã cấp; nút lấy GPS trả fix với sai số 100 m. Một SOS lưu cục bộ xuất hiện trong hộp tin khi quan sát sau đó; không ghi nội dung/ID, không xác định ai tạo và chưa kiểm tra sau restart. Chưa nghiệm thu persistence/upload, Nearby, pin hay giao nhận. AND-02/04 chưa nghiệm thu đầy đủ; AND-03/E2E-01 cần thêm hai điện thoại. Chi tiết và checksum APK tại `docs/DEVICE_ACCEPTANCE.md`.

### Trạng thái hiện tại — 2026-11-28

Laptop có RescueLink Docker stack (`db`, `api`, `dashboard`) healthy; gọi `http://127.0.0.1:18080/api/health` trả `ok`, `0.2.0`, `DRILL_ONLY`. ADB hiện không thấy thiết bị, vì vậy không thực hiện restart hay kiểm tra SOS trên điện thoại trong lần tiếp tục này. Không thay đổi dữ liệu Postgres.

### Hoàn thiện giao diện AI và hướng dẫn — 2026-11-28

Dashboard hiện hiển thị điểm từng lớp P1/P2/P3, lớp dự đoán từ nội dung, ưu tiên gợi ý sau luật an toàn, phiên bản/ngưỡng model và chỉ số test tổng hợp so với keyword baseline. API `/api/v1/triage/info` và `/api/v1/triage/preview` đã được gọi thành công bằng token local; không ghi SOS. `npm run build`, Python compile và Docker rebuild API/dashboard thành công; volume PostgreSQL vẫn gắn nguyên. Hướng dẫn chạy AI và database: `docs/AI_GUIDE.md`, `docs/DATABASE.md`.
