import gc
import unittest
from datetime import date,timedelta
from unittest.mock import Mock,patch

from client.models.session import Session
from client.views.guided_view import ClientView
from server.core.errors import AppError
from server.modules.booking import service


class BookingReviewSecurityTests(unittest.TestCase):
    def test_other_customer_cannot_read_photos_or_details(self):
        ctx={'user':{'id':19,'role':'CUSTOMER'}}
        with patch.object(service,'fetch_one',return_value=None) as read,patch('server.modules.homestay.photos._read') as photos:
            for fn in (service.detail,service.room_photo):
                with self.assertRaises(AppError):fn(ctx,{'bookingId':71,'homestayId':999})
            self.assertEqual(read.call_args.args[1],(71,19));photos.assert_not_called()

    def test_photo_uses_owned_booking_room_and_ignores_forged_homestay_id(self):
        with patch.object(service,'_my_booking',return_value={'homestay_id':23}),patch('server.modules.homestay.photos._read',return_value={'success':True}) as photos:
            service.room_photo({'user':{'id':7}},{'bookingId':71,'homestayId':999,'photoIndex':2})
            self.assertEqual(photos.call_args.args[0],23)

    def test_refund_preview_matches_two_day_boundary_and_disallows_finished_orders(self):
        base={'booking_status':'APPROVED','payment_status':'DEPOSITED','deposit_amount':300000}
        for days,refund in ((1,0),(2,300000),(3,300000)):
            terms=service.cancellation_terms({**base,'check_in':str(date.today()+timedelta(days=days))})
            self.assertTrue(terms['allowed']);self.assertEqual(terms['refundAmount'],refund)
        for state in ('CHECKED_IN','COMPLETED','CANCELLED','REJECTED'):
            terms=service.cancellation_terms({**base,'booking_status':state,'check_in':str(date.today()+timedelta(days=3))})
            self.assertFalse(terms['allowed']);self.assertEqual(terms['refundAmount'],0)
        self.assertEqual(service.cancellation_terms({**base,'payment_status':'UNPAID','check_in':str(date.today()+timedelta(days=3))})['refundAmount'],0)


