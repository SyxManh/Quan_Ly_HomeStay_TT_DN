# Sử dụng giao diện F5 Stay

Chạy `BAT_DAU_TAI_DAY.bat` sau khi giải nén toàn bộ ZIP. Giữ cửa sổ máy chủ mở. Lần đầu cần Internet để cài thư viện hiển thị ảnh Pillow cùng các thư viện của ứng dụng.

## Tìm và đặt chỗ nghỉ

- Chọn **Khám phá chỗ nghỉ** trong thanh bên. Khu vực, số khách, địa danh và bộ lọc giá được gửi đến máy chủ khi bấm **Tìm chỗ nghỉ**. Để trống để xem toàn bộ danh mục trong phạm vi được phép.
- Bấm **Lọc theo giá** để mở mức giá từ/đến. Thu gọn bộ lọc vẫn giữ các giá trị đã nhập; trở lại trang tìm kiếm sẽ mở lại bộ lọc đang có giá trị.
- **Tìm nhanh** lọc theo tên hoặc địa chỉ trong kết quả vừa tải; có thể gõ không dấu. Xóa ô này để xem lại tất cả kết quả. Sắp xếp theo tên hoặc giá; phòng cần liên hệ báo giá luôn ở cuối khi sắp theo giá.
- Bấm **Xem phòng** để đọc thông tin, nguồn và ghi chú giá. Dùng **Ảnh trước / Ảnh tiếp** để xem toàn bộ ảnh của phòng; ảnh chi tiết giữ nguyên khung hình.
- Đăng nhập bằng vai trò Khách hàng để dùng **Đặt phòng**. Phòng chưa có giá xác nhận không thể đặt với giá 0.
- Các ngày có nút **Lịch**; có thể chọn trong lịch hoặc nhập `YYYY-MM-DD`. Dịch vụ bổ sung cho phép chọn nhiều mục.
- Theo dõi đơn trong **Chuyến đi của tôi**, chọn một dòng rồi dùng chức năng thanh toán, khai báo khách hoặc xem chi tiết. Thanh toán của đồ án là mô phỏng.

## Các vai trò

Thanh bên giữ toàn bộ chức năng theo tài khoản đang đăng nhập. Nhấn **Ctrl+F** rồi nhập tên chức năng, không cần gõ dấu; nhấn **Esc** trong ô tìm để hiển thị lại tất cả.

- **Khách hàng:** tìm phòng, đặt phòng, khách lưu trú, thanh toán, công nợ, dịch vụ và đánh giá.
- **Chủ nhà:** chỗ nghỉ, ảnh, lịch, đặt phòng, dịch vụ, nhân sự, doanh thu và báo cáo.
- **Quản lý:** bài đăng, công việc, kiểm tra phòng, sự cố, ưu đãi, báo cáo và tài chính trong phạm vi phân công.
- **Lễ tân:** xác nhận đơn, nhận/trả phòng, thu tiền và hồ sơ lưu trú.
- **Nhân viên:** nhiệm vụ, cập nhật tiến độ, dịch vụ và báo cáo hư hỏng.
- **Công an:** hồ sơ, tiếp nhận/bổ sung, tra cứu và thống kê trong khu vực được phân công.
- **Admin:** tài khoản, vai trò, phân công phạm vi và tổng quan hệ thống.

Tab **Danh sách** giữ đầy đủ các cột; kéo thanh ngang để xem phần ngoài khung. Chọn dòng để cập nhật mục đang thao tác. Tab **Thông tin chi tiết** hiển thị cả các phần dữ liệu lồng nhau. **Đã xem** lưu các danh sách trong phiên để quay lại nhanh; đăng xuất sẽ xóa dữ liệu phiên trên giao diện.

Các lựa chọn hiển thị tiếng Việt vẫn gửi đúng mã nghiệp vụ. Giao diện khóa biểu mẫu khi đang xử lý, giữ bản nháp khi chuyển chức năng và giữ kết quả khi máy chủ báo lỗi. Mật khẩu không được lưu vào bản nháp. Xác nhận hủy đơn, phân quyền và các thao tác quan trọng vẫn được giữ.

## Kết nối và máy chủ

Bấm trạng thái kết nối ở góc trên để mở địa chỉ/cổng hoặc ngắt kết nối. Khi mất kết nối, phần thiết lập xuất hiện lại. Không đóng Server khi Client đang làm việc.

Cửa sổ Server có trạng thái TCP, MySQL, số Client và số yêu cầu thực tế; các nút khởi động, dừng, kiểm tra MySQL và xóa phần nhật ký đang hiển thị. Xóa hiển thị không xóa dữ liệu nghiệp vụ.

## Kiểm tra khi sửa giao diện

```powershell
python -B -m unittest discover -s tests -v
python -B tests/integration_mysql_demo.py --env DUONG_DAN_ENV_KIEM_THU
python -B tests/integration_portable_catalog.py
```

Kiểm thử GUI bao gồm mọi biểu mẫu của cả 7 vai trò, mã lựa chọn, lịch ngày, bản nháp, khóa thao tác khi chờ, lọc/sắp xếp và xác nhận hủy. Kiểm thử MySQL dùng database ngẫu nhiên riêng và đi hết vòng đời đặt phòng; kiểm thử danh mục đối chiếu 54 phòng và 255 ảnh qua TCP. Xem README để chuẩn bị môi trường kiểm thử.
