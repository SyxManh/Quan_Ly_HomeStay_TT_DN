# Quản lý Homestay khu vực trung tâm Đà Nẵng

## Phần Võ Quang Cường — `feature/01-core-mvc`

Nhánh này bổ sung nền tảng ứng dụng desktop Python/Tkinter, MVC, TCP Socket/JSON,
xác thực, phân quyền, kết nối MySQL và giao diện tích hợp các mô đun.

- Mã phụ trách: `client/`, `common/`, `server/core/`, `server/network/`,
  `server/database/`, `server/views/`, `server/modules/auth/`,
  `server/main.py`, `server/gui_main.py` và các script khởi động.
- `server/modules/common.py` và các `__init__.py` là phần dùng chung cần cho tích hợp.
- Kiểm thử kèm theo: giao thức, mật khẩu, controller/giao diện, TCP và kiểm tra quyền.
- Không đưa `.env`, `.venv`, dữ liệu MySQL hoặc ảnh cục bộ lên nhánh.

**Trạng thái tích hợp:** đây là phần việc của Cường, chưa phải bản chạy độc lập đầy đủ.
Router cần các mô đun homestay, booking, payment, checkin, checkout, operation,
service, residence và report của các thành viên; MySQL cần `database/schema.sql`.
Cần tích hợp các phần này trước khi khởi động server hoặc chạy toàn bộ kiểm thử.

Sau khi tích hợp: chạy `setup.bat`, chỉnh `.env` theo `.env.example`, nhập schema
MySQL, rồi chạy `start_server_gui.bat` và `start_client_gui.bat`.
Server phải hiển thị IP/cổng; client kết nối bằng TCP và trao đổi JSON.
Các module ứng dụng không sử dụng HTTP/HTTPS, REST API hoặc microservice.

**Phân biệt bản giới thiệu cũ:** `main.py` ở thư mục gốc và hướng dẫn Flask bên
dưới được giữ từ `main` để không làm thay đổi bản preview của nhóm. Flask không
phải server TCP và không phải luồng trình diễn theo yêu cầu học phần.
`requirements.txt` giữ Flask cho preview, đồng thời bổ sung thư viện MySQL/dotenv.

---

Đồ án quản lý thông tin homestay, phòng nghỉ và đặt phòng tại khu vực trung tâm thành phố Đà Nẵng.

## Công nghệ dự kiến

- Python (Flask)
- MySQL
- Railway (triển khai bản xem trước)

## Trạng thái

Repository hiện có trang giới thiệu ban đầu để triển khai thử trên Railway. Các chức năng quản lý và kết nối cơ sở dữ liệu sẽ được nhóm phát triển tiếp.

## Chạy thử trên máy

```bash
pip install -r requirements.txt
python main.py
```

Sau đó mở http://localhost:5000.
