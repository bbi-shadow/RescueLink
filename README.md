# RescueLink v0.2 — MVP nghiên cứu

Hệ thống diễn tập hỗ trợ cứu hộ: **Flutter Android/Kotlin + Nearby + SQLite → gateway → FastAPI/PostgreSQL + TF-IDF/Logistic Regression → React/MapLibre**. Giữ kiến trúc hiện có; AI chỉ gợi ý, người trực quyết định.

App Android yêu cầu đăng ký/đăng nhập trước khi sử dụng; URL API được nhập ngay trên màn hình đăng nhập. SOS đã gửi gắn account ID trong chữ ký. Tab tài khoản tải lịch sử SOS của chính người dùng và trạng thái tiếp nhận/xác minh/phân công/hoàn tất, có phân trang. SOS có thể tạo/lưu ngoại tuyến khi phiên đăng nhập 8 giờ còn hạn. Đây là chức năng diễn tập; HTTP LAN không bảo vệ mật khẩu khỏi người nghe lén.

Kiểm chứng thiết bị 2026-11-28: APK cài/mở trên Xiaomi 2201117TG; GPS thật trả fix khoảng 100 m; điện thoại kết nối health API VM thành công. Một SOS cục bộ xuất hiện trong hộp tin khi quan sát sau đó, chưa kiểm tra sau restart và không dùng làm nghiệm thu có kiểm soát. **Chưa nghiệm thu Nearby nhiều hop, SQLite sau restart, upload SOS và pin; cần thêm 2 Android cho luồng A→B→C.** Xem [ACCEPTANCE.md](ACCEPTANCE.md), [PROGRESS.md](PROGRESS.md), [phiếu thiết bị](docs/DEVICE_ACCEPTANCE.md).

## Môi trường

- Python 3.12 (phiên này 3.12.15), dependencies trong `backend/requirements.txt`, AI trong `ai/requirements.txt`.
- Node 22+ (host đã kiểm chứng 24.22.0; Docker dùng 22), npm theo `dashboard/package-lock.json`.
- Docker Compose v2, PostgreSQL 16. Docker không publish cổng DB; web proxy `/api` qua nginx.
- Android đã build bằng Flutter 3.47.7 / Dart 3.13.5, JDK 21.0.12.1, AGP 9.1.0, Gradle 9.3.1, SDK 36, build-tools 36.0.0, NDK 28.2.13676358. App minSdk26, targetSdk35, compileSdk theo Flutter. JDK chỉ phục vụ Gradle.

Máy Ubuntu hiện tại có SDK/runtime riêng ở `.tools/` (không commit). Từ gốc repository:

```bash
source scripts/dev_env.sh
```

Script ưu tiên công cụ cục bộ nếu có, không cài hoặc đổi công cụ hệ thống. Máy mới cần chuẩn bị Python3.12/Node/Docker và Flutter/Android SDK tương ứng; `.tools/` không đi kèm Git.

## Cài đặt và cấu hình

Máy mới, từ gốc repository:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt -r ai/requirements.txt
npm --prefix dashboard ci
python scripts/setup.py
```

`setup.py` tạo `.env` ngẫu nhiên, mode0600, không ghi đè file đã có. `.env.example` chỉ chứa placeholder. Không commit `.env`, packet riêng, keystore hay token. Lần đầu vào dashboard, chọn **Khởi tạo admin**, nhập ADMIN_TOKEN và tạo tài khoản (mật khẩu tối thiểu 12 ký tự). Sau đó đăng nhập bằng tài khoản cá nhân; ADMIN_TOKEN không còn truy cập API dashboard. DRILL_KEY dùng gateway; không đổi mật khẩu PostgreSQL của volume đã tồn tại tùy tiện.

## Chạy, dừng, chạy lại trên Ubuntu hiện tại

Cổng8080 đang thuộc dịch vụ khác; RescueLink dùng **18080**, Compose project **rescuelink-dev**, volume **rescuelink-dev_rescue_db** riêng:

```bash
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev up -d --build
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev ps
curl http://localhost:18080/api/health
```

Mở **http://localhost:18080**. Lần đầu chọn **Khởi tạo admin** với ADMIN_TOKEN từ cấu hình cục bộ; các lần sau dùng tên đăng nhập/mật khẩu. Gateway điện thoại dùng `http://IP_LAN_UBUNTU:18080`, không thêm `/api`, không dùng localhost trên điện thoại. HTTP LAN chỉ dành cho diễn tập debug; release cần HTTPS hợp lệ.

