# Bản tích hợp các nhánh thành viên

## Nguồn GitHub

Các đầu nhánh đã được gộp theo lịch sử Git:

- `feature/01-core-mvc`: `a9742396cd3e9660fcf410747d47390686ce64fc`.
- `feature/hung-homestay`: `96e7cce51b315a1b310815661cdba1883c47807c`.
- `feature/03-booking`: `f5cfecb5f448ba85ae7a011e8120d21bfb233b92`.
- `feature/04-payment-stay`: `588bd3506463292c9aa18621e431937aa9d9a408`.
- `member5-operation`: `54022f28316d856735a3f81b00d85e7d582c6cfa`.

Các commit merge giữ nguyên tác giả/lịch sử thành viên. Mã bổ sung cho schema, controller, nghiệp vụ dùng chung và chương trình chạy demo lấy từ `Homestay_Python_MVC_Chay_May_Khac.zip` của nhóm; không ghi nhận các phần bổ sung này thành commit cũ của thành viên.

## Các điểm đã thống nhất

Hai nhánh đặt phòng và lưu trú cùng thêm `payment/service.py`; nội dung giống nhau sau chuẩn hóa xuống dòng, nên dùng một module thanh toán. README riêng của thành viên 4 được giữ tại `docs/TRAN_DUC_MANH_PAYMENT_STAY.md`.

Nền tảng TCP định tuyến tới `controller.handle(action, ctx, data)` và các service trả `success/message/data`. Handler thành viên 5 dùng `(data, db_conn)` cùng phản hồi `status`, bảng `staff_tasks`/`room_inspections`, các cột `room_id`, `guest_name`, `quantity` của voucher và trạng thái `COMPLETED` cho dịch vụ. Những hợp đồng đó khác với phần đặt phòng, công nợ, phân quyền và GUI đã được các thành viên khác đưa lên.

Bản chạy chung sử dụng `database/schema.sql` duy nhất và các module `operation/service.py`, `service/service.py`, `residence/service.py`, `report/service.py` cùng controller còn thiếu từ ZIP đầy đủ. Quy tắc giao việc, kiểm tra phòng, báo cáo sự cố, lưu trú, voucher và thống kê được đưa vào hợp đồng này với kiểm tra phiên đăng nhập/phạm vi cơ sở. Các bản handler/schema nguyên gốc thành viên 5 được giữ trong `docs/legacy/member5/` để đối chiếu, không import vào runtime và không chạy cạnh schema chuẩn.

Dịch vụ hoàn tất dùng `DONE`, công việc dùng `ASSIGNED → IN_PROGRESS → DONE`, hồ sơ lưu trú dùng `SENT/RECEIVED/NEED_MORE`. Chi phí dịch vụ phát sinh được cộng và đối chiếu với sổ thanh toán trong transaction có khóa đơn. Bảng `tasks`, `room_checks`, `declaration_people` và các khóa ngoại dùng chung với `bookings`/`homestays`.

## Dữ liệu và chạy thử

Gói tích hợp có 54 hạng phòng, 255 file PNG cùng nguồn và hash; không chứa `.env`, mật khẩu, database MySQL hoặc `.venv` của máy lập trình. `BAT_DAU_TAI_DAY.bat` tạo môi trường/database cục bộ, nạp dữ liệu theo ID thực trên máy nhận và kiểm tra số ảnh trước khi mở GUI.

Bộ kiểm tra gồm test nghiệp vụ/GUI/TCP, luồng MySQL thật với cả 7 vai trò và kiểm thử 255 ảnh trên bản demo. Workflow GitHub Actions chạy test GUI dưới Xvfb và luồng MySQL trong container riêng. Xem các lệnh cụ thể trong README.

Kết quả kiểm tra cục bộ ngày 10/12/2026: 39 test nghiệp vụ/GUI/TCP đạt; MySQL thật thực hiện 93 thao tác được kiểm tra, gồm cả vòng đời từ đặt phòng tới đánh giá, các trường hợp bị từ chối và đối chiếu công nợ/phạm vi; 54 phòng và 255/255 ảnh qua TCP đúng SHA-256. Database kiểm thử có tên riêng và đã được xóa sau khi chạy; dữ liệu demo được giữ để mở ứng dụng.
