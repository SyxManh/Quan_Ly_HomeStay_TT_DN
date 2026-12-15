from server.core.security import get_session
from server.core.errors import AppError
from server.database.connection import fetch_one
from server.modules.auth import controller as auth_controller
from server.modules.homestay import controller as homestay_controller
from server.modules.booking import controller as booking_controller
from server.modules.operation import controller as operation_controller
from server.modules.service import controller as service_controller
from server.modules.checkin import service as checkin_service

PUBLIC = "PUBLIC"
ANY = "ANY"

ROUTES = {
    'LISTING_PHOTO':['HOST','MANAGER','ADMIN'],
    'ADMIN_LISTING_PENDING':['ADMIN'],'ADMIN_LISTING_APPROVE':['ADMIN'],'ADMIN_LISTING_REJECT':['ADMIN'],
    "HOMESTAY_PHOTO": PUBLIC, "HOST_PHOTO_UPLOAD": ["HOST"],
    "UI_OPTIONS": PUBLIC, "HOST_REPORT_LIST": ["HOST"], "HOMESTAY_PROMOTIONS": ["CUSTOMER"],
    "ADMIN_SCOPE_ASSIGN": ["ADMIN"], "ADMIN_SCOPE_LIST": ["ADMIN"],
    "AUTH_REGISTER": PUBLIC, "AUTH_REGISTER_HOST": PUBLIC, "AUTH_LOGIN": PUBLIC,
    "HOMESTAY_SEARCH": PUBLIC, "HOMESTAY_DETAIL": PUBLIC, "HOMESTAY_AVAILABILITY": PUBLIC,
    "AUTH_LOGOUT": ANY, "AUTH_UPDATE_PROFILE": ANY, "AUTH_CHANGE_PASSWORD": ANY,

    "BOOKING_CREATE": ["CUSTOMER"], "BOOKING_DECLARE_GUESTS": ["CUSTOMER"],
    "BOOKING_PAY_DEPOSIT": ["CUSTOMER"], "BOOKING_PAY_REMAINING": ["CUSTOMER"],
    "BOOKING_DEBT": ["CUSTOMER"], "BOOKING_MY_LIST": ["CUSTOMER"],
    "BOOKING_DETAIL": ["CUSTOMER"], "BOOKING_CANCEL": ["CUSTOMER"],
    "REVIEW_CREATE": ["CUSTOMER"], "REVIEW_UPDATE": ["CUSTOMER"], "REVIEW_MINE": ["CUSTOMER"],

    "HOST_HOMESTAY_CREATE": ["HOST"], "HOST_HOMESTAY_UPDATE": ["HOST"],
    "HOST_HOMESTAY_LIST": ["HOST"], "HOST_CALENDAR_VIEW": ["HOST"],
    "HOST_CALENDAR_ADJUST": ["HOST"], "HOST_BOOKING_LIST": ["HOST"],
    "HOST_BOOKING_GUESTS": ["HOST"], "HOST_REVENUE": ["HOST"],
    "HOST_SERVICE_CREATE": ["HOST"], "HOST_SERVICE_LIST": ["HOST"],
    "HOST_SERVICE_UPDATE": ["HOST"], "HOST_STAFF_ASSIGN": ["HOST"], "HOST_STAFF_LIST": ["HOST"],

    "MANAGER_LISTING_PENDING": ["MANAGER"], "MANAGER_LISTING_APPROVE": ["MANAGER"],
    "MANAGER_LISTING_REJECT": ["MANAGER"], "MANAGER_TODAY_GUESTS": ["MANAGER"],
    "MANAGER_TASK_ASSIGN": ["MANAGER"], "MANAGER_TASK_LIST": ["MANAGER"],
    "MANAGER_ROOM_CHECK": ["MANAGER"], "MANAGER_INCIDENT_RECORD": ["MANAGER"],
    "MANAGER_INCIDENT_LIST": ["MANAGER"], "MANAGER_INCIDENT_RESOLVE": ["MANAGER"],
    "MANAGER_REPORT_SEND": ["MANAGER"], "MANAGER_PROMO_LIST": ["MANAGER"],
    "MANAGER_PROMO_CREATE": ["MANAGER"], "MANAGER_PROMO_UPDATE": ["MANAGER"],
    "MANAGER_STATS": ["MANAGER"], "MANAGER_FINANCE_VIEW": ["MANAGER"],
    "MANAGER_FINANCE_RECONCILE": ["MANAGER"], "MANAGER_COMMISSION": ["MANAGER"],

    "RECEPTION_PENDING_LIST": ["RECEPTIONIST"], "RECEPTION_BOOKING_APPROVE": ["RECEPTIONIST"],
    "RECEPTION_BOOKING_REJECT": ["RECEPTIONIST"], "RECEPTION_CHECKIN": ["RECEPTIONIST"],
    "RECEPTION_COLLECT_REMAINING": ["RECEPTIONIST"], "RECEPTION_STAYING_LIST": ["RECEPTIONIST"],
    "RECEPTION_DECLARE_RESIDENCE": ["RECEPTIONIST"], "RECEPTION_DECLARE_ABSENCE": ["RECEPTIONIST"],
    "RECEPTION_DECLARATION_LIST": ["RECEPTIONIST"], "RECEPTION_DECLARATION_SUPPLEMENT": ["RECEPTIONIST"],
    "RECEPTION_CHECKOUT": ["RECEPTIONIST"],

    "STAFF_TASK_LIST": ["STAFF"], "STAFF_TASK_DETAIL": ["STAFF"],
    "STAFF_TASK_UPDATE": ["STAFF"], "STAFF_INCIDENT_REPORT": ["STAFF"],

    "POLICE_LIST": ["POLICE"], "POLICE_DETAIL": ["POLICE"], "POLICE_RECEIVE": ["POLICE"],
    "POLICE_REQUEST_MORE": ["POLICE"], "POLICE_LOOKUP_CCCD": ["POLICE"], "POLICE_STATS": ["POLICE"],

    "ADMIN_USER_LIST": ["ADMIN"], "ADMIN_USER_CREATE": ["ADMIN"], "ADMIN_USER_LOCK": ["ADMIN"],
    "ADMIN_USER_UNLOCK": ["ADMIN"], "ADMIN_USER_SET_ROLE": ["ADMIN"], "ADMIN_VIEW_STATS": ["ADMIN"],
    "ADMIN_VIEW_PROMOTIONS": ["ADMIN"], "ADMIN_VIEW_FINANCE": ["ADMIN"], "ADMIN_VIEW_COMMISSION": ["ADMIN"],

    "SERVICE_REQUEST_CREATE": ["CUSTOMER"],
    "SERVICE_REQUEST_LIST": ["CUSTOMER","HOST","MANAGER","RECEPTIONIST","STAFF"],
    "SERVICE_REQUEST_UPDATE": ["MANAGER","RECEPTIONIST","STAFF"],
}

