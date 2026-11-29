# Checkpoint RescueLink

## 2026-11-29 — APP REQUEST TRACKING-01

- Thêm `GET /api/v1/auth/app/requests`: bearer app-user, phân trang giới hạn, chỉ trả SOS có `sender_account_id` trùng user; gồm trạng thái điều phối, đội phụ trách, ưu tiên, vị trí và thời điểm nhận.
- Tab **Tài khoản** hiển thị/làm mới trạng thái tiếp nhận, xác minh, phân công, hoàn tất. SOS khách/ngoại tuyến chưa đồng bộ không hiện trong lịch sử máy chủ.
- Kiểm tra: SQLite **51 passed, 1 skipped**; PostgreSQL **52 passed**; Flutter analyze PASS, widget **4 passed**; Kotlin JVM **5 passed**; APK debug build PASS; `git diff --check` PASS.
- Rebuild riêng API `rescuelink-dev`; chưa chạy trên điện thoại thật, không tạo tài khoản/SOS, giữ nguyên volume database.
- APK SHA-256: `6db94a168e6af0f2a33f3113a34f425729ca71268d0785dcd19a4c758f3af9a3`.

## 2026-11-29 — APP LOGIN GATE + LAUNCHER ICON

- Khóa giao diện SOS khi chưa có phiên app-user hợp lệ; đăng nhập/đăng ký là bước đầu tiên và nhận URL API ngay trên màn hình. Logout/hết hạn đưa về gate; native core từ chối tạo SOS nếu phiên hết hạn.
- Thay launcher icon Flutter bằng icon adaptive RescueLink: ghim vị trí nền xanh đậm, dấu cứu trợ màu đỏ.
- Flutter analyze/widget **4 PASS**, Kotlin JVM **5 PASS**, APK debug build PASS. Cài và mở trên Xiaomi 2201117TG qua ADB; session có sẵn được giữ khi `install -r`, không đăng ký tài khoản hoặc gửi SOS.
- APK SHA-256: `087c0188e123df23619382521bea0349c6a0820332df3135d4a0cf549c201e0b`.

## 2026-11-29 — APP USER AUTH-02

- Thêm đăng ký/đăng nhập cho người gửi Android, PBKDF2 trên API, phiên 8 giờ mã hóa AES-GCM bằng Android Keystore; khóa ký thiết bị liên kết với tài khoản. SOS ngoại tuyến/khách vẫn được tạo; account ID chỉ gắn khi có phiên hợp lệ và được ký trong envelope.
- Server từ chối SOS có account ID nếu cặp account/device key chưa liên kết. Bổ sung tab tài khoản, logout, hướng dẫn Android và acceptance.
- Kiểm tra: SQLite **51 passed, 1 PostgreSQL-only skip**; PostgreSQL16 **52 passed** trong schema riêng; Flutter analyze PASS, widget **4 passed**; Kotlin JVM protocol **5 passed**; `git diff --check` PASS.
- Chưa thử đăng ký trên điện thoại thật, browser dashboard account flow hoặc Nearby/E2E; ADB không có Android. Không tạo tài khoản/dữ liệu trong DB chính.
- Hoàn tất rebuild API/dashboard trong `rescuelink-dev`; `db`, `api`, `dashboard` healthy và `/api/health` trả `ok`, `0.2.0`, `DRILL_ONLY`. PostgreSQL volume được giữ nguyên.
- `flutter build apk --debug` PASS: `mobile/build/app/outputs/flutter-apk/app-debug.apk` (SHA-256 `07b1408934d7e87d157bf89a7b379d5fa4496ed2b3113ee6ba9a44c4cf7f540a`). Chưa cài/chạy APK trên thiết bị trong lượt này; ADB hiện không có thiết bị.

## 2026-11-29 — DEMO AUTH-01

