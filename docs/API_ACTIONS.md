# Danh sách action TCP

Mỗi action được gửi qua TCP bằng JSON Lines. Server xác thực token và vai trò trước khi gọi nghiệp vụ.

Các route bổ sung cho luồng tạo phòng kèm ảnh và duyệt:

- `BOOKING_MY_LIST` trả thêm `homestay_id`, địa chỉ/khu vực và tiền cọc để hiển thị thẻ chuyến đi.
- `BOOKING_DETAIL` chỉ trả đơn của chính Customer, kèm `room` (thông tin hiện tại kể cả bài không công khai) và `cancellation` (`allowed`, `refundAmount` dự kiến, `policy`). Giá, ngày và dịch vụ của đơn không lấy lại từ giá phòng hiện tại.
- `BOOKING_ROOM_PHOTO`: chỉ Customer sở hữu đơn; nhận `bookingId`, `photoIndex`, tùy chọn `thumbnail: true`. Homestay được suy ra từ đơn đã kiểm tra quyền, bỏ qua `homestayId` do Client gửi. Được đọc cả khi bài không còn APPROVED; không thay quyền của `HOMESTAY_PHOTO` công khai hoặc `LISTING_PHOTO` cho Chủ nhà/Quản lý.
- `BOOKING_CANCEL` giữ quy tắc hiện có của báo cáo: chỉ hủy trước lưu trú, hoàn cọc khi còn ít nhất 2 ngày; tính lại quyền/trạng thái và khoản hoàn dưới khóa dòng trong transaction. Preview không phải cam kết số tiền nếu trạng thái đã thay đổi.

- `MANAGER_LISTING_PENDING`, `MANAGER_LISTING_APPROVE`, `MANAGER_LISTING_REJECT`: chỉ Quản lý được phân công; xem bài PENDING và duyệt hoặc yêu cầu sửa kèm lý do. Approve/Reject dùng `homestayId`, Reject cần `reason`. Admin không có route duyệt bài; gọi route của Quản lý cũng bị từ chối tại Server.
- `LISTING_PHOTO`: Chủ nhà sở hữu hoặc Quản lý được phân công; xem ảnh kể cả bài chưa duyệt. `HOMESTAY_PHOTO` vẫn công khai nhưng chỉ cho bài đã duyệt. Hai route nhận `homestayId`, `photoIndex` và tùy chọn `thumbnail: true`.
- `HOST_HOMESTAY_CREATE`: có thể gửi thêm `imageBase64` (ảnh JPG/PNG/WebP tối đa 10 MB). `HOST_PHOTO_UPLOAD` đổi ảnh sau khi tạo, cùng giới hạn và kiểm tra quyền sở hữu.
- Tổng gói JSON Lines tối đa 16 MB; ảnh được tối ưu trước khi lưu. Không gửi đường dẫn file từ Client cho Server đọc.

