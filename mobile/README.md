# RescueLink Android v0.2

Flutter UI + native Kotlin core, minSdk 26, targetSdk 35, compileSdk theo Flutter.
Khung Android đã được tạo và kiểm chứng với Flutter 3.47.7, Dart 3.13.5,
AGP 9.1.0, Gradle 9.3.1, JDK 21, SDK 36, NDK 28.2.13676358.

Từ gốc repository trên máy Ubuntu đã chuẩn bị:

```bash
source scripts/dev_env.sh
cd mobile
flutter pub get
flutter analyze
flutter test
./android/gradlew -p android testDebugUnitTest
flutter build apk --debug
```

APK: `build/app/outputs/flutter-apk/app-debug.apk` (HTTP LAN chỉ dành cho diễn tập).
Không có thiết bị trong phiên kiểm chứng; xem `../docs/FIELD_TEST.md` và
`../ACCEPTANCE.md` trước khi kết luận GPS/Nearby/SQLite/relay/pin hoạt động.
Widget tests dùng MethodChannel giả cho hợp đồng UI. JVM tests kiểm crypto/schema,
không thay thế Keystore, database hoặc radio trên Android thật.

`android-overrides/app` là nguồn tùy chỉnh. Khi sửa Kotlin/manifest/build config,
cập nhật tại overrides rồi chạy `python scripts/update_mobile.py` từ gốc;
script backup app cũ, giữ wrapper/settings. Nếu chưa có `android`, mới dùng
`bootstrap_mobile.py`; script không ghi đè khung hiện có.

Tài liệu chạy: `../docs/ANDROID.md`, `../README.md`.
