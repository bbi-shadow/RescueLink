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

## Mốc OPS-01 và API: PostgreSQL thật
- Thêm fixture RESCUELINK_TEST_DATABASE_URL, mỗi test tạo schema test_<uuid> riêng và giữ lại; không drop/truncate dữ liệu.
- backend/tests/test_postgres.py kiểm tra quota với 40 ingest/8 workers và 12 retry; test_queries.py kiểm paging, stats và khóa priority khi RESOLVED.
- Suite trong container API, PostgreSQL 16: **43 passed**, 1 warning AnyIO deprecated; SQLite **42 passed, 1 PG-only skipped**.
- compose.yaml thêm health API (truy vấn DB) và dashboard (qua nginx), chờ API healthy. Cả 3 healthy tại 18080; dữ liệu còn sau recreate.
- SIM: hai lần nodes30/seeds10, CSV giống nhau. AI train/export chạy riêng đạt parity270, macro-F1 tổng hợp0.7592838196286472, không suy diễn thực địa.

## Mốc WEB-02/03: browser thật
- Sửa refresh bỏ response cũ khác token/trang; logout xóa state; tách lỗi thao tác khỏi polling; hiển thị thành công/loading và lỗi tải audit; audit hiển thị lý do/đội.
- scripts/verify_dashboard.py chạy Chromium với API/PostgreSQL thật, không route mock. Tạo fixture diễn tập để có >100 tin.
- PASS: token sai/đúng, trang1/2, tìm/lọc/rỗng, map pins/fit/heatmap, chi tiết, conflict thật từ operator thứ2 và lỗi còn sau polling, workflow/đội/priority/reason/audit, CSV download, preview model, đối chiếu DB nguồn không đổi. 0 page errors.
- Bằng chứng: artifacts/private/browser/report.json, dashboard.png, dashboard.csv (gitignored); log /tmp/rescuelink-browser-checks.log.
- Android: JDK21.0.12.1, SDK36/build-tools36, NDK28.2.13676358 cục bộ .tools. Analyze phát hiện value deprecated, đã dùng initialValue và sửa footer v0.2. Widget tests/build đang chạy.

## Chốt WEB-02/03
- Chromium chạy lại sau kiểm tra diff, bổ sung mất mạng/khôi phục: PASS; API thật, không mock response.
- Kiểm thử nguồn giữ priority ban đầu trong DB sau operator chỉnh; audit đủ 6 events.
- Dashboard build TS/Vite PASS và ảnh browser đã xem. Chuẩn bị commit UI trên binh.

## Điều chỉnh bằng chứng chạy lại browser
- Lượt đầu browser đầy đủ đã PASS, nhưng lượt thêm network dừng trước bước mạng: fixture trùng tên giữa các lần chạy, search trả 2 cards thay vì 1. Ghi “network PASS” ở mốc Chốt trước đó là sớm; chưa tính bằng chứng mạng cho tới khi chạy lại thành công.
- Sửa script đặt địa điểm fixture theo time_ns, không xóa bản ghi cũ. Đang chạy lại.
- Android build thực tế đã PASS: mobile/build/app/outputs/flutter-apk/app-debug.apk; flutter test 3 PASS; analyze No issues. adb devices -l trống, tiêu chí thực địa tiếp tục bị chặn.

## Xác nhận browser tái lập
- Đã đọc kết quả lượt chạy lại: 7 nhóm kiểm tra PASS, bao gồm network loss/recovery, 0 page errors. Report đã cập nhật tại artifacts/private/browser/report.json.
- Fixture dùng time_ns, chạy lại giữ dữ liệu cũ và không bị nhập nhằng search. Đây là bằng chứng mạng thay cho ghi nhận sớm ở checkpoint trước.

## AI fallback khi artifact hỏng
- Tái hiện 4 FAILED: JSON hỏng/thiếu cấu trúc và chiều weights sai trước đây làm preview/ingest lỗi.
- TextClassifier kiểm chiều feature/classes/weights hữu hạn/metadata; classifier bắt lỗi đọc/định dạng để dùng baseline, không log nội dung hay khóa.
- Sau sửa: suite SQLite **47 passed, 1 PG-only skipped**; train/export lần cuối parity270 PASS. Kiểm artifact backend và AI giống byte.
- scripts/verify_postgres.py chuẩn hóa chạy suite trên stack dev, schema test giữ lại, không in URL DB. Sẽ chạy tổng kiểm tra PG sau rebuild API.

