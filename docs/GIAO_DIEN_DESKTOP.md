# Sử dụng giao diện F5 Stay

Chạy `BAT_DAU_TAI_DAY.bat` sau khi giải nén toàn bộ ZIP. Giữ cửa sổ máy chủ mở. Lần đầu cần Internet để cài thư viện hiển thị ảnh Pillow cùng các thư viện của ứng dụng.

## Đăng ký và đăng nhập

Khách hàng và Chủ nhà dùng chung màn hình **Đăng nhập** ở góc trên hoặc thanh bên. Nhập email hoặc số điện thoại đã đăng ký cùng mật khẩu; Server tự xác định vai trò, không đăng nhập bằng họ tên hoặc CCCD.

Đăng ký thành công sẽ chuyển sang Đăng nhập, điền sẵn tài khoản và để trống mật khẩu. Nhập lại mật khẩu vừa tạo rồi bấm Đăng nhập. Không lưu mật khẩu vào bản nháp.

Email cần có `@` và tên miền, điện thoại đủ 10 số bắt đầu bằng 0, CCCD đủ 12 số, mật khẩu ít nhất 6 ký tự. Email/điện thoại/CCCD là duy nhất cho từng tài khoản; không thể dùng lại thông tin của tài khoản Khách để tạo thêm Chủ nhà. Nếu báo trùng, chọn **Đã có tài khoản? Đăng nhập**. Dùng các tài khoản demo riêng trong README nếu chỉ muốn thử từng vai trò.

Tài khoản cũ có email gõ thiếu `@` vẫn được giữ; có thể đăng nhập bằng số điện thoại đã lưu hoặc đúng chuỗi email đã đăng ký. Bản sửa không tự thay email, đổi vai trò hoặc xóa tài khoản cũ. Tài khoản mới chỉ tồn tại trong database của bản đang chạy; giải nén sang thư mục khác tạo database demo riêng, không tự mang theo tài khoản từ thư mục trước.

## Tìm và đặt chỗ nghỉ

- Chọn **Khám phá chỗ nghỉ** trong thanh bên. Khu vực, số khách, địa danh và bộ lọc giá được gửi đến máy chủ khi bấm **Tìm chỗ nghỉ**. Để trống để xem toàn bộ danh mục trong phạm vi được phép.
- **Khu vực / thành phố:** nhập `Hải Châu`, `Đà Nẵng` hoặc không dấu như `hai chau`, `da nang`. Tìm khớp một phần trong khu vực và địa chỉ đã lưu.
- **Địa danh / tên đường:** nhập `Cầu Rồng`, `Chợ Hàn`, `Bạch Đằng`, `Nguyễn Văn Linh` hoặc không dấu. Tìm trong danh sách địa danh và địa chỉ; không tính khoảng cách thực tế trên bản đồ.
- Các bộ lọc kết hợp bằng điều kiện **đồng thời**. Ví dụ đã chọn Hải Châu thì địa danh/tên đường cũng phải khớp chính phòng đó. Xóa các ô còn lại nếu muốn thử từng bộ lọc; lọc giá sẽ bỏ qua phòng chưa có báo giá.
- Bấm **Lọc theo giá** để mở mức giá từ/đến. Thu gọn bộ lọc vẫn giữ các giá trị đã nhập; trở lại trang tìm kiếm sẽ mở lại bộ lọc đang có giá trị.
- **Tìm nhanh** lọc theo tên hoặc địa chỉ trong kết quả vừa tải; có thể gõ không dấu. Xóa ô này để xem lại tất cả kết quả. Sắp xếp theo tên hoặc giá; phòng cần liên hệ báo giá luôn ở cuối khi sắp theo giá.
- Bấm **Xem phòng** để đọc thông tin, nguồn và ghi chú giá. Dùng **Ảnh trước / Ảnh tiếp** để xem toàn bộ ảnh của phòng; ảnh chi tiết giữ nguyên khung hình.
- Đăng nhập bằng vai trò Khách hàng để dùng **Đặt phòng**. Phòng chưa có giá xác nhận không thể đặt với giá 0.
- Nút **Đặt phòng** nằm ở góc phải ảnh trên thẻ; trong chi tiết có **Đặt phòng này** ở đầu trang. Cửa sổ riêng giữ cố định phòng đã chọn, bạn chọn ngày và số khách rồi xác nhận. Nếu chưa đăng nhập, hệ thống giữ phòng đã chọn để tiếp tục sau khi đăng nhập bằng tài khoản Khách hàng.
- Bật **Chỉ phòng đặt được** để ẩn phòng chưa có giá hoặc chưa được duyệt. Dòng “Chưa mở đặt trực tuyến” cho biết phòng còn cần liên hệ báo giá; hệ thống không tự đặt giá cho các phòng lấy từ web.
- Các ngày có nút **Lịch** hoặc **Chọn ngày**; có thể chọn trong lịch hoặc nhập `YYYY-MM-DD`. Dịch vụ bổ sung trong cửa sổ đặt phòng dùng các ô tích, cho phép chọn nhiều mục.
- Theo dõi đơn trong **Chuyến đi của tôi**, chọn một dòng rồi dùng chức năng thanh toán, khai báo khách hoặc xem chi tiết. Thanh toán của đồ án là mô phỏng.
- **Chuyến đi của tôi** có thẻ ảnh cho từng đơn. **Xem phòng** mở ảnh, tiện ích, địa chỉ của đúng phòng; **Chi tiết đơn** mở ngày ở, giá và dịch vụ của đúng đơn. Trong cửa sổ tạo đơn thành công có **Xem phòng đã đặt**; từ trang phòng đã đặt có **Về chi tiết đơn**. Khách đã đặt vẫn xem được ảnh khi bài ngừng công khai; người khác không được phép dùng mã đơn để xem.
- **Đặt nhầm? Hủy đơn** điền sẵn đúng đơn. Trước khi hủy có bước đọc lại thông tin và xác nhận tên phòng, ngày ở, tiền hoàn cọc dự kiến. Bấm Không giữ nguyên đơn; bấm Có mới gửi yêu cầu hủy. Kết quả hoàn tiền thực tế hiển thị sau khi xử lý; đơn đã hủy vẫn xem lại được ảnh phòng. Ảnh/mô tả là dữ liệu hiện tại, còn số tiền và ngày ở là dữ liệu đã lưu của đơn.

