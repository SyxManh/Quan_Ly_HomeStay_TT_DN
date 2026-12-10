from server.database.connection import fetch_one, fetch_all, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay
from server.modules.payment.service import outstanding_amount
import math

def checkout(ctx,data):
    require(data,"bookingId","roomCondition")
    b=fetch_one("SELECT * FROM bookings WHERE id=%s",(data["bookingId"],))
    if not b: raise AppError("Không tìm thấy đơn")
    can_access_homestay(ctx,b["homestay_id"])
    if b["booking_status"]!="CHECKED_IN": raise AppError("Đơn chưa Check-in")
    if b["payment_status"]!="PAID": raise AppError("Chưa hoàn tất khoản phải trả, không thể Check-out")
    extra=float(data.get("extraFee") or 0)
    if not math.isfinite(extra) or extra<0: raise AppError("Phụ phí không hợp lệ")
    with transaction() as (conn,cur):
        cur.execute("SELECT booking_status, payment_status, total_amount FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        current = cur.fetchone()
        if current["booking_status"] != "CHECKED_IN" or current["payment_status"] != "PAID":
            raise AppError("Đơn đã trả phòng hoặc chưa hoàn tất thanh toán")
        if outstanding_amount(cur, b["id"], current["total_amount"]) > 0:
            raise AppError("Đơn vẫn còn công nợ, cần đối chiếu thanh toán trước khi trả phòng")
        cur.execute("""INSERT INTO check_outs(booking_id,receptionist_id,room_condition,extra_fee,note)
            VALUES(%s,%s,%s,%s,%s)""",
            (b["id"],ctx["user"]["id"],data["roomCondition"],extra,data.get("note","")))
        if extra > 0:
            cur.execute("UPDATE bookings SET total_amount=total_amount+%s WHERE id=%s",
                        (extra,b["id"]))
            cur.execute("""INSERT INTO payments(booking_id,payment_type,method,amount,received_by,status)
                VALUES(%s,'REMAINING','CASH',%s,%s,'SUCCESS')""",(b["id"],extra,ctx["user"]["id"]))
        cur.execute("UPDATE bookings SET booking_status='COMPLETED',payment_status='PAID',remaining_amount=0,updated_at=NOW() WHERE id=%s",(b["id"],))
        cur.execute("""UPDATE residence_declarations SET ended_at=NOW()
            WHERE booking_id=%s AND declaration_type='TAM_TRU' AND ended_at IS NULL""",(b["id"],))
    return ok({"bookingId":b["id"],"extraFee":extra,"bookingStatus":"COMPLETED"},
              "Đã Check-out, đơn hoàn tất")

