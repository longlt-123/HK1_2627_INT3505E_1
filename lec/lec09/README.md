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