## Các vai trò

Thanh bên giữ toàn bộ chức năng theo tài khoản đang đăng nhập. Nhấn **Ctrl+F** rồi nhập tên chức năng, không cần gõ dấu; nhấn **Esc** trong ô tìm để hiển thị lại tất cả.

- **Khách hàng:** tìm phòng, đặt phòng, khách lưu trú, thanh toán, công nợ, dịch vụ và đánh giá.
- **Chủ nhà:** chỗ nghỉ, ảnh, lịch, đặt phòng, dịch vụ, nhân sự, doanh thu và báo cáo.
- **Quản lý:** bài đăng, công việc, kiểm tra phòng, sự cố, ưu đãi, báo cáo và tài chính trong phạm vi phân công.
- **Lễ tân:** xác nhận đơn, nhận/trả phòng, thu tiền và hồ sơ lưu trú.
- **Nhân viên:** nhiệm vụ, cập nhật tiến độ, dịch vụ và báo cáo hư hỏng.
- **Công an:** hồ sơ, tiếp nhận/bổ sung, tra cứu và thống kê trong khu vực được phân công.
- **Admin:** tài khoản, vai trò, phân công phạm vi và xem tổng quan hệ thống. Không duyệt bài đăng hay đơn đặt phòng.

## Chủ nhà tạo phòng và Quản lý duyệt

1. Chủ nhà mở **Thêm chỗ nghỉ**, nhập tên, địa chỉ, khu vực, giá/đêm, sức chứa. Có thể chọn **Ảnh bìa** ngay tại đây; chấp nhận JPG, PNG, WebP tối đa 10 MB.
2. Gửi xong, **Chỗ nghỉ của tôi** hiện trạng thái chờ duyệt cùng ảnh. Nếu chọn ảnh hỏng/quá lớn, Server từ chối trước khi tạo bài để tránh lưu một bài đăng thiếu ảnh ngoài ý muốn.
3. Chủ nhà vào **Quản lý nhân sự → Gán nhân sự**, chọn chỗ nghỉ, nhập email Quản lý và vai trò **MANAGER**. Quản lý đăng nhập rồi vào **Danh sách bài chờ duyệt**. Chỉ thấy và duyệt bài của cơ sở được phân công. Bấm **Xem phòng** để đọc thông tin/ảnh; bấm **Duyệt** hoặc **Duyệt bài đăng** để mở bước xác nhận. Có thể yêu cầu Chủ nhà sửa, kèm lý do.
4. Sau khi duyệt, phòng xuất hiện công khai. Khách chọn phòng và đặt bằng giá chủ nhà đã khai báo. Chủ nhà phân công Lễ tân/Nhân viên cho chỗ nghỉ để tiếp tục xử lý nhận và trả phòng. Khách đặt cọc xong thì **Lễ tân** duyệt đơn; Quản lý duyệt bài đăng, không duyệt đơn đặt phòng.

Ảnh được tối ưu và bỏ thông tin EXIF; ảnh nguồn 10 MB không được gửi nguyên dung lượng đó khi duyệt danh sách. Các ảnh PNG và thư viện ảnh có sẵn vẫn dùng được. Có thể đổi ảnh sau này trong **Cập nhật ảnh bìa**. Ảnh chưa duyệt không được tải bằng API công khai.

Tab **Danh sách** giữ đầy đủ các cột; kéo thanh ngang để xem phần ngoài khung. Chọn dòng để cập nhật mục đang thao tác. Tab **Thông tin chi tiết** hiển thị cả các phần dữ liệu lồng nhau. **Đã xem** lưu các danh sách trong phiên để quay lại nhanh; đăng xuất sẽ xóa dữ liệu phiên trên giao diện.

