import base64
import gc
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from PIL import Image
from common.photo_rules import MAX_UPLOAD_BYTES,MAX_STORED_BYTES,encode_photo_file
from client.views.guided_view import ClientView
from client.models.session import Session
from server.modules.homestay import photos
from server.core.errors import AppError


def image_bytes(fmt='PNG'):
    picture=Image.effect_noise((1200,900),100).convert('RGB')
    stream=io.BytesIO();picture.save(stream,format=fmt,**({'compress_level':0} if fmt=='PNG' else {}))
    return stream.getvalue()


class PhotoUploadTests(unittest.TestCase):
    def test_photo_above_old_limit_and_three_formats_are_optimized(self):
        for fmt in ('PNG','JPEG','WEBP'):
            with self.subTest(format=fmt):
                raw=image_bytes(fmt)
                self.assertGreater(len(raw),180000);self.assertLess(len(raw),MAX_UPLOAD_BYTES)
                prepared=photos.prepare_image(base64.b64encode(raw).decode('ascii'))
                self.assertLessEqual(len(prepared),MAX_STORED_BYTES)
                with Image.open(io.BytesIO(prepared)) as picture:
                    self.assertEqual(picture.format,'JPEG');self.assertLessEqual(max(picture.size),2048)

    def test_client_accepts_large_file_and_server_rejects_fake_or_oversized_input(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'cover.png';path.write_bytes(image_bytes())
            encoded=encode_photo_file(path)
            self.assertGreater(len(base64.b64decode(encoded)),180000)
        for encoded in (base64.b64encode(b'\x89PNG\r\n\x1a\n'+b'fake'*30).decode(), 'a'*(MAX_UPLOAD_BYTES*4//3+10)):
            with self.assertRaises(AppError):photos.prepare_image(encoded)

    def test_pending_photo_is_private_and_owner_can_preview(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(photos,'PHOTO_DIR',Path(folder)):
            stored=photos.save_cover(42,photos.prepare_image(base64.b64encode(image_bytes()).decode()))
            self.assertTrue(stored.exists())
            with patch.object(photos,'fetch_one',return_value=None),self.assertRaises(AppError):
                photos.get({'homestayId':42})
            with patch.object(photos,'can_access_homestay',return_value={'id':42,'host_id':7}):
                result=photos.review({'user':{'id':7,'role':'HOST'}},{'homestayId':42,'thumbnail':True})['data']
                with Image.open(io.BytesIO(base64.b64decode(result['imageBase64']))) as picture:
                    self.assertLessEqual(picture.width,640);self.assertLessEqual(picture.height,400)
            for role in ('CUSTOMER','ADMIN'):
                with self.assertRaises(AppError):photos.review({'user':{'id':3,'role':role}},{'homestayId':42})


class BookingApprovalGuiTests(unittest.TestCase):
    def setUp(self):
        self.app=ClientView();self.app.withdraw();self.addCleanup(self.close_app)
        self.app.work=lambda fn,callback:callback(fn())
        self.room={'id':42,'title':'Chỗ nghỉ thử','price_per_night':450000,'status':'APPROVED','max_guests':3}
        self.app.controller.client=Mock()
        def request(action,data):
            if action=='HOMESTAY_DETAIL':return {'success':True,'data':self.room}
            if action=='HOMESTAY_AVAILABILITY':return {'success':True,'data':{'unavailableRanges':[]}}
            return {'success':True,'data':[self.room] if action=='UI_OPTIONS' and data['field']=='homestayId' else []}
        self.app.controller.request=Mock(side_effect=request)

    def close_app(self):
        app=self.app;self.app=None;app.destroy();del app;gc.collect()

    def role(self,role):
        self.app.controller.session=Session('demo',{'role':role,'fullName':'Demo'}) if role else None
        self.app.build_menu()

    def test_detail_booking_prefills_selected_room_without_creating_order(self):
        self.role('CUSTOMER');self.app.render_detail(self.room)
        buttons=[w for w in self.app.detail_actions.winfo_children() if hasattr(w,'invoke')]
        next(w for w in buttons if w.cget('text')=='Đặt phòng này').invoke()
        self.assertEqual(self.app.booking_dialog.room_id,42)
        self.assertTrue(self.app.booking_dialog.loaded)
        self.assertNotIn('homestayId',self.app.booking_dialog.inputs)
        self.assertNotIn('BOOKING_CREATE',[c.args[0] for c in self.app.controller.request.call_args_list])

    def test_guest_returns_to_selected_booking_after_login(self):
        self.role(None);self.app.card_book(self.room)
        self.assertEqual(self.app.current[1],'AUTH_LOGIN')
        self.app.controller.session=Session('demo',{'role':'CUSTOMER','fullName':'Demo'})
        self.app.receive('AUTH_LOGIN',{'success':True,'data':{}})
        self.assertEqual(self.app.booking_dialog.room_id,42)
        self.assertTrue(self.app.booking_dialog.loaded)
        self.app.booking_dialog.close()
        self.assertIsNone(self.app.booking_dialog)
        self.assertIn('HOMESTAY_SEARCH',[c.args[0] for c in self.app.controller.request.call_args_list])

    def test_bookable_filter_excludes_unknown_prices_and_pending_listings(self):
        self.role('CUSTOMER')
        self.app.render_list('HOMESTAY_SEARCH',[self.room,{**self.room,'id':43,'price_per_night':0},
                                               {**self.room,'id':44,'status':'PENDING'}])
        self.app.bookable_only.set(True);self.app.refresh_gallery()
        self.assertEqual([r['id'] for r in self.app.visible_gallery_rows],[42])

    def test_manager_approval_menu_prefills_room_and_requires_confirmation(self):
        self.role('MANAGER')
        self.assertIn('MANAGER_LISTING_APPROVE',{i[1] for i in self.app.nodes.values()})
        self.app.moderate_room({**self.room,'status':'PENDING'})
        self.assertEqual(self.app.current[1],'MANAGER_LISTING_APPROVE')
        self.assertEqual(self.app.values()['homestayId'],'42')
        self.app.controller.request.reset_mock()
        with patch('client.views.guided_view.messagebox.askyesno',return_value=False):self.app.submit_request()
        self.app.controller.request.assert_not_called()

    def test_admin_cannot_moderate_even_when_given_a_pending_room(self):
        self.role('ADMIN');self.app.navigate('ADMIN_USER_LIST')
        self.assertFalse(any('_LISTING_' in i[1] for i in self.app.nodes.values()))
        self.app.render_detail({**self.room,'status':'PENDING'})
        self.assertFalse(any(hasattr(w,'invoke') for w in self.app.detail_actions.winfo_children()))
        self.app.moderate_room({**self.room,'status':'PENDING'})
        self.assertEqual(self.app.current[1],'ADMIN_USER_LIST')

    def test_manager_cannot_approve_revision_before_host_resubmits(self):
        self.role('MANAGER');self.app.navigate('MANAGER_LISTING_PENDING')
        self.app.moderate_room({**self.room,'status':'NEEDS_REVISION'})
        self.assertEqual(self.app.current[1],'MANAGER_LISTING_PENDING')

    def test_host_creation_form_has_optional_cover(self):
        self.role('HOST');self.app.navigate('HOST_HOMESTAY_CREATE')
        field=next(f for f in self.app.current[2] if f[0]=='imageBase64')
        self.assertEqual(field[2:4],('photo',True))


class ReviewPermissionTests(unittest.TestCase):
    def test_service_rejects_non_managers_before_reading_or_writing(self):
        from server.modules.operation import service
        for role in ('ADMIN','HOST','CUSTOMER','RECEPTIONIST'):
            ctx={'user':{'id':7,'role':role}}
            with patch.object(service,'can_access_homestay') as access:
                with self.assertRaises(AppError):service.listing_pending(ctx)
                with self.assertRaises(AppError):service.listing_decide(ctx,{'homestayId':42},True)
                access.assert_not_called()
