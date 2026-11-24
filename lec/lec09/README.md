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

