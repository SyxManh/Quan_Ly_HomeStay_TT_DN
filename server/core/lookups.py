"""Read-only form choices over the same TCP connection, with server-side scopes."""
from server.core.errors import AppError, ok
from server.core.security import get_session
from server.core.scope import scope_clause
from server.database.connection import fetch_one, fetch_all

def options(message, data):
    from server.core.router import ROUTES, PUBLIC, ANY
    target = data.get('targetAction')
    permission = ROUTES.get(target)
    if permission is None or target == 'UI_OPTIONS':
        raise AppError('Chức năng lựa chọn không hợp lệ')
    user = get_session(message.get('token'))
    if user:
        current = fetch_one('SELECT id,role,status FROM users WHERE id=%s',(user['id'],))
        if not current or current['status']!='ACTIVE' or current['role']!=user['role']:
            raise AppError('Phiên đã thay đổi, vui lòng đăng nhập lại',code='SESSION_REVOKED')
    if permission != PUBLIC and not user:
        raise AppError('Phiên đã hết hạn, vui lòng đăng nhập lại',code='SESSION_EXPIRED')
    if permission != PUBLIC and (not user or (permission != ANY and user['role'] not in permission)):
        raise AppError('Bạn không có quyền xem danh sách này')
    ctx={'user':user} if user else None
    role=user['role'] if user else None
    field=data.get('field')
    rows=[]
    if field=='homestayId':
        if target.startswith('HOMESTAY_') or target=='BOOKING_CREATE':
            bookable=" AND price_per_night>0" if target=='BOOKING_CREATE' else ''
            rows=fetch_all("SELECT id,title,address,price_per_night,status FROM homestays WHERE status='APPROVED'"+bookable+" ORDER BY title")
        elif ctx:
            scope,args=scope_clause(ctx,'id')
            if target in ('ADMIN_LISTING_APPROVE','ADMIN_LISTING_REJECT','MANAGER_LISTING_APPROVE','MANAGER_LISTING_REJECT'):
                scope+=" AND status IN ('PENDING','NEEDS_REVISION')"
            rows=fetch_all('SELECT id,title,address,price_per_night,status FROM homestays WHERE '+scope+' ORDER BY title',tuple(args))
    elif field=='bookingId' and ctx:
        if role=='CUSTOMER': scope,args='b.customer_id=%s',[user['id']]
        else: scope,args=scope_clause(ctx,'b.homestay_id')
        statuses={
            'BOOKING_PAY_DEPOSIT':('WAITING_DEPOSIT',),
            'RECEPTION_BOOKING_APPROVE':('PENDING_APPROVAL',),'RECEPTION_BOOKING_REJECT':('PENDING_APPROVAL',),
            'RECEPTION_CHECKIN':('APPROVED',),'RECEPTION_CHECKOUT':('CHECKED_IN',),
            'SERVICE_REQUEST_CREATE':('CHECKED_IN',),'REVIEW_CREATE':('COMPLETED',),
            'BOOKING_CANCEL':('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED'),
            'BOOKING_DECLARE_GUESTS':('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED'),
            'BOOKING_PAY_REMAINING':('APPROVED','CHECKED_IN'),'RECEPTION_COLLECT_REMAINING':('APPROVED','CHECKED_IN'),
            'RECEPTION_DECLARE_RESIDENCE':('APPROVED','CHECKED_IN')}.get(target)
        if statuses:
            scope+=' AND b.booking_status IN ('+','.join(['%s']*len(statuses))+')'; args.extend(statuses)
        rows=fetch_all('SELECT b.id,h.title,b.homestay_id,b.check_in,b.check_out,b.booking_status,b.payment_status FROM bookings b JOIN homestays h ON h.id=b.homestay_id WHERE '+scope+' ORDER BY b.id DESC',tuple(args))
    elif field in ('serviceId','serviceIds') and ctx:
        hid=data.get('homestayId')
        if target=='SERVICE_REQUEST_CREATE':
            b=fetch_one("SELECT homestay_id FROM bookings WHERE id=%s AND customer_id=%s AND booking_status='CHECKED_IN'",(data.get('bookingId'),user['id']))
            if not b: return ok([])
            hid=b['homestay_id']
        if role=='CUSTOMER':
            if not hid: return ok([])
            rows=fetch_all("SELECT s.id,s.service_name,s.price,s.unit FROM services s JOIN homestays h ON h.id=s.homestay_id WHERE s.homestay_id=%s AND s.is_active=1 AND h.status='APPROVED'",(hid,))
        else:
            scope,args=scope_clause(ctx,'homestay_id')
            if hid: scope+=' AND homestay_id=%s'; args.append(hid)
            rows=fetch_all('SELECT id,service_name,price,unit,is_active FROM services WHERE '+scope,tuple(args))
    elif field in ('promoCode','code') and ctx:
        if field=='code' and target=='MANAGER_PROMO_UPDATE':
            rows=fetch_all('SELECT code AS id,code,discount_percent,expiry_date FROM promotions ORDER BY code')
        elif field=='promoCode' and role=='CUSTOMER':
            rows=fetch_all("SELECT code AS id,code,discount_percent,expiry_date FROM promotions WHERE is_active=1 AND expiry_date>=CURDATE() AND (usage_limit IS NULL OR usage_limit=0 OR used_count<usage_limit)")
    elif field=='reviewId' and role=='CUSTOMER':
        rows=fetch_all('SELECT id,booking_id,rating,comment FROM reviews WHERE customer_id=%s',(user['id'],))
    elif field=='taskId' and role=='STAFF':
        rows=fetch_all('SELECT id,target,status FROM tasks WHERE staff_id=%s',(user['id'],))
    elif field=='requestId' and role in ('MANAGER','RECEPTIONIST','STAFF'):
        scope,args=scope_clause(ctx,'b.homestay_id')
        rows=fetch_all("SELECT sr.id,s.service_name,sr.booking_id,sr.status FROM service_requests sr JOIN bookings b ON b.id=sr.booking_id JOIN services s ON s.id=sr.service_id WHERE sr.status IN ('REQUESTED','IN_PROGRESS') AND "+scope,tuple(args))
    elif field=='declarationId' and role in ('POLICE','RECEPTIONIST'):
        scope,args=scope_clause(ctx,'d.homestay_id')
        rows=fetch_all('SELECT d.id,h.title,d.booking_id,d.status FROM residence_declarations d JOIN homestays h ON h.id=d.homestay_id WHERE '+scope,tuple(args))
    elif field=='incidentId' and role=='MANAGER':
        scope,args=scope_clause(ctx,'homestay_id')
        rows=fetch_all('SELECT id,content,status FROM incidents WHERE '+scope,tuple(args))
    elif field=='userId' and role=='ADMIN':
        rows=fetch_all('SELECT id,full_name,email,role FROM users ORDER BY role,full_name')
    # Whitelist independent of the desktop client; never trust a requested field alone.
    field_targets={
      'homestayId': {'ADMIN_LISTING_APPROVE','ADMIN_LISTING_REJECT','HOST_PHOTO_UPLOAD','HOMESTAY_DETAIL','HOMESTAY_AVAILABILITY','BOOKING_CREATE','HOST_HOMESTAY_UPDATE','HOST_CALENDAR_VIEW','HOST_CALENDAR_ADJUST','HOST_BOOKING_LIST','HOST_SERVICE_CREATE','HOST_SERVICE_LIST','HOST_STAFF_ASSIGN','HOST_STAFF_LIST','MANAGER_LISTING_APPROVE','MANAGER_LISTING_REJECT','MANAGER_TODAY_GUESTS','MANAGER_TASK_ASSIGN','MANAGER_TASK_LIST','MANAGER_ROOM_CHECK','MANAGER_INCIDENT_RECORD','MANAGER_REPORT_SEND','STAFF_INCIDENT_REPORT','ADMIN_SCOPE_ASSIGN'},
      'bookingId': {'BOOKING_DECLARE_GUESTS','BOOKING_DETAIL','BOOKING_CANCEL','BOOKING_PAY_DEPOSIT','BOOKING_PAY_REMAINING','BOOKING_DEBT','SERVICE_REQUEST_CREATE','REVIEW_CREATE','HOST_BOOKING_GUESTS','RECEPTION_BOOKING_APPROVE','RECEPTION_BOOKING_REJECT','RECEPTION_CHECKIN','RECEPTION_COLLECT_REMAINING','RECEPTION_DECLARE_RESIDENCE','RECEPTION_CHECKOUT'},
      'serviceId': {'HOST_SERVICE_UPDATE','SERVICE_REQUEST_CREATE'},'serviceIds':{'BOOKING_CREATE'},
      'promoCode':{'BOOKING_CREATE'},'code':{'MANAGER_PROMO_UPDATE'},'reviewId':{'REVIEW_UPDATE'},
      'taskId':{'STAFF_TASK_DETAIL','STAFF_TASK_UPDATE'},'requestId':{'SERVICE_REQUEST_UPDATE'},
      'declarationId':{'POLICE_DETAIL','POLICE_RECEIVE','POLICE_REQUEST_MORE','RECEPTION_DECLARATION_SUPPLEMENT'},
      'incidentId':{'MANAGER_INCIDENT_RESOLVE'},'userId':{'ADMIN_USER_LOCK','ADMIN_USER_UNLOCK','ADMIN_USER_SET_ROLE','ADMIN_SCOPE_ASSIGN'}}
    if target not in field_targets.get(field,set()):
        raise AppError('Trường lựa chọn không thuộc chức năng')
    return ok(rows)
