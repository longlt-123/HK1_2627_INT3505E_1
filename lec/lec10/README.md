# HW1: Viết Dockerfile + GitHub Actions workflow cho một Flask API bất kỳ. Tag image bằng git SHA

Kết quả khi chạy và VMUbuntu làm runner để deploy.
![ketqua](/lec/lec10/evidence/hw1-cicd.png)

# HW2: Lấy code từ bài tập Buổi 6 API có auth + CRUD, thêm Talisman + Flask-Limiter + input validate. Chạy curl chứng minh 4 lớp protection đều hoạt động.

Script chạy: [Script chạy curl](/lec/lec10/scripts/proof.sh)

OpenAPI buổi 6: [openapi.yaml](/lec/lec06/openapi.yaml)

Mã nguồn API: 	[social.py](/lec/lec10/social.py) chứa login, refresh, phân quyền và CRUD bài viết. [app.py](/lec/lec10/app.py) cấu hình ứng dụng. [database.py](/lec/lec10/database.py) định nghĩa bảng và dữ liệu mẫu.

Bộ test: [test_api.py](/lec/lec10/tests/test_api.py)

Kết quả chạy: [file text](/lec/lec10/evidence/curl.txt)

![ketqua](/lec/lec10/evidence/hw2.png)

| Lớp bảo vệ | Nằm ở đâu trong mã nguồn? | Bằng chứng trong log của bạn |
|---|---|---|
| **1. Xác thực JWT** | `@protected` kiểm tra Bearer token trước khi cho truy cập API. [social.py](/lec/lec10/social.py) | `Thiếu JWT` → **401**, `Bearer sai` → **401**, còn `Đọc bài public bằng JWT` → **200**. |
| **2. Talisman** | `Talisman(...)` cấu hình các header bảo mật cho phản hồi Flask. [app.py](/lec/lec10/app.py) | Phản hồi HTTPS có **`Strict-Transport-Security`**, **`Content-Security-Policy`** và **`X-Content-Type-Options: nosniff`**. Đây là phần cần chỉ ra khi trình bày Talisman. |
| **3. Flask-Limiter** | `@limiter.limit("10/minute", key_func=client_key)` áp giới hạn cho `POST /items`. [app.py](/lec/lec10/app.py) | Các request hợp lệ ban đầu trả **201**. Khi vượt 10 request/phút của cùng user, API trả **429** kèm **`Retry-After: 59`** trong lần chạy của bạn. |
| **4. Input validation** | Hàm `body()` kiểm tra Content-Type, trường JSON, kiểu và độ dài. `POST /items` yêu cầu `name` là chuỗi dài 1–64 ký tự. [social.py](/lec/lec10/social.py) · [app.py](/lec/lec10/app.py) | Gửi `{"name":17}` → **400**; gửi `{"name":"book"}` với JWT hợp lệ → **201**. Gửi sai Content-Type tới `/auth/refresh` → **415**. |

# HW3: Triển khai prometheus_flask_exporter, scrape bằng Prometheus thật, tạo dashboard Grafana với 4 panel RED + 1 alert rule. 

Grafana RED: Request rate, HTTP 5xx, p50 và p95

![ketqua](/lec/lec10/evidence/hw3(1).png)

Grafana USE: Biểu đồ host và PostgreSQL cho Lab tổng hợp

![ketqua](/lec/lec10/evidence/hw3(2).png)

Prometheus Targets: Bốn target `UP`

![ketqua](/lec/lec10/evidence/hw3(3).png)

Prometheus Alerts: Rule `ApiP95High`

![ketqua](/lec/lec10/evidence/hw3(4).png)