- Thêm tài khoản dashboard admin/operator: bootstrap admin một lần bằng `ADMIN_TOKEN`, PBKDF2 password hashes, HMAC bearer session 8 giờ; sau bootstrap token setup không còn quyền API dashboard. Admin tạo tài khoản điều phối; audit ghi tên actor.
- Thêm đăng nhập/khởi tạo admin và quản lý tài khoản vào dashboard; tự đăng xuất khi API trả 401. Cập nhật hướng dẫn vận hành/demo/ngày thi.
- Bổ sung tìm kiếm nội dung/địa điểm và lọc trạng thái toàn bộ dữ liệu trước phân trang.
- Kiểm tra: SQLite suite **50 passed, 1 PostgreSQL-only skip**; PostgreSQL16 suite **51 passed** trong schema test cô lập; test API riêng **24 passed**; dashboard TypeScript/Vite và Compose image build PASS (bundle >500KB warning); Flutter analyze PASS; widget **3 passed**; `git diff --check` PASS.
- Rebuild/restart chỉ API/dashboard của project dev `rescuelink-dev`; `db`, `api`, `dashboard` đều healthy; HTTP health trả `DRILL_ONLY`. Named DB volume giữ nguyên. Không chạy seed hoặc browser account flow vì cần tài khoản do chủ dự án khởi tạo. ADB chỉ thấy Linux; không có Android thật. Gradle JVM test bắt đầu nhưng không hoàn tất trong thời gian lượt này.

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

## Tiếp tục nghiệm thu thiết bị — 2026-10-22 09:30 UTC
- Yêu cầu mới: chưa tạo thêm commit/push/merge. Bắt đầu ở binh/0b7a1d1, working tree sạch; giữ nguyên các phần đã đạt, không chạy lại suite.
- Đã đọc ACCEPTANCE.md, PROGRESS.md, docs/DEVICE_ACCEPTANCE.md và FIELD_TEST.md. Không tìm thấy AGENTS.md ở workspace hoặc các thư mục cha đã kiểm tra.
- APK tồn tại, 150974992 bytes, checksum vẫn c431debcf3999cfe1c8244faac0010160a5044fb67eeee0067ee5f4bb08fb45a; aapt xác nhận package vn.edu.rescuelink.rescue_link, version0.2.0/code2, min26/target35.
- ADB trong sandbox không mở được socket; đã chạy lại ngoài sandbox theo quyền được cấp: `List of devices attached` trống. Không được kết luận thiết bị đã thử.
- Chỉ kiểm tra điều kiện cần: host /api/health ok0.2.0 DRILL_ONLY, db/api/dashboard healthy. IP LAN hiện tại192.168.1.54 trên Wi-Fi; gateway dự kiến http://192.168.1.54:18080. Chưa kiểm tra kết nối từ điện thoại.
- Thư mục bằng chứng riêng: artifacts/private/field/20261022T093021Z/; session.json ghi APK/phiên/roles chưa gán, cases.csv và battery_runs.csv chỉ header, không có kết quả giả. Không lưu token.
- Đã yêu cầu thao tác vật lý ngắn: cắm cáp dữ liệu, mở khóa/bật USB debugging/xác nhận RSA; nếu VM thì gắn USB vào VM. Đang chờ số máy đã kết nối để tự đọc ADB, gán A/B/C và cài bằng install -r (không uninstall/clear data).
- AND-02/03/04/E2E-01 vẫn bị chặn. Pin cần các ca60 phút × ít nhất3 lần theo FIELD_TEST; không đo khi cắm sạc và không thay bằng emulator/JVM.
- Kiểm chữ ký APK bằng apksigner với JDK cục bộ: PASS; APK debuggable. Log APK/ADB nằm trong thư mục bằng chứng riêng, ADB lần kiểm tra tiếp vẫn trống. Không sửa mã nguồn hoặc build lại.

