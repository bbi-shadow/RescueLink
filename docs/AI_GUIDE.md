# Chạy và xem AI phân loại SOS

## Mô hình hiện tại

- Mô hình văn bản: TF-IDF word 1–2 gram + Logistic Regression cân bằng lớp. Runtime đọc JSON và tự tính điểm; không tải pickle hoặc cần scikit-learn lúc chạy API.
- `ai/data/sos_demo.csv` có 270 câu tổng hợp thuộc 90 tình huống; các biến thể cùng `group_id` được giữ trong cùng một phân vùng khi đánh giá. Train/validation/test: 162/54/54.
- `ai/train.py` xuất `triage_model.json` và `evaluation.json`, tính confusion matrix, precision/recall/F1 và so với baseline từ khóa trên cùng test; có kiểm tra kết quả JSON khớp scikit-learn.
- Chỉ số hiện tại là smoke-test trên dữ liệu tổng hợp, chưa phải kết quả thực địa. Điểm softmax chưa hiệu chuẩn, không phải xác suất cứu hộ. Model chỉ gợi ý; người điều phối quyết định.

## Huấn luyện lại và xem báo cáo

Từ thư mục gốc repo:

```bash
source scripts/dev_env.sh
python -m pip install -r ai/requirements.txt
python ai/train.py --data ai/data/sos_demo.csv --out /tmp/rescuelink-ai-candidate
```

Xem `/tmp/rescuelink-ai-candidate/evaluation.json` để biết split theo group, confusion matrix và chỉ số model/baseline. Xem `triage_model.json` để kiểm tra vocabulary, IDF, trọng số, phiên bản và SHA256 dữ liệu.

Để chạy ứng viên bằng API local SQLite, mở terminal mới và dùng đường dẫn tuyệt đối:

```bash
TRIAGE_MODEL=/tmp/rescuelink-ai-candidate/triage_model.json \
TRIAGE_EVALUATION=/tmp/rescuelink-ai-candidate/evaluation.json \
python scripts/dev_api.py
```

Dashboard dev ở terminal khác:

```bash
npm --prefix dashboard run dev
```

Đăng nhập bằng tài khoản admin/operator, mở mục **Phân loại SOS bằng AI**. Nhập một câu diễn tập rồi bấm **Phân loại thử**. Kết quả hiển thị lớp P1/P2/P3, điểm từng lớp, mức gợi ý sau luật an toàn, phiên bản model, ngưỡng rà soát, số mẫu split, Macro-F1/Recall P1 so với baseline và SHA256 dữ liệu. API tương ứng: `GET /api/v1/triage/info` và `POST /api/v1/triage/preview` (dùng Bearer phiên cá nhân sau đăng nhập). ADMIN_TOKEN chỉ dùng bootstrap admin lần đầu.

## Đưa model ứng viên lên Docker dev

Chỉ làm sau khi đã xem báo cáo và chấp nhận candidate. Hai file ở `/tmp` được mount chỉ đọc vào API; không phải chép đè model đang theo dõi trong Git:

```bash
TRIAGE_MODEL_FILE=/tmp/rescuelink-ai-candidate/triage_model.json \
TRIAGE_EVALUATION_FILE=/tmp/rescuelink-ai-candidate/evaluation.json \
DASHBOARD_PORT=18080 docker compose -p rescuelink-dev up -d --build api
```

Trở về model mặc định bằng cách chạy lại Compose mà không đặt `TRIAGE_MODEL_FILE`/`TRIAGE_EVALUATION_FILE`. Tin đã nhận giữ nguyên kết quả AI tại thời điểm ingest; cần restart API để nạp model mới.

## Tích hợp vào SOS

Khi API nhận envelope hợp lệ, `backend/app/main.py` gọi `suggest()` và lưu kết quả trong cột JSON `incidents.ai`. `backend/app/triage.py` kết hợp lớp model với baseline từ khóa, nhu cầu y tế/sơ tán và mức người gửi. Mức điều phối có thể chỉnh riêng bởi người trực và được audit; chữ ký nguồn không bị sửa. Nếu artifact thiếu/hỏng, API dùng fallback từ khóa và vẫn yêu cầu xác minh.

Các file chính: `ai/train.py`, `ai/data/sos_demo.csv`, `backend/app/ml.py`, `backend/app/triage.py`, `backend/app/research_api.py`, `backend/models/triage_model.json`, `backend/models/evaluation.json`, `dashboard/src/main.tsx`.
