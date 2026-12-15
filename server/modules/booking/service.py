import re
import json
from datetime import date
from server.database.connection import fetch_one, fetch_all, execute, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import nights, today
from server.modules.booking.models import BookingAmounts
from common.form_rules import validate_fields

ACTIVE_BOOKING_STATES = ("WAITING_DEPOSIT", "PENDING_APPROVAL", "APPROVED", "CHECKED_IN")

def _validate_guests(guests, count, exact=True):
    if not isinstance(guests, list) or not guests:
        raise AppError("Chưa khai báo thông tin khách lưu trú")
    if len(guests) > int(count) or (exact and len(guests) != int(count)):
        raise AppError(f"Cần khai báo đúng {count} khách (hiện có {len(guests)})")
    seen = set()
    for i, guest in enumerate(guests, 1):
        cccd = str(guest.get("cccd",""))
        if not guest.get("fullName") or not re.fullmatch(r"\d{12}", cccd):
            raise AppError(f"Khách {i}: cần họ tên và CCCD đủ 12 chữ số")
        if cccd in seen:
            raise AppError(f"Khách {i}: trùng số CCCD")
        seen.add(cccd)

def create(ctx, data):
    validate_fields(data)
    require(data, "homestayId", "checkIn", "checkOut", "guestCount")
    check_in = date.fromisoformat(str(data["checkIn"])[:10])
    check_out = date.fromisoformat(str(data["checkOut"])[:10])
    if check_in < date.today():
        raise AppError("Ngày nhận phòng không được ở quá khứ")
    if check_out <= check_in:
        raise AppError("Ngày trả phòng phải sau ngày nhận phòng")
    count = int(data["guestCount"])
    if count < 1:
        raise AppError("Số lượng khách không hợp lệ")
    if data.get("guests"):
        _validate_guests(data["guests"], count, exact=False)

    # Khóa dòng homestay trong transaction để tránh hai khách đặt trùng lịch đồng thời.
    with transaction() as (conn, cur):
        cur.execute("SELECT * FROM homestays WHERE id=%s FOR UPDATE", (data["homestayId"],))
        h = cur.fetchone()
        if not h or h["status"] != "APPROVED":
            raise AppError("Homestay không khả dụng")
        if float(h['price_per_night']) <= 0:
            raise AppError('Phòng chưa có giá xác nhận. Vui lòng liên hệ cơ sở theo thông tin trong chi tiết phòng.')
        if count > h["max_guests"]:
            raise AppError(f"Homestay chỉ nhận tối đa {h['max_guests']} khách")
        cur.execute("""SELECT id FROM bookings WHERE homestay_id=%s
            AND booking_status IN ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED','CHECKED_IN')
            AND check_in < %s AND check_out > %s LIMIT 1""",
            (h["id"], check_out.isoformat(), check_in.isoformat()))
        if cur.fetchone():
            raise AppError("Khoảng ngày đã có người đặt, vui lòng chọn ngày khác")
        cur.execute("""SELECT id FROM calendar_closures WHERE homestay_id=%s
            AND start_date < %s AND end_date > %s LIMIT 1""",
            (h["id"], check_out.isoformat(), check_in.isoformat()))
        if cur.fetchone():
            raise AppError("Homestay tạm ngưng nhận khách trong khoảng ngày này")

        n = (check_out - check_in).days
        subtotal = n * float(h["price_per_night"])
        chosen_services = []
        service_ids = data.get("serviceIds", []) or []
        if not isinstance(service_ids, list):
            raise AppError("Danh sách dịch vụ không hợp lệ")
        if len(set(map(str, service_ids))) != len(service_ids):
            raise AppError("Không được chọn trùng dịch vụ")
        for sid in service_ids:
            cur.execute("SELECT * FROM services WHERE id=%s AND homestay_id=%s AND is_active=1", (sid,h["id"]))
            svc = cur.fetchone()
            if not svc:
                raise AppError("Dịch vụ không tồn tại, đã ngừng hoặc không thuộc Homestay đã chọn")
            chosen_services.append(svc)
            subtotal += float(svc["price"])
        discount = 0
        promo_code = data.get("promoCode")
        if promo_code:
            cur.execute("SELECT * FROM promotions WHERE code=%s AND is_active=1 FOR UPDATE", (str(promo_code).upper(),))
            promo = cur.fetchone()
            if not promo or str(promo["expiry_date"]) < today():
                raise AppError("Mã khuyến mãi không hợp lệ hoặc đã hết hạn")
            if promo["usage_limit"] and promo["used_count"] >= promo["usage_limit"]:
                raise AppError("Mã khuyến mãi đã hết lượt dùng")
            discount = min(round(subtotal * float(promo["discount_percent"]) / 100), float(promo["max_discount"]))
            cur.execute("UPDATE promotions SET used_count=used_count+1 WHERE id=%s", (promo["id"],))
        # Theo góp ý của thầy: bỏ thiết lập tỷ lệ cọc riêng; áp dụng mặc định 30%.
        amounts = BookingAmounts.calculate(subtotal, discount, 30.0)
        total, deposit_percent, deposit, remaining = amounts.total, amounts.deposit_percent, amounts.deposit, amounts.remaining
        cur.execute("""INSERT INTO bookings(customer_id,homestay_id,check_in,check_out,guest_count,
            subtotal,discount_amount,total_amount,deposit_percent,deposit_amount,remaining_amount,
            booking_status,payment_status,promo_code)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'WAITING_DEPOSIT','UNPAID',%s)""",
            (ctx["user"]["id"],h["id"],check_in.isoformat(),check_out.isoformat(),count,
             subtotal,discount,total,deposit_percent,deposit,remaining,promo_code))
        booking_id = cur.lastrowid
        for svc in chosen_services:
            cur.execute("""INSERT INTO booking_services(booking_id,service_id,service_name,quantity,unit_price,total_price)
                VALUES(%s,%s,%s,1,%s,%s)""",
                (booking_id,svc["id"],svc["service_name"],svc["price"],svc["price"]))
        for guest in data.get("guests", []) or []:
            cur.execute("INSERT INTO booking_guests(booking_id,full_name,cccd) VALUES(%s,%s,%s)",
                        (booking_id,guest["fullName"],guest["cccd"]))
    return ok({"bookingId":booking_id,"bookingStatus":"WAITING_DEPOSIT","totalAmount":total,
               "depositAmount":deposit,"remainingAmount":remaining,"depositPercent":30},
              "Đã tạo đơn đặt phòng. Vui lòng đặt cọc để gửi đơn cho Lễ tân duyệt")

