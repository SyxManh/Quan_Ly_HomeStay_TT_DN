"""User-facing regressions for selecting a card and booking that exact room."""
import gc
import unittest
from datetime import date,timedelta
from unittest.mock import Mock

from client.models.session import Session
from client.views.guided_view import ClientView


class BookingDialogTests(unittest.TestCase):
    def setUp(self):
        self.app=ClientView();self.app.withdraw();self.addCleanup(self.close_app)
        self.room={'id':23,'title':'Phòng bên sông','address':'Hải Châu, Đà Nẵng','price_per_night':500000,
                   'max_guests':3,'status':'APPROVED','services':[{'id':8,'serviceName':'Giặt ủi','price':50000,'unit':'lượt'}]}
        self.app.controller.session=Session('test',{'role':'CUSTOMER','fullName':'Khách thử'})
        self.app.controller.client=Mock();self.app.controller.request=Mock(side_effect=self.request)
        self.app.work=lambda fn,cb:cb(fn());self.app.build_menu();self.app.navigate('HOMESTAY_SEARCH')

    def close_app(self):
        app=self.app;self.app=None;app.destroy();del app;gc.collect()

    def request(self,action,data):
        if action=='HOMESTAY_SEARCH':return {'success':True,'data':[self.room,{**self.room,'id':24,'price_per_night':0}]}
        if action=='HOMESTAY_DETAIL':return {'success':True,'data':self.room}
        if action=='HOMESTAY_AVAILABILITY':return {'success':True,'data':{'unavailableRanges':[]}}
        if action=='UI_OPTIONS':return {'success':True,'data':[{'id':'SAVE','code':'SAVE','discount_percent':10,'max_discount':80000}] if data['field']=='promoCode' else []}
        if action=='BOOKING_CREATE':return {'success':True,'data':{'bookingId':71,'totalAmount':470000,'depositAmount':141000}}
        return {'success':True,'data':[]}

    def open(self):
        self.app.card_booking_buttons[23].invoke()
        return self.app.booking_dialog

    def test_card_corner_selects_exact_room_without_a_room_dropdown_or_order_write(self):
        dialog=self.open()
        self.assertTrue(dialog.loaded)
        self.assertEqual(dialog.room_id,23);self.assertNotIn('homestayId',dialog.inputs)
        self.assertEqual(dialog.payload()['homestayId'],23)
        self.assertFalse(any(c.args[0]=='BOOKING_CREATE' for c in self.app.controller.request.call_args_list))
        self.assertEqual(self.app.card_booking_buttons[24].cget('text'),'Liên hệ báo giá')

    def test_dates_capacity_and_existing_booking_are_validated_before_submit(self):
        dialog=self.open();self.app.controller.request.reset_mock()
        dialog.vars['checkOut'].set(dialog.vars['checkIn'].get());dialog.submit()
        self.assertIn('phải sau',dialog.message.get());self.app.controller.request.assert_not_called()
        dialog.vars['checkOut'].set((date.today()+timedelta(days=1)).isoformat());dialog.vars['guestCount'].set('4');dialog.submit()
        self.assertIn('tối đa 3',dialog.message.get());self.app.controller.request.assert_not_called()
        dialog.vars['guestCount'].set('2')
        dialog.ranges=[{'start':date.today().isoformat(),'end':(date.today()+timedelta(days=1)).isoformat()}]
        dialog.submit();self.assertIn('đã có khách',dialog.message.get());self.app.controller.request.assert_not_called()

    def test_service_checks_voucher_and_estimate_reach_server_for_selected_room(self):
        dialog=self.open();dialog.service_vars['8'].set(True);dialog.vars['promoCode'].set('save')
        self.assertIn('495.000',dialog.estimate.get())
        self.app.controller.request.reset_mock();dialog.submit();dialog.submit()
        self.app.controller.request.assert_called_once_with('BOOKING_CREATE',{
            'homestayId':23,'checkIn':date.today().isoformat(),'checkOut':(date.today()+timedelta(days=1)).isoformat(),
            'guestCount':1,'serviceIds':['8'],'promoCode':'SAVE'})
        self.assertEqual(dialog.result['bookingId'],71)
        self.assertIn('470.000',dialog.estimate.get())  # The returned amount replaces the estimate.

    def test_server_reject_keeps_dates_and_room_and_gallery_for_retry(self):
        dialog=self.open();dialog.vars['guestCount'].set('2')
        self.app.controller.request=Mock(return_value={'success':False,'message':'Phòng vừa có người đặt'})
        dialog.submit()
        self.assertIsNone(dialog.result);self.assertIn('vừa có người đặt',dialog.message.get())
        self.assertEqual(dialog.vars['guestCount'].get(),'2');self.assertEqual(dialog.room_id,23)
        self.assertEqual(len(self.app.row_data),2);self.assertEqual(str(dialog.confirm.cget('state')),'normal')

    def test_busy_submit_and_success_cannot_create_duplicate_orders_and_payment_is_prefilled(self):
        dialog=self.open();self.app.busy=True;self.app.toggle();self.app.controller.request.reset_mock()
        dialog.submit();self.app.controller.request.assert_not_called()
        self.assertEqual(str(dialog.confirm.cget('state')),'disabled')
        self.app.busy=False;self.app.toggle();dialog.submit();dialog.submit()
        self.assertEqual(self.app.controller.request.call_count,1)
        dialog.next_button.invoke()
        self.assertIsNone(self.app.booking_dialog);self.assertEqual(self.app.current[1],'BOOKING_PAY_DEPOSIT')
        self.assertEqual(self.app.selected['bookingId'],71)

    def test_expired_session_closes_dialog_and_clears_private_state(self):
        dialog=self.open();self.app.controller.session=None
        self.app.controller.request=Mock(return_value={'success':False,'code':'SESSION_EXPIRED','message':'Đăng nhập lại'})
        dialog.submit()
        self.assertIsNone(self.app.booking_dialog);self.assertEqual(self.app.current[1],'AUTH_LOGIN')
        self.assertFalse(self.app.row_data)

    def test_small_window_keeps_card_action_and_dialog_confirmation_above_fold(self):
        self.app.geometry('1024x700');self.app.deiconify();self.app.update()
        button=self.app.card_booking_buttons[23]
        self.assertTrue(button.winfo_viewable())
        self.assertLess(button.winfo_rooty()+button.winfo_height(),self.app.winfo_rooty()+self.app.winfo_height())
        dialog=self.open();self.app.update()
        self.assertTrue(dialog.confirm.winfo_viewable())
        self.assertLessEqual(dialog.confirm.winfo_rooty()+dialog.confirm.winfo_height(),dialog.winfo_rooty()+dialog.winfo_height())
        dialog.close();self.assertEqual(self.app.current[1],'HOMESTAY_SEARCH')

    def test_booking_menu_opens_gallery_and_lists_do_not_reserve_form_space(self):
        self.app.navigate('BOOKING_CREATE');self.assertEqual(self.app.current[1],'HOMESTAY_SEARCH')
        self.assertNotIn('homestayId',self.app.inputs)
        self.app.navigate('BOOKING_MY_LIST');self.assertFalse(self.app.form_shell.winfo_manager())
