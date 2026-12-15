# Đối chiếu báo cáo và mã nguồn (Python/MySQL, TCP Socket, MVC)

## Quyền duyệt theo báo cáo mới nhất

Đối chiếu `NhomF5_Bao_cao_Homestay.docx` (bản ngày 02/12/2026): FR-06, Bảng 13 / MOD-02-02 quy định **chỉ Quản lý có quyền duyệt bài**; Bảng 11 / MOD-01-03 ghi Admin không thực hiện duyệt bài. FR-16 và MOD-05-01 quy định **Lễ tân duyệt đơn đã đặt cọc**, Chủ nhà chỉ theo dõi.

- Chủ nhà tạo bài PENDING → gán Quản lý tại Quản lý nhân sự → Quản lý của cơ sở xem ảnh, duyệt hoặc yêu cầu sửa có lý do → Chủ nhà sửa và gửi lại PENDING → Quản lý duyệt → Khách tìm và đặt.
- Admin quản trị tài khoản, vai trò, phạm vi và xem dữ liệu theo quyền; không có API/menu duyệt bài hoặc duyệt đơn. Server chặn cả khi Client tự gửi action duyệt của Quản lý/Lễ tân.
- Mã nguồn giữ tên trạng thái bài bị yêu cầu sửa là NEEDS_REVISION để tương thích dữ liệu hiện có; tương ứng REJECTED của bài đăng trong báo cáo. Đây khác trạng thái REJECTED của đơn đặt phòng. Bài chỉ được duyệt lại sau khi Chủ nhà sửa/gửi lại PENDING.
- Báo cáo có một dòng tóm tắt vận hành ghi “Quản lý duyệt bài/đơn”, mâu thuẫn với FR-16 và MOD-05-01. Áp dụng đặc tả chi tiết: Quản lý duyệt bài, Lễ tân duyệt đơn. Nhóm nên sửa dòng tóm tắt khi nộp báo cáo.
- Bản khảo sát cũ `Bao-cao-Chuc-nang-va-Doi-tuong-He-thong-Homestay.docx` còn mô hình 3 vai trò và Admin duyệt bài; không dùng để thay quyền của bản báo cáo 7 vai trò mới nhất.

## Các điểm triển khai cần trình bày đúng

- Bảng trong phần mô hình khái niệm của báo cáo dùng tên tiếng Việt; bảng triển khai thật trong `database/schema.sql` dùng tiếng Anh.
- nguoi_dung -> users; homestay -> homestays; dat_phong -> bookings; giao_dich_thanh_toan -> payments; yeu_cau_dich_vu -> service_requests.
- Mật khẩu: PBKDF2-SHA256 (xem `server/core/security.py`), **không phải bcrypt**.
- Token: phiên được tạo ngẫu nhiên và lưu phía Server, **không phải JWT/HMAC ký**.
- Dịch vụ: yêu cầu mới có trạng thái REQUESTED, chưa cộng tiền; khi DONE mới cộng tiền vào `total_amount` và `remaining_amount` trong một transaction.
- Giao diện chính là Tkinter; Console vẫn dùng được. Cả hai đi qua client/controllers -> TCP/JSON Lines -> Server router -> modules/services -> MySQL. `main.py` là trang Flask giới thiệu cũ, không phải ứng dụng nghiệp vụ.
- Token có thời hạn 8 giờ, thu hồi khi khóa/đổi vai trò; đổi mật khẩu giữ phiên hiện tại và thu hồi phiên khác. Không mô tả token là JWT.
- Dashboard và xuất CSV đã có trong bản hiện tại. Thu ròng = giao dịch cọc thành công + thu còn lại thành công - hoàn tiền thành công, không gọi là lợi nhuận.
- Đã có phép kiểm thử MySQL hai Client đồng thời và GUI/TCP/MySQL thật trong `tests/integration_mysql_demo.py --gui`. Chạy lại trên máy thuyết trình để lấy bằng chứng phù hợp với môi trường đó; không thay số liệu kiểm thử thành số liệu kinh doanh thật.
