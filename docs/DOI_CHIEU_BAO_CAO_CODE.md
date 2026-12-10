# Đối chiếu báo cáo và mã nguồn (Python/MySQL, TCP Socket, MVC)

- Bảng trong phần mô hình khái niệm của báo cáo dùng tên tiếng Việt; bảng triển khai thật trong `database/schema.sql` dùng tiếng Anh.
- nguoi_dung -> users; homestay -> homestays; dat_phong -> bookings; giao_dich_thanh_toan -> payments; yeu_cau_dich_vu -> service_requests.
- Mật khẩu: PBKDF2-SHA256 (xem `server/core/security.py`), **không phải bcrypt**.
- Token: phiên được tạo ngẫu nhiên và lưu phía Server, **không phải JWT/HMAC ký**.
- Dịch vụ: yêu cầu mới có trạng thái REQUESTED, chưa cộng tiền; khi DONE mới cộng tiền vào `total_amount` và `remaining_amount` trong một transaction.
- Giao diện Console -> client/controllers -> network TCP/JSON -> Server router -> modules/services -> MySQL. Không có website/REST API.
- Việc test tự động không thay thế chạy thực tế với MySQL và hai client đồng thời; cần bổ sung ảnh và log chạy thử sau khi triển khai.
