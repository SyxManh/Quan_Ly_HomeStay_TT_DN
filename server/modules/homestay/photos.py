"""Small PNG cover files delivered as base64 JSON over TCP, never HTTP."""
import base64
import struct
import os
import tempfile
from pathlib import Path
from server.database.connection import fetch_one
from server.modules.common import can_access_homestay
from server.core.errors import AppError, require, ok

PHOTO_DIR=Path(__file__).resolve().parents[3]/'data'/'homestay_photos'
MAX_BYTES=180000

def validate_png(encoded):
    try:
        if not isinstance(encoded,str) or len(encoded)>MAX_BYTES*4//3+8: raise ValueError()
        raw=base64.b64decode(encoded,validate=True)
        if len(raw)>MAX_BYTES or raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[12:16]!=b'IHDR': raise ValueError()
        width,height=struct.unpack('>II',raw[16:24])
        if not (1<=width<=2048 and 1<=height<=2048): raise ValueError()
        return raw
    except (ValueError,TypeError,struct.error):
        raise AppError('Chọn ảnh PNG tối đa 180 KB, kích thước tối đa 2048 × 2048.') from None

def upload(ctx,data):
    require(data,'homestayId','imageBase64')
    h=can_access_homestay(ctx,data['homestayId'])
    if h['host_id']!=ctx['user']['id']: raise AppError('Chỉ Chủ nhà được đổi ảnh')
    raw=validate_png(data['imageBase64'])
    PHOTO_DIR.mkdir(parents=True,exist_ok=True)
    path=None
    try:
        with tempfile.NamedTemporaryFile(dir=PHOTO_DIR,suffix='.tmp',delete=False) as f:
            path=Path(f.name); f.write(raw)
        os.replace(path,PHOTO_DIR/f"{int(h['id'])}.png")
    finally:
        if path and path.exists(): path.unlink()
    return ok(message='Đã cập nhật ảnh bìa Homestay')

def get(data):
    require(data,'homestayId')
    h=fetch_one("SELECT id FROM homestays WHERE id=%s AND status='APPROVED'",(data['homestayId'],))
    if not h: raise AppError('Homestay chưa công khai hoặc không tồn tại')
    cover=PHOTO_DIR/f"{int(h['id'])}.png"
    paths=([cover] if cover.exists() else []) + sorted((PHOTO_DIR/str(int(h['id']))).glob('*.png'))[:7]
    raw_index=data.get('photoIndex',0)
    if isinstance(raw_index,bool) or not str(raw_index).isdigit():
        raise AppError('Số thứ tự ảnh không hợp lệ')
    index=int(raw_index)
    if index and index>=len(paths): raise AppError('Ảnh không tồn tại')
    path=paths[index] if paths else None
    return ok({'imageBase64':base64.b64encode(path.read_bytes()).decode('ascii') if path else None,
               'photoCount':len(paths),'photoIndex':index})
