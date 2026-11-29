# Phiếu nghiệm thu thiết bị — chưa thực hiện

Trạng thái 2026-11-28: Xiaomi 2201117TG kết nối ADB và đã cài APK; chỉ kiểm tra mở app và health gateway. Các bài radio/GPS/E2E vẫn chưa thực hiện; cần 3 Android.
Không điền PASS từ APK, JVM, widget tests hoặc simulator.
APK đã build: `mobile/build/app/outputs/flutter-apk/app-debug.apk`.
SHA256 APK mới build ngày 2026-11-28: `deee82d929a730f6f9c09048dd8a2086c48ea1b78b99e0a6b687dcf678d5f4d0`.

## Kết quả kết nối 2026-11-28

- Thiết bị: Xiaomi 2201117TG, Android package `vn.edu.rescuelink.rescue_link`, version `0.2.0` / code `2`.
- Cài cập nhật bằng `adb install -r`: Success; app mở và hiển thị màn hình chính.
- Điện thoại ping được VM `192.168.1.54`; trong app, **Kiểm tra máy chủ** trả `Kết nối máy chủ OK · v0.2.0 · DRILL_ONLY`.
- Quyền vị trí đã được cấp; **Lấy vị trí GPS** trả tọa độ với sai số hiển thị 100 m. Không ghi lại tọa độ vì là vị trí thiết bị.
- Khi quan sát phiên app sau đó, hộp tin có một SOS đang lưu cục bộ. Nội dung/ID không được ghi lại; không xác định ai tạo và không dùng làm kết quả nghiệm thu có kiểm soát. Chưa xác nhận SQLite sau restart, upload, Nearby, pin hoặc A→B→C.
- Lần tiếp tục 2026-11-28: ADB không thấy thiết bị, nên không restart app và không đọc/đụng vào dữ liệu trên điện thoại.

## Chuẩn bị

Cần 3 Android 8+ có Google Play services, USB debugging được chủ thiết bị cho phép,
Bluetooth/Wi-Fi/vị trí hoạt động. Ghi model/Android/Play services/battery policy,
APK checksum, thời gian UTC/clock skew và mã phiên. Không dùng dữ liệu cá nhân thật.
Backend diễn tập đang chạy cổng 18080; dùng IP LAN Ubuntu, không dùng localhost
trên điện thoại. ADMIN_TOKEN chỉ ở dashboard; DRILL_KEY chỉ ở gateway C.
Theo `FIELD_TEST.md` để ghi số lần lặp, khoảng cách, deadline và pin.

## Kịch bản và bằng chứng bắt buộc

| Tiêu chí | Thao tác / điều kiện đạt | Bằng chứng cần lưu | Kết quả thực tế |
|---|---|---|---|
| AND-02 tạo/lưu | A không có Internet, tạo SOS đủ text/vị trí/số người/needs/priority | ID, ảnh hộp tin và CREATED log; không quay token | Chưa thử |
| AND-02 GPS/quyền | Từ chối quyền rồi cấp quyền; lấy vị trí mới/cũ và sai số; vẫn nhập mô tả khi không fix | Model, permission state, timestamp/accuracy và kết quả | Chưa thử |
| AND-02 persistence | Force-stop A sau lưu, mở lại: đúng ID/nội dung còn; relay chỉ bật theo người dùng | Video và ID trước/sau | Chưa thử |
| AND-03 pairing | A/B offline, so mã trên cả hai; từ chối mã không khớp không truyền DATA | Video 2 máy, CONNECTED/SEND_ATTEMPT log | Chưa thử |
| AND-03 A→B | B lưu bền vững trước STORED_ACK; retry không tạo bản trùng | STORED B, RELAY_ACK A; mở lại B vẫn có ID | Chưa thử |
| AND-03 B→C | Tắt relay A/rời phạm vi; B gặp C, C có cùng ID và hop=2 | Log A/B/C theo cùng ID | Chưa thử |
| AND-03 TTL/hop/buffer | Kiểm biên TTL/hop và hàng đợi 5:3:1/buffer bằng bản test có kiểm soát; không sửa gói đã ký để giả test hợp lệ | Cấu hình, ID/priority/hop/expiry, log và kết quả thực tế | Chưa thử |
| AND-04 gateway | C sai key/mất mạng giữ tin; sửa key/khôi phục mạng retry đúng receipt ID rồi mới mark uploaded | HTTP/error + SERVER_RECEIVED và backend received_at_ms | Chưa thử |
| AND-04 nền/pin | Khóa màn hình và các ca baseline/scanning/relay theo FIELD_TEST; ghi cả thất bại | field_runs.csv, pin đầu/cuối/thời gian/rotation logs | Chưa thử |
| E2E-01 backend/dashboard | Dashboard cùng ID, model_version; operator VERIFIED→ASSIGNED→RESOLVED; priority có lý do; audit đúng | CSV, audit, ảnh UI và log C | Chưa thử |
| E2E-01 retry/restart | Retry cùng ID đúng một incident; restart app/dịch vụ vẫn còn; thông báo đúng mức ACK | Count/ID/audit trước/sau và video | Chưa thử |

Lưu log A/B/C ngoài Git ở `artifacts/private/field/<ma-phien>/`.
Dùng `python scripts/evaluate_logs.py A.jsonl B.jsonl C.jsonl --out field-evaluation.json`.
Đối chiếu tất cả CREATED với phiếu trước khi tính delivery ratio. Script không
thay phép đo pin/radio và receipt không có nghĩa đội cứu hộ đã tới.
Chỉ chuyển trạng thái ACCEPTANCE.md khi đã đọc bằng chứng thực tế tương ứng.
