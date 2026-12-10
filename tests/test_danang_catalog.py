import base64
import copy
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from client.controllers.gui_controller import GuiController
from client.views.presentation import display
from server import seed_danang_center as importer
from server.core.errors import AppError
from server.modules.booking import service as booking
from server.modules.homestay import photos

PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aRZkAAAAASUVORK5CYII=')


class CatalogTests(unittest.TestCase):
    def test_bundled_catalog_has_valid_photos_and_unique_room_types(self):
        catalog = importer.load_catalog()
        rooms = catalog['rooms']
        self.assertGreaterEqual(len(rooms), 50)
        self.assertEqual(len(rooms), len({(r['property_name'], r['room_type']) for r in rooms}))
        for room in rooms:
            self.assertIn(room['district'], ['Hải Châu'])
            self.assertTrue(room['source_url'].startswith(('https://','http://')))
            self.assertIn('Nguồn chính thức:', importer.description(room))
            self.assertIn('mô phỏng', importer.description(room))

    def test_unknown_price_is_contact_and_cannot_create_free_booking(self):
        self.assertEqual(display('price_per_night', 0), 'Liên hệ báo giá')
        cur = Mock()
        cur.fetchone.return_value = {'id': 1, 'status': 'APPROVED', 'price_per_night': 0, 'max_guests': 2}
        @contextmanager
        def tx():
            yield None, cur
        with patch.object(booking, 'transaction', tx), self.assertRaisesRegex(AppError, 'giá xác nhận'):
            booking.create({'user': {'id': 7}}, {'homestayId': 1, 'checkIn': str(date.today()+timedelta(days=2)),
                'checkOut': str(date.today()+timedelta(days=3)), 'guestCount': 1})
        self.assertFalse(any('INSERT INTO bookings' in call.args[0] for call in cur.execute.call_args_list))

    def test_photo_gallery_indices_and_publication_check(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(photos, 'PHOTO_DIR', Path(temp)), \
                patch.object(photos, 'fetch_one', return_value={'id': 15}):
            root = Path(temp)
            (root/'15.png').write_bytes(PNG)
            (root/'15').mkdir()
            (root/'15'/'02.png').write_bytes(PNG)
            result = photos.get({'homestayId': 15, 'photoIndex': 1})['data']
            self.assertEqual((result['photoCount'], result['photoIndex']), (2, 1))
            self.assertEqual(base64.b64decode(result['imageBase64']), PNG)
            for index in [-1, 2, '../secret', True]:
                with self.assertRaises(AppError): photos.get({'homestayId': 15, 'photoIndex': index})
            with patch.object(photos, 'fetch_one', return_value=None), self.assertRaises(AppError):
                photos.get({'homestayId': 15})

    def test_all_search_cards_receive_cover_images_after_24(self):
        controller = GuiController()
        controller.client = Mock()
        rows = [{'id': i+1} for i in range(54)]
        def send(action, data):
            if action == 'HOMESTAY_SEARCH': return {'success': True, 'data': rows}
            return {'success': True, 'data': {'imageBase64': base64.b64encode(PNG).decode(), 'photoCount': 3}}
        controller.client.send.side_effect = send
        response = controller.request('HOMESTAY_SEARCH', {})
        self.assertEqual(len([r for r in response['data'] if r.get('_photo')]), 54)
        self.assertEqual(rows[-1]['_photo_count'], 3)

    def test_import_is_idempotent_and_preserves_existing_listing_and_cover(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        self.addCleanup(db.close)
        db.executescript('''CREATE TABLE users(id INTEGER PRIMARY KEY,email TEXT,role TEXT,status TEXT);
            INSERT INTO users VALUES(1,'host@homestay.vn','HOST','ACTIVE');
            CREATE TABLE homestays(id INTEGER PRIMARY KEY,host_id INT,title TEXT,description TEXT,address TEXT,district TEXT,
                price_per_night NUMERIC,max_guests INT,deposit_percent NUMERIC,amenities TEXT,nearby_landmarks TEXT,status TEXT);
            INSERT INTO homestays VALUES(1,1,'Bài có sẵn 1','Giữ nguyên','Địa chỉ gốc','Hải Châu',300000,2,30,'[]','[]','APPROVED');
            INSERT INTO homestays VALUES(2,1,'Bài có sẵn 2','Giữ nguyên','Địa chỉ gốc','Hải Châu',300000,2,30,'[]','[]','APPROVED');
            INSERT INTO homestays VALUES(3,1,'Bài có sẵn 3','Giữ nguyên','Địa chỉ gốc','Hải Châu',300000,2,30,'[]','[]','APPROVED');
            INSERT INTO homestays VALUES(4,1,'Bài có sẵn 4','Giữ nguyên','Địa chỉ gốc','Hải Châu',300000,2,30,'[]','[]','APPROVED');
            INSERT INTO homestays VALUES(5,1,'Bài có sẵn 5','Giữ nguyên','Địa chỉ gốc','Hải Châu',300000,2,30,'[]','[]','APPROVED');''')
        class Cursor:
            def execute(self, sql, args=()):
                self.cursor = db.execute(sql.replace('%s','?').replace(' FOR UPDATE','').replace(' ENGINE=InnoDB',''),args)
                return self
            def fetchone(self):
                row = self.cursor.fetchone()
                return dict(row) if row else None
            @property
            def lastrowid(self): return self.cursor.lastrowid
        @contextmanager
        def tx():
            with db: yield db, Cursor()
        room = copy.deepcopy(json.loads((importer.CATALOG_DIR/'catalog.json').read_text(encoding='utf-8'))['rooms'][0])
        room['images'] = [{'path': 'fixture.png'}]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/'fixture.png').write_bytes(PNG)
            photo_dir = root/'installed'
            with patch.object(importer, 'CATALOG_DIR', root), patch.object(importer, 'PHOTO_DIR', photo_dir), \
                 patch.object(importer, 'load_catalog', return_value={'rooms': [room]}), \
                 patch('server.database.connection.transaction', tx), \
                 patch('server.database.connection.execute', lambda sql: Cursor().execute(sql)), redirect_stdout(io.StringIO()):
                self.assertEqual(importer.seed(), 1)
                cover = next(photo_dir.glob('*.png'))
                self.assertEqual(cover.name, '6.png')
                cover.write_bytes(b'HOST_REPLACED_COVER')
                self.assertEqual(importer.seed(), 0)
                self.assertEqual(cover.read_bytes(), b'HOST_REPLACED_COVER')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM homestays').fetchone()[0], 6)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM homestays WHERE id<=5 AND description='Giữ nguyên'").fetchone()[0], 5)


if __name__ == '__main__':
    unittest.main()
