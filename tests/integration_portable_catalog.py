"""Validate the freshly extracted package against its own local MySQL demo.

Run after BAT_DAU_TAI_DAY.bat --prepare-only in an isolated extracted copy.
"""
import base64
import hashlib
import json
import logging
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import load_dotenv
load_dotenv(ROOT / '.env', override=True)
from server.database.connection import fetch_all, fetch_one
from server.seed_danang_center import load_catalog, seed
from server.network.tcp_server import ThreadedTCPServer, ClientHandler
from client.network.tcp_client import TCPClient


def main():
    settings_path = ROOT / '.runtime/settings.json'
    if not settings_path.exists():
        raise RuntimeError('Chỉ kiểm tra trên database demo riêng của bản giải nén.')
    settings = json.loads(settings_path.read_text(encoding='utf-8'))
    import os
    assert int(os.environ['DB_PORT']) == settings['db_port']
    catalog = load_catalog()
    assert seed() == 0, 'Lần chạy trước chưa nạp đầy đủ dữ liệu'
    assert fetch_one('SELECT COUNT(*) AS n FROM homestays')['n'] == 54
    links = {r['source_key']: r['homestay_id'] for r in fetch_all(
        'SELECT source_key,homestay_id FROM danang_catalog_imports')}
    logging.disable(logging.CRITICAL)
    server = ThreadedTCPServer(('127.0.0.1',0), ClientHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = TCPClient(*server.server_address)
    count = 0
    try:
        client.connect()
        response = client.send('HOMESTAY_SEARCH', {})
        assert response['success'] and len(response['data']) == 54
        # Search the actual bundled data, including Vietnamese Đ and ordinary street prefixes.
        def search(data):
            response=client.send('HOMESTAY_SEARCH',data)
            assert response['success'],response
            return response['data']
        for area in ('Hải Châu','hai chau','Quận Hải Châu','Đà Nẵng','da nang','TP. Đà Nẵng','  Đà   Nẵng  '):
            assert len(search({'district':area}))==54,area
        for query,address in (('Bạch Đằng','Bạch Đằng'),('bach dang','Bạch Đằng'),('đường Bạch Đằng','Bạch Đằng'),
                              ('Nguyễn Văn Linh','Nguyễn Văn Linh'),('nguyen van linh','Nguyễn Văn Linh')):
            expected=sum(address in room['address'] or any(address in v for v in room['nearby_landmarks']) for room in catalog['rooms'])
            rows=search({'landmark':query})
            assert len(rows)==expected and expected>0,(query,len(rows),expected)
        expected=sum('Cầu Rồng' in room['nearby_landmarks'] for room in catalog['rooms'])
        assert len(search({'landmark':'cau rong'}))==expected>0
        assert not search({'district':'Thanh Khê','landmark':'Bạch Đằng'})
        assert not search({'landmark':'%'}), 'A literal percent sign must not match every room'
        assert not search({'district':"' OR 1=1 --"})
        print('LOCATION_SEARCH_PASS: city/district/street/landmark; accents, prefixes, literal wildcards and combined filters')
        for room in catalog['rooms']:
            hid = links[room['source_key']]
            for index, photo in enumerate(room['images']):
                response = client.send('HOMESTAY_PHOTO', {'homestayId':hid,'photoIndex':index})
                assert response['success'], response.get('message')
                data = response['data']
                assert data['photoCount'] == len(room['images'])
                raw = base64.b64decode(data['imageBase64'])
                assert hashlib.sha256(raw).hexdigest() == photo['sha256']
                count += 1
        assert count == 255
        print('PASS: ZIP giải nén mới -> MySQL 54 phòng -> TCP 54 kết quả và 255/255 ảnh đúng SHA-256; nhập lại không trùng.')
    finally:
        client.close()
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


if __name__ == '__main__':
    main()
