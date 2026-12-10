from server.database.connection import fetch_one, fetch_all, execute, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay, assigned_homestay_ids, bool_value
from server.modules.auth.service import register
from datetime import date
from common.form_rules import validate_fields
from server.core.scope import scope_clause, scoped_rows

def listing_pending(ctx):
    return ok(scoped_rows(ctx,"SELECT * FROM homestays WHERE status IN ('PENDING','NEEDS_REVISION')",'id',order=' ORDER BY created_at'))

def listing_decide(ctx,data,approve):
    require(data,"homestayId")
    h=can_access_homestay(ctx,data["homestayId"])
    if not h: raise AppError("Không tìm thấy homestay")
    if h["status"] not in ("PENDING","NEEDS_REVISION"):
        raise AppError("Bài đăng không ở trạng thái chờ duyệt")
    if approve:
        execute("UPDATE homestays SET status='APPROVED',reject_reason=NULL,updated_at=NOW() WHERE id=%s",(h["id"],))
        return ok({"homestayId":h["id"],"status":"APPROVED"},"Đã duyệt bài đăng")
    require(data,"reason")
    execute("UPDATE homestays SET status='NEEDS_REVISION',reject_reason=%s,updated_at=NOW() WHERE id=%s",
            (data["reason"],h["id"]))
    return ok({"homestayId":h["id"],"status":"NEEDS_REVISION","reason":data["reason"]},
              "Đã gửi yêu cầu chỉnh sửa cho Chủ nhà; bài đăng sẽ quay lại danh sách Quản lý duyệt sau khi cập nhật")

def today_guests(ctx,data):
    chosen=data.get("date") or date.today().isoformat()
    sql="""SELECT b.id AS booking_id,h.title AS homestay,b.check_in,b.check_out,b.booking_status,
        GROUP_CONCAT(g.full_name SEPARATOR ', ') AS guests
        FROM bookings b JOIN homestays h ON h.id=b.homestay_id
        LEFT JOIN booking_guests g ON g.booking_id=b.id
        WHERE b.booking_status IN ('APPROVED','CHECKED_IN')"""
    args=[]
    if data.get("homestayId"): sql+=" AND b.homestay_id=%s"; args.append(data["homestayId"])
    scope,args_scope=scope_clause(ctx,"b.homestay_id")
    sql+=" AND "+scope; args.extend(args_scope)
    sql+=" GROUP BY b.id"
    rows=fetch_all(sql,tuple(args))
    return ok({"date":chosen,
        "arrivals":[r for r in rows if str(r["check_in"])[:10]==chosen],
        "departures":[r for r in rows if str(r["check_out"])[:10]==chosen]})

def task_assign(ctx,data):
    require(data,"homestayId","staffEmail","type","target")
    can_access_homestay(ctx,data["homestayId"])
    typ=str(data["type"]).upper()
    if typ not in ("CLEANING","SERVICE"): raise AppError("Loại nhiệm vụ phải là CLEANING hoặc SERVICE")
    staff=fetch_one("""SELECT u.* FROM users u JOIN user_homestays uh ON uh.user_id=u.id
        WHERE u.email=%s AND u.role='STAFF' AND uh.homestay_id=%s""",(data["staffEmail"],data["homestayId"]))
    if not staff: raise AppError("Không tìm thấy nhân viên dịch vụ được phân công")
    tid,_=execute("""INSERT INTO tasks(homestay_id,staff_id,task_type,target,note,status)
        VALUES(%s,%s,%s,%s,%s,'ASSIGNED')""",
        (data["homestayId"],staff["id"],typ,data["target"],data.get("note","")))
    return ok({"taskId":tid,"staff":staff["full_name"]},"Đã giao việc cho nhân viên")

