# Lab01

## Thiết kế webhook thanh toán

- Payload `payment.paid` (`id` là id của sự kiện, gửi lại không đổi):

```json
{
  "id": "evt_1001",
  "type": "payment.paid",
  "created_at": "2026-12-06T10:00:00Z",
  "data": {
    "payment_id": "pay_8f2a",
    "order_id": "ord_42",
    "amount": 150000,
    "currency": "VND",
    "status": "paid"
  }
}
```

- Server gửi lại theo backoff 1s, 2s, 4s. Receiver có thể nhận trùng; nếu không bỏ qua `id` đã xử lý thì tiền bị cộng 2 lần.

- Header `X-Signature` của body với secret chung, sai thì trả 401. Receiver lưu `id` đã xử lý, gặp lại thì trả 200 và bỏ qua.

## Demo

Lần 1 trả 500, sender chờ 1s gửi lại; lần 2 receiver nhận cùng `evt_1001` nên báo `duplicate`, không cộng tiền lần nữa:

sender:

![alt text](lab1(2).png)

receiver:

![alt text](lab1(1).png)

Chữ ký sai trả 401:

sender:

![alt text](lab1(3).png)

receiver:

![alt text](lab1(4).png)
