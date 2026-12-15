import re
from server.database.connection import fetch_one, execute
from server.core.errors import AppError, require, ok
from server.core.security import hash_password, verify_password, issue_token, revoke_token, revoke_user_tokens
from server.modules.common import public_user
from common.form_rules import valid_email

def _valid_phone(phone):
    return bool(re.fullmatch(r"0\d{9}", str(phone or "")))

def _valid_cccd(cccd):
    return bool(re.fullmatch(r"\d{12}", str(cccd or "")))

def register(data, role="CUSTOMER"):
    require(data, "fullName", "phone", "cccd", "email", "password")
    data={**data,**{key:str(data[key]).strip() for key in ('fullName','phone','cccd','email')}}
    data['email']=data['email'].lower()
    if not data['fullName'] or len(data['fullName'])>150:
        raise AppError('Họ tên cần từ 1 đến 150 ký tự')
    if not valid_email(data['email']):
        raise AppError('Email không hợp lệ. Cần có @ và tên miền, ví dụ tenban@gmail.com.')
    if not _valid_phone(data["phone"]):
        raise AppError("Số điện thoại không hợp lệ (10 số, bắt đầu bằng 0)")
    if not _valid_cccd(data["cccd"]):
        raise AppError("Số CCCD không hợp lệ (đủ 12 chữ số)")
    if len(str(data["password"])) < 6:
        raise AppError("Mật khẩu tối thiểu 6 ký tự")
    if fetch_one("SELECT id FROM users WHERE email=%s OR phone=%s OR cccd=%s",
                 (data["email"].strip().lower(), data["phone"], data["cccd"])):
        raise AppError("Email, số điện thoại hoặc CCCD đã có tài khoản. Hãy chọn Đăng nhập; mỗi thông tin này chỉ dùng cho một tài khoản.",code='DUPLICATE_ACCOUNT')
    uid, _ = execute(
        "INSERT INTO users(full_name,email,phone,cccd,password_hash,role,status) VALUES(%s,%s,%s,%s,%s,%s,'ACTIVE')",
        (data["fullName"].strip(), data["email"].strip().lower(), data["phone"],
         data["cccd"], hash_password(str(data["password"])), role)
    )
    return ok({"id": uid, "email": data["email"]}, "Đăng ký tài khoản thành công, vui lòng đăng nhập")

def login(data):
    require(data, "account", "password")
    user = fetch_one("SELECT * FROM users WHERE email=%s OR phone=%s",
                     (data["account"].strip().lower(), data["account"].strip()))
    if not user or not verify_password(str(data["password"]), user["password_hash"]):
        raise AppError("Tài khoản hoặc mật khẩu không đúng")
    if user["status"] == "LOCKED":
        raise AppError("Tài khoản đã bị khóa")
    token = issue_token(user)
    return ok({"token": token, "user": public_user(user)}, "Đăng nhập thành công")

def logout(token):
    revoke_token(token)
    return ok(None, "Đã đăng xuất")

def update_profile(ctx, data):
    uid = ctx["user"]["id"]
    user = fetch_one("SELECT * FROM users WHERE id=%s", (uid,))
    full_name = data.get("fullName") or user["full_name"]
    phone = data.get("phone") or user["phone"]
    cccd = data.get("cccd") or user["cccd"]
    if not _valid_phone(phone):
        raise AppError("Số điện thoại không hợp lệ")
    if not _valid_cccd(cccd):
        raise AppError("Số CCCD không hợp lệ (đủ 12 chữ số)")
    duplicate = fetch_one("SELECT id FROM users WHERE id<>%s AND (phone=%s OR cccd=%s)", (uid, phone, cccd))
    if duplicate:
        raise AppError("Số điện thoại hoặc CCCD đã được sử dụng")
    execute("UPDATE users SET full_name=%s,phone=%s,cccd=%s,updated_at=NOW() WHERE id=%s",
            (full_name, phone, cccd, uid))
    return ok({"fullName": full_name, "phone": phone, "cccd": cccd}, "Đã cập nhật hồ sơ")

def change_password(ctx, data):
    require(data, "oldPassword", "newPassword")
    user = fetch_one("SELECT password_hash FROM users WHERE id=%s", (ctx["user"]["id"],))
    if not verify_password(str(data["oldPassword"]), user["password_hash"]):
        raise AppError("Mật khẩu cũ không đúng")
    if len(str(data["newPassword"])) < 6:
        raise AppError("Mật khẩu mới tối thiểu 6 ký tự")
    execute("UPDATE users SET password_hash=%s WHERE id=%s",
            (hash_password(str(data["newPassword"])), ctx["user"]["id"]))
    revoke_user_tokens(ctx['user']['id'],keep_token=ctx.get('token'))
    return ok(None, "Đã đổi mật khẩu và đăng xuất các phiên khác")
