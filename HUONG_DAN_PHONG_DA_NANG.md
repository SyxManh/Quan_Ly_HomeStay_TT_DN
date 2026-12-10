# Phòng ở trung tâm Đà Nẵng

Bản cập nhật bổ sung **54 hạng phòng tại 9 cơ sở thật, kèm 255 ảnh**, lấy từ trang chính thức và thông tin đối chiếu ngày **09/12/2026**. Dữ liệu nằm sẵn trong `data/danang_center/catalog.json`, ảnh PNG nằm trong `data/danang_center/photos/`. Không cần mạng khi nhập dữ liệu hoặc xem ảnh trong ứng dụng.

Phạm vi: lõi trung tâm Hải Châu quanh Bạch Đằng, chợ Hàn, cầu Rồng, Phan Châu Trinh, Hoàng Diệu, Lê Duẩn, Nguyễn Văn Linh và đoạn đường 2 Tháng 9 gần công viên APEC. “Hải Châu” là nhãn khu vực tương thích với dự án gốc, không phải dữ liệu địa giới hành chính hiện hành. Không thêm cơ sở ở khu biển Mỹ Khê, Sơn Trà, Ngũ Hành Sơn, Hội An hay vùng ngoại ô.

## Nhập vào ứng dụng

**Cách khuyến nghị khi chuyển ZIP sang máy khác:** giải nén toàn bộ vào thư mục mới, chạy `BAT_DAU_TAI_DAY.bat`. Máy cần Python 3.10+ và MySQL Server 8.x; script tự nạp dữ liệu và ảnh, sau đó mở cả Server và Client. Chỉ dùng các bước thủ công dưới đây nếu muốn nhập vào database đang dùng. Có ảnh trong ZIP không đồng nghĩa ảnh đã được liên kết với ID trong MySQL của máy nhận.

1. Giải nén dự án. Chạy `setup.bat` nếu chưa có môi trường Python.
2. Cấu hình `.env` theo `.env.example`, bảo đảm MySQL đang chạy và tài khoản có quyền trên database.
3. Với database mới, chạy `database/schema.sql` rồi `python -m server.seed_demo` để tạo các tài khoản demo của dự án gốc. Với database có sẵn, giữ nguyên dữ liệu và dùng tài khoản vai trò HOST đang hoạt động.
4. Chạy `import_danang_center.bat`, hoặc lệnh:

```powershell
python -X utf8 -m server.seed_danang_center
```

Nếu tài khoản chủ nhà khác email mặc định:

```powershell
python -X utf8 -m server.seed_danang_center --host-email email_chu_nha_cua_ban
```

5. Mở lại Server và Client bằng các tệp khởi động GUI có sẵn. Đăng nhập khách hàng, mở **Khám phá Homestay**, bấm **Xem chi tiết** để xem thông số, nguồn, điện thoại và chuyển **Ảnh trước / Ảnh tiếp**.

Lệnh nhập chỉ bổ sung các hạng phòng chưa có; chạy lại không tạo trùng, không xóa đơn đặt phòng, không ghi đè bài đăng hay ảnh bìa đã được thay thủ công. Ánh xạ nguồn với ID thực được lưu trong bảng `danang_catalog_imports`. Ảnh được chép đúng ID MySQL sang `data/homestay_photos/`. Không gán tự động các cơ sở thật cho tài khoản quản lý, lễ tân hoặc công an; dùng chức năng phân công của dự án khi cần.

Tài khoản HOST trong đồ án là tài khoản quản lý dữ liệu mô phỏng, không chứng minh quan hệ sở hữu/hợp tác với khách sạn. Mẫu `Homestay Cầu Rồng View` do `seed_demo` của dự án gốc tạo vẫn là dữ liệu giả lập riêng.

## Mức độ xác thực

