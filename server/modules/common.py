from datetime import date, datetime
from server.database.connection import fetch_one, fetch_all
from server.core.errors import AppError

def today():
    return date.today().isoformat()

def nights(start, end):
    return (date.fromisoformat(str(end)[:10]) - date.fromisoformat(str(start)[:10])).days

def overlap(a_start, a_end, b_start, b_end):
    return str(a_start)[:10] < str(b_end)[:10] and str(a_end)[:10] > str(b_start)[:10]

def current_user(ctx):
    row = fetch_one("SELECT * FROM users WHERE id=%s", (ctx["user"]["id"],))
    if not row:
        raise AppError("Không tìm thấy tài khoản")
    return row

def assigned_homestay_ids(user_id):
    rows = fetch_all("SELECT homestay_id FROM user_homestays WHERE user_id=%s", (user_id,))
    return [r["homestay_id"] for r in rows]

def can_access_homestay(ctx, homestay_id):
    h = fetch_one("SELECT * FROM homestays WHERE id=%s", (homestay_id,))
    if not h:
        raise AppError("Không tìm thấy homestay")
    role = ctx["user"]["role"]
    uid = ctx["user"]["id"]
    if role == "ADMIN":
        return h
    if role == "MANAGER" and int(homestay_id) in assigned_homestay_ids(uid):
        return h
    if role == "HOST" and h["host_id"] == uid:
        return h
    if int(homestay_id) in assigned_homestay_ids(uid):
        return h
    raise AppError("Bạn không được phân công hoặc không sở hữu homestay này")

def public_user(row):
    return {
        "id": row["id"], "fullName": row["full_name"], "email": row["email"],
        "phone": row["phone"], "cccd": row["cccd"], "role": row["role"],
        "status": row["status"], "homestayIds": assigned_homestay_ids(row["id"])
    }

def row_to_dict(row):
    if not row:
        return None
    return {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()}

def bool_value(v):
    return v is True or str(v).strip().lower() in ("1", "true", "yes", "y", "co", "có")