def _my_booking(ctx, booking_id):
    b = fetch_one("SELECT * FROM bookings WHERE id=%s AND customer_id=%s", (booking_id,ctx["user"]["id"]))
    if not b:
        raise AppError("Không tìm thấy đơn đặt phòng của bạn")
    return b

def declare_guests(ctx, data):
    require(data,"bookingId","guests")
    b = _my_booking(ctx,data["bookingId"])
    if b["booking_status"] not in ("WAITING_DEPOSIT","PENDING_APPROVAL","APPROVED"):
        raise AppError("Đơn không còn ở trạng thái cho phép khai báo khách")
    _validate_guests(data["guests"],b["guest_count"],exact=True)
    with transaction() as (conn,cur):
        cur.execute("SELECT booking_status FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        if cur.fetchone()["booking_status"] not in ("WAITING_DEPOSIT", "PENDING_APPROVAL", "APPROVED"):
            raise AppError("Đơn không còn cho phép thay đổi khách lưu trú")
        cur.execute("DELETE FROM booking_guests WHERE booking_id=%s",(b["id"],))
        for g in data["guests"]:
            cur.execute("INSERT INTO booking_guests(booking_id,full_name,cccd) VALUES(%s,%s,%s)",
                        (b["id"],g["fullName"],g["cccd"]))
    return ok(data["guests"],"Đã lưu thông tin khách khai báo")

def my_list(ctx):
    return ok(fetch_all("""SELECT b.id,b.homestay_id,h.title AS homestay,h.address,h.district,b.check_in,b.check_out,b.guest_count,
        b.total_amount,b.deposit_amount,b.booking_status,b.payment_status FROM bookings b
        JOIN homestays h ON h.id=b.homestay_id WHERE b.customer_id=%s ORDER BY b.created_at DESC""",
        (ctx["user"]["id"],)))

def detail(ctx,data):
    require(data,"bookingId")
    b = _my_booking(ctx,data["bookingId"])
    room=fetch_one('SELECT id,title,address,district,description,amenities,nearby_landmarks,max_guests,price_per_night,status FROM homestays WHERE id=%s',(b['homestay_id'],))
    if room:
        for field in ('amenities','nearby_landmarks'):
            try:room[field]=json.loads(room.get(field) or '[]')
            except (ValueError,TypeError):room[field]=room.get(field) or []
    b['room']=room
    b['cancellation']=cancellation_terms(b)
    b["guests"] = fetch_all("SELECT full_name,cccd FROM booking_guests WHERE booking_id=%s",(b["id"],))
    b["services"] = fetch_all("SELECT * FROM booking_services WHERE booking_id=%s",(b["id"],))
    b["serviceRequests"] = fetch_all("SELECT * FROM service_requests WHERE booking_id=%s",(b["id"],))
    b["payments"] = fetch_all("SELECT * FROM payments WHERE booking_id=%s ORDER BY created_at",(b["id"],))
    return ok(b)


def room_photo(ctx,data):
    require(data,'bookingId')
    b=_my_booking(ctx,data['bookingId'])
    from server.modules.homestay.photos import _read
    # An owned booking authorizes review even if the listing is no longer public.
    return _read(b['homestay_id'],data)


def cancellation_terms(b):
    allowed=b['booking_status'] in ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED')
    refund=0
    if allowed and b['payment_status']!='UNPAID':
        days_before=(date.fromisoformat(str(b['check_in'])[:10])-date.today()).days
        if days_before>=2:refund=float(b['deposit_amount'])
    return {'allowed':allowed,'refundAmount':refund,
            'policy':'Chưa đặt cọc: hủy không phát sinh hoàn tiền. Đã đặt cọc: hoàn cọc nếu còn ít nhất 2 ngày trước ngày nhận; dưới 2 ngày không hoàn cọc. Đơn đang lưu trú hoặc đã kết thúc không thể hủy.'}

def cancel(ctx,data):
    require(data,"bookingId")
    b = _my_booking(ctx,data["bookingId"])
    with transaction() as (conn,cur):
        cur.execute("SELECT * FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        b = cur.fetchone()
        terms=cancellation_terms(b)
        if not terms['allowed']:
            raise AppError("Đơn không thể hủy ở trạng thái hiện tại")
        refund=terms['refundAmount']
        cur.execute("UPDATE bookings SET booking_status='CANCELLED',cancel_reason=%s,refund_amount=%s WHERE id=%s",
                    (data.get("reason") or "Khách hủy",refund,b["id"]))
        release_promotion(cur, b)
        if refund:
            cur.execute("INSERT INTO payments(booking_id,payment_type,method,amount,status) VALUES(%s,'REFUND','AUTO',%s,'SUCCESS')",
                        (b["id"],refund))
    return ok({"bookingId":b["id"],"refundAmount":refund},
              f"Đã hủy đơn. Số tiền hoàn: {refund:,.0f}đ")

def review_create(ctx,data):
    require(data,"bookingId","rating")
    b = _my_booking(ctx,data["bookingId"])
    if b["booking_status"] != "COMPLETED":
        raise AppError("Chỉ đánh giá sau khi hoàn tất lưu trú")
    rating = int(data["rating"])
    if rating < 1 or rating > 5:
        raise AppError("Số sao phải từ 1 đến 5")
    if fetch_one("SELECT id FROM reviews WHERE booking_id=%s",(b["id"],)):
        raise AppError("Đơn này đã được đánh giá")
    rid,_=execute("INSERT INTO reviews(booking_id,homestay_id,customer_id,rating,comment) VALUES(%s,%s,%s,%s,%s)",
                  (b["id"],b["homestay_id"],ctx["user"]["id"],rating,data.get("comment","")))
    return ok({"reviewId":rid},"Cảm ơn bạn đã đánh giá")

def review_update(ctx,data):
    require(data,"reviewId")
    r=fetch_one("SELECT * FROM reviews WHERE id=%s AND customer_id=%s",(data["reviewId"],ctx["user"]["id"]))
    if not r: raise AppError("Không tìm thấy đánh giá của bạn")
    rating=int(data.get("rating") or r["rating"])
    if rating<1 or rating>5: raise AppError("Số sao phải từ 1 đến 5")
    comment=data.get("comment") if data.get("comment") not in (None,"") else r["comment"]
    execute("UPDATE reviews SET rating=%s,comment=%s,updated_at=NOW() WHERE id=%s",(rating,comment,r["id"]))
    return ok({"reviewId":r["id"],"rating":rating,"comment":comment},"Đã cập nhật đánh giá")

def review_mine(ctx):
    return ok(fetch_all("SELECT * FROM reviews WHERE customer_id=%s ORDER BY created_at DESC",(ctx["user"]["id"],)))


def release_promotion(cur, booking):
    # The caller holds the booking lock and permits only its first cancellation/rejection.
    if booking.get('promo_code'):
        cur.execute("UPDATE promotions SET used_count=CASE WHEN used_count>0 THEN used_count-1 ELSE 0 END WHERE code=%s",
                    (booking['promo_code'],))
