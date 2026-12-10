# Hồ Sỹ Mạnh — Đặt phòng và thanh toán

Nhánh `feature/03-booking` chứa phần đặt phòng và thanh toán của hệ thống Python MVC dùng MySQL/TCP. Mã trong `server/modules/booking/` và `server/modules/payment/` được đồng bộ từ `Homestay_Python_MVC_Chay_May_Khac.zip`.

## Phạm vi

- `server/modules/booking/models.py`: tính tổng tiền, giảm giá, đặt cọc mặc định 30% và phần còn lại.
- `server/modules/booking/service.py`: tạo đơn, kiểm tra lịch và sức chứa, khai báo khách, danh sách/chi tiết đơn, hủy đơn và đánh giá sau lưu trú. Kiểm tra ngày/giá và dịch vụ được chọn; phòng chưa có giá xác nhận không được tạo đơn. Hủy đơn hoàn lượt voucher trong cùng transaction có khóa đơn.
- `server/modules/booking/controller.py`: định tuyến các action đặt phòng, đánh giá và thanh toán của khách hàng.
- `server/modules/payment/service.py`: đặt cọc, thanh toán trực tuyến hoặc tại quầy, xem công nợ, thu phần còn lại, xem tài chính và đối soát theo phạm vi phụ trách. Số phải thu được tính từ các giao dịch thành công; thanh toán hoàn tất đặt công nợ còn lại về 0.

Các tệp đặt phòng cũ được cập nhật tại cùng đường dẫn. Thanh toán được thêm thành module riêng, không tạo bản sao của module đặt phòng.

## Ghép với các phần còn lại

Đây là nhánh thành viên, cần ghép với nền tảng MVC/TCP của nhóm và schema MySQL của dự án để chạy toàn bộ ứng dụng. Các phụ thuộc dùng chung gồm:

- `common/form_rules.py`;
- `server/core/errors.py`, `server/core/scope.py`;
- `server/database/connection.py`, `server/modules/common.py`;
- các bảng `homestays`, `bookings`, `booking_guests`, `booking_services`, `services`, `calendar_closures`, `promotions`, `reviews`, `payments` và `service_requests`.

Controller đặt phòng xử lý `BOOKING_CREATE`, `BOOKING_DECLARE_GUESTS`, `BOOKING_MY_LIST`, `BOOKING_DETAIL`, `BOOKING_CANCEL`, `REVIEW_CREATE`, `REVIEW_UPDATE`, `REVIEW_MINE`, `BOOKING_PAY_DEPOSIT`, `BOOKING_PAY_REMAINING`, `BOOKING_DEBT`.

Các module khác gọi `payment.collect_remaining`, `payment.finance_view`, `payment.reconcile`, `payment.outstanding_amount` và `booking.release_promotion` theo giao diện hiện có trong ZIP. Luồng VNPAY/VIETQR là mô phỏng của đồ án.

## Kiểm thử

Kiểm tra phép tính tiền ngay trên nhánh này:

```powershell
python -B -m unittest discover -s tests -p test_booking_models.py -v
```

Sau khi ghép đầy đủ các module của nhóm:

```powershell
python -B -m unittest discover -s tests -p test_workflow_regressions.py -v
```

Kiểm thử hồi quy dùng SQLite trong bộ nhớ, bao gồm thu đúng khoản còn thiếu sau dịch vụ phát sinh, xử lý công nợ cũ, chặn thu tiền hai lần, chặn duyệt/hủy/từ chối lặp và đối chiếu điều kiện check-in/check-out. Nó cần các module `checkin`, `checkout` và `service` từ bản đầy đủ; không thay thế kiểm thử khóa InnoDB và thanh toán thực tế trên MySQL.
