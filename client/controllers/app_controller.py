from client.models.session import Session
from client.views.console_view import choose, collect, show_response, login_fields, print_banner

F=lambda k,l,o=False,t="text":(k,l,t,o)
N=lambda k,l,o=False:F(k,l,o,"number")
CSV=lambda k,l,o=False:F(k,l,o,"csv")
G=lambda k,l:F(k,l,False,"guests")
P=lambda k,l:F(k,l,False,"password")

ROLE_NAMES={
 "CUSTOMER":"Khách hàng","HOST":"Chủ nhà","MANAGER":"Quản lý",
 "RECEPTIONIST":"Lễ tân","STAFF":"Nhân viên dịch vụ",
 "POLICE":"Công an khu vực","ADMIN":"Quản trị viên"
}

PUBLIC_MENU=[
 ("Đăng ký tài khoản Khách hàng","AUTH_REGISTER",[F("fullName","Họ tên"),F("phone","Số điện thoại"),F("cccd","CCCD 12 số"),F("email","Email"),P("password","Mật khẩu")]),
 ("Đăng ký tài khoản Chủ nhà","AUTH_REGISTER_HOST",[F("fullName","Họ tên"),F("phone","Số điện thoại"),F("cccd","CCCD 12 số"),F("email","Email"),P("password","Mật khẩu")]),
 ("Tìm kiếm Homestay","HOMESTAY_SEARCH",[F("district","Khu vực",True),N("guests","Số khách",True),N("minPrice","Giá thấp nhất",True),N("maxPrice","Giá cao nhất",True),F("landmark","Gần địa danh",True)]),
 ("Xem chi tiết Homestay","HOMESTAY_DETAIL",[F("homestayId","Mã Homestay")]),
]