```bash
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev stop
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev up -d
```

`stop` giữ DB; không dùng `down -v`. Đọc log: `docker compose -p rescuelink-dev logs --tail=100 api dashboard`. API và dashboard có healthcheck qua DB; dashboard đợi API healthy. Không dùng project/volume của hệ thống khác để test.

Không Docker: `python scripts/dev_api.py` chạy API loopback8000 với SQLite `dev-rescue.db`; terminal khác `npm --prefix dashboard run dev` (Vite proxy, mặc định5173). Dừng bằng Ctrl+C. Kiểm tra SQLite không thay bằng chứng PostgreSQL.

## Dữ liệu demo và luồng điều phối

```bash
python scripts/seed_demo.py --url http://localhost:18080
```

Seed tạo3 gói đã ký trong `artifacts/private/demo-packets.json` và gửi lên server. Chạy lại dùng đúng bytes/ID, trả `duplicate=true`; không thêm incident/audit. Có test partial upload và restart. Chọn `--state artifacts/private/buoi-moi.json` để tạo batch của buổi mới; không xóa batch cũ. Gói hết TTL chưa từng được nhận sẽ bị từ chối; script không sửa chữ ký để lách TTL.

Demo server: đăng nhập → tìm SOS trên toàn bộ dữ liệu → xem AI/nguồn/GPS → xác minh → nhập đội và phân công → điều chỉnh priority kèm lý do nếu cần → hoàn tất → xem audit và CSV. Nội dung có chữ ký không bị sửa; priority điều phối là cột riêng. Sai version trả409 và yêu cầu tải lại. Polling5s không xóa lỗi thao tác. Có phân trang; thống kê toàn DB; CSV tối đa10.000. Nền OSM là tùy chọn cần Internet, bản đồ tọa độ vẫn có thể hiển thị khi không bật tile.

Seed là dữ liệu HTTP diễn tập, **không phải SOS đã truyền qua Nearby**. Luồng sản phẩm A offline→B→C gateway→API→dashboard/audit và biểu mẫu đo ở [FIELD_TEST](docs/FIELD_TEST.md), [DEVICE_ACCEPTANCE](docs/DEVICE_ACCEPTANCE.md).

## Kiểm thử và tái lập

Tài liệu chạy riêng cho [database](docs/DATABASE.md), [AI phân loại](docs/AI_GUIDE.md) và [kịch bản demo/ngày thi](docs/EXAM_DEMO.md). Giao diện điều phối có mục **Phân loại SOS bằng AI** để thử câu, xem điểm P1/P2/P3 và chỉ số dataset/model.

```bash
PYTHONPATH=backend python -m pytest backend/tests simulation/test_dtn.py scripts/test_mobile_config.py scripts/test_seed_demo.py -q
python scripts/verify_postgres.py --project rescuelink-dev
npm --prefix dashboard run build
python ai/train.py --out /tmp/rescuelink-ai-validation
python simulation/dtn.py --nodes 30 --seeds 10 --out /tmp/rescuelink-sim
```

`verify_postgres.py` cần stack phát triển đang chạy và quyền Docker; mỗi test dùng schema mới, giữ lại bằng chứng, không drop/truncate DB. Credentials chỉ mở rộng bên trong container. Mặc định pytest local dùng SQLite; test quota đồng thời PG được skip rõ ràng.

Browser thật (cần bộ dependencies Python backend ở trên):

```bash
python -m pip install -r scripts/requirements-browser.txt
python -m playwright install chromium
python scripts/verify_dashboard.py --url http://localhost:18080
```

Script yêu cầu username/password tài khoản dashboard (prompt ẩn mật khẩu hoặc dùng biến môi trường `RESCUELINK_TEST_USERNAME`/`RESCUELINK_TEST_PASSWORD`), tạo fixture diễn tập trong DB dev để đủ hai trang, không xóa bản ghi cũ và không mock API. Kiểm đăng nhập sai/đúng, paging, search/filter/empty, map/heatmap, conflict người trực thứ2, workflow, priority/audit, CSV, AI và mất mạng/khôi phục. Ảnh/report/CSV ở `artifacts/private/browser/`, không commit. Khi dùng SDK Chromium cục bộ phiên này, `source scripts/dev_env.sh` đã đặt đường dẫn tải browser.

Kết quả cuối đã đọc trong phiên:

| Kiểm tra | Kết quả |
|---|---|
| Python/SQLite (2026-11-29) | 51 PASS, 1 test PG-only skip |
| Python/PostgreSQL16 (2026-11-29) | 52 PASS trong schema test riêng, gồm app-user login/device binding, query search/filter, quota40 ingest đồng thời và12 duplicate retry |
| Dashboard TypeScript/Vite + Docker image | PASS; warning bundle >500KB |
| Chromium + API/PostgreSQL thật | Có 7 nhóm kết quả lịch sử; browser account flow mới chưa chạy |
| AI train/export | Parity270 mẫu; split162/54/54; test tổng hợp macro-F1=0.7592838196286472 |
| Simulator | 7 test trong suite PASS; nodes30/seeds10 chạy hai lần có CSV giống nhau |
| Flutter analyze / widget | Không issue / 3 PASS |
| Kotlin JVM protocol | 5 PASS, gồm signed app account ID; không test Keystore/radio trên thiết bị |
| APK debug | Build PASS |

Có warning deprecated từ Starlette/AnyIO và Gradle; không tắt test để bỏ qua. CI chưa được chạy trên GitHub trong phiên này.

## Android

Scaffold Android và wrapper đã được đưa vào Git. Từ gốc:

```bash
source scripts/dev_env.sh
cd mobile
flutter pub get
flutter analyze
flutter test
./android/gradlew -p android testDebugUnitTest
flutter build apk --debug
flutter devices
```

APK build lại ngày 2026-11-28: **`mobile/build/app/outputs/flutter-apk/app-debug.apk`** (150977006 bytes).
SHA256: `deee82d929a730f6f9c09048dd8a2086c48ea1b78b99e0a6b687dcf678d5f4d0`.
Không commit APK. Bản debug lớn vì chứa nhiều ABI và runtime debug; chưa phải release để công bố.

Chỉ khi có thiết bị và được chủ thiết bị cho phép: `flutter run -d DEVICE_ID`. Quyền, ghép nối/so mã, GPS, LAN và đo pin: [ANDROID](docs/ANDROID.md). JVM test chỉ kiểm crypto/schema/TTL/hop; widget tests giả MethodChannel chỉ kiểm UI/payload/lỗi. Chúng không chứng minh Keystore/SQLite/Nearby/GPS thật.

Kotlin/manifest/build tùy chỉnh nằm trong `mobile/android-overrides/app`; sau sửa chạy `python scripts/update_mobile.py` từ gốc để backup rồi đồng bộ vào scaffold. Chỉ dùng `bootstrap_mobile.py` nếu chưa có `mobile/android`; không chạy lại trên khung đã tồn tại.

## Giới hạn MVP

- ADB không thấy thiết bị ở lần kiểm tra tiếp tục 2026-11-28. GPS đã có một lần lấy fix thật, nhưng persistence sau restart, radio nhiều hop, foreground/pin và E2E điện thoại **chưa nghiệm thu**. Cần ít nhất3 Android8+ có Google Play services để hoàn thành phiếu.
- Android là bounded Epidemic + hàng đợi5:3:1; Spray-and-Wait chỉ simulator. Không suy hiệu quả radio/pin từ mô phỏng.
- NLP từ270 câu tổng hợp, test54 câu: macro-F1~0.7593, recallP1~0.6111; score chưa calibrated. Không tự dispatch hoặc khẳng định độ tin cậy cứu hộ thật. Artifact hỏng/không đọc được dùng rules fallback; thay file model cần restart API để xóa cache.
- Chưa E2EE; relay đọc body/GPS. Chữ ký chứng minh khóa, không chứng minh người thật. Hop metadata chưa chống peer cố tình giảm hop. Receipt server chưa ký/gossip.
- Dashboard hiện có tài khoản admin/operator; mật khẩu PBKDF2, phiên ký HMAC hết hạn sau 8 giờ, ADMIN_TOKEN bị khóa khỏi API dashboard sau bootstrap. Chưa có đặt lại mật khẩu, MFA, giới hạn thử mật khẩu riêng hay triển khai HTTPS; SQLite development không bảo đảm quota đồng thời như PostgreSQL.
- Foreground service bật bởi người dùng, không tự phục hồi force-stop/reboot; buffer1000 không tự xóa own SOS; TTL phụ thuộc đồng hồ. Cần đo thực địa theo từng hãng.
- Ảnh/audio/CV/PhoBERT, iOS/BLE Mesh chuẩn, routing đường, quản lý kho và production deployment ngoài MVP theo [BACKLOG](docs/BACKLOG.md).

Không push, merge vào main hay phát hành công khai trong phiên. Git làm việc trên nhánh `binh`; lịch sử giữ nguyên từ `d16f57f`.