Các lựa chọn hiển thị tiếng Việt vẫn gửi đúng mã nghiệp vụ. Giao diện khóa biểu mẫu khi đang xử lý, giữ bản nháp khi chuyển chức năng và giữ kết quả khi máy chủ báo lỗi. Mật khẩu không được lưu vào bản nháp. Xác nhận hủy đơn, phân quyền và các thao tác quan trọng vẫn được giữ.

## Kết nối và máy chủ

Bấm trạng thái kết nối ở góc trên để mở địa chỉ/cổng hoặc ngắt kết nối. Khi mất kết nối, phần thiết lập xuất hiện lại. Không đóng Server khi Client đang làm việc.

Cửa sổ Server có trạng thái TCP, MySQL, số Client và số yêu cầu thực tế; các nút khởi động, dừng, kiểm tra MySQL và xóa phần nhật ký đang hiển thị. Xóa hiển thị không xóa dữ liệu nghiệp vụ.

## Dashboard, xuất dữ liệu và phiên

Chủ nhà dùng **Doanh thu**, Quản lý dùng **Tổng quan hoạt động**, Admin dùng **Tổng quan hệ thống**. Chọn ngày rồi gửi yêu cầu để xem thu ròng, cọc, thu còn lại và hoàn tiền. Biểu đồ hiển thị tối đa 12 tháng kết thúc ở ngày đến; tất cả số đều áp dụng phạm vi Server và chỉ tính giao dịch thành công. Có thể mở lại tab **Thông tin chi tiết** để đối chiếu dữ liệu.

**Xuất CSV** xuất đúng tab đang xem: thẻ phòng đang lọc nhanh, danh sách, chi tiết hoặc dashboard. File có UTF-8 BOM, bỏ mật khẩu/token/ảnh base64; số 0 đầu và chuỗi có thể trở thành công thức được thêm dấu nháy đơn để Excel không tự chuyển đổi. Dashboard có nhóm tổng hợp, trạng thái và dòng thu theo tháng trong cùng file.

**Tự cập nhật 30s** chỉ gửi lại các truy vấn đọc đã chọn, bỏ qua khi bận hoặc khi sửa biểu mẫu. Bỏ chọn để ngừng cập nhật. Đây là polling, không phải thông báo đẩy. **Tải lại** sẽ tải cả lựa chọn tham chiếu và danh sách tương ứng.

Mọi vai trò đều có **Hồ sơ cá nhân / Đổi mật khẩu**. Phiên tối đa 8 giờ; đổi mật khẩu đăng xuất các phiên khác. Khi bị khóa hoặc đổi vai trò, token cũ bị thu hồi và không sống lại sau khi mở khóa. Giao diện trở về đăng nhập và xóa kết quả phiên khi nhận thông báo hết hạn.

## Kiểm tra khi sửa giao diện

Luồng đặt phòng hiện tại: **Khám phá chỗ nghỉ → Đặt phòng ở góc ảnh → chọn ngày, số khách → Xác nhận đặt phòng → Tiếp tục đặt cọc**. Tên phòng được giữ cố định trong cửa sổ riêng; không chọn lại phòng bằng danh sách. Menu **Chọn phòng để đặt** mở danh sách phòng. Khách chưa đăng nhập được đưa về đúng phòng sau đăng nhập.

Bộ lọc tìm phòng gọn một hàng ở cửa sổ đủ rộng; giá nằm trong phần mở rộng. Danh sách không có trường nhập sẽ ẩn khung biểu mẫu trống. Dịch vụ dùng các ô tích, mã giảm giá nằm trong phần tùy chọn của cửa sổ đặt phòng; thanh tạm tính và nút xác nhận luôn cố định phía cuối. Lịch ngày đóng xong trả quyền thao tác về cửa sổ đặt phòng.

Client kiểm tra ngày, sức chứa và khoảng đã đặt khi mở cửa sổ để giúp người dùng sửa nhanh; Server vẫn kiểm tra lại trong transaction khi tạo đơn. Tạm tính có tính giá dịch vụ và mức trần giảm giá; số tiền cuối cùng, tiền cọc lấy từ phản hồi Server. Nút xác nhận bị khóa trong khi gửi và sau khi tạo thành công, tránh bấm lặp. Lỗi nghiệp vụ giữ nguyên phòng/ngày đã nhập để sửa; lỗi phiên xóa dữ liệu và trở về đăng nhập.

```powershell
python -B -m unittest discover -s tests -v
python -B tests/integration_mysql_demo.py --env DUONG_DAN_ENV_KIEM_THU
python -B tests/integration_portable_catalog.py
```

Kiểm thử GUI bao gồm mọi biểu mẫu của cả 7 vai trò, mã lựa chọn, lịch ngày, bản nháp, khóa thao tác khi chờ, lọc/sắp xếp và xác nhận hủy. Kiểm thử MySQL dùng database ngẫu nhiên riêng và đi hết vòng đời đặt phòng; kiểm thử danh mục đối chiếu 54 phòng và 255 ảnh qua TCP. Xem README để chuẩn bị môi trường kiểm thử.
