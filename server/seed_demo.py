from server.database.connection import fetch_one, execute
from server.core.security import hash_password

DEMO_USERS = [
    ("Quản trị viên","admin@homestay.vn","0900000001","048000000001","ADMIN"),
    ("Nguyễn Văn Chủ Nhà","host@homestay.vn","0900000002","048000000002","HOST"),
    ("Lê Quản Lý","manager@homestay.vn","0900000003","048000000003","MANAGER"),
    ("Phạm Thu Hà","letan@homestay.vn","0900000004","048000000004","RECEPTIONIST"),
    ("Hoàng Anh","nhanvien@homestay.vn","0900000005","048000000005","STAFF"),
    ("Đặng Văn Bình","congan@homestay.vn","0900000006","048000000006","POLICE"),
    ("Trần Thị Khách","customer@homestay.vn","0900000007","048000000007","CUSTOMER"),
]

def seed():
    if fetch_one("SELECT id FROM users LIMIT 1"):
        print("CSDL đã có dữ liệu người dùng; bỏ qua seed.")
        return
    ids={}
    pwd=hash_password("123456")
    for name,email,phone,cccd,role in DEMO_USERS:
        uid,_=execute("""INSERT INTO users(full_name,email,phone,cccd,password_hash,role,status)
            VALUES(%s,%s,%s,%s,%s,%s,'ACTIVE')""",(name,email,phone,cccd,pwd,role))
        ids[role]=uid
    hid,_=execute("""INSERT INTO homestays(host_id,title,description,address,district,price_per_night,max_guests,
        deposit_percent,amenities,nearby_landmarks,status)
        VALUES(%s,%s,%s,%s,%s,%s,%s,30,%s,%s,'APPROVED')""",
        (ids["HOST"],"Homestay Cầu Rồng View","Gần Cầu Rồng, đầy đủ tiện nghi",
         "123 Bạch Đằng, Hải Châu, Đà Nẵng","Hải Châu",650000,4,
         '["Wifi","Bếp","Hồ bơi"]','["Cầu Rồng","Biển Mỹ Khê"]'))
    for role in ("MANAGER","RECEPTIONIST","STAFF"):
        execute("INSERT INTO user_homestays(user_id,homestay_id) VALUES(%s,%s)",(ids[role],hid))
    execute("INSERT INTO services(homestay_id,service_name,description,price,unit,is_active) VALUES(%s,%s,%s,%s,%s,1)",
            (hid,"Thuê xe máy","Thuê xe máy theo ngày",120000,"ngày"))
    execute("INSERT INTO services(homestay_id,service_name,description,price,unit,is_active) VALUES(%s,%s,%s,%s,%s,1)",
            (hid,"Giặt ủi","Dịch vụ giặt ủi",50000,"lượt"))
    execute("""INSERT INTO promotions(code,discount_percent,max_discount,expiry_date,usage_limit,used_count,is_active)
        VALUES('DANANG10',10,200000,'2030-12-31',100,0,1)""")
    print("Đã tạo dữ liệu mẫu. Mật khẩu chung của 7 tài khoản: 123456")
    print("Homestay mẫu ID:",hid)

if __name__=="__main__":
    seed()
