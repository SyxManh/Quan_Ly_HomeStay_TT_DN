import json
import re

LABELS = {
 'id':'Mã','title':'Tên Homestay','homestay':'Homestay','address':'Địa chỉ','district':'Khu vực',
 'price_per_night':'Giá mỗi đêm','price':'Giá','max_guests':'Sức chứa','description':'Mô tả',
 'amenities':'Tiện ích','nearby_landmarks':'Địa danh gần đây','nearbyLandmarks':'Địa danh gần đây',
 'status':'Trạng thái','booking_status':'Trạng thái đơn','payment_status':'Thanh toán',
 'check_in':'Ngày nhận','check_out':'Ngày trả','guest_count':'Số khách','total_amount':'Tổng tiền',
 'remaining_amount':'Còn phải thu','deposit_amount':'Tiền cọc','subtotal':'Tạm tính',
 'discount_amount':'Tiền giảm','deposit_percent':'Tỷ lệ cọc (%)','promo_code':'Mã giảm giá',
 'services':'Dịch vụ đã chọn','serviceRequests':'Dịch vụ phát sinh','reviews':'Đánh giá',
 'guests':'Khách lưu trú','payments':'Giao dịch','people':'Người lưu trú','full_name':'Họ tên',
 'cccd':'CCCD','service_name':'Dịch vụ','serviceName':'Dịch vụ','unit':'Đơn vị',
 'quantity':'Số lượng','unit_price':'Đơn giá','total_price':'Thành tiền','note':'Ghi chú',
 'payment_type':'Loại giao dịch','method':'Phương thức','amount':'Số tiền','rating':'Số sao',
 'comment':'Nhận xét','averageRating':'Điểm đánh giá','booking_id':'Mã đơn','homestay_id':'Mã Homestay',
 'created_at':'Ngày tạo','updated_at':'Cập nhật','code':'Mã giảm giá','discount_percent':'Giảm (%)',
 'max_discount':'Giảm tối đa','expiry_date':'Hết hạn','usage_limit':'Giới hạn lượt','used_count':'Đã dùng',
 'content':'Nội dung','sender':'Người gửi','kind':'Loại báo cáo','task_type':'Loại việc','target':'Công việc',
 'email':'Email','role':'Vai trò','phone':'Số điện thoại','is_active':'Đang hoạt động',
 'date_from':'Từ ngày','date_to':'Đến ngày','declaration_type':'Loại hồ sơ','cancel_reason':'Lý do hủy/từ chối',
 'refund_amount':'Tiền hoàn','reject_reason':'Lý do cần sửa','unavailableRanges':'Khoảng ngày không còn trống',
 'start':'Từ ngày','end':'Đến ngày','type':'Loại','bookingId':'Mã đơn','homestayId':'Mã Homestay',
 'totalAmount':'Tổng tiền','remainingAmount':'Còn lại','depositAmount':'Tiền cọc','receiptAmount':'Đã thu',
 'bookingStatus':'Trạng thái đơn','paymentStatus':'Thanh toán','refundAmount':'Hoàn tiền',
}
STATES={'WAITING_DEPOSIT':'Chờ đặt cọc','PENDING_APPROVAL':'Chờ duyệt đơn','APPROVED':'Đã duyệt',
 'CHECKED_IN':'Đang lưu trú','COMPLETED':'Hoàn tất','REJECTED':'Từ chối','CANCELLED':'Đã hủy',
 'REQUESTED':'Chờ tiếp nhận','IN_PROGRESS':'Đang thực hiện','DONE':'Hoàn thành','PAID':'Đã thanh toán',
 'UNPAID':'Chưa đặt cọc','DEPOSITED':'Đã đặt cọc','PARTIAL':'Còn công nợ','PENDING':'Chờ duyệt',
 'NEEDS_REVISION':'Cần chỉnh sửa','SENT':'Đã gửi','RECEIVED':'Đã tiếp nhận','NEED_MORE':'Cần bổ sung',
 'ASSIGNED':'Đã giao','ACTIVE':'Hoạt động','LOCKED':'Đã khóa','DEPOSIT':'Đặt cọc','REMAINING':'Thu còn lại',
 'REFUND':'Hoàn tiền','SUCCESS':'Thành công','BOOKED':'Đã có khách đặt','CLOSED':'Ngừng nhận khách'}

