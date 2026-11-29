# Bắt đầu với RescueLink trên Ubuntu

Đọc `README.md` ở gốc và `ACCEPTANCE.md` trước. Nhánh làm việc là `binh`;
không cần git init, không merge/push để chạy cục bộ.
Hướng dẫn riêng: [database](DATABASE.md), [AI phân loại](AI_GUIDE.md), [Android](ANDROID.md).

## Máy Ubuntu hiện tại

Từ `~/rescue-link`:

```bash
source scripts/dev_env.sh
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev up -d --build
curl http://localhost:18080/api/health
python scripts/seed_demo.py --url http://localhost:18080
```

Web: http://localhost:18080. Lần đầu khởi tạo admin bằng ADMIN_TOKEN trong `.env`; sau đó đăng nhập bằng tài khoản riêng. Admin tạo tài khoản điều phối trong mục **Quản lý tài khoản**.
DRILL_KEY chỉ nhập ở gateway. Không chụp/in token trong báo cáo.
8080 đang thuộc dịch vụ khác, không dừng dịch vụ đó.

Dừng RescueLink, giữ DB:

```bash
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev stop
```

Chạy lại bằng lệnh `up -d`. Không dùng `down -v`. Máy mới xem phần môi trường/cài đặt
trong README; `.tools/` chỉ tồn tại cục bộ, không được commit.

## Kiểm thử

```bash
PYTHONPATH=backend python -m pytest backend/tests simulation/test_dtn.py scripts/test_mobile_config.py scripts/test_seed_demo.py -q
python scripts/verify_postgres.py
npm --prefix dashboard ci
npm --prefix dashboard run build
python scripts/verify_dashboard.py --url http://localhost:18080
```

Browser cần `scripts/requirements-browser.txt` và Chromium Playwright theo README.
Kịch bản tạo dữ liệu diễn tập và giữ lại trong DB dev; không chạy vào production.
Test PostgreSQL dùng schema độc lập, không xóa dữ liệu.

## Android

Scaffold đã có, không bootstrap lại:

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

APK `mobile/build/app/outputs/flutter-apk/app-debug.apk` tính từ gốc.
Chưa có điện thoại trong phiên kiểm chứng. Chỉ cài/chạy khi chủ thiết bị cho phép.
Cần3 Android có Play services để thực hiện `docs/DEVICE_ACCEPTANCE.md`.

Nếu dùng Windows với Flutter/Android Studio đã cài: PowerShell tại gốc,
`python scripts\update_mobile.py` khi cần đồng bộ overrides, rồi `cd mobile`,
`flutter pub get`, `flutter analyze`, `flutter test`, `flutter build apk --debug`.
Gradle wrapper Windows: `android\gradlew.bat -p android testDebugUnitTest`.
Không dùng scripts/dev_env.sh trong PowerShell. Không hạ NDK/AGP tùy tiện khi lỗi.

Điện thoại gateway dùng IP LAN Ubuntu và cổng18080; localhost là chính điện thoại.
Debug cho HTTP LAN, release cần HTTPS. Cấu hình USB/permissions/GPS/Nearby:
`ANDROID.md`. Đo radio/pin và log: `FIELD_TEST.md`, `DEVICE_ACCEPTANCE.md`.

## Tiếp tục phần còn lại

`PROGRESS.md` ghi commit, dịch vụ, lệnh và checkpoint. Một máy Xiaomi đã xác minh
GPS và API health; SQLite sau restart, upload SOS, Nearby, pin và A→B→C còn phải thử.
Cần ba máy thật cho luồng nhiều hop. Không suy kết quả radio từ APK hay simulator.