## Mốc AND-01: Android build đã kiểm chứng
- Flutter3.47.7/Dart3.13.5; JDK21.0.12.1; AGP9.1.0; Gradle9.3.1; compileSdk36/target35/min26; NDK28.2.13676358. Giữ phiên bản template và overrides, không đổi framework.
- Commit scaffold/wrapper và pubspec.lock; local.properties/keystore/cache/build vẫn gitignored.
- Protocol.kt dùng Base64 chuẩn, P-256 đúng parameters, validation kiểu int/long, giới hạn trước chuyển Int, extra fields, accuracy/timestamp GPS. Đồng bộ android-overrides qua update_mobile.py có backup.
- Tổng kiểm tra cuối: flutter analyze No issues; flutter test **3 PASS**; testDebugUnitTest **4 PASS/0 skipped/0 errors**; flutter build apk --debug **PASS**.
- APK mobile/build/app/outputs/flutter-apk/app-debug.apk: 150974992 bytes; SHA256 c431debcf3999cfe1c8244faac0010160a5044fb67eeee0067ee5f4bb08fb45a. Không commit APK.
- JVM chỉ kiểm chữ ký/hash/schema/TTL/hop, không chứng minh AndroidKeyStore/SQLite/Nearby/GPS. Widget tests giả MethodChannel chỉ kiểm UI/payload/lỗi.
- adb devices -l trống; AND-02/03/04 và E2E-01 bị chặn thiết bị thật. Không tự báo 100%.
- scripts/dev_env.sh đã source kiểm tra Python/Flutter/Java; dùng tools riêng workspace, không yêu cầu sudo hệ thống.
- Sau rebuild API mới: verify_postgres.py **48 PASS**; suite SQLite cuối **47 PASS/1 PG-only skipped**; dashboard TS/Vite build PASS; compileall PASS; health 3 dịch vụ healthy; seed3 retry vẫn duplicate=true.

- Đã thêm docs/DEVICE_ACCEPTANCE.md: phiếu chưa thử, ánh xạ đủ AND-02/03/04/E2E-01, yêu cầu ID/log/video/count và đo pin; không có kết quả giả.

## Bàn giao / checkpoint cuối 2026-10-22
- README, docs/START_HERE.md, ANDROID.md, VERIFICATION.md, ai/README.md phản ánh đúng runtime, lệnh và giới hạn hiện tại. Liên kết local README đã kiểm tra tồn tại.
- scripts/verify_postgres.py chạy được:48 PASS. README có lệnh SQLite, PG, Chromium, AI/simulator, Flutter/JVM/APK và cách chạy/dừng.
- Docker restart riêng db/api/dashboard: so tổng số và SHA256 đầy đủ rows trước/sau; chi tiết /tmp/rescuelink-restart-check.log. Giữ volume và mọi dữ liệu.
- Giữ CRLF của wrapper Windows khi checkout qua .gitattributes; chuẩn hóa blob Git LF, không đổi lệnh wrapper.
- ACCEPTANCE.md:18 đạt,4 bị chặn thiết bị,0 lỗi,0 chưa kiểm tra. Không nghiệm thu100%.
- Dịch vụ đang chạy: rescuelink-dev db/api/dashboard, web http://localhost:18080. Dừng: DASHBOARD_PORT=18080 docker compose -p rescuelink-dev stop; chạy lại up -d, không xóa volume.
- APK cuối và checksum ở README/DEVICE_ACCEPTANCE; không commit build. .env mode0600, ignored; SDK/JDK/Python/cache/artifacts riêng ignored.
- Git chỉ commit trên binh; main vẫn d16f57f. Không push/merge/force/amend/reset/stash/xóa lịch sử. Giữ remote có sẵn, không thay đổi cấu hình remote.
- Commits đã tạo: d19eb1e seed; e0fe0a8 auth; 2e4ad33 PG/health; 4314f3d UI; 39e5e20 browser repeatability; 28f5938 AI fallback; 13bf3b3 Android. Commit bàn giao tiếp theo chứa tài liệu/script tái lập và normalize wrapper.

## Công việc tiếp theo cần điều kiện bên ngoài
1. Kết nối và cho phép thử ít nhất3 Android8+ có Google Play services; adb hiện không có thiết bị. Không cần tài khoản/API trả phí.
2. Chạy docs/DEVICE_ACCEPTANCE.md và FIELD_TEST.md: AND-02 GPS/quyền/SQLite/Keystore; AND-03 pairing/ACK/Nearby/TTL/hop/buffer/ưu tiên; AND-04 retry/mất mạng/nền/pin; E2E-01 A→B→C→backend→AI/dashboard→workflow/audit.
3. Thu CREATED/STORED/RELAY_ACK/SERVER_RECEIVED cùng ID, CSV/audit, phiếu pin và restart. Chỉ cập nhật PASS khi có bằng chứng thực tế; sửa lỗi theo log nếu phát hiện.
4. Không làm lại các phần đã đạt nếu không có thay đổi/nghi vấn mới. Không có cam kết chạy ngầm sau khi phiên kết thúc.

## Kiểm tra Git cuối
- Commit bàn giao:5c29acf. Kiểm diff toàn nhánh phát hiện dòng trống EOF dư ở test_regressions.py; đã bỏ (không đổi hành vi), chạy lại 2 auth regression tests PASS.
- Các commit chỉ ở binh; main d16f57f; không push. Kiểm tra working tree và diff lần cuối sau commit vệ sinh.
