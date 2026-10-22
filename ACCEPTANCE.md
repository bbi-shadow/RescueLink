# Nghiệm thu RescueLink MVP

Ngày bắt đầu kiểm chứng: 2026-10-22. Nhánh làm việc: `binh`.
Phạm vi theo README, docs/BACKLOG.md và mã hiện có; không bao gồm mục Could/Won't.
Kết quả tài liệu cũ không được tính là bằng chứng phiên này. “Đạt” chỉ áp dụng đúng lớp kiểm tra mô tả.

| Mã / chức năng | Hành vi mong đợi | Cách kiểm tra / điều kiện đạt | Trạng thái | Bằng chứng phiên này |
|---|---|---|---|---|
| ENV-01 Môi trường | Dependencies đúng khai báo, cấu hình riêng, không lộ bí mật | Cài theo requirements/lock; kiểm tra cấu hình và phiên bản | chưa kiểm tra | Python 3.14.4, Node 24.22.0; thiếu ensurepip |
| API-01 Health/persistence | Health truy vấn DB; dữ liệu còn sau restart | Test và HTTP thật, khởi động lại | chưa kiểm tra | |
| API-02 Auth | Operator/gateway tách quyền, token sai bị từ chối | Test token đúng/sai/chéo quyền | đạt | test_auth_boundaries và hồi quy token non-ASCII: PASS; full suite 40 passed/1 PG-only skipped |
| API-03 Protocol | Kiểm schema, ECDSA P-256, hash, TTL, hop | Test dữ liệu hợp lệ và sửa đổi, hết hạn, vượt hop | chưa kiểm tra | |
| API-04 Ingest | Dedup/retry bền vững, quota 30/khóa/giờ | Test duplicate, collision, quota và persistence | chưa kiểm tra | |
| API-05 Truy vấn | Danh sách/phân trang/thống kê/CSV đúng | Test order, offset, stats và formula guard | chưa kiểm tra | |
| API-06 Điều phối | NEW → VERIFIED → ASSIGNED → RESOLVED; đội bắt buộc | Test đường thành công và chuyển sai | chưa kiểm tra | |
| API-07 Priority/audit/conflict | Lý do bắt buộc, nguồn bất biến, version chống ghi đè | Test version cũ, audit, cập nhật cạnh tranh | chưa kiểm tra | |
| AI-01 Inference | Model thật được tải; fallback; chỉ gợi ý | Test model version, score, fallback và tích hợp SOS | chưa kiểm tra | |
| AI-02 Train/export | Tách group; JSON parity; báo số liệu thật | Train riêng, parity toàn dataset; lưu kết quả | chưa kiểm tra | |
| SIM-01 DTN | TTL/hop/dedup/token/buffer/priority đúng | Test simulator và chạy cùng seed hai lần, so sánh | chưa kiểm tra | |
| WEB-01 Build | TypeScript và Vite build thành công | npm ci; npm run build | đạt | npm ci; npm run build: TypeScript/Vite PASS; cảnh báo bundle >500KB |
| WEB-02 Truy vấn/UI | Auth, paging, tìm/lọc, map/heatmap, stats, detail | Browser thật trên API; loading/empty/error | chưa kiểm tra | |
| WEB-03 Điều phối/UI | Workflow, priority/reason, audit, CSV, AI, thông báo đúng | Browser thật, thành công và lỗi/conflict | chưa kiểm tra | |
| OPS-01 Docker/Postgres | Compose build/chạy; health; web → API → PG | Stack riêng, HTTP và test nghiệp vụ trên PG thật | chưa kiểm tra | Cổng 8080 đang được ứng dụng khác sử dụng |
| DEMO-01 Seed | Chạy lại không tạo trùng | Chạy seed hai lần, so ID/count | đạt | test_seed_demo: replay sau partial upload và restart; HTTP/PostgreSQL seed lần 1: 3×201, lần 2: 3×200 duplicate=true |
| AND-01 Toolchain/APK | Bootstrap bảo toàn overrides; pub/analyze/test/APK đạt | Chạy Flutter và build debug APK | chưa kiểm tra | Chưa thấy Flutter/JDK/SDK trong PATH |
| AND-02 SOS/GPS/SQLite | Tạo SOS đủ trường, quyền/GPS, mở lại còn dữ liệu | Thử Android thật, ghi ID/GPS/restart | bị chặn | Chưa có thiết bị được xác nhận |
| AND-03 Nearby/DTN | Pair/code/inventory/dedup/ACK sau lưu/TTL/hop/buffer/5:3:1 | Thử ít nhất 3 điện thoại, log và đối chiếu FIELD_TEST | bị chặn | Chưa có thiết bị được xác nhận |
| AND-04 Gateway/nền/pin | Retry khi mất mạng, receipt đúng ID, service và pin được đo | Thử điện thoại/mất mạng/mở lại/log và đo pin | bị chặn | Chưa có thiết bị được xác nhận |
| E2E-01 A → B → C → trung tâm | Offline local → Nearby → relay → gateway → DB → AI/dashboard → workflow/audit | Thử 3 máy thật, restart/mất mạng/dedup/lỗi; lưu ID và log | bị chặn | Chưa có thiết bị; không dùng simulator thay radio |
| DOC-01 Bàn giao | Hướng dẫn chạy/dừng/demo/giới hạn đúng phiên bản | Đối chiếu lệnh thực chạy và checkpoint cuối | chưa kiểm tra | |

Ưu tiên: môi trường → API/AI/simulator → seed → Docker/PG → dashboard → Android → E2E thiết bị → tổng kiểm tra/tài liệu.