def label(key): return LABELS.get(key,re.sub(r'([a-z])([A-Z])',r'\1 \2',key).replace('_',' ').capitalize())
def display(key,value):
    if value is None: return '—'
    if key=='price_per_night' and str(value) not in ('','None'):
        try:
            if float(value)<=0: return 'Liên hệ báo giá'
        except (ValueError,TypeError): pass
    if isinstance(value,(dict,list)):
        return ', '.join(map(str,value)) if isinstance(value,list) and not any(isinstance(x,(dict,list)) for x in value) else f'{len(value)} mục'
    if isinstance(value,str) and value.startswith('['):
        try: return display(key,json.loads(value))
        except ValueError: pass
    if key in ('price_per_night','price','unit_price','total_price','amount','max_discount','maxDiscount','receiptAmount','totalAmount','remainingAmount','depositAmount','refundAmount') or key.endswith('_amount'):
        try: return f'{float(value):,.0f}'.replace(',','.')+' đ'
        except (ValueError,TypeError): pass
    return STATES.get(str(value),str(value))

REFERENCES={'homestayId','bookingId','serviceId','serviceIds','promoCode','reviewId','requestId','taskId','declarationId','incidentId','userId'}
def is_reference(action,key): return key in REFERENCES or (key=='code' and action=='MANAGER_PROMO_UPDATE')

def choices(action,key,label_text):
    if key=='method':
        return {'BOOKING_PAY_DEPOSIT':['VNPAY','VIETQR'],'BOOKING_PAY_REMAINING':['ONLINE','AT_COUNTER'],
                'RECEPTION_COLLECT_REMAINING':['CASH','TRANSFER']}.get(action,[])
    if key in ('isActive','clean','equipmentOk'): return ['true','false']
    if key=='role':
        if action=='HOST_STAFF_ASSIGN': return ['MANAGER','RECEPTIONIST','STAFF']
        if action=='ADMIN_USER_CREATE': return ['MANAGER','POLICE']
        return ['CUSTOMER','HOST','MANAGER','RECEPTIONIST','STAFF','POLICE','ADMIN']
    if key=='status' and action=='HOST_BOOKING_LIST':
        return ['WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED','CHECKED_IN','COMPLETED','CANCELLED','REJECTED']
    if key=='rating': return ['1','2','3','4','5']
    # Fixed tokens already declared in the shared menu labels.
    return list(dict.fromkeys(re.findall(r'\b[A-Z][A-Z_]{2,}\b',label_text))) if key in ('status','action','type','kind') else []

def entity_field(action):
    if action in ('HOMESTAY_SEARCH','HOST_HOMESTAY_LIST','MANAGER_LISTING_PENDING','HOMESTAY_DETAIL'): return 'homestayId'
    if 'BOOKING' in action or action in ('RECEPTION_PENDING_LIST','RECEPTION_STAYING_LIST'): return 'bookingId'
    for token,field in [('DECLARATION','declarationId'),('POLICE_LIST','declarationId'),('SERVICE_REQUEST','requestId'),
                        ('SERVICE_LIST','serviceId'),('TASK','taskId'),('INCIDENT','incidentId'),('REVIEW','reviewId'),('USER_LIST','userId')]:
        if token in action: return field
    if action=='HOMESTAY_PROMOTIONS': return 'promoCode'
    if action=='MANAGER_PROMO_LIST': return 'code'
    return None

def option_label(row):
    parts=[str(row.get('id',''))]
    for key in ('title','service_name','full_name','email','code','target','content','booking_id','check_in','check_out','booking_status','status','price','price_per_night','discount_percent'):
        if row.get(key) not in (None,''):
            parts.append(display(key,row[key]))
    return ' · '.join(parts)[:230]

def detail_text(data,level=0):
    lines=[]
    if isinstance(data,dict):
        for key,value in data.items():
            if key in ('password_hash','token','_photo','_photo_count','imageBase64'): continue
            if isinstance(value,(dict,list)):
                lines.append('\n'+'  '*level+label(key).upper())
                lines.extend(detail_text(value,level+1))
            else: lines.append('  '*level+label(key)+': '+display(key,value))
    elif isinstance(data,list):
        if not data: lines.append('  '*level+'Chưa có dữ liệu.')
        for i,value in enumerate(data,1):
            if isinstance(value,(dict,list)):
                lines.append('  '*level+f'— {i} —'); lines.extend(detail_text(value,level+1))
            else: lines.append('  '*level+'• '+str(value))
    elif data is not None: lines.append(str(data))
    return lines