| Action | Quyền |
|---|---|
| `AUTH_REGISTER` | Công khai |
| `AUTH_REGISTER_HOST` | Công khai |
| `AUTH_LOGIN` | Công khai |
| `HOMESTAY_SEARCH` | Công khai |
| `HOMESTAY_DETAIL` | Công khai |
| `HOMESTAY_AVAILABILITY` | Công khai |
| `AUTH_LOGOUT` | Đã đăng nhập |
| `AUTH_UPDATE_PROFILE` | Đã đăng nhập |
| `AUTH_CHANGE_PASSWORD` | Đã đăng nhập |
| `BOOKING_CREATE` | CUSTOMER |
| `BOOKING_DECLARE_GUESTS` | CUSTOMER |
| `BOOKING_PAY_DEPOSIT` | CUSTOMER |
| `BOOKING_PAY_REMAINING` | CUSTOMER |
| `BOOKING_DEBT` | CUSTOMER |
| `BOOKING_MY_LIST` | CUSTOMER |
| `BOOKING_DETAIL` | CUSTOMER |
| `BOOKING_CANCEL` | CUSTOMER |
| `REVIEW_CREATE` | CUSTOMER |
| `REVIEW_UPDATE` | CUSTOMER |
| `REVIEW_MINE` | CUSTOMER |
| `HOST_HOMESTAY_CREATE` | HOST |
| `HOST_HOMESTAY_UPDATE` | HOST |
| `HOST_HOMESTAY_LIST` | HOST |
| `HOST_CALENDAR_VIEW` | HOST |
| `HOST_CALENDAR_ADJUST` | HOST |
| `HOST_BOOKING_LIST` | HOST |
| `HOST_BOOKING_GUESTS` | HOST |
| `HOST_REVENUE` | HOST |
| `HOST_SERVICE_CREATE` | HOST |
| `HOST_SERVICE_LIST` | HOST |
| `HOST_SERVICE_UPDATE` | HOST |
| `HOST_STAFF_ASSIGN` | HOST |
| `HOST_STAFF_LIST` | HOST |
| `MANAGER_LISTING_PENDING` | MANAGER |
| `MANAGER_LISTING_APPROVE` | MANAGER |
| `MANAGER_LISTING_REJECT` | MANAGER |
| `MANAGER_TODAY_GUESTS` | MANAGER |
| `MANAGER_TASK_ASSIGN` | MANAGER |
| `MANAGER_TASK_LIST` | MANAGER |
| `MANAGER_ROOM_CHECK` | MANAGER |
| `MANAGER_INCIDENT_RECORD` | MANAGER |
| `MANAGER_INCIDENT_LIST` | MANAGER |
| `MANAGER_INCIDENT_RESOLVE` | MANAGER |
| `MANAGER_REPORT_SEND` | MANAGER |
| `MANAGER_PROMO_LIST` | MANAGER |
| `MANAGER_PROMO_CREATE` | MANAGER |
| `MANAGER_PROMO_UPDATE` | MANAGER |
| `MANAGER_STATS` | MANAGER |
| `MANAGER_FINANCE_VIEW` | MANAGER |
| `MANAGER_FINANCE_RECONCILE` | MANAGER |
| `MANAGER_COMMISSION` | MANAGER |
| `RECEPTION_PENDING_LIST` | RECEPTIONIST |
| `RECEPTION_BOOKING_APPROVE` | RECEPTIONIST |
| `RECEPTION_BOOKING_REJECT` | RECEPTIONIST |
| `RECEPTION_CHECKIN` | RECEPTIONIST |
| `RECEPTION_COLLECT_REMAINING` | RECEPTIONIST |
| `RECEPTION_STAYING_LIST` | RECEPTIONIST |
| `RECEPTION_DECLARE_RESIDENCE` | RECEPTIONIST |
| `RECEPTION_DECLARE_ABSENCE` | RECEPTIONIST |
| `RECEPTION_DECLARATION_LIST` | RECEPTIONIST |
| `RECEPTION_DECLARATION_SUPPLEMENT` | RECEPTIONIST |
| `RECEPTION_CHECKOUT` | RECEPTIONIST |
| `STAFF_TASK_LIST` | STAFF |
| `STAFF_TASK_DETAIL` | STAFF |
| `STAFF_TASK_UPDATE` | STAFF |
| `STAFF_INCIDENT_REPORT` | STAFF |
| `POLICE_LIST` | POLICE |
| `POLICE_DETAIL` | POLICE |
| `POLICE_RECEIVE` | POLICE |
| `POLICE_REQUEST_MORE` | POLICE |
| `POLICE_LOOKUP_CCCD` | POLICE |
| `POLICE_STATS` | POLICE |
| `ADMIN_USER_LIST` | ADMIN |
| `ADMIN_USER_CREATE` | ADMIN |
| `ADMIN_USER_LOCK` | ADMIN |
| `ADMIN_USER_UNLOCK` | ADMIN |
| `ADMIN_USER_SET_ROLE` | ADMIN |
| `ADMIN_VIEW_STATS` | ADMIN |
| `ADMIN_VIEW_PROMOTIONS` | ADMIN |
| `ADMIN_VIEW_FINANCE` | ADMIN |
| `ADMIN_VIEW_COMMISSION` | ADMIN |
| `SERVICE_REQUEST_CREATE` | CUSTOMER |
| `SERVICE_REQUEST_LIST` | CUSTOMER, HOST, MANAGER, RECEPTIONIST, STAFF |
| `SERVICE_REQUEST_UPDATE` | MANAGER, RECEPTIONIST, STAFF |
