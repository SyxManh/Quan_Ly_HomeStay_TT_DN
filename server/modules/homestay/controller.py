from server.modules.homestay import service
from server.modules.homestay import photos

def handle(action, ctx, data):
    mapping = {
        "HOMESTAY_PHOTO": lambda: photos.get(data),
        "HOST_PHOTO_UPLOAD": lambda: photos.upload(ctx,data),
        "HOST_REPORT_LIST": lambda: service.host_reports(ctx),
        "HOMESTAY_PROMOTIONS": lambda: service.promotions(),
        "HOMESTAY_SEARCH": lambda: service.search(data),
        "HOMESTAY_DETAIL": lambda: service.detail(data),
        "HOMESTAY_AVAILABILITY": lambda: service.availability(data),
        "HOST_HOMESTAY_CREATE": lambda: service.host_create(ctx,data),
        "HOST_HOMESTAY_UPDATE": lambda: service.host_update(ctx,data),
        "HOST_HOMESTAY_LIST": lambda: service.host_list(ctx),
        "HOST_CALENDAR_VIEW": lambda: service.calendar_view(ctx,data),
        "HOST_CALENDAR_ADJUST": lambda: service.calendar_adjust(ctx,data),
        "HOST_BOOKING_LIST": lambda: service.host_booking_list(ctx,data),
        "HOST_BOOKING_GUESTS": lambda: service.booking_guests(ctx,data),
        "HOST_REVENUE": lambda: service.revenue(ctx,data),
        "HOST_SERVICE_CREATE": lambda: service.service_create(ctx,data),
        "HOST_SERVICE_LIST": lambda: service.service_list(ctx,data),
        "HOST_SERVICE_UPDATE": lambda: service.service_update(ctx,data),
        "HOST_STAFF_ASSIGN": lambda: service.staff_assign(ctx,data),
        "HOST_STAFF_LIST": lambda: service.staff_list(ctx,data),
    }
    if action not in mapping:
        raise ValueError("Action homestay không hợp lệ")
    return mapping[action]()
