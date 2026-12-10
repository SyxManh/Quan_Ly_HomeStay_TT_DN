# Quản lý Homestay khu vực trung tâm Đà Nẵng

## Phần Trần Đức Mạnh — `feature/04-payment-stay`

**Thành viên 4 – Payment và lưu trú**

Nhánh này phụ trách các mô đun quản lý thanh toán, giao dịch và lưu trú khách hàng trong hệ thống quản lý Homestay khu vực trung tâm Đà Nẵng.

### 1. Cấu trúc mã nguồn phụ trách

- `server/modules/payment/`: Quản lý thanh toán và giao dịch.
- `server/modules/checkin/`: Quản lý nhận phòng và xác minh CCCD.
- `server/modules/checkout/`: Quản lý trả phòng và tính phụ phí.

### 2. Chức năng phụ trách

#### Payment – Quản lý thanh toán

- Thanh toán tiền đặt cọc.
- Thanh toán phần chi phí còn lại.
- Quản lý giao dịch thanh toán.
- Duyệt hoặc từ chối đơn đặt phòng, phối hợp với thành viên 5 trong nghiệp vụ lễ tân.

#### Check-in – Quản lý nhận phòng

- Thực hiện thủ tục nhận phòng.
- Kiểm tra thông tin đặt phòng.
- Xác minh thông tin CCCD của khách hàng.

#### Check-out – Quản lý trả phòng

- Thực hiện thủ tục trả phòng.
- Tính toán các khoản phụ phí phát sinh.
- Hoàn tất quá trình lưu trú của khách hàng.

### 3. Công nghệ sử dụng

- Ngôn ngữ lập trình: Python.
- Kiến trúc phần mềm: MVC.
- Mô hình giao tiếp: Client–Server.
- Giao thức kết nối: TCP Socket.
- Định dạng trao đổi dữ liệu: JSON.
- Hệ quản trị cơ sở dữ liệu: MySQL.

### 4. Trạng thái tích hợp

Nhánh này chỉ chứa mã nguồn thuộc phạm vi công việc của thành viên 4, không bao gồm toàn bộ mã nguồn của các thành viên khác.

Các mô đun Payment, Check-in và Check-out cần được tích hợp với nền tảng MVC, Router, hệ thống xác thực, phân quyền, quản lý đặt phòng và cơ sở dữ liệu MySQL chung của nhóm.

Nhánh này chưa phải phiên bản chạy độc lập hoàn chỉnh của toàn bộ hệ thống.

### 5. Quy định mã nguồn

- Không đưa file `.env`, `venv/`, `.venv/` hoặc `__pycache__/` lên GitHub.
- Không đưa mật khẩu, thông tin CCCD thật hoặc dữ liệu cá nhân của khách hàng lên repository.
- Tuân thủ kiến trúc MVC và giao thức TCP Socket/JSON chung của nhóm.
- Không sử dụng HTTP/HTTPS, REST API hoặc microservice để thay thế giao tiếp TCP của hệ thống.

### 6. Thông tin thành viên

| Thông tin | Nội dung |
|---|---|
| Họ và tên | Trần Đức Mạnh |
| Mã sinh viên | 2351220214 |
| Nhóm | F5 |
| Vị trí | Thành viên 4 |
| Nhiệm vụ | Payment và lưu trú |
| Nhánh GitHub | feature/04-payment-stay |
| Học phần | Lập trình mạng |
