import unittest
from datetime import date,timedelta
from unittest.mock import Mock,patch
from common.form_rules import validate_fields
from client.views.presentation import detail_text,choices,entity_field
from server.modules.booking import service as booking
from server.core.errors import AppError
from server.core.scope import scope_clause
from server.modules.homestay.photos import validate_png
from server.modules.homestay import photos
import tempfile
from pathlib import Path

class RulesTests(unittest.TestCase):
    def test_invalid_dates_numbers_and_ranges(self):
        for data in ({'checkIn':'08/12/2026'},{'expiryDate':'2026-02-30'},{'from':'2026-1-01'},
                     {'price':-1},{'pricePerNight':0},{'maxGuests':1.5},{'discountPercent':101},
                     {'discountPercent':0},{'price':'nan'},{'maxDiscount':-1},{'usageLimit':-1},
                     {'checkIn':'2026-12-09','checkOut':'2026-12-08'}):
            with self.subTest(data=data),self.assertRaises(ValueError): validate_fields(data)

    def test_valid_dates_and_prices(self):
        validate_fields({'price':0,'discountPercent':100,'expiryDate':'2028-02-29','maxGuests':2})

    def test_detail_keeps_main_information_and_nested_sections(self):
        text='\n'.join(detail_text({'title':'Demo','price_per_night':650000,'services':[{'serviceName':'Giặt ủi','price':50000}], '_photo':'PRIVATE_BINARY'}))
        for expected in ('Tên Homestay: Demo','650.000 đ','Giặt ủi','50.000 đ'): self.assertIn(expected,text)
        self.assertNotIn('PRIVATE_BINARY',text)

    def test_fixed_options(self):
        self.assertEqual(choices('BOOKING_PAY_DEPOSIT','method',''),['VNPAY','VIETQR'])
        self.assertEqual(choices('SERVICE_REQUEST_UPDATE','status','IN_PROGRESS / DONE / CANCELLED'),['IN_PROGRESS','DONE','CANCELLED'])
        self.assertEqual(entity_field('RECEPTION_PENDING_LIST'),'bookingId')

    def test_scope_is_closed_without_admin_role(self):
        for role in ('MANAGER','POLICE'):
            clause,args=scope_clause({'user':{'id':91,'role':role}},'b.homestay_id')
            self.assertIn('user_homestays',clause); self.assertEqual(args,[91])
        self.assertEqual(scope_clause({'user':{'id':1,'role':'ADMIN'}},'h.id'),('1=1',[]))

    def test_invalid_service_aborts_booking_before_insert(self):
        cur=Mock(); cur.fetchone.side_effect=[{'id':1,'status':'APPROVED','max_guests':4,'price_per_night':500000},None,None,None]
        tx=Mock(); tx.__enter__=Mock(return_value=(None,cur)); tx.__exit__=Mock(return_value=False)
        with patch.object(booking,'transaction',return_value=tx),self.assertRaises(AppError):
            booking.create({'user':{'id':7}}, {'homestayId':1,'checkIn':str(date.today()+timedelta(days=5)),
                'checkOut':str(date.today()+timedelta(days=7)),'guestCount':1,'serviceIds':[999999]})
        self.assertFalse(any('INSERT INTO bookings' in call.args[0] for call in cur.execute.call_args_list))

    def test_photo_invalid_payload(self):
        for value in ('not-base64','a'*300000,'aGVsbG8='):
            with self.assertRaises(AppError): validate_png(value)

    def test_photo_upload_roundtrip_and_ownership(self):
        import base64,io
        from PIL import Image
        stream=io.BytesIO();Image.new('RGB',(200,120),'navy').save(stream,format='PNG')
        encoded=base64.b64encode(stream.getvalue()).decode('ascii')
        with tempfile.TemporaryDirectory() as temp, patch.object(photos,'PHOTO_DIR',Path(temp)), \
             patch.object(photos,'can_access_homestay',return_value={'id':1,'host_id':2}), \
             patch.object(photos,'fetch_one',return_value={'id':1}):
            photos.upload({'user':{'id':2,'role':'HOST'}}, {'homestayId':1,'imageBase64':encoded})
            raw=base64.b64decode(photos.get({'homestayId':1})['data']['imageBase64'])
            with Image.open(io.BytesIO(raw)) as image:
                self.assertEqual(image.size,(200,120));self.assertEqual(image.format,'JPEG')
            with self.assertRaises(AppError):
                photos.upload({'user':{'id':3,'role':'HOST'}}, {'homestayId':1,'imageBase64':encoded})

if __name__=='__main__': unittest.main()
