# Kịch bản demo và bảo vệ Homestay F5

## Chuẩn bị

Giải nén ZIP mới hoàn toàn, chạy `BAT_DAU_TAI_DAY.bat`. Máy cần Python có Tkinter và MySQL Server 8.x; lần đầu cần Internet cài thư viện. Xác nhận Client tìm được 54 hạng phòng, mở một phòng và chuyển đủ ảnh. Chuẩn bị ít nhất hai cửa sổ Client, một Server; dùng tài khoản demo trong README.

Để demo nghiệp vụ, Chủ nhà tạo **một chỗ nghỉ thử nghiệm có tên rõ ràng**, giá và sức chứa do nhóm tự đặt. Không sửa giá chưa xác nhận của phòng lấy từ web thành giá kinh doanh thật. Phân công Quản lý, Lễ tân và Nhân viên cho chỗ nghỉ thử; Admin gán Công an vào phạm vi cần trình bày. Chọn ngày nhận hôm nay nếu muốn demo check-in ngay.

## Luồng trình bày khoảng 10–15 phút

1. **Trưởng nhóm:** mở Server, giải thích địa chỉ/cổng, số Client và log có request_id/action/bytes/thời gian xử lý. Chỉ rõ Client không nối MySQL trực tiếp. Khi dùng LAN, Server lắng nghe IP phù hợp; Client nhập IP máy Server, không dùng 127.0.0.1 của máy mình.
2. **Chủ nhà và Quản lý:** tạo chỗ nghỉ thử, phân công nhân sự, duyệt bài đăng. Client Khách hàng tìm và xem đúng bài được duyệt. Cho thấy bài chưa duyệt không xuất hiện công khai.
3. **Khách hàng:** tạo đơn ngày hôm nay → ngày mai, hai khách, một dịch vụ bổ sung; đặt cọc mô phỏng. Chỉ rõ giá tính từ Server và dịch vụ được lưu theo giá tại lúc đặt.
4. **Lễ tân và Công an:** thấy đơn chờ, duyệt; Khách khai báo đủ hai người; Lễ tân gửi tạm trú; Công an trong phạm vi tiếp nhận. Check-in đối chiếu CCCD. Dùng dữ liệu giả được ghi rõ, không dùng CCCD thật khi chiếu màn hình.
5. **Nhân viên và thanh toán:** tạo yêu cầu dịch vụ phát sinh, chuyển IN_PROGRESS → DONE; công nợ tăng đúng một lần. Thanh toán phần còn lại, trả phòng và viết đánh giá.
6. **Chủ nhà/Quản lý:** mở Doanh thu/Tổng quan, lọc hôm nay, đối chiếu cọc + thu còn lại - hoàn tiền với giao dịch. Mở tab dữ liệu chi tiết, xuất CSV rồi đối chiếu các cột. Thu ròng chưa phải lợi nhuận.
7. **Trưởng nhóm:** chạy phép kiểm thử hai Client cạnh tranh trên database riêng; giải thích vì sao chỉ có một đơn và một tiền cọc. Cho thấy CI và các lỗi đầu vào/phạm vi đều được kiểm tra.

Tự cập nhật danh sách là polling mỗi 30 giây, có thể tắt; bấm Tải lại khi cần demo ngay. Không gọi đây là Server push.

## Lệnh nghiệm thu

```powershell
python -B -m unittest discover -s tests -v
python -B tests/integration_mysql_demo.py --env DUONG_DAN_ENV_KIEM_THU --gui
python -B -m server.seed_danang_center --check
python -B tests/integration_portable_catalog.py
```

Env kiểm thử dùng tài khoản MySQL có quyền CREATE/DROP database. Script chỉ tạo/xóa `homestay_test_<mã ngẫu nhiên>`, không dùng DB_NAME để chọn database bị xóa. Không công khai env, mật khẩu MySQL hoặc `.runtime/`. Không dùng tài khoản demo/mật khẩu mẫu trên hệ thống thực tế.

## Các câu hỏi mỗi thành viên cần trả lời được

- **TCP:** tại sao một lần recv không tương ứng một thông điệp? JSON Lines phân khung thế nào? request_id dùng để làm gì? Khi mất kết nối, vì sao không tự gửi lại thao tác thu tiền?
- **MVC:** chọn một thao tác và lần theo view → controller → TCP → router → service → transaction → MySQL → response → worker queue → view.
- **Trùng lịch:** vì sao phải khóa cùng dòng homestay trước khi kiểm tra giao nhau? Vì sao test SQLite không đủ chứng minh khóa InnoDB?
- **Phân quyền:** nếu sửa Client để gửi action Admin thì Server chặn ở đâu? Một Quản lý không được phân công sẽ nhận dữ liệu gì?
- **Thanh toán:** vì sao phải khóa đơn trước khi ghi tiền cọc? Khi dịch vụ DONE hai lần thì điều gì ngăn cộng nợ lặp? Tiền hoàn ảnh hưởng báo cáo thế nào?
- **Phiên:** token có phải JWT không? Token sống bao lâu? Sau khi mở khóa tài khoản, token cũ có hoạt động lại không?
- **Dữ liệu thật và mô phỏng:** giá chưa xác nhận hiển thị thế nào? 54 hạng phòng có phải 54 cơ sở không? Vì sao thanh toán chưa phải giao dịch ngân hàng thật?

Xem `docs/INTEGRATION.md` để giải thích cách ghép nhánh của năm thành viên. Mỗi người cần tự chạy và giải thích được phần code của mình; không chỉ đọc phần phân công.