MENUS={
"CUSTOMER":[
 ("Hồ sơ cá nhân",[
  ("Cập nhật hồ sơ","AUTH_UPDATE_PROFILE",[F("fullName","Họ tên",True),F("phone","Số điện thoại",True),F("cccd","CCCD",True)]),
  ("Đổi mật khẩu","AUTH_CHANGE_PASSWORD",[P("oldPassword","Mật khẩu cũ"),P("newPassword","Mật khẩu mới")])]),
 ("Tìm kiếm và khám phá",[
  ("Tìm kiếm và lọc Homestay","HOMESTAY_SEARCH",[F("district","Khu vực",True),N("minPrice","Giá tối thiểu",True),N("maxPrice","Giá tối đa",True),N("guests","Số khách",True),F("landmark","Gần địa danh",True)]),
  ("Xem chi tiết Homestay","HOMESTAY_DETAIL",[F("homestayId","Mã Homestay")]),
  ("Xem lịch nhận phòng có thể đăng ký","HOMESTAY_AVAILABILITY",[F("homestayId","Mã Homestay")])]),
 ("Đặt phòng",[
  ("Tạo đơn và đăng ký ngày nhận phòng","BOOKING_CREATE",[F("homestayId","Mã Homestay"),F("checkIn","Ngày nhận phòng YYYY-MM-DD"),F("checkOut","Ngày trả phòng YYYY-MM-DD"),N("guestCount","Số khách"),CSV("serviceIds","Mã dịch vụ chọn (cách nhau dấu phẩy)",True),F("promoCode","Mã khuyến mãi",True)]),
  ("Khai báo khách lưu trú","BOOKING_DECLARE_GUESTS",[F("bookingId","Mã đơn"),G("guests","Danh sách khách")]),
  ("Lịch sử đặt phòng","BOOKING_MY_LIST",[]),
  ("Chi tiết đơn đặt phòng","BOOKING_DETAIL",[F("bookingId","Mã đơn")]),
  ("Hủy đơn đặt phòng","BOOKING_CANCEL",[F("bookingId","Mã đơn"),F("reason","Lý do",True)])]),
 ("Thanh toán",[
  ("Đặt cọc","BOOKING_PAY_DEPOSIT",[F("bookingId","Mã đơn"),F("method","Phương thức VNPAY / VIETQR")]),
  ("Thanh toán phần còn lại","BOOKING_PAY_REMAINING",[F("bookingId","Mã đơn"),F("method","ONLINE / AT_COUNTER")]),
  ("Xem công nợ đơn đặt phòng","BOOKING_DEBT",[F("bookingId","Mã đơn")])]),
 ("Dịch vụ trong thời gian lưu trú",[
  ("Gửi yêu cầu dịch vụ phòng","SERVICE_REQUEST_CREATE",[F("bookingId","Mã đơn đang lưu trú"),F("serviceId","Mã dịch vụ"),N("quantity","Số lượng"),F("note","Ghi chú",True)]),
  ("Xem yêu cầu dịch vụ của tôi","SERVICE_REQUEST_LIST",[])]),
 ("Đánh giá và phản hồi",[
  ("Viết đánh giá","REVIEW_CREATE",[F("bookingId","Mã đơn đã hoàn tất"),N("rating","Số sao 1-5"),F("comment","Nhận xét",True)]),
  ("Sửa đánh giá","REVIEW_UPDATE",[F("reviewId","Mã đánh giá"),N("rating","Số sao mới",True),F("comment","Nhận xét mới",True)]),
  ("Xem đánh giá của tôi","REVIEW_MINE",[])])
],
"HOST":[
 ("Quản lý Homestay",[
  ("Đăng Homestay mới","HOST_HOMESTAY_CREATE",[F("title","Tên Homestay"),F("address","Địa chỉ"),F("district","Quận/khu vực"),N("pricePerNight","Giá mỗi đêm"),N("maxGuests","Số khách tối đa"),F("description","Mô tả",True)]),
  ("Chỉnh sửa bài đăng / gửi lại duyệt","HOST_HOMESTAY_UPDATE",[F("homestayId","Mã Homestay"),F("title","Tên mới",True),F("description","Mô tả mới",True),F("address","Địa chỉ mới",True),F("district","Khu vực mới",True),N("pricePerNight","Giá mới",True),N("maxGuests","Số khách tối đa mới",True)]),
  ("Danh sách Homestay của tôi","HOST_HOMESTAY_LIST",[])]),
 ("Lịch nhận khách",[
  ("Xem lịch đặt phòng","HOST_CALENDAR_VIEW",[F("homestayId","Mã Homestay")]),
  ("Tạm ngưng / mở nhận khách","HOST_CALENDAR_ADJUST",[F("homestayId","Mã Homestay"),F("startDate","Từ ngày YYYY-MM-DD"),F("endDate","Đến ngày YYYY-MM-DD"),F("action","CLOSE hoặc OPEN"),F("reason","Lý do",True)])]),
 ("Theo dõi đặt phòng",[
  ("Danh sách đơn","HOST_BOOKING_LIST",[F("homestayId","Mã Homestay (bỏ trống xem tất cả)",True),F("status","Lọc trạng thái",True)]),
  ("Xem khách trong đơn","HOST_BOOKING_GUESTS",[F("bookingId","Mã đơn")]),
  ("Doanh thu","HOST_REVENUE",[F("from","Từ ngày",True),F("to","Đến ngày",True)])]),
 ("Quản lý dịch vụ",[
  ("Thêm dịch vụ","HOST_SERVICE_CREATE",[F("homestayId","Mã Homestay"),F("serviceName","Tên dịch vụ"),N("price","Giá"),F("unit","Đơn vị",True)]),
  ("Danh sách dịch vụ","HOST_SERVICE_LIST",[F("homestayId","Mã Homestay")]),
  ("Cập nhật dịch vụ","HOST_SERVICE_UPDATE",[F("serviceId","Mã dịch vụ"),F("serviceName","Tên mới",True),N("price","Giá mới",True),F("isActive","Hoạt động true/false",True)])]),
 ("Quản lý nhân sự",[
  ("Gán nhân sự","HOST_STAFF_ASSIGN",[F("homestayId","Mã Homestay"),F("email","Email nhân sự"),F("role","MANAGER / RECEPTIONIST / STAFF"),F("fullName","Họ tên nếu tạo mới",True),F("phone","SĐT nếu tạo mới",True),F("cccd","CCCD nếu tạo mới",True),F("password","Mật khẩu nếu tạo mới",True,"password")]),
  ("Danh sách nhân sự","HOST_STAFF_LIST",[F("homestayId","Mã Homestay")])])
],
"MANAGER":[
 ("Duyệt bài đăng Homestay",[
  ("Danh sách bài chờ duyệt","MANAGER_LISTING_PENDING",[]),
  ("Duyệt bài đăng","MANAGER_LISTING_APPROVE",[F("homestayId","Mã Homestay")]),
  ("Yêu cầu chỉnh sửa / từ chối kèm lý do","MANAGER_LISTING_REJECT",[F("homestayId","Mã Homestay"),F("reason","Lý do cần chỉnh sửa")])]),
 ("Giám sát lưu trú",[
  ("Khách nhận / trả phòng trong ngày","MANAGER_TODAY_GUESTS",[F("date","Ngày YYYY-MM-DD (bỏ trống hôm nay)",True),F("homestayId","Mã Homestay",True)])]),
 ("Điều phối công việc",[
  ("Giao việc cho nhân viên","MANAGER_TASK_ASSIGN",[F("homestayId","Mã Homestay"),F("staffEmail","Email nhân viên"),F("type","CLEANING hoặc SERVICE"),F("target","Phòng / dịch vụ"),F("note","Ghi chú",True)]),
  ("Theo dõi công việc","MANAGER_TASK_LIST",[F("homestayId","Mã Homestay",True)])]),
 ("Kiểm tra chất lượng",[
  ("Kiểm tra phòng","MANAGER_ROOM_CHECK",[F("homestayId","Mã Homestay"),F("room","Phòng"),F("clean","Đã vệ sinh? y/n"),F("equipmentOk","Thiết bị tốt? y/n"),F("note","Ghi chú",True)])]),
 ("Sự cố và khiếu nại",[
  ("Ghi nhận sự cố / khiếu nại","MANAGER_INCIDENT_RECORD",[F("homestayId","Mã Homestay"),F("type","COMPLAINT hoặc ROOM_CHANGE"),F("content","Nội dung"),F("newRoom","Phòng mới nếu đổi",True)]),
  ("Danh sách sự cố","MANAGER_INCIDENT_LIST",[]),
  ("Xác nhận đã xử lý","MANAGER_INCIDENT_RESOLVE",[F("incidentId","Mã sự cố"),F("resolution","Cách xử lý")])]),
 ("Khuyến mãi",[
  ("Danh sách voucher","MANAGER_PROMO_LIST",[]),
  ("Tạo voucher","MANAGER_PROMO_CREATE",[F("code","Mã voucher"),N("discountPercent","Phần trăm giảm"),N("maxDiscount","Giảm tối đa"),F("expiryDate","Ngày hết hạn YYYY-MM-DD"),N("usageLimit","Giới hạn lượt dùng",True)]),
  ("Cập nhật voucher","MANAGER_PROMO_UPDATE",[F("code","Mã voucher"),N("discountPercent","Phần trăm giảm mới",True),F("isActive","Hoạt động true/false",True)])]),
 ("Thống kê và tài chính",[
  ("Thống kê hệ thống","MANAGER_STATS",[F("from","Từ ngày",True),F("to","Đến ngày",True)]),
  ("Gửi báo cáo cho Chủ nhà","MANAGER_REPORT_SEND",[F("homestayId","Mã Homestay"),F("kind","ASSET hoặc OPERATION"),F("content","Nội dung")]),
  ("Xem giao dịch","MANAGER_FINANCE_VIEW",[F("from","Từ ngày",True),F("to","Đến ngày",True)]),
  ("Đối soát giao dịch","MANAGER_FINANCE_RECONCILE",[F("from","Từ ngày",True),F("to","Đến ngày",True)]),
  ("Hoa hồng Chủ nhà","MANAGER_COMMISSION",[F("from","Từ ngày",True),F("to","Đến ngày",True)] )]),
 ("Yêu cầu dịch vụ phòng",[
  ("Danh sách yêu cầu","SERVICE_REQUEST_LIST",[]),
  ("Cập nhật trạng thái yêu cầu","SERVICE_REQUEST_UPDATE",[F("requestId","Mã yêu cầu"),F("status","IN_PROGRESS / DONE / CANCELLED")])])
],
"RECEPTIONIST":[
 ("Duyệt đơn",[
  ("Danh sách đơn đã đặt cọc chờ duyệt","RECEPTION_PENDING_LIST",[]),
  ("Duyệt đơn","RECEPTION_BOOKING_APPROVE",[F("bookingId","Mã đơn")]),
  ("Từ chối đơn và hoàn cọc","RECEPTION_BOOKING_REJECT",[F("bookingId","Mã đơn"),F("reason","Lý do")])]),
 ("Check-in",[
  ("Check-in và xác minh CCCD cùng lúc","RECEPTION_CHECKIN",[F("bookingId","Mã đơn"),CSV("cccds","CCCD của tất cả khách, cách nhau dấu phẩy")]),
  ("Danh sách khách đang lưu trú","RECEPTION_STAYING_LIST",[]),
  ("Thu phần tiền còn lại","RECEPTION_COLLECT_REMAINING",[F("bookingId","Mã đơn"),F("method","CASH hoặc TRANSFER")])]),
 ("Khai báo lưu trú",[
  ("Gửi khai báo tạm trú","RECEPTION_DECLARE_RESIDENCE",[F("bookingId","Mã đơn")]),
  ("Khai báo tạm vắng","RECEPTION_DECLARE_ABSENCE",[F("cccd","CCCD khách"),F("reason","Lý do"),F("from","Từ ngày"),F("to","Đến ngày")]),
  ("Theo dõi hồ sơ","RECEPTION_DECLARATION_LIST",[F("status","SENT / RECEIVED / NEED_MORE",True)]),
  ("Bổ sung hồ sơ","RECEPTION_DECLARATION_SUPPLEMENT",[F("declarationId","Mã hồ sơ"),F("info","Thông tin bổ sung")])]),
 ("Check-out",[
  ("Xác nhận trả phòng","RECEPTION_CHECKOUT",[F("bookingId","Mã đơn"),F("roomCondition","Tình trạng phòng"),N("extraFee","Phụ phí (nếu có)",True)])]),
 ("Dịch vụ phòng",[
  ("Danh sách yêu cầu dịch vụ","SERVICE_REQUEST_LIST",[]),
  ("Cập nhật trạng thái yêu cầu","SERVICE_REQUEST_UPDATE",[F("requestId","Mã yêu cầu"),F("status","IN_PROGRESS / DONE / CANCELLED")])])
],
"STAFF":[
 ("Công việc được giao",[
  ("Danh sách nhiệm vụ","STAFF_TASK_LIST",[]),
  ("Chi tiết nhiệm vụ","STAFF_TASK_DETAIL",[F("taskId","Mã nhiệm vụ")]),
  ("Cập nhật tiến độ","STAFF_TASK_UPDATE",[F("taskId","Mã nhiệm vụ"),F("status","IN_PROGRESS / DONE"),F("note","Ghi chú",True)]),
  ("Báo cáo sự cố","STAFF_INCIDENT_REPORT",[F("homestayId","Mã Homestay"),F("description","Mô tả sự cố"),F("attachment","Tên tệp đính kèm (tham khảo)",True)])]),
 ("Yêu cầu dịch vụ phòng",[
  ("Danh sách yêu cầu","SERVICE_REQUEST_LIST",[]),
  ("Cập nhật trạng thái","SERVICE_REQUEST_UPDATE",[F("requestId","Mã yêu cầu"),F("status","IN_PROGRESS / DONE / CANCELLED")])])
],
"POLICE":[
 ("Tiếp nhận hồ sơ tạm trú / tạm vắng",[
  ("Danh sách hồ sơ","POLICE_LIST",[F("status","SENT / RECEIVED / NEED_MORE",True),F("type","TAM_TRU / TAM_VANG",True)]),
  ("Chi tiết hồ sơ","POLICE_DETAIL",[F("declarationId","Mã hồ sơ")]),
  ("Xác nhận tiếp nhận","POLICE_RECEIVE",[F("declarationId","Mã hồ sơ")]),
  ("Yêu cầu bổ sung","POLICE_REQUEST_MORE",[F("declarationId","Mã hồ sơ"),F("note","Nội dung yêu cầu")])]),
 ("Tra cứu và thống kê",[
  ("Tra cứu theo CCCD","POLICE_LOOKUP_CCCD",[F("cccd","CCCD 12 số")]),
  ("Thống kê hồ sơ","POLICE_STATS",[F("from","Từ ngày",True),F("to","Đến ngày",True)])])
],
"ADMIN":[
 ("Quản lý tài khoản",[
  ("Danh sách tài khoản","ADMIN_USER_LIST",[F("role","Lọc vai trò",True)]),
  ("Tạo tài khoản Quản lý / Công an","ADMIN_USER_CREATE",[F("role","MANAGER hoặc POLICE"),F("fullName","Họ tên"),F("phone","Số điện thoại"),F("cccd","CCCD"),F("email","Email"),P("password","Mật khẩu")]),
  ("Khóa tài khoản","ADMIN_USER_LOCK",[F("userId","ID hoặc email")]),
  ("Mở khóa tài khoản","ADMIN_USER_UNLOCK",[F("userId","ID hoặc email")]),
  ("Phân quyền tài khoản","ADMIN_USER_SET_ROLE",[F("userId","ID hoặc email"),F("role","Vai trò mới")])]),
 ("Theo dõi chỉ xem",[
  ("Thống kê hệ thống","ADMIN_VIEW_STATS",[F("from","Từ ngày",True),F("to","Đến ngày",True)]),
  ("Danh sách khuyến mãi","ADMIN_VIEW_PROMOTIONS",[]),
  ("Tài chính và thanh toán","ADMIN_VIEW_FINANCE",[F("from","Từ ngày",True),F("to","Đến ngày",True)]),
  ("Hoa hồng Chủ nhà","ADMIN_VIEW_COMMISSION",[])])
]}

