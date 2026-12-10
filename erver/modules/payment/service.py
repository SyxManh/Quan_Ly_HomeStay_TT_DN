from server.database.connection import fetch_one, fetch_all, transaction
from server.core.errors import AppError, require, ok

def outstanding_amount(cur, booking_id, total):
    """Call while holding the booking lock; support old rows with stale remaining_amount."""
    cur.execute("""SELECT COALESCE(SUM(amount),0) AS paid FROM payments
        WHERE booking_id=%s AND status='SUCCESS' AND payment_type IN ('DEPOSIT','REMAINING')""",
        (booking_id,))
    return max(0, total - cur.fetchone()["paid"])

def _my_booking(ctx, booking_id):
    b=fetch_one("SELECT * FROM bookings WHERE id=%s AND customer_id=%s",(booking_id,ctx["user"]["id"]))
    if not b: raise AppError("Không tìm thấy đơn đặt phòng của bạn")
    return b

def pay_deposit(ctx,data):
    require(data,"bookingId","method")
    method=str(data["method"]).upper()
    if method not in ("VNPAY","VIETQR"):
        raise AppError("Phương thức phải là VNPAY hoặc VIETQR")
    b=_my_booking(ctx,data["bookingId"])
    if b["booking_status"]!="WAITING_DEPOSIT":
        raise AppError("Đơn không ở trạng thái chờ đặt cọc")
    with transaction() as (conn,cur):
        cur.execute("SELECT * FROM bookings WHERE id=%s FOR UPDATE",(b["id"],))
        current=cur.fetchone()
        if current["booking_status"]!="WAITING_DEPOSIT":
            raise AppError("Đơn đã được xử lý")
        cur.execute("INSERT INTO payments(booking_id,payment_type,method,amount,status) VALUES(%s,'DEPOSIT',%s,%s,'SUCCESS')",
                    (b["id"],method,b["deposit_amount"]))
        cur.execute("UPDATE bookings SET payment_status='DEPOSITED',booking_status='PENDING_APPROVAL' WHERE id=%s",(b["id"],))
    return ok({"bookingId":b["id"],"depositAmount":float(b["deposit_amount"]),"bookingStatus":"PENDING_APPROVAL"},
              "Đặt cọc thành công, đơn đang chờ Lễ tân duyệt")

def pay_remaining_customer(ctx,data):
    require(data,"bookingId","method")
    b=_my_booking(ctx,data["bookingId"])
    if b["booking_status"] not in ("APPROVED","CHECKED_IN"):
        raise AppError("Chỉ thanh toán phần còn lại sau khi đơn được duyệt")
    if b["payment_status"]=="PAID":
        raise AppError("Khoản còn lại đã được thanh toán")
    method=str(data["method"]).upper()
    if method=="AT_COUNTER":
        return ok({"remainingAmount":float(b["remaining_amount"])},"Vui lòng thanh toán tại quầy Lễ tân")
    if method!="ONLINE":
        raise AppError("Hình thức phải là ONLINE hoặc AT_COUNTER")
    with transaction() as (conn,cur):
        cur.execute("SELECT payment_status, booking_status, total_amount FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        current = cur.fetchone()
        if current["booking_status"] not in ("APPROVED", "CHECKED_IN") or current["payment_status"] == "PAID":
            raise AppError("Đơn đã được thanh toán hoặc không còn ở trạng thái hợp lệ")
        amount = outstanding_amount(cur, b["id"], current["total_amount"])
        cur.execute("INSERT INTO payments(booking_id,payment_type,method,amount,status) VALUES(%s,'REMAINING','ONLINE',%s,'SUCCESS')",
                    (b["id"],amount))
        cur.execute("UPDATE bookings SET payment_status='PAID',remaining_amount=0 WHERE id=%s",(b["id"],))
    return ok({"bookingId":b["id"],"paymentStatus":"PAID"},"Đã thanh toán phần còn lại")

def debt(ctx,data):
    require(data,"bookingId")
    b=_my_booking(ctx,data["bookingId"])
    return ok({"totalAmount":float(b["total_amount"]),"depositAmount":float(b["deposit_amount"]),
               "depositPaid":b["payment_status"]!="UNPAID","remainingAmount":float(b["remaining_amount"]),
               "remainingPaid":b["payment_status"]=="PAID"})

def collect_remaining(ctx,data):
    require(data,"bookingId","method")
    b=fetch_one("SELECT b.* FROM bookings b JOIN homestays h ON h.id=b.homestay_id WHERE b.id=%s",(data["bookingId"],))
    if not b: raise AppError("Không tìm thấy đơn")
    from server.modules.common import can_access_homestay
    can_access_homestay(ctx,b["homestay_id"])
    if b["booking_status"] not in ("APPROVED","CHECKED_IN"):
        raise AppError("Đơn chưa ở trạng thái thu tiền")
    if b["payment_status"]=="PAID": raise AppError("Khoản còn lại đã được thanh toán")
    method=str(data["method"]).upper()
    if method not in ("CASH","TRANSFER"): raise AppError("Hình thức phải là CASH hoặc TRANSFER")
    with transaction() as (conn,cur):
        cur.execute("SELECT payment_status, booking_status, total_amount FROM bookings WHERE id=%s FOR UPDATE", (b["id"],))
        current = cur.fetchone()
        if current["booking_status"] not in ("APPROVED", "CHECKED_IN") or current["payment_status"] == "PAID":
            raise AppError("Đơn đã được thanh toán hoặc không còn ở trạng thái hợp lệ")
        amount = outstanding_amount(cur, b["id"], current["total_amount"])
        cur.execute("INSERT INTO payments(booking_id,payment_type,method,amount,received_by,status) VALUES(%s,'REMAINING',%s,%s,%s,'SUCCESS')",
                    (b["id"],method,amount,ctx["user"]["id"]))
        cur.execute("UPDATE bookings SET payment_status='PAID',remaining_amount=0 WHERE id=%s",(b["id"],))
    return ok({"receiptAmount":float(amount),"paymentStatus":"PAID"},"Đã thu phần còn lại")

def finance_view(ctx,data):
    from server.core.scope import scope_clause
    scope,args=scope_clause(ctx,"b.homestay_id")
    sql="SELECT p.* FROM payments p JOIN bookings b ON b.id=p.booking_id WHERE "+scope
    if data.get("from"): sql+=" AND DATE(p.created_at)>=%s"; args.append(data["from"])
    if data.get("to"): sql+=" AND DATE(p.created_at)<=%s"; args.append(data["to"])
    rows=fetch_all(sql+" ORDER BY p.created_at DESC",tuple(args))
    totals={}
    for r in rows: totals[r["payment_type"]]=totals.get(r["payment_type"],0)+float(r["amount"])
    return ok({"payments":rows,"deposits":totals.get("DEPOSIT",0),"remaining":totals.get("REMAINING",0),
               "refunds":totals.get("REFUND",0),"unreconciled":sum(1 for r in rows if not r["reconciled"])})

def reconcile(ctx,data):
    from server.core.scope import scope_clause
    scope,args=scope_clause(ctx,"b.homestay_id")
    sql="UPDATE payments p JOIN bookings b ON b.id=p.booking_id SET p.reconciled=1 WHERE p.reconciled=0 AND "+scope
    if data.get("from"): sql+=" AND DATE(p.created_at)>=%s"; args.append(data["from"])
    if data.get("to"): sql+=" AND DATE(p.created_at)<=%s"; args.append(data["to"])
    with transaction() as (conn,cur):
        cur.execute(sql,tuple(args)); n=cur.rowcount
    return ok({"reconciled":n},f"Đã đối soát {n} giao dịch")
