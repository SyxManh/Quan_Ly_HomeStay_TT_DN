# Đối chiếu Homestay và Smart Parking

Đối chiếu ngày 15/12/2026 từ ZIP `smart_parking-main (1).zip` do nhóm cung cấp và mã nguồn Homestay hiện tại. Đây là rà soát mã nguồn tham khảo; chưa chạy toàn bộ PostgreSQL, PySide6, camera hoặc dịch vụ OCR của Smart Parking. ZIP không có phiếu chấm nên không thể khẳng định lý do giảng viên cho A+ hoặc cam kết điểm của Homestay.

## Những điểm mạnh có bằng chứng trong Smart Parking

**Các module phối hợp thành một câu chuyện demo.** `client/composition.py` ghép màn hình theo vai trò; `tests/integration/test_postgres_workflows.py` có luồng đăng ký xe → duyệt/gán chỗ → vào/ra → thanh toán qua TCP. Một thay đổi của cư dân tạo ra công việc thực tế cho quản lý và nhân viên, giúp chứng minh kiến trúc mạng thay vì chỉ mở từng biểu mẫu riêng.

**Có xử lý mạng hai chiều.** `modules/core_network/client/network/socket_client.py` phân biệt response theo request_id và push; `server/models/session_manager.py` trong module core quản lý kết nối, heartbeat và thu hồi phiên; `server/services/realtime.py` và module thông báo có cập nhật trạng thái. Đây là điểm sâu về Lập trình mạng, không thể thay bằng đổi màu giao diện.

**Màn hình chuyên biệt và sản phẩm đầu ra.** `dashboard_view.py`, `dashboard_charts.py`, các màn hình duyệt xe, cổng vào/ra và `invoice_export.py` có giao diện phù hợp nhiệm vụ, biểu đồ và xuất chứng từ. `server/window.py` và `packet_details.py` phục vụ quan sát trao đổi mạng. Không chỉ có danh sách và ô nhập chung.

**Tài liệu và bằng chứng kiểm thử có cấu trúc.** README giải thích cài đặt/LAN, phân công module; mỗi module có README, kế hoạch và test. `tests/integration/tcp_contract.json` trong ZIP thực tế có 101 route (tài liệu `mvc-verification.md` vẫn ghi 92 action, vì vậy không coi mọi số liệu trong README là đã xác minh). Có 87 định nghĩa hàm test trong 9 tệp test theo phân tích AST, không đồng nghĩa đã chạy đạt 87 test trên máy hiện tại và không phải thước đo điểm số.

Những đặc điểm trên có thể giúp bài trình bày thuyết phục hơn. Điểm A+ thực tế còn phụ thuộc rubric môn học, thuyết trình, trả lời câu hỏi, mức hoàn thành từng thành viên và điều kiện demo.

## Homestay trước khi hoàn thiện đợt này

Đã có 7 vai trò, MVC/TCP/MySQL, phân quyền và phạm vi tại Server, vòng đời đặt phòng đầy đủ, khóa dòng chống trùng lịch, danh mục 54 hạng phòng/255 ảnh, giao diện Tkinter thống nhất và CI. Bộ kiểm thử trước đợt này có 48 test tự động cùng 93 yêu cầu nghiệp vụ MySQL.

Các khoảng trống cụ thể: thống kê chủ yếu hiện như văn bản; số đơn chưa áp dụng nhất quán bộ lọc ngày; báo cáo chưa loại giao dịch thất bại ở mọi nơi; chưa xuất CSV; token chưa có thời hạn/thu hồi theo tài khoản; tài liệu còn ghi giao diện Console. Có test mạng nhiều Client nhưng chưa chứng minh hai yêu cầu đặt cùng ngày và đặt cọc cùng đơn cạnh tranh trên MySQL thật.

## Thay đổi đã thực hiện

- Dashboard cho Chủ nhà, Quản lý và Admin: thẻ thu cọc/thu còn lại/hoàn/thu ròng, biểu đồ tối đa 12 tháng, phân bố trạng thái đơn; giữ nguyên tab chi tiết dữ liệu.
- Báo cáo dùng phạm vi sở hữu/phân công tại Server. Ngày tạo đơn và ngày giao dịch được ghi rõ; chỉ tính payment SUCCESS. Giao dịch FAILED vẫn hiện trong danh sách để đối chiếu nhưng không được cộng tổng hoặc đối soát như giao dịch thành công.
- Xuất CSV theo tab đang xem: hỗ trợ tiếng Việt, giữ số 0 đầu, bỏ mật khẩu/token/ảnh base64, xử lý ô có thể bị Excel hiểu thành công thức.
- Tự cập nhật sau 30 giây cho các action đọc được cho phép; bỏ qua khi đang chờ hoặc sửa biểu mẫu, không tự gửi lại thao tác ghi.
- Token hết hạn sau 8 giờ; đổi mật khẩu thu hồi phiên khác, khóa/đổi vai trò thu hồi mọi phiên. Giao diện xóa dữ liệu phiên và trở về đăng nhập khi hết hạn. Không cho hạ quyền Admin hoạt động cuối cùng.
- Test cạnh tranh đặt phòng/đặt cọc, lọc ngày/phạm vi/doanh thu, phiên, CSV và đường đi GUI → worker → TCP → MySQL. CI chạy cả GUI qua Xvfb và MySQL riêng.
- Cập nhật kiến trúc, đối chiếu báo cáo/code và kịch bản demo để nhóm có thể giải thích thay đổi.

Không chép source, ảnh hoặc giao diện Smart Parking vào Homestay. Giữ Tkinter và MySQL để bảo toàn bài đã tích hợp; đổi sang PySide6 hoặc thêm AI không tự động làm bài tốt hơn khi không phục vụ yêu cầu Homestay.

## Giới hạn cần nói đúng khi bảo vệ

Homestay hiện làm mới bằng polling, chưa có push/heartbeat như Smart Parking. Chưa có TLS, gửi OTP qua email/SMS, xuất PDF chứng từ hoặc xác thực cổng thanh toán thật. Danh mục phòng lấy từ nguồn được ghi trong từng phòng, không xác nhận được tình trạng phòng và giá thực tế theo thời gian thực. VNPAY/VIETQR là mô phỏng; camera/OCR của bài tham khảo không liên quan trực tiếp đến yêu cầu Homestay.

Không dùng số lượng chức năng, số test hoặc hình thức giao diện để bảo đảm A+. Bằng chứng quan trọng là chạy ổn, dữ liệu đúng, hai máy phối hợp được và mỗi thành viên giải thích được phần mình phụ trách.
