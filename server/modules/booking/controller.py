from server.modules.booking import service
from server.modules.payment import service as payment

def handle(action,ctx,data):
    mapping={
        "BOOKING_CREATE":lambda:service.create(ctx,data),
        "BOOKING_DECLARE_GUESTS":lambda:service.declare_guests(ctx,data),
        "BOOKING_MY_LIST":lambda:service.my_list(ctx),
        "BOOKING_DETAIL":lambda:service.detail(ctx,data),
        "BOOKING_ROOM_PHOTO":lambda:service.room_photo(ctx,data),
        "BOOKING_CANCEL":lambda:service.cancel(ctx,data),
        "REVIEW_CREATE":lambda:service.review_create(ctx,data),
        "REVIEW_UPDATE":lambda:service.review_update(ctx,data),
        "REVIEW_MINE":lambda:service.review_mine(ctx),
        "BOOKING_PAY_DEPOSIT":lambda:payment.pay_deposit(ctx,data),
        "BOOKING_PAY_REMAINING":lambda:payment.pay_remaining_customer(ctx,data),
        "BOOKING_DEBT":lambda:payment.debt(ctx,data),
    }
    if action not in mapping: raise ValueError("Action đặt phòng không hợp lệ")
    return mapping[action]()