def task_list(ctx,data):
    if ctx["user"]["role"]=="STAFF":
        return ok(fetch_all("SELECT * FROM tasks WHERE staff_id=%s ORDER BY created_at DESC",(ctx["user"]["id"],)))
    rows=fetch_all("SELECT * FROM tasks ORDER BY created_at DESC")
    allowed=[]
    for r in rows:
        try: can_access_homestay(ctx,r["homestay_id"]); allowed.append(r)
        except AppError: pass
    if data.get("homestayId"):
        allowed=[r for r in allowed if int(r["homestay_id"])==int(data["homestayId"])]
    return ok(allowed)

def room_check(ctx,data):
    require(data,"homestayId","room","clean","equipmentOk")
    can_access_homestay(ctx,data["homestayId"])
    clean=bool_value(data["clean"]); equipment=bool_value(data["equipmentOk"])
    result="READY" if clean and equipment else "NOT_READY"
    rid,_=execute("""INSERT INTO room_checks(homestay_id,room,clean,equipment_ok,note,result)
        VALUES(%s,%s,%s,%s,%s,%s)""",
        (data["homestayId"],data["room"],clean,equipment,data.get("note",""),result))
    return ok({"roomCheckId":rid,"result":result},"Kết quả kiểm tra: "+("SẴN SÀNG" if result=="READY" else "CHƯA ĐẠT"))

def incident_record(ctx,data,staff=False):
    require(data,"homestayId","description" if staff else "type","content" if not staff else "description")
    can_access_homestay(ctx,data["homestayId"])
    typ="DAMAGE" if staff else str(data["type"]).upper()
    if not staff and typ not in ("COMPLAINT","ROOM_CHANGE"):
        raise AppError("Loại phải là COMPLAINT hoặc ROOM_CHANGE")
    content=data.get("description") if staff else data.get("content")
    iid,_=execute("""INSERT INTO incidents(homestay_id,incident_type,content,new_room,reporter_id,status)
        VALUES(%s,%s,%s,%s,%s,'OPEN')""",
        (data["homestayId"],typ,content,data.get("newRoom"),ctx["user"]["id"]))
    return ok({"incidentId":iid},"Đã ghi nhận và gửi báo cáo sự cố")

def incident_list(ctx):
    return ok(scoped_rows(ctx,"""SELECT i.*,h.title AS homestay,u.full_name AS reporter
        FROM incidents i JOIN homestays h ON h.id=i.homestay_id JOIN users u ON u.id=i.reporter_id
        WHERE 1=1""", "i.homestay_id", order=" ORDER BY i.created_at DESC"))

def incident_resolve(ctx,data):
    require(data,"incidentId","resolution")
    r=fetch_one("SELECT id,homestay_id FROM incidents WHERE id=%s",(data["incidentId"],))
    if not r: raise AppError("Không tìm thấy sự cố")
    can_access_homestay(ctx,r["homestay_id"])
    execute("UPDATE incidents SET status='RESOLVED',resolution=%s WHERE id=%s",(data["resolution"],r["id"]))
    return ok({"incidentId":r["id"],"status":"RESOLVED"},"Đã xử lý sự cố")

def report_send(ctx,data):
    require(data,"homestayId","kind","content")
    h=can_access_homestay(ctx,data["homestayId"])
    rid,_=execute("INSERT INTO reports(homestay_id,kind,content,from_id) VALUES(%s,%s,%s,%s)",
                  (h["id"],data["kind"],data["content"],ctx["user"]["id"]))
    return ok({"reportId":rid},"Đã gửi báo cáo cho Chủ nhà")

def promo_list():
    return ok(fetch_all("SELECT * FROM promotions ORDER BY id DESC"))

def promo_create(data):
    validate_fields(data)
    require(data,"code","discountPercent","maxDiscount","expiryDate")
    pct=float(data["discountPercent"])
    if pct<=0 or pct>100: raise AppError("Phần trăm giảm phải từ 1 đến 100")
    if fetch_one("SELECT id FROM promotions WHERE code=%s",(str(data["code"]).upper(),)):
        raise AppError("Mã khuyến mãi đã tồn tại")
    pid,_=execute("""INSERT INTO promotions(code,discount_percent,max_discount,expiry_date,usage_limit)
        VALUES(%s,%s,%s,%s,%s)""",
        (str(data["code"]).upper(),pct,float(data["maxDiscount"]),data["expiryDate"],
         int(data["usageLimit"]) if data.get("usageLimit") else None))
    return ok({"promotionId":pid},"Đã tạo voucher")

