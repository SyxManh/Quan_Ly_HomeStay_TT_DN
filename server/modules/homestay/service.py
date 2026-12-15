import json
import re
import unicodedata
from common.form_rules import validate_fields
from server.database.connection import fetch_one, fetch_all, execute, transaction
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay, assigned_homestay_ids, nights, today

def _decode_list(value):
    try:
        return json.loads(value or "[]")
    except Exception:
        return []

def _location_pattern(value):
    text=unicodedata.normalize('NFC',' '.join(str(value).split())).casefold()
    text=re.sub(r'^(?:(?:quận|quan|q\.?|thành phố|thanh pho|tp\.?|đường|duong|đ\.|d\.|phố|pho)\s+)+','',text)
    text=text.replace('đ','d')
    return '%'+text.replace('!','!!').replace('%','!%').replace('_','!_')+'%'


def _location_condition(columns):
    # Schema is utf8mb4. Explicit collation ignores accents/case; Đ needs folding separately.
    return '('+' OR '.join("REPLACE(REPLACE("+column+",'Đ','D'),'đ','d') COLLATE utf8mb4_unicode_ci LIKE %s ESCAPE '!'"
                           for column in columns)+')'


def search(data):
    sql = "SELECT * FROM homestays WHERE status='APPROVED'"
    args = []
    if data.get('minPrice') or data.get('maxPrice'):
        sql += ' AND price_per_night>0'
    if str(data.get('district') or '').strip():
        sql += ' AND '+_location_condition(('district','address'))
        args.extend([_location_pattern(data['district'])]*2)
    if data.get("guests"):
        sql += " AND max_guests>=%s"; args.append(int(data["guests"]))
    if data.get("minPrice"):
        sql += " AND price_per_night>=%s"; args.append(float(data["minPrice"]))
    if data.get("maxPrice"):
        sql += " AND price_per_night<=%s"; args.append(float(data["maxPrice"]))
    if str(data.get('landmark') or '').strip():
        sql += ' AND '+_location_condition(('nearby_landmarks','address'))
        args.extend([_location_pattern(data['landmark'])]*2)
    rows = fetch_all(sql + " ORDER BY created_at DESC", tuple(args))
    execute("UPDATE app_meta SET meta_value=meta_value+1 WHERE meta_key='visits'")
    return ok(rows)

def detail(data):
    require(data, "homestayId")
    h = fetch_one("SELECT * FROM homestays WHERE id=%s AND status='APPROVED'", (data["homestayId"],))
    if not h:
        raise AppError("Không tìm thấy homestay")
    h["amenities"] = _decode_list(h["amenities"])
    h["nearbyLandmarks"] = _decode_list(h["nearby_landmarks"])
    h["services"] = fetch_all("SELECT id,service_name AS serviceName,description,price,unit FROM services WHERE homestay_id=%s AND is_active=1", (h["id"],))
    h["reviews"] = fetch_all("SELECT r.rating,r.comment,r.created_at,u.full_name FROM reviews r JOIN users u ON u.id=r.customer_id WHERE r.homestay_id=%s ORDER BY r.created_at DESC", (h["id"],))
    avg = fetch_one("SELECT AVG(rating) AS avg_rating FROM reviews WHERE homestay_id=%s", (h["id"],))
    h["averageRating"] = round(float(avg["avg_rating"]), 1) if avg and avg["avg_rating"] is not None else None
    return ok(h)

def availability(data):
    require(data, "homestayId")
    bookings = fetch_all(
        """SELECT check_in AS start,check_out AS end,'BOOKED' AS type FROM bookings
           WHERE homestay_id=%s AND booking_status IN
           ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED','CHECKED_IN')""",
        (data["homestayId"],)
    )
    closed = fetch_all(
        "SELECT start_date AS start,end_date AS end,'CLOSED' AS type FROM calendar_closures WHERE homestay_id=%s",
        (data["homestayId"],)
    )
    return ok({"homestayId": data["homestayId"], "unavailableRanges": bookings + closed})

def host_create(ctx, data):
    validate_fields(data)
    require(data, "title", "address", "district", "pricePerNight", "maxGuests")
    if float(data["pricePerNight"]) <= 0 or int(data["maxGuests"]) < 1:
        raise AppError("Giá/đêm và số khách tối đa phải lớn hơn 0")
    from server.modules.homestay import photos
    cover=photos.prepare_image(data['imageBase64']) if data.get('imageBase64') else None
    saved=None
    try:
        with transaction() as (conn,cur):
            cur.execute(
                """INSERT INTO homestays(host_id,title,description,address,district,price_per_night,max_guests,
                   deposit_percent,amenities,nearby_landmarks,status)
                   VALUES(%s,%s,%s,%s,%s,%s,%s,30,%s,%s,'PENDING')""",
                (ctx["user"]["id"],data["title"],data.get("description",""),data["address"],data["district"],
                 float(data["pricePerNight"]),int(data["maxGuests"]),
                 json.dumps(data.get("amenities",[]),ensure_ascii=False),
                 json.dumps(data.get("nearbyLandmarks",[]),ensure_ascii=False)))
            uid=cur.lastrowid
            if cover:saved=photos.save_cover(uid,cover)
    except Exception:
        if saved and saved.exists():saved.unlink()
        raise
    return ok({"homestayId": uid, "status": "PENDING", "depositPercent": 30,'coverSaved':cover is not None},
              "Đã gửi bài đăng, chờ Quản lý duyệt. Hãy gán Quản lý trong mục Quản lý nhân sự để người đó nhận được bài đăng.")

