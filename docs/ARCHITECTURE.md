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
- `BookingDialog` sở hữu phòng đã chọn, ngày, số khách, checkbox dịch vụ, mã giảm giá và tạm tính. Đọc chi tiết/lịch/ưu đãi qua TCP rồi chỉ gửi `BOOKING_CREATE` khi người dùng xác nhận; không đọc toàn bộ danh sách phòng để chọn lại. Worker và phiên dùng chung với cửa sổ chính; polling tạm dừng khi dialog mở. Kết quả tạo đơn giữ lại và điền sẵn `bookingId` khi chuyển sang đặt cọc. Console giữ menu nghiệp vụ cũ.
- Token ngẫu nhiên sống tối đa 8 giờ (SESSION_TTL_SECONDS). Đổi mật khẩu thu hồi các phiên khác; khóa hoặc đổi vai trò thu hồi toàn bộ token của tài khoản. Server kiểm tra lại trạng thái/vai trò mỗi yêu cầu bảo vệ.
- TCP hiện dùng JSON Lines với giới hạn 16 MB/thông điệp để chứa base64 của ảnh nguồn tối đa 10 MB; timeout Client 10 giây. Chưa có TLS, heartbeat hay hàng đợi push; dùng trong máy cục bộ/LAN phục vụ đồ án.
- Ảnh nguồn JPEG/PNG/WebP được giải mã thật, giới hạn 64 triệu điểm ảnh, tự xoay theo EXIF, bỏ metadata và lưu JPEG cạnh dài tối đa 2048 px, tối đa 2 MB. Danh sách dùng thumbnail có cache; PNG của danh mục cũ vẫn đọc nguyên vẹn. Ảnh bài chưa duyệt đi qua route LISTING_PHOTO có xác thực và phạm vi; route HOMESTAY_PHOTO công khai chỉ đọc bài APPROVED.
- HOST_HOMESTAY_CREATE nhận ảnh tùy chọn trong cùng yêu cầu. Server kiểm tra ảnh trước; thêm dòng và ghi ảnh trong transaction, rollback/dọn ảnh mới nếu thất bại. Chỉ Quản lý được phân công duyệt bài PENDING; Admin không có quyền duyệt bài. Quyết định duyệt khóa dòng để chặn quyết định cũ ghi đè quyết định mới.

## Kiểm chứng qua nhiều module

`tests/integration_mysql_demo.py --env PATH --gui` tạo database `homestay_test_<mã ngẫu nhiên>`, chạy TCP Server thật và các Client của 7 vai trò. Ngoài vòng đời đặt phòng, phép kiểm thử cho hai Client tranh cùng khoảng ngày (chỉ một đơn được tạo), tranh cùng tiền cọc (chỉ một giao dịch), kiểm tra thu hồi phiên và xuất CSV qua giao diện Tkinter thật. Database thử nghiệm tự xóa trong `finally`.
