"""Import the bundled, sourced room catalogue without replacing existing data."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_DIR = ROOT / 'data' / 'danang_center'
PHOTO_DIR = ROOT / 'data' / 'homestay_photos'


def load_catalog():
    catalog = json.loads((CATALOG_DIR / 'catalog.json').read_text(encoding='utf-8'))
    seen = set()
    for room in catalog['rooms']:
        key = room['source_key']
        if key in seen or room['district'] != 'Hải Châu':
            raise ValueError('Trùng khóa nguồn hoặc dữ liệu ngoài phạm vi: ' + key)
        seen.add(key)
        if not room['images']:
            raise ValueError('Chưa có ảnh thật cho ' + key)
        for photo in room['images']:
            path = (CATALOG_DIR / photo['path']).resolve()
            if not path.is_relative_to(CATALOG_DIR.resolve()):
                raise ValueError('Đường dẫn ảnh không hợp lệ')
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != photo['sha256']:
                raise ValueError('Ảnh bị thay đổi: ' + str(path))
            if len(raw) > 180000 or not raw.startswith(b'\x89PNG\r\n\x1a\n'):
                raise ValueError('Ảnh không tương thích TCP: ' + str(path))
    return catalog


def description(room):
    lines = [
        room['room_type'] + ' tại ' + room['property_name'] + '.',
        'Diện tích: ' + (str(room['area_m2']) + ' m²' if room['area_m2'] else 'chưa công bố'),
        'Giường: ' + room['bed_configuration'],
        'Hướng nhìn: ' + room['view'],
        'Sức chứa: ' + room['occupancy_note'],
        'Giá: ' + room['price_note'],
        'Điện thoại cơ sở: ' + room['phone'],
        'Nguồn chính thức: ' + room['source_url'],
    ]
    lines += ['Nguồn đối chiếu: ' + url for url in room['additional_sources']]
    lines += ['Ngày kiểm tra: ' + room['checked_on']]
    if room['verification_notes']:
        lines += ['Cần xác nhận: ' + room['verification_notes']]
    lines += ['Danh mục tham khảo cho ứng dụng mô phỏng. Một mục là một hạng phòng, không phải tồn phòng thực tế; chưa có liên kết đặt chỗ với cơ sở. Ảnh từ trang nguồn, quyền ảnh thuộc cơ sở/website gốc.']
    return '\n'.join(lines)


def install_photos(homestay_id, room):
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    folder = PHOTO_DIR / str(int(homestay_id))
    folder.mkdir(exist_ok=True)
    for index, photo in enumerate(room['images']):
        target = PHOTO_DIR / f'{int(homestay_id)}.png' if index == 0 else folder / f'{index + 1:02d}.png'
        # Preserve a host's manually replaced cover when repairing an existing import.
        if target.exists():
            continue
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, suffix='.tmp', delete=False) as f:
                temp = Path(f.name)
                f.write((CATALOG_DIR / photo['path']).read_bytes())
            os.replace(temp, target)
        finally:
            if temp and temp.exists():
                temp.unlink()


def seed(host_email='host@homestay.vn'):
    from server.database.connection import execute, transaction
    catalog = load_catalog()  # Validate every file before touching MySQL.
    execute('''CREATE TABLE IF NOT EXISTS danang_catalog_imports (
        source_key VARCHAR(160) PRIMARY KEY,
        homestay_id BIGINT NOT NULL UNIQUE,
        imported_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (homestay_id) REFERENCES homestays(id) ON DELETE CASCADE
    ) ENGINE=InnoDB''')
    added = 0
    linked = []
    with transaction() as (_, cur):
        cur.execute("SELECT id FROM users WHERE email=%s AND role='HOST' AND status='ACTIVE' FOR UPDATE", (host_email,))
        host = cur.fetchone()
        if not host:
            raise ValueError('Cần tài khoản HOST đang hoạt động. Chạy seed_demo trên CSDL mới hoặc dùng --host-email EMAIL_CHU_NHA.')
        for room in catalog['rooms']:
            cur.execute('SELECT homestay_id FROM danang_catalog_imports WHERE source_key=%s', (room['source_key'],))
            existing = cur.fetchone()
            if existing:
                hid = existing['homestay_id']
            else:
                # Reuse an existing matching listing owned by this host, if present.
                title = room['property_name'] + ' · ' + room['room_type']
                cur.execute('SELECT id FROM homestays WHERE host_id=%s AND title=%s AND address=%s LIMIT 1', (host['id'], title, room['address']))
                match = cur.fetchone()
                if match:
                    hid = match['id']
                else:
                    cur.execute('''INSERT INTO homestays(host_id,title,description,address,district,
                        price_per_night,max_guests,deposit_percent,amenities,nearby_landmarks,status)
                        VALUES(%s,%s,%s,%s,%s,%s,%s,30,%s,%s,'APPROVED')''', (
                        host['id'], title, description(room), room['address'], room['district'],
                        room['price_per_night_vnd'] or 0, room['max_guests'],
                        json.dumps(room['amenities'], ensure_ascii=False),
                        json.dumps(room['nearby_landmarks'], ensure_ascii=False)))
                    hid = cur.lastrowid
                    added += 1
                cur.execute('INSERT INTO danang_catalog_imports(source_key,homestay_id) VALUES(%s,%s)', (room['source_key'], hid))
            linked.append((hid, room))
    # A failed file copy can be repaired by rerunning: mappings are durable and no rows duplicate.
    for hid, room in linked:
        install_photos(hid, room)
    print(f'Đã thêm {added} hạng phòng; tổng {len(linked)} hạng phòng có ảnh từ {len({r[1]["property_name"] for r in linked})} cơ sở.')
    print('Không ghi đè bài đăng/ảnh hiện có. Nguồn và ghi chú nằm trong phần chi tiết từng phòng.')
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-email', default='host@homestay.vn')
    parser.add_argument('--check', action='store_true', help='Kiểm tra dữ liệu và ảnh, không cần MySQL')
    args = parser.parse_args()
    if args.check:
        c = load_catalog()
        print(f'Hợp lệ: {len(c["rooms"])} hạng phòng, {sum(len(r["images"]) for r in c["rooms"])} ảnh PNG.')
    else:
        seed(args.host_email)


if __name__ == '__main__':
    main()
