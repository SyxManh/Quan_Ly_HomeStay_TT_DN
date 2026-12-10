# Nhánh thành viên đã được tích hợp

Danh sách dưới đây dựa trên các nhánh và commit thực tế đã có trên GitHub, dùng để đối chiếu nguồn code khi trình bày đồ án.

- Võ Quang Cường — nền tảng MVC/TCP, Client, xác thực và phân quyền: [feature/01-core-mvc — a974239](https://github.com/SyxManh/Quan_Ly_HomeStay_TT_DN/commit/a9742396cd3e9660fcf410747d47390686ce64fc).
- Nguyễn Mạnh Hùng — Homestay, tìm kiếm, ảnh và quản lý chủ nhà: [feature/hung-homestay — 96e7cce](https://github.com/SyxManh/Quan_Ly_HomeStay_TT_DN/commit/96e7cce51b315a1b310815661cdba1883c47807c).
- Hồ Sỹ Mạnh — đặt phòng và thanh toán: [feature/03-booking — f5cfecb](https://github.com/SyxManh/Quan_Ly_HomeStay_TT_DN/commit/f5cfecb5f448ba85ae7a011e8120d21bfb233b92).
- Trần Đức Mạnh — thanh toán, nhận phòng và trả phòng: [feature/04-payment-stay — 588bd35](https://github.com/SyxManh/Quan_Ly_HomeStay_TT_DN/commit/588bd3506463292c9aa18621e431937aa9d9a408).
- Đào Xuân Thành — vận hành, dịch vụ, lưu trú, báo cáo và schema: [member5-operation — 54022f2](https://github.com/SyxManh/Quan_Ly_HomeStay_TT_DN/commit/54022f28316d856735a3f81b00d85e7d582c6cfa).

Các nhánh được giữ lịch sử bằng merge commit. Những thay đổi ghép nối/schema và bộ chạy demo là phần tích hợp của nhóm trưởng, được ghi trong commit mới. Chi tiết chuyển đổi và kiểm thử ở [INTEGRATION.md](INTEGRATION.md).

Để kiểm tra bằng Git:

```powershell
git log --all --graph --oneline --decorate
git shortlog -sne main
git log --first-parent --oneline main
```
