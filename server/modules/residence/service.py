from server.database.connection import fetch_one, fetch_all, execute, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay
from server.core.scope import scope_clause

def _booking(ctx, booking_id):
    b=fetch_one("SELECT * FROM bookings WHERE id=%s",(booking_id,))
    if not b: raise AppError("Không tìm thấy đơn")
    can_access_homestay(ctx,b["homestay_id"])
    return b

def declare_residence(ctx,data):
    require(data,"bookingId")
    b=_booking(ctx,data["bookingId"])
    if b["booking_status"] not in ("APPROVED","CHECKED_IN"):
        raise AppError("Chỉ khai báo cho đơn đã được duyệt")
    guests=fetch_all("SELECT full_name,cccd FROM booking_guests WHERE booking_id=%s",(b["id"],))
    if len(guests)!=int(b["guest_count"]):
        raise AppError("Chưa khai báo đủ thông tin khách lưu trú")
    if fetch_one("SELECT id FROM residence_declarations WHERE booking_id=%s AND declaration_type='TAM_TRU'",(b["id"],)):
        raise AppError("Đơn này đã có hồ sơ tạm trú")
    with transaction() as (conn,cur):
        cur.execute("""INSERT INTO residence_declarations(booking_id,homestay_id,declaration_type,date_from,date_to,status,note,created_by)
            VALUES(%s,%s,'TAM_TRU',%s,%s,'SENT','',%s)""",
            (b["id"],b["homestay_id"],b["check_in"],b["check_out"],ctx["user"]["id"]))
        did=cur.lastrowid
        for g in guests:
            cur.execute("INSERT INTO declaration_people(declaration_id,full_name,cccd) VALUES(%s,%s,%s)",
                        (did,g["full_name"],g["cccd"]))
    return ok({"declarationId":did,"people":len(guests)},"Đã gửi khai báo tạm trú")

def declare_absence(ctx,data):
    require(data,"cccd","reason","from","to")
    rows=fetch_all("""SELECT b.*,g.full_name,g.cccd FROM bookings b JOIN booking_guests g ON g.booking_id=b.id
        WHERE b.booking_status='CHECKED_IN' AND g.cccd=%s""",(data["cccd"],))
    chosen=None
    for row in rows:
        try:
            can_access_homestay(ctx,row["homestay_id"]); chosen=row; break
        except AppError:
            pass
    if not chosen: raise AppError("Không tìm thấy khách đang lưu trú với CCCD này")
    with transaction() as (conn,cur):
        cur.execute("""INSERT INTO residence_declarations(booking_id,homestay_id,declaration_type,date_from,date_to,status,note,created_by)
            VALUES(%s,%s,'TAM_VANG',%s,%s,'SENT',%s,%s)""",
            (chosen["id"],chosen["homestay_id"],data["from"],data["to"],data["reason"],ctx["user"]["id"]))
        did=cur.lastrowid
        cur.execute("INSERT INTO declaration_people(declaration_id,full_name,cccd) VALUES(%s,%s,%s)",
                    (did,chosen["full_name"],chosen["cccd"]))
    return ok({"declarationId":did},"Đã gửi khai báo tạm vắng")

def declaration_list(ctx,data):
    rows=fetch_all("""SELECT d.*,h.title AS homestay,
        (SELECT COUNT(*) FROM declaration_people p WHERE p.declaration_id=d.id) AS people
        FROM residence_declarations d JOIN homestays h ON h.id=d.homestay_id
        WHERE 1=1 ORDER BY d.created_at DESC""")
    allowed=[]
    for r in rows:
        try:
            can_access_homestay(ctx,r["homestay_id"])
            if not data.get("status") or r["status"]==data["status"]:
                allowed.append(r)
        except AppError:
            continue
    return ok(allowed)

