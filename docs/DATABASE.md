# Database và cách xem dữ liệu RescueLink

## PostgreSQL cho hệ thống Docker

Compose chạy PostgreSQL 16 và lưu dữ liệu trong named volume. Với project dev `rescuelink-dev`, volume là `rescuelink-dev_rescue_db`. Database không publish cổng ra host; API kết nối nội bộ qua Compose network. Không dùng `down -v` hoặc xóa volume nếu cần giữ dữ liệu.

Khởi động từ repo root:

```bash
source scripts/dev_env.sh
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev up -d --build
docker compose -p rescuelink-dev ps
curl http://localhost:18080/api/health
```

Liệt kê bảng và xem số lượng/tình trạng incident:

```bash
docker compose -p rescuelink-dev exec db psql -U rescuelink -d rescuelink -c '\dt'
docker compose -p rescuelink-dev exec db psql -U rescuelink -d rescuelink -c 'SELECT status, priority, count(*) FROM incidents GROUP BY status, priority ORDER BY status, priority;'
```

Xem schema ứng dụng: `backend/app/database.py`. `incidents` lưu Message ID, Incident ID, nội dung ký nguyên bản, bản envelope, vị trí, mức ưu tiên điều phối, trạng thái, version và kết quả AI JSON. `audit_events` lưu nhận tin, chuyển trạng thái và lý do đổi ưu tiên. `message_id` là khóa chính; `incident_id` là unique. Danh sách API không trả khóa/token.

Dashboard xem hồ sơ qua API; CSV tải tối đa 10.000 dòng. Không chạy truy vấn ghi trực tiếp để sửa trạng thái vì sẽ bỏ qua kiểm version và audit. Dùng API operator để workflow.

## SQLite chỉ dành cho development local

`python scripts/dev_api.py` mặc định tạo `dev-rescue.db` tại repo root. Đây là tiện ích dev; quota đồng thời và hành vi multi-worker không tương đương PostgreSQL. Giữ file này như dữ liệu local; xóa hoặc thay DB chỉ khi chủ dữ liệu yêu cầu.

## Bảo toàn dữ liệu

- `docker compose stop` dừng dịch vụ nhưng giữ volume.
- Chạy lại bằng cùng project name để gắn lại cùng volume.
- `docker compose down` không dùng cờ `-v` sẽ giữ named volume.
- Các lệnh nghiệm thu PostgreSQL trong `scripts/verify_postgres.py` dùng schema riêng và giữ lại; không drop/truncate DB chính.