def _run_item(client, item, session=None):
    label,action,fields=item
    data=collect(fields)
    response=client.send(action,data)
    show_response(response)
    if action=="AUTH_LOGIN" and response.get("success"):
        pass
    return response

def run_app(client):
    print_banner()
    session=None
    while True:
        if session is None:
            options=[x[0] for x in PUBLIC_MENU]+["Đăng nhập","Thoát"]
            choice=choose("HOMESTAY - CHƯA ĐĂNG NHẬP",options,back="Thoát")
            if choice==0 or choice==len(options): break
            if choice==len(PUBLIC_MENU)+1:
                credentials=login_fields()
                response=client.send("AUTH_LOGIN",credentials)
                show_response(response)
                if response.get("success"):
                    payload=response["data"]
                    client.token=payload["token"]
                    session=Session(payload["token"],payload["user"])
                    print(f"Xin chào {session.user.get('fullName')} - {ROLE_NAMES.get(session.role,session.role)}")
                continue
            item=PUBLIC_MENU[choice-1]
            _run_item(client,item)
            continue

        groups=MENUS.get(session.role,[])
        group_choice=choose(f"{ROLE_NAMES.get(session.role,session.role)} - {session.user.get('fullName')}",
                            [g[0] for g in groups]+["Đăng xuất"],back="Đăng xuất")
        if group_choice==0 or group_choice==len(groups)+1:
            try: show_response(client.send("AUTH_LOGOUT",{}))
            except Exception: pass
            client.token=None
            session=None
            continue
        if group_choice<0: continue
        title,items=groups[group_choice-1]
        item_choice=choose(title,[i[0] for i in items],back="Quay lại")
        if item_choice==0: continue
        if item_choice<0: continue
        response=_run_item(client,items[item_choice-1],session)
        if response.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):
            client.token=None;session=None
        elif items[item_choice-1][1]=='AUTH_UPDATE_PROFILE' and response.get('success'):
            session.user.update(response.get('data') or {})


