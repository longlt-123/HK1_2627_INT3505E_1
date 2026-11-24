# Lab01 - Path versioning with Flask Blueprint

API v1 result
![Chạy test](/lec/lec09/images/lab1(2).png)

API v2 result
![Chạy test](/lec/lec09/images/lab1(1).png)

## Bài mở rộng

POST cho api v2

![Chạy test](/lec/lec09/images/lab1(3).png)


Sunset response header khi v1 sắp tắt

![Chạy test](/lec/lec09/images/lab1(4).png)

# Lab 2 – Header versioning với decorator `@api_version`

**Headers** ở khung phản hồi phía dưới.

| Giá trị gửi | HTTP | Body | Header `X-API-Version-Served` |
| --- | --- | --- | --- |
| Bỏ chọn header | 200 | `id`, `first_name`, `last_name`, `email` | `2` |
| `1` | 200 | `id`, `full_name` | `1` |
| `2` | 200 | `id`, `first_name`, `last_name`, `email` | `2` |
| `99` | 400 | `{"error":"unsupported version"}` | Không có |

Không chọn header -> tự chọn v2

![Chạy test](/lec/lec09/images/lab2(4).png)

Truyền header `X-API-Version-Served: 1`

![Chạy test](/lec/lec09/images/lab2(1).png)

Truyền header `X-API-Version-Served: 2`

![Chạy test](/lec/lec09/images/lab2(2).png)

Truyền header không hợp lệ `X-API-Version-Served: 999`

![Chạy test](/lec/lec09/images/lab2(3).png)

# Lab 3 – Sunset middleware với decorator `@deprecate_at`

Route `GET /api/v1/users/{id}` dùng decorator trong [sunset.py](./sunset.py). Mốc mặc định là **31/12/2026 lúc 23:59:59 UTC**. Mỗi lần gọi route đã lên lịch ngừng đều ghi warning `deprecated_call` kèm đường dẫn và địa chỉ IP của client.

**Trước hạn.** 

![Chạy test](/lec/lec09/images/lab3(2).png)

**Sau hạn.** Đặt ngày đã qua rồi chạy lại ứng dụng.

   ```powershell
   $env:V1_SUNSET_DATE = '2020-01-01'
   .\.venv\Scripts\python.exe .\lec\lec09\app.py
   ```

![Chạy test](/lec/lec09/images/lab3(1).png)

**Kiểm tra log.** Trong cửa sổ chạy Flask, mỗi request ở trên có một dòng warning chứa `deprecated_call /api/v1/users/1 127.0.0.1`.

![Chạy test](/lec/lec09/images/lab3(3).png)

# Lab 4 – Blue-green routing cho `POST /orders`

[Gateway](./gateway.py) ưu tiên header `X-Cohort` (`beta` hoặc `internal`), sau đó xét `account_id` (`acct_42` hoặc `acct_99`). Cả hai nhóm đều vào v2. Với các tài khoản còn lại, gateway lấy giá trị MD5 của `account_id` modulo 100. Ở mức mặc định 10%, bucket 0–9 vào v2. Gửi lại cùng tài khoản với cùng cấu hình sẽ chọn cùng handler.

### Chạy test với `$env:V2_PERCENT = 10`:

Truyền header `X-Cohort` hợp lệ nên chọn v2

![Chạy test](/lec/lec09/images/lab4(2).png)

Không truyền header `X-Cohort` nhưng tài khoản trong `allow-list`

![Chạy test](/lec/lec09/images/lab4(3).png)

Không truyền header `X-Cohort` và tài khoản không trong `allow-list` nên 90% vào v1

![Chạy test](/lec/lec09/images/lab4(4).png)

Không truyền header `X-Cohort` và tài khoản không trong `allow-list` nên 10% vào v2

![Chạy test](/lec/lec09/images/lab4(1).png)

### Chạy test với `$env:V2_PERCENT = 100`:

Không truyền header `X-Cohort` và tài khoản không trong `allow-list` nhưng tỉ lệ v2 là 100% nên tài khoản `"acct_1"` sẽ vào v2

![Chạy test](/lec/lec09/images/lab4(5).png)

| V2_PERCENT | X-Cohort | account_id | Lý do chọn | Kết quả |
| --- | --- | --- | --- | --- |
| 10 | beta | acct_1 | Cohort ưu tiên | 201 · v2 |
| 10 | Bỏ chọn | acct_42 | Tài khoản trong allow-list | 201 · v2 |
| 10 | Bỏ chọn | acct_1 | Bucket 0-9 | 200 · v1 |
| 10 | Bỏ chọn | acct_72 | Bucket 10-99 | 201 · v2 |
| 100 | Bỏ chọn | acct_1 | Tất cả bucket vào v2 | 201 · v2 |