def supplement(ctx,data):
    require(data,"declarationId","info")
    d=fetch_one("SELECT * FROM residence_declarations WHERE id=%s",(data["declarationId"],))
    if not d: raise AppError("Không tìm thấy hồ sơ")
    can_access_homestay(ctx,d["homestay_id"])
    if d["status"]!="NEED_MORE": raise AppError("Hồ sơ không có yêu cầu bổ sung")
    execute("UPDATE residence_declarations SET supplement=%s,status='SENT' WHERE id=%s",(data["info"],d["id"]))
    return ok({"declarationId":d["id"]},"Đã bổ sung và gửi lại hồ sơ")

def police_list(ctx,data):
    sql="""SELECT d.id,d.declaration_type,d.date_from,d.date_to,d.status,h.title AS homestay,
        (SELECT COUNT(*) FROM declaration_people p WHERE p.declaration_id=d.id) AS people
        FROM residence_declarations d JOIN homestays h ON h.id=d.homestay_id WHERE 1=1"""
    scope,args=scope_clause(ctx,"d.homestay_id")
    sql+=" AND "+scope
    if data.get("status"): sql+=" AND d.status=%s"; args.append(data["status"])
    if data.get("type"): sql+=" AND d.declaration_type=%s"; args.append(data["type"])
    return ok(fetch_all(sql+" ORDER BY d.created_at DESC",tuple(args)))

def police_detail(ctx,data):
    require(data,"declarationId")
    d=fetch_one("SELECT d.*,h.title AS homestay FROM residence_declarations d JOIN homestays h ON h.id=d.homestay_id WHERE d.id=%s",(data["declarationId"],))
    if not d: raise AppError("Không tìm thấy hồ sơ")
    can_access_homestay(ctx,d["homestay_id"])
    d["people"]=fetch_all("SELECT full_name,cccd FROM declaration_people WHERE declaration_id=%s",(d["id"],))
    return ok(d)

def police_receive(ctx,data):
    require(data,"declarationId")
    d=fetch_one("SELECT id,homestay_id FROM residence_declarations WHERE id=%s",(data["declarationId"],))
    if not d: raise AppError("Không tìm thấy hồ sơ")
    can_access_homestay(ctx,d["homestay_id"])
    execute("UPDATE residence_declarations SET status='RECEIVED',received_by=%s WHERE id=%s",(ctx["user"]["id"],d["id"]))
    return ok({"declarationId":d["id"],"status":"RECEIVED"},"Đã tiếp nhận hồ sơ")

def police_request_more(ctx,data):
    require(data,"declarationId","note")
    d=fetch_one("SELECT id,homestay_id FROM residence_declarations WHERE id=%s",(data["declarationId"],))
    if not d: raise AppError("Không tìm thấy hồ sơ")
    can_access_homestay(ctx,d["homestay_id"])
    execute("UPDATE residence_declarations SET status='NEED_MORE',note=%s WHERE id=%s",(data["note"],d["id"]))
    return ok({"declarationId":d["id"],"status":"NEED_MORE"},"Đã yêu cầu bổ sung hồ sơ")

def police_lookup(ctx,data):
    require(data,"cccd")
    scope,args=scope_clause(ctx,"d.homestay_id")
    rows=fetch_all("""SELECT d.id AS declaration_id,d.declaration_type,d.date_from,d.date_to,d.status,h.title AS homestay
        FROM declaration_people p JOIN residence_declarations d ON d.id=p.declaration_id
        JOIN homestays h ON h.id=d.homestay_id WHERE p.cccd=%s AND """+scope,(data["cccd"],*args))
    return ok(rows)

def police_stats(ctx,data):
    sql="""SELECT d.declaration_type,d.status,COUNT(DISTINCT d.id) AS declarations,COUNT(p.id) AS people
        FROM residence_declarations d LEFT JOIN declaration_people p ON p.declaration_id=d.id WHERE 1=1"""
    scope,args=scope_clause(ctx,"d.homestay_id")
    sql+=" AND "+scope
    if data.get("from"): sql+=" AND d.date_from>=%s"; args.append(data["from"])
    if data.get("to"): sql+=" AND d.date_from<=%s"; args.append(data["to"])
    sql+=" GROUP BY d.declaration_type,d.status"
    return ok(fetch_all(sql,tuple(args)))
