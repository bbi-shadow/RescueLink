# Kịch bản demo RescueLink (môi trường diễn tập)

Tài liệu này giúp trình bày MVP trong buổi demo. Chỉ dùng môi trường dev và dữ liệu diễn tập; không nhập thông tin cá nhân, không gọi lực lượng cứu hộ thật.

## Trước buổi demo

1. Từ thư mục gốc, nạp công cụ cục bộ rồi khởi động stack dev:

   ```bash
   source scripts/dev_env.sh
   DASHBOARD_PORT=18080 docker compose -p rescuelink-dev up -d
   docker compose -p rescuelink-dev ps
   curl http://localhost:18080/api/health
   ```

   Chỉ tiếp tục khi `db`, `api`, `dashboard` healthy và health trả `mode: DRILL_ONLY`.
2. Mở dashboard tại `http://localhost:18080`. Lần đầu chọn **Khởi tạo admin**, nhập `ADMIN_TOKEN` từ `.env` và tạo mật khẩu ít nhất 12 ký tự. Các lần sau đăng nhập bằng username/mật khẩu. Không chụp màn hình hoặc đưa token vào slide.
   Tài khoản admin có thể tạo tài khoản **Điều phối viên** trong mục **Quản lý tài khoản**. Mật khẩu chỉ hiển thị lúc người quản trị nhập; gửi cho người dùng qua kênh riêng.
3. Trên Android, dùng APK debug đã chuẩn bị. Ở tab **Tiếp sức**, đặt URL thành `http://IP_LAN_MAY_CHU:18080`, nhập `DRILL_KEY`, lưu rồi bấm **Kiểm tra máy chủ**. Health check không gửi SOS. Mở tab **Tài khoản** để đăng ký/đăng nhập người gửi; tài khoản này khác tài khoản dashboard. Đăng nhập cần kết nối tới API.
4. Nếu không có ba điện thoại, trình bày luồng server/dashboard bằng dữ liệu demo có nhãn diễn tập. Seed không chứng minh Nearby hoặc truyền SOS từ điện thoại.

## Luồng trình bày gợi ý

1. **Tạo tin trên Android:** nhập mô tả diễn tập, vị trí dạng chữ, số người và nhu cầu; GPS là tùy chọn. Nêu rõ màn hình xác nhận tin đã lưu trên điện thoại, chưa phải trung tâm nhận.
   Khi đã đăng nhập, SOS chứa account ID đã ký và server kiểm tra khóa thiết bị đã được liên kết; khi ngoại tuyến hoặc đăng xuất, SOS vẫn tạo được nhưng không gắn account ID.
2. **Tiếp sức (nếu có thiết bị):** bật relay do người dùng chủ động; so mã trên hai điện thoại trước khi chấp nhận. `STORED_ACK` chỉ xác nhận peer đã lưu bền vững.
3. **Gateway:** đồng bộ bằng URL LAN và DRILL_KEY. Chỉ trạng thái `Server đã nhận` kèm receipt khớp ID mới chứng minh API nhận packet.
4. **Dashboard:** tìm SOS trên toàn bộ tập kết quả, lọc trạng thái, mở chi tiết, xem GPS/AI/audit. Chọn **Xác nhận đã kiểm tra**, nhập đội khi phân công, rồi hoàn tất. Chỉnh priority cần lý do.
5. **AI:** thử nội dung trong mục phân loại. Giải thích đây là gợi ý từ dữ liệu tổng hợp; operator chịu trách nhiệm xác minh và quyết định.

Nếu cần tạo bản ghi server để diễn tập dashboard, dùng `python scripts/seed_demo.py --url http://localhost:18080`. Script tạo packet ký số trong kho riêng và hỗ trợ replay idempotent. Đây là fixture diễn tập qua HTTP, không phải bài kiểm tra điện thoại/Nearby. Chạy seed sẽ thêm dữ liệu vào **database dev**; không chạy nếu chưa xác nhận đúng Compose project.

## Câu hỏi thường gặp

- **Có phải ứng dụng cứu hộ production không?** Không. Đây là MVP nghiên cứu, có dấu DIỄN TẬP; không dispatch hoặc liên hệ đơn vị cứu hộ.
- **Nếu mất Internet thì sao?** Tạo/lưu SOS cục bộ được; chuyển tiếp cần các thiết bị gặp nhau qua Nearby. Khi có gateway và mạng LAN/Internet tới server mới upload được.
- **Mã hóa thế nào?** Packet có hash và chữ ký ECDSA để phát hiện sửa đổi/kiểm tra khóa ký; body/GPS chưa mã hóa đầu cuối và relay đọc được.
- **AI chính xác đến đâu?** Test ghi nhận dùng 270 câu tổng hợp; điểm chưa hiệu chuẩn và recall P1 còn hạn chế. Chỉ dùng tham khảo, mọi quyết định quan trọng cần người xác nhận.
- **Đã kiểm thử A→B→C chưa?** Chưa có bằng chứng nghiệm thu nhiều máy; build, simulator và unit test không thay thế kiểm thử radio trên ít nhất ba Android thật.

## Kết thúc

Đóng app/relay từ giao diện. Dừng dịch vụ dev nhưng giữ dữ liệu:

```bash
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev stop
```

Không dùng `down -v`. Không chạy seed/test vào server hoặc volume chưa xác nhận là dev.