def host_update(ctx, data):
    validate_fields(data)
    require(data, "homestayId")
    h = can_access_homestay(ctx, data["homestayId"])
    if h["host_id"] != ctx["user"]["id"]:
        raise AppError("Bạn không sở hữu homestay này")
    fields = {
        "title": data.get("title") or h["title"],
        "description": data.get("description") if data.get("description") is not None else h["description"],
        "address": data.get("address") or h["address"],
        "district": data.get("district") or h["district"],
        "pricePerNight": float(data.get("pricePerNight") or h["price_per_night"]),
        "maxGuests": int(data.get("maxGuests") or h["max_guests"]),
    }
    # Bài bị yêu cầu chỉnh sửa sẽ được gửi lại Quản lý sau khi Chủ nhà cập nhật.
    new_status = "PENDING" if h["status"] == "NEEDS_REVISION" else h["status"]
    execute("""UPDATE homestays SET title=%s,description=%s,address=%s,district=%s,
               price_per_night=%s,max_guests=%s,status=%s,updated_at=NOW() WHERE id=%s""",
            (fields["title"],fields["description"],fields["address"],fields["district"],
             fields["pricePerNight"],fields["maxGuests"],new_status,data["homestayId"]))
    return ok({"homestayId": data["homestayId"], "status": new_status},
              "Đã cập nhật và gửi lại Quản lý duyệt" if new_status == "PENDING" else "Đã cập nhật homestay")

def host_list(ctx):
    rows = fetch_all("SELECT * FROM homestays WHERE host_id=%s ORDER BY created_at DESC", (ctx["user"]["id"],))
    return ok(rows)

def calendar_view(ctx, data):
    require(data, "homestayId")
    can_access_homestay(ctx, data["homestayId"])
    bookings = fetch_all("""SELECT id,check_in,check_out,booking_status FROM bookings
        WHERE homestay_id=%s AND booking_status IN ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED','CHECKED_IN')""",
        (data["homestayId"],))
    closures = fetch_all("SELECT * FROM calendar_closures WHERE homestay_id=%s", (data["homestayId"],))
    return ok({"bookings": bookings, "closures": closures})

def calendar_adjust(ctx, data):
    validate_fields(data)
    require(data, "homestayId", "startDate", "endDate", "action")
    can_access_homestay(ctx, data["homestayId"])
    if str(data["endDate"]) <= str(data["startDate"]):
        raise AppError("Ngày kết thúc phải sau ngày bắt đầu")
    if data["action"].upper() == "CLOSE":
        conflict = fetch_one("""SELECT id FROM bookings WHERE homestay_id=%s
            AND booking_status IN ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED','CHECKED_IN')
            AND check_in < %s AND check_out > %s LIMIT 1""",
            (data["homestayId"], data["endDate"], data["startDate"]))
        if conflict:
            raise AppError("Khoảng ngày này đã có đơn đặt, không thể tạm ngưng")
        uid, _ = execute("INSERT INTO calendar_closures(homestay_id,start_date,end_date,reason) VALUES(%s,%s,%s,%s)",
                         (data["homestayId"], data["startDate"], data["endDate"], data.get("reason","")))
        return ok({"closureId": uid}, "Đã tạm ngưng nhận khách")
    if data["action"].upper() == "OPEN":
        _, count = execute("""DELETE FROM calendar_closures WHERE homestay_id=%s
            AND start_date < %s AND end_date > %s""", (data["homestayId"], data["endDate"], data["startDate"]))
        return ok({"removed": count}, "Đã mở nhận khách lại")
    raise AppError("Thao tác phải là CLOSE hoặc OPEN")

def host_booking_list(ctx, data):
    if data.get("homestayId"):
        ids = [int(data["homestayId"])]
    elif ctx["user"]["role"] == "HOST":
        ids = [r["id"] for r in fetch_all("SELECT id FROM homestays WHERE host_id=%s", (ctx["user"]["id"],))]
    else:
        ids = assigned_homestay_ids(ctx["user"]["id"])
    if data.get("homestayId"):
        h = can_access_homestay(ctx, data["homestayId"])
        if h["host_id"] != ctx["user"]["id"]:
            raise AppError("Bạn không sở hữu homestay này")
    if not ids:
        return ok([])
    marks = ",".join(["%s"] * len(ids))
    sql = f"""SELECT b.*,h.title AS homestay FROM bookings b JOIN homestays h ON h.id=b.homestay_id
              WHERE b.homestay_id IN ({marks})"""
    args = list(ids)
    if data.get("status"):
        sql += " AND b.booking_status=%s"; args.append(data["status"])
    return ok(fetch_all(sql + " ORDER BY b.created_at DESC", tuple(args)))

