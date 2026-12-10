import re
from datetime import date
from server.modules.booking.service import release_promotion
from server.database.connection import fetch_one, fetch_all, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay

def _booking_for_staff(ctx, booking_id):
    b=fetch_one("SELECT * FROM bookings WHERE id=%s",(booking_id,))
    if not b: raise AppError("Không tìm thấy đơn")
    can_access_homestay(ctx,b["homestay_id"])
    return b

def pending_list(ctx):
    ids=[r["homestay_id"] for r in fetch_all("SELECT homestay_id FROM user_homestays WHERE user_id=%s",(ctx["user"]["id"],))]
    if not ids: return ok([])
    marks=",".join(["%s"]*len(ids))
    rows=fetch_all(f"""SELECT b.id,b.homestay_id,h.title AS homestay,b.check_in,b.check_out,
        b.guest_count,b.deposit_amount FROM bookings b JOIN homestays h ON h.id=b.homestay_id
        WHERE b.booking_status='PENDING_APPROVAL' AND b.homestay_id IN ({marks}) ORDER BY b.created_at""",tuple(ids))
    return ok(rows)

def approve(ctx,data):
    require(data,"bookingId")
    b=_booking_for_staff(ctx,data["bookingId"])
    with transaction() as (conn,cur):
        cur.execute("SELECT booking_status FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        if cur.fetchone()["booking_status"] != "PENDING_APPROVAL":
            raise AppError("Đơn không ở trạng thái chờ duyệt")
        cur.execute("UPDATE bookings SET booking_status='APPROVED',updated_at=NOW() WHERE id=%s",(b["id"],))
    return ok({"bookingId":b["id"],"bookingStatus":"APPROVED"},"Đã duyệt đơn")

def reject(ctx,data):
    require(data,"bookingId","reason")
    b=_booking_for_staff(ctx,data["bookingId"])
    with transaction() as (conn,cur):
        cur.execute("SELECT * FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        b = cur.fetchone()
        if b["booking_status"] != "PENDING_APPROVAL":
            raise AppError("Đơn không ở trạng thái chờ duyệt")
        release_promotion(cur, b)
        cur.execute("UPDATE bookings SET booking_status='REJECTED',cancel_reason=%s,refund_amount=deposit_amount WHERE id=%s",
                    (data["reason"],b["id"]))
        cur.execute("INSERT INTO payments(booking_id,payment_type,method,amount,status) VALUES(%s,'REFUND','AUTO',%s,'SUCCESS')",
                    (b["id"],b["deposit_amount"]))
    return ok({"bookingId":b["id"],"refundAmount":float(b["deposit_amount"])},"Đã từ chối đơn và ghi nhận hoàn cọc")

def checkin(ctx,data):
    require(data,"bookingId","cccds")
    b=_booking_for_staff(ctx,data["bookingId"])
    raw=data["cccds"]
    given=raw if isinstance(raw,list) else [x.strip() for x in str(raw).split(",") if x.strip()]
    if any(not re.fullmatch(r"\d{12}",str(x)) for x in given):
        raise AppError("Mỗi CCCD phải đủ 12 chữ số")
    with transaction() as (conn,cur):
        cur.execute("SELECT * FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        b = cur.fetchone()
        if b["booking_status"] != "APPROVED":
            raise AppError("Đơn đã được Check-in hoặc không còn hợp lệ")
        if date.today() < date.fromisoformat(str(b["check_in"])[:10]):
            raise AppError("Chưa đến ngày nhận phòng")
        if date.today() >= date.fromisoformat(str(b["check_out"])[:10]):
            raise AppError("Đã hết khoảng thời gian lưu trú của đơn")
        cur.execute("SELECT full_name,cccd FROM booking_guests WHERE booking_id=%s", (b["id"],))
        guests = cur.fetchall()
        if len(guests) != int(b["guest_count"]):
            raise AppError("Khách chưa khai báo đủ thông tin lưu trú")
        declared = {g["cccd"] for g in guests}
        if set(given) != declared or len(given) != len(declared):
            raise AppError("CCCD không khớp danh sách khách đã khai báo")
        if int(b["guest_count"]) >= 2:
            cur.execute("SELECT id FROM residence_declarations WHERE booking_id=%s AND declaration_type='TAM_TRU'", (b["id"],))
            if not cur.fetchone():
                raise AppError("Cần gửi khai báo tạm trú trước khi Check-in")
        cur.execute("""INSERT INTO check_ins(booking_id,receptionist_id,cccd_verified,note)
            VALUES(%s,%s,1,%s)""",(b["id"],ctx["user"]["id"],data.get("note","")))
        cur.execute("UPDATE bookings SET booking_status='CHECKED_IN',updated_at=NOW() WHERE id=%s",(b["id"],))
    return ok({"bookingId":b["id"],"bookingStatus":"CHECKED_IN","guests":guests},
              "Check-in thành công; thông tin CCCD đã được xác minh")

def staying_list(ctx):
    ids=[r["homestay_id"] for r in fetch_all("SELECT homestay_id FROM user_homestays WHERE user_id=%s",(ctx["user"]["id"],))]
    if not ids: return ok([])
    marks=",".join(["%s"]*len(ids))
    return ok(fetch_all(f"""SELECT b.id AS booking_id,h.title AS homestay,g.full_name,g.cccd,b.check_out
        FROM bookings b JOIN homestays h ON h.id=b.homestay_id
        JOIN booking_guests g ON g.booking_id=b.id
        WHERE b.booking_status='CHECKED_IN' AND b.homestay_id IN ({marks})""",tuple(ids)))