def dispatch(message):
    action = str(message.get("action") or "").upper()
    data = message.get("data") or {}
    from common.form_rules import validate_fields
    try:
        validate_fields(data)
    except ValueError as exc:
        raise AppError(str(exc)) from None
    token = message.get("token")
    permission = ROUTES.get(action)
    if permission is None:
        raise AppError(f"Action không hợp lệ: {action}")
    ctx = None
    if permission != PUBLIC:
        user = get_session(token)
        if not user:
            raise AppError("Chưa đăng nhập hoặc phiên đã hết hạn. Vui lòng đăng nhập lại.",code='SESSION_EXPIRED')
        current = fetch_one("SELECT id, role, status FROM users WHERE id=%s", (user["id"],))
        if not current or current["status"] != "ACTIVE":
            raise AppError("Tài khoản đã bị khóa hoặc không còn tồn tại",code='SESSION_REVOKED')
        if current["role"] != user["role"]:
            raise AppError("Quyền tài khoản đã thay đổi, vui lòng đăng nhập lại",code='SESSION_REVOKED')
        if permission != ANY and current["role"] not in permission:
            raise AppError("Bạn không có quyền thực hiện thao tác này")
        ctx = {"user": user,"token":token}

    if action=='LISTING_PHOTO':
        from server.modules.homestay.photos import review
        return review(ctx,data)
    if action == "UI_OPTIONS":
        from server.core.lookups import options
        return options(message,data)
    if action.startswith("AUTH_"):
        return auth_controller.handle(action,ctx,data,token)
    if action.startswith(("HOMESTAY_","HOST_")):
        return homestay_controller.handle(action,ctx,data)
    if action.startswith(("BOOKING_","REVIEW_")):
        return booking_controller.handle(action,ctx,data)
    if action.startswith("SERVICE_REQUEST_"):
        return service_controller.handle(action,ctx,data)
    if action.startswith(("MANAGER_","ADMIN_","STAFF_","POLICE_","RECEPTION_")):
        return operation_controller.handle(action,ctx,data)
    raise AppError("Chức năng chưa được định tuyến")