def promo_update(data):
    validate_fields(data)
    require(data,"code")
    p=fetch_one("SELECT * FROM promotions WHERE code=%s",(str(data["code"]).upper(),))
    if not p: raise AppError("Không tìm thấy voucher")
    pct=float(data.get("discountPercent") or p["discount_percent"])
    active=p["is_active"] if data.get("isActive") in (None,"") else bool_value(data["isActive"])
    execute("UPDATE promotions SET discount_percent=%s,is_active=%s WHERE id=%s",(pct,active,p["id"]))
    return ok({"code":p["code"],"isActive":active},"Đã cập nhật voucher")

def stats(ctx,data):
    if ctx["user"]["role"] != "ADMIN":
        from server.modules.payment.service import finance_view
        scope,args=scope_clause(ctx,"homestay_id")
        n=fetch_one("SELECT COUNT(*) AS n FROM bookings WHERE "+scope,tuple(args))["n"]
        h=fetch_one("SELECT COUNT(*) AS n FROM user_homestays WHERE user_id=%s",(ctx["user"]["id"],))["n"]
        finance=finance_view(ctx,data)["data"]
        return ok({"assignedHomestays":h,"totalBookings":n,"totalRevenue":finance["deposits"]+finance["remaining"]-finance["refunds"]})
    params=[]; where=" WHERE 1=1"
    if data.get("from"): where+=" AND DATE(created_at)>=%s"; params.append(data["from"])
    if data.get("to"): where+=" AND DATE(created_at)<=%s"; params.append(data["to"])
    users=fetch_one("SELECT COUNT(*) AS n FROM users")["n"]
    bookings=fetch_one("SELECT COUNT(*) AS n FROM bookings")["n"]
    homestays=fetch_one("SELECT COUNT(*) AS n FROM homestays WHERE status='APPROVED'")["n"]
    visits=fetch_one("SELECT meta_value FROM app_meta WHERE meta_key='visits'")["meta_value"]
    pay=fetch_all("SELECT payment_type,SUM(amount) AS total FROM payments"+where+" GROUP BY payment_type",tuple(params))
    sums={r["payment_type"]:float(r["total"] or 0) for r in pay}
    return ok({"users":users,"totalBookings":bookings,"approvedHomestays":homestays,"visits":visits,
        "totalRevenue":sums.get("DEPOSIT",0)+sums.get("REMAINING",0)-sums.get("REFUND",0)})

def commission(ctx,data):
    scope,args=scope_clause(ctx,'h.id')
    sql="""SELECT u.full_name AS host,
        COALESCE(SUM(CASE WHEN p.payment_type='REFUND' THEN -p.amount ELSE p.amount END),0) AS revenue
        FROM payments p JOIN bookings b ON b.id=p.booking_id
        JOIN homestays h ON h.id=b.homestay_id JOIN users u ON u.id=h.host_id
        WHERE p.status='SUCCESS' AND """+scope
    if data.get('from'): sql+=' AND DATE(p.created_at)>=%s'; args.append(data['from'])
    if data.get('to'): sql+=' AND DATE(p.created_at)<=%s'; args.append(data['to'])
    rows=fetch_all(sql+' GROUP BY u.id,u.full_name',tuple(args))
    for row in rows:
        row['revenue']=float(row['revenue']); row['commission']=round(row['revenue']*.1)
        row['payoutToHost']=row['revenue']-row['commission']
    return ok({'commissionRate':'10%','rows':rows})


def staff_task_detail(ctx,data):
    require(data,"taskId")
    t=fetch_one("SELECT * FROM tasks WHERE id=%s AND staff_id=%s",(data["taskId"],ctx["user"]["id"]))
    if not t: raise AppError("Không tìm thấy nhiệm vụ của bạn")
    return ok(t)

