# Đối chiếu báo cáo và mã nguồn (Python/MySQL, TCP Socket, MVC)

- Bảng trong phần mô hình khái niệm của báo cáo dùng tên tiếng Việt; bảng triển khai thật trong `database/schema.sql` dùng tiếng Anh.
- nguoi_dung -> users; homestay -> homestays; dat_phong -> bookings; giao_dich_thanh_toan -> payments; yeu_cau_dich_vu -> service_requests.
- Mật khẩu: PBKDF2-SHA256 (xem `server/core/security.py`), **không phải bcrypt**.
- Token: phiên được tạo ngẫu nhiên và lưu phía Server, **không phải JWT/HMAC ký**.
- Dịch vụ: yêu cầu mới có trạng thái REQUESTED, chưa cộng tiền; khi DONE mới cộng tiền vào `total_amount` và `remaining_amount` trong một transaction.
- Giao diện chính là Tkinter; Console vẫn dùng được. Cả hai đi qua client/controllers -> TCP/JSON Lines -> Server router -> modules/services -> MySQL. `main.py` là trang Flask giới thiệu cũ, không phải ứng dụng nghiệp vụ.
- Token có thời hạn 8 giờ, thu hồi khi khóa/đổi vai trò; đổi mật khẩu giữ phiên hiện tại và thu hồi phiên khác. Không mô tả token là JWT.
- Dashboard và xuất CSV đã có trong bản hiện tại. Thu ròng = giao dịch cọc thành công + thu còn lại thành công - hoàn tiền thành công, không gọi là lợi nhuận.
- Đã có phép kiểm thử MySQL hai Client đồng thời và GUI/TCP/MySQL thật trong `tests/integration_mysql_demo.py --gui`. Chạy lại trên máy thuyết trình để lấy bằng chứng phù hợp với môi trường đó; không thay số liệu kiểm thử thành số liệu kinh doanh thật.
