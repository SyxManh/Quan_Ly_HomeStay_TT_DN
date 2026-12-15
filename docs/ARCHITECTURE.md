# Kiến trúc triển khai

```mermaid
flowchart LR
  subgraph CLIENT[Client Python - MVC]
    V[View Tkinter / Console] --> C[Controller]
    C --> M[Model / Session]
    C --> N[TCP Client]
  end
  N <-->|TCP + JSON Lines| S[TCP Server]
  subgraph SERVER[Server Python]
    S --> R[Router + Permission]
    R --> SC[Module Controller]
    SC --> SV[Service nghiệp vụ]
    SV --> DB[Database access]
  end
  DB <--> MYSQL[(MySQL)]
```

## Quy tắc
- Client chỉ giao tiếp với Server, không truy cập MySQL.
- Mỗi kết nối TCP được xử lý trong một thread.
- Một yêu cầu TCP là một dòng JSON kết thúc bằng `\\n`.
- `request_id` dùng để ghép phản hồi với yêu cầu.
- Kiểm tra quyền luôn thực hiện tại Server, không dựa vào việc ẩn menu ở Client.
- Tạo đơn đặt phòng khóa dòng Homestay trong transaction (`SELECT ... FOR UPDATE`) trước khi kiểm tra trùng lịch.
- Tkinter chỉ cập nhật widget từ main thread; yêu cầu TCP chạy trong worker, phản hồi đi qua queue.
- Dashboard Chủ nhà/Quản lý/Admin dùng báo cáo đã giới hạn phạm vi tại Server, chỉ tính giao dịch SUCCESS và trừ REFUND. CSV xuất dữ liệu đã được Server cho phép, không truy vấn thêm từ Client.
- Client tự làm mới một số danh sách/báo cáo đọc sau 30 giây; bỏ qua khi bận hoặc biểu mẫu có thay đổi. Đây là polling có thể tắt, không phải Server push.
- Token ngẫu nhiên sống tối đa 8 giờ (SESSION_TTL_SECONDS). Đổi mật khẩu thu hồi các phiên khác; khóa hoặc đổi vai trò thu hồi toàn bộ token của tài khoản. Server kiểm tra lại trạng thái/vai trò mỗi yêu cầu bảo vệ.
- TCP hiện dùng JSON Lines với giới hạn 1 MB/thông điệp, timeout Client 10 giây. Chưa có TLS, heartbeat hay hàng đợi push; dùng trong máy cục bộ/LAN phục vụ đồ án.

## Kiểm chứng qua nhiều module

`tests/integration_mysql_demo.py --env PATH --gui` tạo database `homestay_test_<mã ngẫu nhiên>`, chạy TCP Server thật và các Client của 7 vai trò. Ngoài vòng đời đặt phòng, phép kiểm thử cho hai Client tranh cùng khoảng ngày (chỉ một đơn được tạo), tranh cùng tiền cọc (chỉ một giao dịch), kiểm tra thu hồi phiên và xuất CSV qua giao diện Tkinter thật. Database thử nghiệm tự xóa trong `finally`.