def staff_task_update(ctx,data):
    require(data,"taskId","status")
    t=fetch_one("SELECT * FROM tasks WHERE id=%s AND staff_id=%s",(data["taskId"],ctx["user"]["id"]))
    if not t: raise AppError("Không tìm thấy nhiệm vụ của bạn")
    status=str(data["status"]).upper()
    if status not in ("IN_PROGRESS","DONE"): raise AppError("Trạng thái phải là IN_PROGRESS hoặc DONE")
    if t["status"]=="DONE": raise AppError("Nhiệm vụ đã hoàn thành")
    execute("UPDATE tasks SET status=%s,done_note=%s,updated_at=NOW() WHERE id=%s",
            (status,data.get("note",""),t["id"]))
    return ok({"taskId":t["id"],"status":status},"Đã cập nhật tiến độ")

def admin_user_list(data):
    sql="SELECT id,full_name,email,phone,cccd,role,status FROM users"; args=[]
    if data.get("role"): sql+=" WHERE role=%s"; args.append(data["role"])
    return ok(fetch_all(sql+" ORDER BY id",tuple(args)))

def admin_user_create(data):
    require(data,"role","fullName","phone","cccd","email","password")
    role=str(data["role"]).upper()
    if role not in ("MANAGER","POLICE"): raise AppError("Admin chỉ tạo tài khoản MANAGER hoặc POLICE")
    return register(data,role)

def admin_user_status(data,active):
    require(data,"userId")
    u=fetch_one("SELECT * FROM users WHERE id=%s OR email=%s",(data["userId"],data["userId"]))
    if not u: raise AppError("Không tìm thấy tài khoản")
    if u["role"]=="ADMIN" and not active: raise AppError("Không thể khóa tài khoản Admin")
    status="ACTIVE" if active else "LOCKED"
    execute("UPDATE users SET status=%s WHERE id=%s",(status,u["id"]))
    return ok({"userId":u["id"],"status":status},"Đã cập nhật trạng thái tài khoản")

def admin_set_role(data):
    require(data,"userId","role")
    roles=("CUSTOMER","HOST","MANAGER","RECEPTIONIST","STAFF","POLICE","ADMIN")
    role=str(data["role"]).upper()
    if role not in roles: raise AppError("Vai trò không hợp lệ")
    u=fetch_one("SELECT id FROM users WHERE id=%s OR email=%s",(data["userId"],data["userId"]))
    if not u: raise AppError("Không tìm thấy tài khoản")
    execute("UPDATE users SET role=%s WHERE id=%s",(role,u["id"]))
    return ok({"userId":u["id"],"role":role},"Đã cập nhật vai trò")


def admin_scope_assign(ctx,data):
    require(data,'userId','homestayId','action')
    user=fetch_one("SELECT id,role FROM users WHERE id=%s",(data['userId'],))
    if not user or user['role'] not in ('MANAGER','POLICE'):
        raise AppError('Chọn tài khoản Quản lý hoặc Công an')
    can_access_homestay(ctx,data['homestayId'])
    if data['action']=='ASSIGN':
        execute('INSERT IGNORE INTO user_homestays(user_id,homestay_id) VALUES(%s,%s)',(user['id'],data['homestayId']))
    elif data['action']=='REMOVE':
        execute('DELETE FROM user_homestays WHERE user_id=%s AND homestay_id=%s',(user['id'],data['homestayId']))
    else: raise AppError('Chọn ASSIGN hoặc REMOVE')
    return ok(message='Đã cập nhật phạm vi phụ trách')

def admin_scope_list():
    return ok(fetch_all("""SELECT u.id AS user_id,u.full_name,u.role,h.id AS homestay_id,h.title
        FROM user_homestays uh JOIN users u ON u.id=uh.user_id JOIN homestays h ON h.id=uh.homestay_id
        WHERE u.role IN ('MANAGER','POLICE') ORDER BY u.id,h.id"""))
