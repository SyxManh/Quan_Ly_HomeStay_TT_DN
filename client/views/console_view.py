import json
from decimal import Decimal
from getpass import getpass

def print_banner():
    print("\\n" + "="*68)
    print("             HỆ THỐNG QUẢN LÝ HOMESTAY ĐÀ NẴNG")
    print("                  PYTHON - TCP SOCKET - MYSQL")
    print("="*68)

def choose(title, options, back="Quay lại"):
    print("\\n---",title,"---")
    for i,item in enumerate(options,1):
        print(f"{i}. {item}")
    print(f"0. {back}")
    raw=input("Chọn chức năng: ").strip()
    try:
        value=int(raw)
        return value if 0 <= value <= len(options) else -1
    except ValueError:
        return -1

def collect(fields):
    data={}
    for field in fields:
        key,label,kind,optional=field
        suffix=" (có thể bỏ trống)" if optional else ""
        if kind=="password":
            value=getpass(f"{label}{suffix}: ").strip()
        elif kind=="guests":
            while True:
                try:
                    count=int(input("Số khách cần khai báo: "))
                    if count>0: break
                except ValueError: pass
                print("Nhập số nguyên lớn hơn 0.")
            guests=[]
            for i in range(count):
                print(f"Khách {i+1}:")
                guests.append({
                    "fullName":input("  Họ tên: ").strip(),
                    "cccd":input("  CCCD 12 số: ").strip()
                })
            data[key]=guests
            continue
        elif kind=="csv":
            value=input(f"{label}{suffix}: ").strip()
            if value:
                data[key]=[x.strip() for x in value.split(",") if x.strip()]
            elif not optional:
                data[key]=[]
            continue
        else:
            value=input(f"{label}{suffix}: ").strip()
        if not value:
            if optional: continue
            print("Trường này không được để trống.")
            value=input(f"{label}: ").strip()
            if not value: continue
        if kind=="photo":
            from pathlib import Path
            import base64
            try:
                photo=Path(value)
                if photo.stat().st_size>180000: raise ValueError('Ảnh vượt quá 180 KB')
                data[key]=base64.b64encode(photo.read_bytes()).decode('ascii')
            except (OSError,ValueError) as exc:
                print('Không đọc được ảnh PNG:',exc)
        elif kind=="number":
            try: data[key]=float(value) if "." in value else int(value)
            except ValueError:
                print("Giá trị không phải số; gửi dưới dạng chuỗi để Server kiểm tra.")
                data[key]=value
        else:
            data[key]=value
    return data

def show_response(response):
    if response.get("success"):
        print("\\n[THÀNH CÔNG]",response.get("message",""))
        payload=response.get("data")
        if payload is not None:
            print(json.dumps(payload,ensure_ascii=False,indent=2,default=str))
    else:
        print("\\n[THẤT BẠI]",response.get("message","Có lỗi xảy ra"))

def login_fields():
    account=input("Email hoặc số điện thoại: ").strip()
    password=getpass("Mật khẩu: ").strip()
    return {"account":account,"password":password}