def booking_guests(ctx, data):
    require(data, "bookingId")
    b = fetch_one("SELECT * FROM bookings WHERE id=%s", (data["bookingId"],))
    if not b:
        raise AppError("Không tìm thấy đơn")
    h = can_access_homestay(ctx, b["homestay_id"])
    if ctx["user"]["role"] == "HOST" and h["host_id"] != ctx["user"]["id"]:
        raise AppError("Bạn không sở hữu homestay này")
    guests = fetch_all("SELECT full_name,cccd FROM booking_guests WHERE booking_id=%s", (b["id"],))
    return ok({"guestCount": b["guest_count"], "guests": guests})

def revenue(ctx,data=None):
    from server.modules.report.analytics import overview
    return overview(ctx,data or {})

def service_create(ctx, data):
    validate_fields(data)
    require(data, "homestayId", "serviceName", "price")
    h = can_access_homestay(ctx, data["homestayId"])
    if h["host_id"] != ctx["user"]["id"]:
        raise AppError("Chỉ Chủ nhà được quản lý dịch vụ")
    if float(data["price"]) < 0:
        raise AppError("Giá dịch vụ không hợp lệ")
    uid, _ = execute("""INSERT INTO services(homestay_id,service_name,description,price,unit,is_active)
        VALUES(%s,%s,%s,%s,%s,1)""",
        (data["homestayId"],data["serviceName"],data.get("description",""),float(data["price"]),data.get("unit","lượt")))
    return ok({"serviceId":uid}, "Đã thêm dịch vụ")

def service_list(ctx, data):
    require(data, "homestayId")
    h = can_access_homestay(ctx, data["homestayId"])
    return ok(fetch_all("SELECT * FROM services WHERE homestay_id=%s ORDER BY id", (h["id"],)))

def service_update(ctx, data):
    validate_fields(data)
    require(data, "serviceId")
    s = fetch_one("SELECT * FROM services WHERE id=%s", (data["serviceId"],))
    if not s:
        raise AppError("Không tìm thấy dịch vụ")
    h = can_access_homestay(ctx, s["homestay_id"])
    if h["host_id"] != ctx["user"]["id"]:
        raise AppError("Chỉ Chủ nhà được quản lý dịch vụ")
    name = data.get("serviceName") or s["service_name"]
    price = float(data["price"]) if data.get("price") not in (None,"") else float(s["price"])
    active = s["is_active"] if data.get("isActive") in (None,"") else str(data["isActive"]).lower() in ("true","1","yes","y")
    execute("UPDATE services SET service_name=%s,price=%s,is_active=%s WHERE id=%s", (name,price,active,s["id"]))
    return ok({"serviceId":s["id"],"serviceName":name,"price":price,"isActive":active},"Đã cập nhật dịch vụ")

def staff_assign(ctx, data):
    require(data, "homestayId", "email", "role")
    h = can_access_homestay(ctx, data["homestayId"])
    if h["host_id"] != ctx["user"]["id"]:
        raise AppError("Chỉ Chủ nhà được phân công nhân sự")
    role = data["role"].upper()
    if role not in ("MANAGER","RECEPTIONIST","STAFF"):
        raise AppError("Vai trò phải là MANAGER, RECEPTIONIST hoặc STAFF")
    user = fetch_one("SELECT * FROM users WHERE email=%s", (data["email"].lower(),))
    if not user:
        from server.modules.auth.service import register
        register(data, role)
        user = fetch_one("SELECT * FROM users WHERE email=%s", (data["email"].lower(),))
    elif user["role"] != role:
        raise AppError(f"Email này đang là tài khoản vai trò {user['role']}")
    execute("INSERT IGNORE INTO user_homestays(user_id,homestay_id) VALUES(%s,%s)", (user["id"],h["id"]))
    return ok({"userId":user["id"],"email":user["email"],"role":user["role"]},"Đã gán nhân sự cho homestay")

def staff_list(ctx, data):
    require(data, "homestayId")
    h = can_access_homestay(ctx, data["homestayId"])
    if h["host_id"] != ctx["user"]["id"]:
        raise AppError("Chỉ Chủ nhà được xem danh sách nhân sự")
    return ok(fetch_all("""SELECT u.id,u.full_name,u.email,u.phone,u.role,u.status
        FROM users u JOIN user_homestays uh ON uh.user_id=u.id WHERE uh.homestay_id=%s""", (h["id"],)))


def host_reports(ctx):
    return ok(fetch_all("""SELECT r.id,h.title AS homestay,r.kind,r.content,u.full_name AS sender,r.created_at
        FROM reports r JOIN homestays h ON h.id=r.homestay_id JOIN users u ON u.id=r.from_id
        WHERE h.host_id=%s ORDER BY r.created_at DESC""",(ctx['user']['id'],)))

def promotions():
    return ok(fetch_all("""SELECT code,discount_percent,max_discount,expiry_date,usage_limit,used_count
        FROM promotions WHERE is_active=1 AND expiry_date>=CURDATE()
        AND (usage_limit IS NULL OR usage_limit=0 OR used_count<usage_limit) ORDER BY expiry_date"""))