- **Tên cơ sở, địa chỉ, loại phòng, ảnh:** lấy từ trang chính thức. Mục Family Suite bị lặp trên website Avora đã được gộp; không tự tạo các số phòng 101/102 hoặc nhân số lượng phòng vật lý.
- **Diện tích, giường, hướng nhìn:** lấy theo từng trang phòng; phần mô tả ghi rõ các trường hợp nguồn tự mâu thuẫn hoặc bỏ trống. Không suy diễn rằng mọi phòng đều có hướng sông, ban công, bồn tắm hoặc bếp.
- **Sức chứa:** ưu tiên số người lớn công bố; thông tin trẻ em nằm trong ghi chú. Trường hợp chỉ có cấu hình giường hoặc thiếu sức chứa được ghi rõ là giới hạn bảo thủ phục vụ mô phỏng, cần xác nhận với cơ sở.
- **Giá:** 8 hạng phòng Mitisa có giá niêm yết công khai từ 1.299.000 đến 2.699.000 đồng/đêm. Các mức này chỉ tham khảo vì website không công bố ngày hiệu lực và đầy đủ điều kiện thuế phí. 46 hạng còn lại hiện **Liên hệ báo giá**. Giá 0 trong database là quy ước thiếu báo giá; Server chặn tạo đơn với giá này. Các phòng thiếu giá được loại khỏi bộ lọc giá.
- **Lịch trống, chính sách đặt cọc/hủy và dịch vụ trả phí:** không đồng bộ với khách sạn thật. Không tạo đánh giá, doanh số hoặc thông tin còn phòng giả. Luồng đặt phòng/thanh toán của dự án vẫn phục vụ mô phỏng.
- **Ảnh:** lưu ảnh thật từ gallery của từng hạng phòng, có URL ảnh gốc, trang nguồn, kích thước và SHA-256 trong manifest. Ảnh đã được thu nhỏ và chuyển PNG để phù hợp Tkinter/TCP (tối đa 180 KB/ảnh). Quyền ảnh thuộc cơ sở/website nguồn; nguồn công khai không mặc nhiên là giấy phép sử dụng thương mại.

## Nguồn

- [Vanda Hotel](https://www.vandahotel.vn/rooms/) — 5 hạng phòng, 03 Nguyễn Văn Linh.
- [Sanouva Danang](https://www.sanouvadanang.com/en/room-suite.html) — 7 hạng phòng, 68 Phan Châu Trinh. Một số thông số đối chiếu thêm [ONDA](https://stay.onda.me/en/property/sanouva-danang-hotel-8449824).
- [HAIAN Riverfront](https://www.haianriverfronthotel.com/rooms) — 7 hạng phòng, 182 Bạch Đằng.
- [Avora Hotel](https://avorahotels.com/rooms/1) — 4 hạng phòng, 170 Bạch Đằng.
- [Avora Boutique](https://avorahotels.com/rooms/2) — 6 hạng phòng, 136 Lê Duẩn.
- [Central Hotel & Spa](http://centralhoteldanang.com/en/rooms.html) — 5 hạng phòng, 21–23 Hoàng Diệu.
- [Central Boutique](http://centralhoteldanang.com/en/central-boutique-hotel.html) — 2 loại studio, 60 đường 2 Tháng 9. Đọc nội dung công khai qua HTTP vì chứng chỉ HTTPS của website đã hết hạn khi kiểm tra.
- [Brilliant Hotel](https://brillianthotel.vn/rooms/) — 10 hạng phòng, 162 Bạch Đằng.
- [Mitisa Hotel](https://mitisahotel.com/) — 8 hạng phòng, 67–69 Nguyễn Văn Linh.

Nguồn từng phòng và từng ảnh được lưu chi tiết trong manifest; mô tả hiển thị trong ứng dụng cũng chứa liên kết nguồn.

## Kiểm tra

```powershell
python -X utf8 -m server.seed_danang_center --check
python -B -m unittest discover -s tests -p test_danang_catalog.py -v
python -B -m unittest discover -s tests -p test_guided_gui.py -v
```

Kiểm thử bổ sung kiểm tra tính hợp lệ toàn bộ dữ liệu/ảnh, nhập hai lần không trùng, giữ nguyên bài đăng và ảnh đã sửa, tải ảnh cho cả các mục sau mục 24, chuyển gallery và chặn đặt phòng khi thiếu giá. Kiểm thử nhập dùng SQLite trong bộ nhớ để kiểm tra luồng dữ liệu; không thay thế kiểm thử MySQL thật.
