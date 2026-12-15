import unittest
import gc
from unittest.mock import Mock
from tkinter import ttk
from client.views.guided_view import ClientView
from client.models.session import Session

class GuidedTests(unittest.TestCase):
    def setUp(self):
        self.app=ClientView(); self.app.withdraw()
        self.addCleanup(self.close_app)
        self.app.work=lambda fn,cb:cb(fn())

    def close_app(self):
        app=self.app; self.app=None
        app.destroy()
        del app
        gc.collect()  # Tk variables must be finalized on the GUI thread before TCP tests start.

    def customer(self):
        self.app.controller.session=Session('test',{'role':'CUSTOMER','fullName':'Demo'})
        self.app.controller.client=Mock()
        def request(action,data):
            if action=='HOMESTAY_SEARCH': return {'success':True,'data':[{'id':5,'title':'Phòng A','price_per_night':500000,'max_guests':3,'status':'APPROVED'}]}
            if action=='UI_OPTIONS':
                rows={'homestayId':[{'id':5,'title':'Phòng A'}],'serviceIds':[{'id':8,'service_name':'Giặt ủi','price':50000}],
                      'bookingId':[{'id':9,'title':'Phòng A'}],'promoCode':[]}
                return {'success':True,'data':rows.get(data['field'],[])}
            if action=='HOMESTAY_AVAILABILITY':return {'success':True,'data':{'unavailableRanges':[]}}
            return {'success':True,'data':{'id':5,'title':'Phòng A','status':'APPROVED','price_per_night':500000,'max_guests':3,
                                         'services':[{'id':8,'serviceName':'Giặt ủi','price':50000}]}}
        self.app.controller.request=request
        self.app.build_menu(); self.app.navigate('HOMESTAY_SEARCH')

    def test_card_booking_prefills_id_and_multi_service_selection(self):
        self.customer(); self.app.card_book({'id':5})
        dialog=self.app.booking_dialog
        self.assertEqual(dialog.payload()['homestayId'],5)
        self.assertNotIn('homestayId',dialog.inputs)
        dialog.service_vars['8'].set(True)
        self.assertEqual(dialog.payload()['serviceIds'],['8'])

    def test_list_survives_details_and_failure_and_navigation(self):
        self.customer(); count=len(self.app.table.get_children())
        self.app.receive('HOMESTAY_DETAIL',{'success':True,'data':{'id':5,'title':'Phòng A','services':[{'serviceName':'Giặt ủi'}]}})
        self.assertEqual(len(self.app.table.get_children()),count)
        self.app.receive('BOOKING_CREATE',{'success':False,'message':'Ngày sai'})
        self.app.navigate('BOOKING_CREATE')
        self.assertEqual(len(self.app.table.get_children()),count)
        self.assertIn('Tên Homestay: Phòng A',self.app.output.get('1.0','end'))

    def test_row_selection_and_payment_dropdown(self):
        self.customer(); self.app.navigate('BOOKING_PAY_DEPOSIT')
        self.app.receive('BOOKING_MY_LIST',{'success':True,'data':[{'id':9,'homestay':'Phòng A','booking_status':'WAITING_DEPOSIT'}]})
        self.app.table.selection_set(self.app.table.get_children()[0]); self.app.pick_row()
        self.assertEqual(self.app.values()['bookingId'],'9')
        self.assertEqual(tuple(self.app.inputs['method']['values']),('VNPAY','VIETQR'))

    def test_session_clear_removes_history(self):
        self.customer(); self.app.clear_results()
        self.assertFalse(self.app.history); self.assertFalse(self.app.selected); self.assertFalse(self.app.table.get_children())

    def test_gallery_navigation_and_session_clear(self):
        encoded='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aRZkAAAAASUVORK5CYII='
        self.app.render_detail({'id':5,'title':'Phòng A','_photo':encoded,'_photo_count':3})
        self.app.controller.request=Mock(return_value={'success':True,'data':{'imageBase64':encoded,'photoIndex':1,'photoCount':3}})
        self.app.load_photo_page(1)
        self.app.controller.request.assert_called_once_with('HOMESTAY_PHOTO',{'homestayId':5,'photoIndex':1})
        self.assertEqual(self.app.photo_caption.cget('text'),'Ảnh 2/3')
        self.app.clear_results()
        self.assertIsNone(self.app.detail_photo_id)
        self.assertEqual(str(self.app.photo_next.cget('state')),'disabled')

if __name__=='__main__': unittest.main()
