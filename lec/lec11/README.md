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

# Bài tập về nhà

Phân tích GitHub REST API (`https://api.github.com`).

## Pattern GitHub dùng

| Pattern | Ở GitHub |
| --- | --- |
| Phương thức chuẩn | `GET`/`POST /repos/{owner}/{repo}/issues`, `GET /repos/{owner}/{repo}/issues/{n}` |
| Cập nhật một phần | `PATCH /repos/{owner}/{repo}/issues/{n}` `{"state": "closed"}` |
| Lọc | `?state=closed&labels=bug` |
| Phân trang | header `Link` (`rel="next"`, `rel="last"`) |
| Tham chiếu | issue nhúng `user` thu gọn và các link `*_url` |
| Add / remove | `PUT`/`DELETE /repos/{owner}/{repo}/collaborators/{user}` |
| Cầu nối | `/orgs/{org}/memberships/{user}` có `role` (admin/member) và `state` (pending/active) |
| Operation dài | `/repos/{owner}/{repo}/stats/*` trả 202 khi đang tính, gọi lại sau |
| Job chạy lại | GitHub Actions: `POST .../actions/workflows/{id}/dispatches`, `POST .../actions/runs/{id}/rerun` |
| Webhook | chữ ký `X-Hub-Signature-256` (HMAC-SHA256), id `X-GitHub-Delivery` |
| Retry | header `X-RateLimit-*`; vượt giới hạn trả 403/429 kèm `retry-after` |

Lọc `status=success` + phân trang `Link` + rate limit:

![alt text](btvn(2).png)

`stats` trả 202: GitHub đang tính, client gọi lại sau:

![alt text](btvn(3).png)

## Anti-pattern

1. **Phân trang offset**: nhiều endpoint vẫn dùng `page=` (ảnh trên, `/commits` có `page=2`, `page=27`), dễ lệch trang khi có commit mới. Nên dùng cursor như issues.
2. **Hierarchy quá sâu**: `/repos/{owner}/{repo}/pulls/{n}/reviews/{id}/comments`.
3. **Không có field mask**: `?fields=name` bị bỏ qua, vẫn trả cả object:

![alt text](btvn(1).png)
