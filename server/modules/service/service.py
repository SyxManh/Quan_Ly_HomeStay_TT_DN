from server.database.connection import fetch_one, fetch_all, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay
from server.modules.payment.service import outstanding_amount

def request_service(ctx, data):
    """Lưu yêu cầu; chỉ phát sinh công nợ khi hoàn tất dịch vụ."""
    require(data, "bookingId", "serviceId", "quantity")
    qty = int(data["quantity"])
    if qty < 1:
        raise AppError("Số lượng phải lớn hơn 0")
    with transaction() as (conn, cur):
        cur.execute("SELECT * FROM bookings WHERE id=%s FOR UPDATE", (data["bookingId"],))
        b = cur.fetchone()
        if not b or b["customer_id"] != ctx["user"]["id"]:
            raise AppError("Không tìm thấy đơn đặt phòng của bạn")
        if b["booking_status"] != "CHECKED_IN":
            raise AppError("Chỉ được yêu cầu dịch vụ trong thời gian lưu trú")
        cur.execute("SELECT * FROM services WHERE id=%s AND homestay_id=%s AND is_active=1",
                    (data["serviceId"], b["homestay_id"]))
        svc = cur.fetchone()
        if not svc:
            raise AppError("Dịch vụ không khả dụng tại homestay này")
        total = float(svc["price"]) * qty
        cur.execute("""INSERT INTO service_requests(booking_id,service_id,quantity,unit_price,total_price,note)
            VALUES(%s,%s,%s,%s,%s,%s)""",
            (b["id"], svc["id"], qty, svc["price"], total, data.get("note", "")))
        request_id = cur.lastrowid
    return ok({"requestId": request_id, "totalPrice": total, "status": "REQUESTED"},
              "Đã gửi yêu cầu dịch vụ; công nợ chỉ phát sinh khi hoàn thành")

def list_requests(ctx,data):
    if ctx["user"]["role"]=="CUSTOMER":
        sql="""SELECT sr.*,s.service_name,b.id AS booking_id FROM service_requests sr
            JOIN services s ON s.id=sr.service_id JOIN bookings b ON b.id=sr.booking_id
            WHERE b.customer_id=%s"""
        return ok(fetch_all(sql,(ctx["user"]["id"],)))
    rows=fetch_all("""SELECT sr.*,s.service_name,b.homestay_id FROM service_requests sr
        JOIN services s ON s.id=sr.service_id JOIN bookings b ON b.id=sr.booking_id ORDER BY sr.requested_at DESC""")
    allowed=[]
    for r in rows:
        try:
            can_access_homestay(ctx,r["homestay_id"]); allowed.append(r)
        except AppError:
            continue
    return ok(allowed)

def update_request(ctx, data):
    require(data, "requestId", "status")
    status = str(data["status"]).upper()
    if status not in ("IN_PROGRESS", "DONE", "CANCELLED"):
        raise AppError("Trạng thái phải là IN_PROGRESS, DONE hoặc CANCELLED")
    # Khóa theo booking rồi theo request: đồng bộ với thanh toán và check-out.
    r = fetch_one("""SELECT sr.booking_id, b.homestay_id FROM service_requests sr
        JOIN bookings b ON b.id=sr.booking_id WHERE sr.id=%s""", (data["requestId"],))
    if not r:
        raise AppError("Không tìm thấy yêu cầu dịch vụ")
    can_access_homestay(ctx, r["homestay_id"])
    with transaction() as (conn, cur):
        cur.execute("SELECT * FROM bookings WHERE id=%s FOR UPDATE", (r["booking_id"],))
        b = cur.fetchone()
        if b["booking_status"] != "CHECKED_IN":
            raise AppError("Đơn không còn đang lưu trú")
        cur.execute("SELECT * FROM service_requests WHERE id=%s FOR UPDATE", (data["requestId"],))
        current = cur.fetchone()
        if not current or current["booking_id"] != b["id"]:
            raise AppError("Yêu cầu dịch vụ không hợp lệ")
        old = current["status"]
        if old in ("DONE", "CANCELLED"):
            raise AppError("Yêu cầu đã kết thúc, không thể xử lý lại")
        if status == "IN_PROGRESS" and old != "REQUESTED":
            raise AppError("Yêu cầu không còn chờ tiếp nhận")
        if status == "DONE" and old not in ("REQUESTED", "IN_PROGRESS"):
            raise AppError("Yêu cầu không thể hoàn thành")
        cur.execute("UPDATE service_requests SET status=%s,completed_at=IF(%s='DONE',NOW(),completed_at) WHERE id=%s",
                    (status, status, current["id"]))
        if status == "DONE":
            amount = current["total_price"]
            remaining = outstanding_amount(cur, b["id"], b["total_amount"] + amount)
            cur.execute("""UPDATE bookings SET total_amount=total_amount+%s,
                remaining_amount=%s,
                payment_status=%s,
                updated_at=NOW() WHERE id=%s""",
                (amount, remaining, 'PARTIAL' if remaining else 'PAID', b["id"]))
    return ok({"requestId": data["requestId"], "status": status}, "Đã cập nhật yêu cầu dịch vụ")