class BookedRoomGuiTests(unittest.TestCase):
    def setUp(self):
        self.app=ClientView();self.app.withdraw();self.addCleanup(self.cleanup)
        self.app.controller.session=Session('test',{'role':'CUSTOMER','fullName':'Khách thử'})
        self.app.controller.client=Mock();self.app.controller.request=Mock(side_effect=self.request)
        self.app.work=lambda fn,cb:cb(fn())
        self.room={'id':23,'title':'Phòng đúng đã đặt','address':'Bạch Đằng','amenities':['Điều hòa'],
                   'status':'NEEDS_REVISION','price_per_night':600000,'max_guests':2}
        self.booking={'id':71,'homestay_id':23,'homestay':self.room['title'],'booking_status':'APPROVED','payment_status':'DEPOSITED',
                      'check_in':str(date.today()+timedelta(days=3)),'check_out':str(date.today()+timedelta(days=4)),
                      'total_amount':500000,'deposit_amount':150000,'guest_count':1,'room':self.room,
                      '_photo':'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aRZkAAAAASUVORK5CYII=',
                      '_photo_count':3,'cancellation':{'allowed':True,'refundAmount':150000,'policy':'Hoàn cọc từ 2 ngày trước ngày nhận.'}}
        self.app.build_menu();self.app.navigate('BOOKING_MY_LIST')

    def cleanup(self):
        app=self.app;self.app=None;app.destroy();del app;gc.collect()

    def request(self,action,data):
        if action=='BOOKING_MY_LIST':return {'success':True,'data':[self.booking]}
        if action=='BOOKING_DETAIL':return {'success':True,'data':self.booking}
        if action=='BOOKING_ROOM_PHOTO':return {'success':True,'data':{'imageBase64':self.booking['_photo'],'photoIndex':data['photoIndex'],'photoCount':3}}
        if action=='BOOKING_CANCEL':return {'success':True,'message':'Đã hủy đơn. Hoàn 150.000đ','data':{'bookingId':71,'refundAmount':150000}}
        if action=='UI_OPTIONS':return {'success':True,'data':[self.booking]}
        return {'success':True,'data':[]}

    def test_trip_card_opens_correct_room_and_private_gallery_then_returns_to_exact_order(self):
        self.app.trip_buttons[71]['room'].invoke()
        self.assertEqual(self.app.detail_data['id'],23)
        self.assertIn('Phòng đúng đã đặt',self.app.output.get('1.0','end'))
        self.assertEqual(self.app.detail_photo_action,'BOOKING_ROOM_PHOTO');self.assertEqual(self.app.detail_photo_id,71)
        self.app.controller.request.reset_mock();self.app.load_photo_page(1)
        self.app.controller.request.assert_called_once_with('BOOKING_ROOM_PHOTO',{'bookingId':71,'photoIndex':1})
        buttons=[w for w in self.app.detail_actions.winfo_children() if hasattr(w,'invoke')]
        next(w for w in buttons if w.cget('text')=='Về chi tiết đơn').invoke()
        self.assertEqual(self.app.detail_data['id'],71)
        self.assertEqual(self.app.detail_data['total_amount'],500000)

    def test_cancel_form_is_prefilled_and_declining_confirmation_never_cancels(self):
        self.app.trip_buttons[71]['cancel'].invoke()
        self.assertEqual(self.app.values()['bookingId'],'71')
        self.app.controller.request.reset_mock()
        with patch('client.views.guided_view.messagebox.askyesno',return_value=False) as confirm:self.app.submit_request()
        self.assertIn('150.000',confirm.call_args.args[1]);self.assertIn('Phòng đúng đã đặt',confirm.call_args.args[1])
        self.app.controller.request.assert_called_once_with('BOOKING_DETAIL',{'bookingId':'71'})

    def test_confirmed_cancel_refreshes_trips_and_shows_actual_refund(self):
        self.app.cancel_selected_booking(71)
        with patch('client.views.guided_view.messagebox.askyesno',return_value=True):self.app.submit_request()
        self.assertEqual(self.app.current[1],'BOOKING_MY_LIST');self.assertIn('150.000',self.app.result_status.get())
        self.assertTrue(any(c.args[0]=='BOOKING_CANCEL' for c in self.app.controller.request.call_args_list))

    def test_completed_trip_keeps_room_review_but_has_no_cancel_button(self):
        self.booking['booking_status']='COMPLETED';self.app.render_list('BOOKING_MY_LIST',[self.booking])
        self.assertNotIn('cancel',self.app.trip_buttons[71])
        self.app.trip_buttons[71]['room'].invoke()
        self.assertFalse(any('Hủy' in str(w.cget('text')) for w in self.app.detail_actions.winfo_children()))

    def test_session_clear_removes_booked_room_context_and_images(self):
        self.app.open_booked_room(71);self.assertIsNotNone(self.app.booked_room_context)
        self.app.clear_results();self.assertIsNone(self.app.booked_room_context);self.assertFalse(self.app.photo_cache)

    def test_background_refresh_does_not_interrupt_reading_the_booked_room(self):
        self.app.open_booked_room(71)
        self.app.refresh_snapshot=('BOOKING_MY_LIST',self.app.values(),{})
        self.app.controller.request.reset_mock();self.app.refresh_readonly()
        self.app.controller.request.assert_not_called()

    def test_photo_page_with_expired_session_clears_private_room_and_returns_to_login(self):
        self.app.open_booked_room(71);self.app.controller.session=None
        self.app.controller.request=Mock(return_value={'success':False,'code':'SESSION_EXPIRED','message':'Hãy đăng nhập lại'})
        self.app.load_photo_page(1)
        self.assertEqual(self.app.current[1],'AUTH_LOGIN');self.assertIsNone(self.app.detail_photo_id)
        self.assertIsNone(self.app.booked_room_context);self.assertFalse(self.app.row_data)
