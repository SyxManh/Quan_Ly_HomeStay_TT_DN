from server.modules.operation import service as s
from server.modules.payment import service as p
from server.modules.residence import service as residence
from server.modules.checkin import service as checkin
from server.modules.checkout import service as checkout
from server.modules.service import service as room_service
from server.modules.report import controller as report_controller

def handle(action,ctx,data):
    mapping={
        'ADMIN_LISTING_PENDING':lambda:s.listing_pending(ctx),
        'ADMIN_LISTING_APPROVE':lambda:s.listing_decide(ctx,data,True),
        'ADMIN_LISTING_REJECT':lambda:s.listing_decide(ctx,data,False),
        "ADMIN_SCOPE_ASSIGN":lambda:s.admin_scope_assign(ctx,data),
        "ADMIN_SCOPE_LIST":lambda:s.admin_scope_list(),
        "MANAGER_LISTING_PENDING":lambda:s.listing_pending(ctx),
        "MANAGER_LISTING_APPROVE":lambda:s.listing_decide(ctx,data,True),
        "MANAGER_LISTING_REJECT":lambda:s.listing_decide(ctx,data,False),
        "MANAGER_TODAY_GUESTS":lambda:s.today_guests(ctx,data),
        "MANAGER_TASK_ASSIGN":lambda:s.task_assign(ctx,data),
        "MANAGER_TASK_LIST":lambda:s.task_list(ctx,data),
        "MANAGER_ROOM_CHECK":lambda:s.room_check(ctx,data),
        "MANAGER_INCIDENT_RECORD":lambda:s.incident_record(ctx,data),
        "MANAGER_INCIDENT_LIST":lambda:s.incident_list(ctx),
        "MANAGER_INCIDENT_RESOLVE":lambda:s.incident_resolve(ctx,data),
        "MANAGER_REPORT_SEND":lambda:report_controller.handle(action,ctx,data),
        "MANAGER_PROMO_LIST":lambda:s.promo_list(),
        "MANAGER_PROMO_CREATE":lambda:s.promo_create(data),
        "MANAGER_PROMO_UPDATE":lambda:s.promo_update(data),
        "MANAGER_STATS":lambda:s.stats(ctx,data),
        "MANAGER_FINANCE_VIEW":lambda:p.finance_view(ctx,data),
        "MANAGER_FINANCE_RECONCILE":lambda:p.reconcile(ctx,data),
        "MANAGER_COMMISSION":lambda:s.commission(ctx,data),
        "STAFF_TASK_LIST":lambda:s.task_list(ctx,data),
        "STAFF_TASK_DETAIL":lambda:s.staff_task_detail(ctx,data),
        "STAFF_TASK_UPDATE":lambda:s.staff_task_update(ctx,data),
        "STAFF_INCIDENT_REPORT":lambda:s.incident_record(ctx,data,True),
        "POLICE_LIST":lambda:residence.police_list(ctx,data),
        "POLICE_DETAIL":lambda:residence.police_detail(ctx,data),
        "POLICE_RECEIVE":lambda:residence.police_receive(ctx,data),
        "POLICE_REQUEST_MORE":lambda:residence.police_request_more(ctx,data),
        "POLICE_LOOKUP_CCCD":lambda:residence.police_lookup(ctx,data),
        "POLICE_STATS":lambda:residence.police_stats(ctx,data),
        "ADMIN_USER_LIST":lambda:s.admin_user_list(data),
        "ADMIN_USER_CREATE":lambda:s.admin_user_create(data),
        "ADMIN_USER_LOCK":lambda:s.admin_user_status(data,False),
        "ADMIN_USER_UNLOCK":lambda:s.admin_user_status(data,True),
        "ADMIN_USER_SET_ROLE":lambda:s.admin_set_role(data),
        "ADMIN_VIEW_STATS":lambda:s.stats(ctx,data),
        "ADMIN_VIEW_PROMOTIONS":lambda:s.promo_list(),
        "ADMIN_VIEW_FINANCE":lambda:p.finance_view(ctx,data),
        "ADMIN_VIEW_COMMISSION":lambda:s.commission(ctx,data),
        "RECEPTION_PENDING_LIST":lambda:checkin.pending_list(ctx),
        "RECEPTION_BOOKING_APPROVE":lambda:checkin.approve(ctx,data),
        "RECEPTION_BOOKING_REJECT":lambda:checkin.reject(ctx,data),
        "RECEPTION_CHECKIN":lambda:checkin.checkin(ctx,data),
        "RECEPTION_STAYING_LIST":lambda:checkin.staying_list(ctx),
        "RECEPTION_COLLECT_REMAINING":lambda:p.collect_remaining(ctx,data),
        "RECEPTION_CHECKOUT":lambda:checkout.checkout(ctx,data),
        "RECEPTION_DECLARE_RESIDENCE":lambda:residence.declare_residence(ctx,data),
        "RECEPTION_DECLARE_ABSENCE":lambda:residence.declare_absence(ctx,data),
        "RECEPTION_DECLARATION_LIST":lambda:residence.declaration_list(ctx,data),
        "RECEPTION_DECLARATION_SUPPLEMENT":lambda:residence.supplement(ctx,data),
        "SERVICE_REQUEST_CREATE":lambda:room_service.request_service(ctx,data),
        "SERVICE_REQUEST_LIST":lambda:room_service.list_requests(ctx,data),
        "SERVICE_REQUEST_UPDATE":lambda:room_service.update_request(ctx,data),
    }
    if action not in mapping: raise ValueError("Action nghiệp vụ không hợp lệ")
    return mapping[action]()
