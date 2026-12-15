# Quản lý Homestay trung tâm Đà Nẵng — Nhóm F5

Bản tích hợp các nhánh thành viên: Python MVC, giao diện Tkinter, MySQL và TCP/JSON Lines. Có 7 vai trò, luồng đăng nhập → tìm phòng → đặt cọc → duyệt đơn → khai báo lưu trú → nhận phòng → dịch vụ → thanh toán → trả phòng → đánh giá.

## Chạy trên Windows

1. Cài **Python 3.10+ có Tkinter** và **MySQL Server 8.x**. Chỉ cài MySQL Workbench chưa đủ.
2. Clone repository hoặc tải ZIP rồi giải nén toàn bộ vào một thư mục mới.
3. Chạy **BAT_DAU_TAI_DAY.bat**.

Lần đầu cần Internet để cài thư viện. Chương trình tự tạo môi trường Python, database demo riêng, nhập **54 hạng phòng và 255 ảnh**, kiểm tra đủ dữ liệu rồi mở Server và Client. Các lần sau chạy lại cùng tệp. Giữ Server mở trong khi sử dụng Client.

Database demo chỉ lắng nghe ở máy cục bộ, tự chọn cổng trống và lưu trong .runtime/; không cần mật khẩu MySQL của người gửi. Tệp .env, môi trường ảo và dữ liệu runtime không được đưa lên GitHub. Nguồn phòng/ảnh và giới hạn giá được ghi trong [hướng dẫn dữ liệu](HUONG_DAN_PHONG_DA_NANG.md).

Tài khoản demo dùng chung mật khẩu **123456**:

- Khách hàng: customer@homestay.vn.
- Chủ nhà: host@homestay.vn.
- Quản lý: manager@homestay.vn.
- Lễ tân: letan@homestay.vn.
- Nhân viên: nhanvien@homestay.vn.
- Công an: congan@homestay.vn.
- Admin: admin@homestay.vn.

Admin phân công Quản lý/Công an qua **Phạm vi phụ trách**; Chủ nhà phân công Lễ tân/Nhân viên/Quản lý qua chức năng nhân sự. Database demo không tự gán Công an vào mọi cơ sở. Phòng chưa có báo giá xác nhận hiển thị **Liên hệ báo giá** và không thể đặt với giá 0. Thanh toán VNPAY/VIETQR là mô phỏng của đồ án.

**Tạo phòng → duyệt → đặt:** Chủ nhà chọn **Thêm chỗ nghỉ**, nhập giá và chọn ảnh bìa JPG/PNG/WebP tối đa **10 MB** ngay trong biểu mẫu. Chủ nhà vào **Quản lý nhân sự → Gán nhân sự**, chọn chỗ nghỉ, nhập email tài khoản Quản lý và vai trò **MANAGER**. Quản lý đăng nhập, mở **Duyệt bài đăng Homestay → Danh sách bài chờ duyệt**, xem ảnh rồi duyệt hoặc yêu cầu sửa kèm lý do. Chỉ Quản lý được phân công có quyền duyệt bài; Admin quản trị tài khoản/phạm vi và xem tổng quan, không duyệt bài. Sau khi duyệt, Khách hàng bấm **Đặt phòng** trên thẻ hoặc **Đặt phòng này** trong chi tiết; phòng đã chọn được điền sẵn. Khách chưa đăng nhập được chuyển về đúng phòng sau khi đăng nhập.

**Đặt trực tiếp trên phòng:** mở **Khám phá chỗ nghỉ**, bấm **Đặt phòng** ở góc phải ảnh của phòng muốn chọn. Cửa sổ riêng giữ đúng tên phòng, chỉ cần chọn ngày nhận/trả, số khách; có thể tích dịch vụ và nhập/chọn mã giảm giá. Phần tạm tính và nút **Xác nhận đặt phòng** luôn ở cuối cửa sổ. Tạo đơn xong, bấm **Tiếp tục đặt cọc**; mã đơn được chọn sẵn. Menu **Chọn phòng để đặt** dẫn về danh sách thẻ phòng, không yêu cầu chọn lại phòng trong combobox. Khách chưa đăng nhập quay về cửa sổ của đúng phòng sau khi đăng nhập.

**Xem lại phòng đã đặt:** vào **Chuyến đi của tôi** để thấy thẻ ảnh từng đơn, ngày ở và tổng tiền. Bấm **Xem phòng** để mở ảnh, địa chỉ, mô tả và tiện ích; **Chi tiết đơn** xem giá/ngày/dịch vụ đã ghi nhận trong đơn. Tạo đơn xong cũng có ngay nút **Xem phòng đã đặt**. Khách chỉ xem được đơn của mình, kể cả khi bài đăng đã ngừng công khai. Ảnh/mô tả là thông tin hiện tại của phòng, không phải bản chụp tại thời điểm đặt; số tiền và ngày ở lấy từ đơn đã lưu.