# Additive menus: console and Tkinter share the same action definitions.
MENUS['CUSTOMER'][1][1].append(('Mã giảm giá đang có','HOMESTAY_PROMOTIONS',[]))
MENUS['HOST'].append(('Báo cáo nhận được',[('Xem báo cáo từ Quản lý','HOST_REPORT_LIST',[])]))
MENUS['HOST'][0][1][0][2].append(F('imageBase64','Ảnh bìa JPG / PNG / WebP (tối đa 10 MB)',True,'photo'))
MENUS['HOST'][0][1].append(('Cập nhật ảnh bìa','HOST_PHOTO_UPLOAD',[F('homestayId','Homestay'),F('imageBase64','Ảnh JPG / PNG / WebP tối đa 10 MB',False,'photo')]))
MENUS['ADMIN'].insert(0,('Duyệt bài đăng chỗ nghỉ',[
    ('Chỗ nghỉ chờ duyệt','ADMIN_LISTING_PENDING',[]),
    ('Duyệt và công khai chỗ nghỉ','ADMIN_LISTING_APPROVE',[F('homestayId','Chỗ nghỉ chờ duyệt')]),
    ('Yêu cầu chỉnh sửa bài đăng','ADMIN_LISTING_REJECT',[F('homestayId','Chỗ nghỉ chờ duyệt'),F('reason','Lý do cần chỉnh sửa')])]))
MENUS['ADMIN'].append(('Phạm vi phụ trách',[
    ('Gán / gỡ phạm vi Quản lý và Công an','ADMIN_SCOPE_ASSIGN',[F('userId','Tài khoản'),F('homestayId','Homestay'),F('action','ASSIGN / REMOVE')]),
    ('Danh sách phân công','ADMIN_SCOPE_LIST',[])]))

# Account controls are available to every role; do not duplicate Customer's existing group.
for role,groups in MENUS.items():
    if role!='CUSTOMER':
        groups.append(('Hồ sơ cá nhân',[
            ('Cập nhật hồ sơ','AUTH_UPDATE_PROFILE',[F('fullName','Họ tên',True),F('phone','Số điện thoại',True),F('cccd','CCCD',True)]),
            ('Đổi mật khẩu','AUTH_CHANGE_PASSWORD',[P('oldPassword','Mật khẩu cũ'),P('newPassword','Mật khẩu mới')])]))
