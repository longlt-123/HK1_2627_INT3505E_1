# Buổi 13 – API as a Product

## Lab 1 – Bảng giá và chi phí sử dụng API

### Bảng giá ba gói – `GET /api/v1/pricing`

![Bảng giá Free, Pro và Enterprise với thời gian lưu cache 60 giây](images/lab1-pricing.png)

### Mức sử dụng và chi phí của cửa hàng – `GET /api/v1/usage/c1`

![Chi phí của cửa hàng c1 trên gói Free và chính sách không lưu cache](images/lab1-usage.png)

## Lab 2 – Đóng gói và kiểm thử Python SDK

![UETShop SDK 1.0.0 gọi API bảng giá và vượt qua 6 kiểm thử](images/lab2-sdk.png)

## Lab 3 – Thống kê lượt gọi API, độ trễ và MAU

![Thống kê 11 lượt gọi trong ngày, độ trễ p99 là 10,67 ms và 1 cửa hàng hoạt động trong 30 ngày](images/lab3-analyst.png)

## Bài tập về nhà – UETShop Returns API

### [Kế hoạch kinh doanh (PDF)](business-plan.pdf)

### Flask MVP – Tạo, tra cứu, duyệt và liệt kê phiếu trả hàng

![Tạo phiếu thành công với mã 201, tra cứu theo ID và duyệt phiếu từ pending sang approved](images/mvp.png)

### Xác thực API key – `401 Unauthorized`

![API trả về 401 khi khóa không hợp lệ](images/unauthorize.png)

### Giới hạn 60 lượt gọi mỗi phút – `429 Too Many Requests`

![Lượt gọi thứ 61 nhận mã 429 và X-RateLimit-Remaining bằng 0](images/too-many-request.png)

### Kiểm thử bằng pytest – 26/26 đạt

![Kết quả pytest với 26 kiểm thử thành công trong 0,50 giây](images/test.png)