Nếu đặt nhầm, chọn **Đặt nhầm? Hủy đơn** hoặc **Hủy đơn** trên thẻ chuyến đi. Ứng dụng hiện đúng tên phòng, ngày ở và tiền hoàn cọc dự kiến để xác nhận. Chưa cọc thì không phát sinh hoàn tiền; đã cọc và còn ít nhất 2 ngày trước ngày nhận thì hoàn cọc, dưới 2 ngày không hoàn cọc theo giả định của báo cáo. Server tính lại trong transaction; đơn đang lưu trú/đã kết thúc không được hủy. Sau đó Khách có thể chọn và đặt lại phòng khác.

Mặc định danh sách ưu tiên phòng có giá; các phòng chưa có giá vẫn hiển thị **Liên hệ báo giá**. Chọn **Chỉ phòng đặt được** để lọc các phòng đã duyệt, có giá. Ảnh lớn được Server kiểm tra, xoay đúng chiều và tối ưu cạnh dài tối đa 2048 px trước khi lưu; giao thức TCP hỗ trợ thông điệp tối đa 16 MB. Ảnh bài đăng chưa duyệt chỉ Chủ nhà sở hữu hoặc Quản lý được phân công xem được.

## Giao diện desktop mới

Client và Server dùng giao diện xanh ngọc thống nhất, thẻ phòng có ảnh, bố cục tự điều chỉnh theo chiều rộng cửa sổ và bảng dữ liệu đầy đủ. Nhấn **Ctrl+F** để tìm chức năng, dùng **Lịch** để chọn ngày, mở **Lọc theo giá** khi cần. Tìm nhanh và sắp xếp trên thẻ phòng không làm mất danh sách hoặc dữ liệu đang nhập. [Hướng dẫn giao diện](docs/GIAO_DIEN_DESKTOP.md) giải thích thao tác cho từng vai trò.

Chủ nhà mở **Doanh thu**, Quản lý/Admin mở **Tổng quan hoạt động / Tổng quan hệ thống** để xem thẻ số liệu và biểu đồ thu ròng theo tháng. **Xuất CSV** xuất dữ liệu trong tab đang xem, có tiếng Việt và mở được bằng Excel. Một số danh sách nghiệp vụ tự cập nhật sau 30 giây; có thể tắt và không gửi lại thao tác ghi. Phiên đăng nhập tự hết hạn sau 8 giờ.

[Kịch bản demo và câu hỏi bảo vệ](docs/DEMO_VA_BAO_VE.md) · [Đối chiếu với dự án tham khảo](docs/SO_SANH_SMART_PARKING.md)

## Dùng MySQL đã cấu hình

Chạy setup.bat, sao chép .env.example thành .env, cấu hình tài khoản MySQL và chạy database/schema.sql. Sau đó:

```powershell
python -m server.seed_demo
python -m server.seed_danang_center
python -m server.gui_main
```

Mở terminal khác trong cùng môi trường Python và chạy `python -m client.gui_main`. Nếu database dùng tài khoản chủ nhà khác email demo, nhập bằng `python -m server.seed_danang_center --host-email EMAIL_CHU_NHA`.

## Code thành viên và bản tích hợp

- feature/01-core-mvc: nền tảng Client/Server MVC, TCP, xác thực và phân quyền — Võ Quang Cường.
- feature/hung-homestay: Homestay, tìm kiếm, lịch, ảnh và quản lý chủ nhà — Nguyễn Mạnh Hùng.
- feature/03-booking: đặt phòng, thông tin khách và thanh toán — Hồ Sỹ Mạnh.
- feature/04-payment-stay: thanh toán, nhận phòng và trả phòng — Trần Đức Mạnh.
- member5-operation: dịch vụ, công việc, lưu trú, sự cố, báo cáo và schema — Đào Xuân Thành.

Lịch sử các nhánh được giữ qua merge commit. [Ghi chú tích hợp](docs/INTEGRATION.md) mô tả schema chung, xử lý phần thanh toán trùng và chuyển đổi handler của thành viên 5. Các module bổ sung để nối toàn bộ ứng dụng và dữ liệu phòng được đối chiếu từ ZIP đầy đủ do nhóm cung cấp.

## Kiểm tra

```powershell
python -B -m unittest discover -s tests -v
python -B tests/integration_mysql_demo.py --env DUONG_DAN_ENV_KIEM_THU --gui
python -B tests/integration_portable_catalog.py
```

Kiểm thử MySQL cần quyền tạo/xóa database kiểm thử, chỉ dùng database tên homestay_test_<mã ngẫu nhiên> và tự xóa sau khi xong. Kiểm thử ảnh chạy sau khi chuẩn bị database demo riêng; đối chiếu 54 kết quả và SHA-256 của toàn bộ 255 ảnh qua TCP. Trên Linux, chạy test GUI bằng `xvfb-run -a python -B -m unittest discover -s tests -v`.

main.py là trang Flask giới thiệu cũ cho Railway; ứng dụng nghiệp vụ chạy bằng các module server và client nêu trên.