## Gateway VM ↔ Android — 2026-11-28
- Thêm nút **Kiểm tra máy chủ** trên app; gọi `/api/health` với timeout 5 giây, yêu cầu API đúng `DRILL_ONLY`, không gửi SOS và không gửi DRILL_KEY. Cập nhật hướng dẫn VM/LAN.
- Sửa bỏ widget test Flutter template bị bỏ sót (tham chiếu lớp `MyApp` và bộ đếm Flutter mẫu). `flutter analyze`: No issues found.
- Android APK build mới: `assembleDebug` PASS, 150977006 bytes, SHA256 `deee82d929a730f6f9c09048dd8a2086c48ea1b78b99e0a6b687dcf678d5f4d0`.
- API gateway cục bộ trả `ok`, version `0.2.0`, `DRILL_ONLY`; IP LAN hiện tại `192.168.1.54`, cổng `18080`.
- ADB ngoài sandbox khởi động được nhưng danh sách thiết bị trống; chưa cài APK/kiểm thử radio/GPS trên máy thật. Cần cắm và xác nhận USB debugging để tiếp tục AND-02/03/04/E2E-01.
- Cập nhật ngay sau đó: Xiaomi 2201117TG xuất hiện trong ADB; `adb install -r` thành công, app mở foreground. `ping 192.168.1.54` từ điện thoại PASS; UI health-check hiển thị `Kết nối máy chủ OK · v0.2.0 · DRILL_ONLY`. Chưa gửi SOS hoặc thử GPS/Nearby. Phiếu `DEVICE_ACCEPTANCE.md` phản ánh phạm vi này.
- Nghiệm thu tiếp: quyền vị trí trên Xiaomi đã granted; thao tác Lấy vị trí GPS trả về fix thật với accuracy hiển thị 100 m (không lưu tọa độ trong log/tài liệu). Chưa tạo SOS. Điện thoại khóa màn hình trước bước lưu local; đang chờ mở khóa để force-stop/reopen và xác nhận SQLite. Pin 21% và đang sạc nên không đo pin.

## AI, database và hướng dẫn chạy — 2026-11-28
- Dashboard: bổ sung phân bố điểm P1/P2/P3 cho preview và incident, tách nhãn văn bản khỏi ưu tiên gợi ý sau safety rules; panel model hiện version, algorithm, số features/split, Macro-F1/Recall P1 so với keyword baseline, data hash và cảnh báo synthetic/uncalibrated.
- API: thêm admin-only `GET /api/v1/triage/info`; preview giờ trả `class_scores`. Live API trả metadata (train162/validation54/test54; test synthetic Macro-F1 0.7593; P1 recall0.6111; baseline Macro-F1 0.4252; P1 recall0.1667) và phân loại mẫu diễn tập P1 score0.8012. Preview không ghi DB.
- Model AI hiện hành tái huấn luyện riêng vào `/tmp/rescuelink-ai-review`: parity270 PASS; backend model khác byte trước đó nên đã đồng bộ model hiện hành và evaluation sang `backend/models/`; artifact và report có cùng dataset hash. Compose mount 2 file model/report read-only và hỗ trợ override candidate qua `TRIAGE_MODEL_FILE`/`TRIAGE_EVALUATION_FILE`.
- Compose rebuild API/dashboard thành công; Postgres container giữ nguyên volume. `npm run build` PASS; `python -m compileall -q backend/app` PASS. Không chạy pytest/bộ test trong lượt này.
- Thêm `docs/AI_GUIDE.md`, `docs/DATABASE.md`, cập nhật README/START_HERE/ai README. Hướng dẫn có lệnh train, preview, truy vấn PostgreSQL và giữ volume.
- Laptop dev VM: API `/api/health` và 3 container (`db`, `api`, `dashboard`) healthy. Seed mặc định là replay duplicate; tạo batch mới `artifacts/private/ai-demo-20261128.json`, 3 SOS nhận 201 và hiện có `ai.class_scores` trong PostgreSQL (tổng DB 108). Đây là dữ liệu diễn tập, không phải SOS từ điện thoại.

## Tiếp tục hoàn thiện — 2026-11-28
- Kiểm tra lại Docker: `rescuelink-dev-db`, `api`, `dashboard` healthy; HTTP `127.0.0.1:18080/api/health` trả `ok`, `0.2.0`, `DRILL_ONLY`. Không chỉnh/xóa volume Postgres.
- ADB ở lần kiểm tra này không thấy thiết bị. Không restart app hoặc đọc nội dung SOS trên điện thoại. Hồ sơ nghiệm thu ghi nhận hộp tin từng hiển thị một SOS cục bộ, nhưng chưa kiểm chứng ID/restart; không tính là PASS.
- Cập nhật `ACCEPTANCE.md`, `README.md`, `docs/DEVICE_ACCEPTANCE.md`, `docs/ANDROID.md` để thống nhất bản APK mới, GPS/health đã xác nhận và các giới hạn Android còn lại.
