"""Validated covers and private review previews delivered over TCP."""
import base64
import io
import os
import tempfile
import warnings
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageOps,UnidentifiedImageError
from common.photo_rules import MAX_UPLOAD_BYTES,MAX_SOURCE_PIXELS,MAX_DISPLAY_SIDE,MAX_STORED_BYTES
from server.database.connection import fetch_one
from server.modules.common import can_access_homestay
from server.core.errors import AppError, require, ok

PHOTO_DIR=Path(__file__).resolve().parents[3]/'data'/'homestay_photos'
MAX_BYTES=MAX_UPLOAD_BYTES

def prepare_image(encoded):
    try:
        if not isinstance(encoded,str) or len(encoded)>MAX_UPLOAD_BYTES*4//3+8:raise ValueError()
        raw=base64.b64decode(encoded,validate=True)
        if not 0<len(raw)<=MAX_UPLOAD_BYTES:raise ValueError()
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as opened:
                if opened.format not in ('JPEG','PNG','WEBP'):raise ValueError()
                if not 0<opened.width*opened.height<=MAX_SOURCE_PIXELS:raise ValueError()
                opened.draft('RGB',(MAX_DISPLAY_SIDE,MAX_DISPLAY_SIDE))
                opened.thumbnail((MAX_DISPLAY_SIDE,MAX_DISPLAY_SIDE),Image.Resampling.LANCZOS)
                picture=ImageOps.exif_transpose(opened)
                if 'A' in picture.getbands() or picture.mode=='P':
                    rgba=picture.convert('RGBA');picture=Image.new('RGB',rgba.size,'white');picture.paste(rgba,mask=rgba.getchannel('A'))
                else:picture=picture.convert('RGB')
                picture.thumbnail((MAX_DISPLAY_SIDE,MAX_DISPLAY_SIDE),Image.Resampling.LANCZOS)
                for quality in (88,80,70,60):
                    out=io.BytesIO();picture.save(out,format='JPEG',quality=quality,optimize=True)
                    result=out.getvalue()
                    if len(result)<=MAX_STORED_BYTES:return result
                picture.thumbnail((1400,1400),Image.Resampling.LANCZOS)
                out=io.BytesIO();picture.save(out,format='JPEG',quality=75,optimize=True)
                if out.tell()>MAX_STORED_BYTES:raise ValueError()
                return out.getvalue()
    except (ValueError,TypeError,OSError,UnidentifiedImageError,Image.DecompressionBombWarning,Image.DecompressionBombError):
        raise AppError('Chọn ảnh JPG, PNG hoặc WebP hợp lệ, tối đa 10 MB và 64 triệu điểm ảnh.') from None

def validate_png(encoded):
    """Compatibility name; new uploads accept JPEG/PNG/WebP and normalize to JPEG."""
    return prepare_image(encoded)

def save_cover(homestay_id,raw):
    PHOTO_DIR.mkdir(parents=True,exist_ok=True)
    target=PHOTO_DIR/f'{int(homestay_id)}.jpg'
    path=None
    try:
        with tempfile.NamedTemporaryFile(dir=PHOTO_DIR,suffix='.tmp',delete=False) as f:
            path=Path(f.name);f.write(raw)
        os.replace(path,target)
    finally:
        if path and path.exists():path.unlink()
    return target

def upload(ctx,data):
    require(data,'homestayId','imageBase64')
    h=can_access_homestay(ctx,data['homestayId'])
    if ctx['user'].get('role')!='HOST' or h['host_id']!=ctx['user']['id']:raise AppError('Chỉ Chủ nhà được đổi ảnh')
    save_cover(h['id'],prepare_image(data['imageBase64']))
    return ok(message='Đã cập nhật ảnh bìa. Ảnh đã được tối ưu để hiển thị nhanh.')

@lru_cache(maxsize=128)
def _thumbnail(path,mtime,size):
    with Image.open(path) as picture:
        picture=picture.convert('RGB');picture.thumbnail((640,400),Image.Resampling.LANCZOS)
        out=io.BytesIO();picture.save(out,format='JPEG',quality=80,optimize=True)
        return out.getvalue()

def _read(homestay_id,data):
    jpg=PHOTO_DIR/f'{int(homestay_id)}.jpg'
    png=PHOTO_DIR/f'{int(homestay_id)}.png'
    cover=jpg if jpg.exists() else png
    paths=([cover] if cover.exists() else [])+sorted((PHOTO_DIR/str(int(homestay_id))).glob('*.png'))[:7]
    raw_index=data.get('photoIndex',0)
    if isinstance(raw_index,bool) or not str(raw_index).isdigit():
        raise AppError('Số thứ tự ảnh không hợp lệ')
    index=int(raw_index)
    if index and index>=len(paths): raise AppError('Ảnh không tồn tại')
    path=paths[index] if paths else None
    raw=None
    if path:
        stat=path.stat()
        raw=_thumbnail(str(path),stat.st_mtime_ns,stat.st_size) if data.get('thumbnail') is True else path.read_bytes()
    return ok({'imageBase64':base64.b64encode(raw).decode('ascii') if raw else None,
               'photoCount':len(paths),'photoIndex':index})

def get(data):
    require(data,'homestayId')
    h=fetch_one("SELECT id FROM homestays WHERE id=%s AND status='APPROVED'",(data['homestayId'],))
    if not h:raise AppError('Homestay chưa công khai hoặc không tồn tại')
    return _read(h['id'],data)

def review(ctx,data):
    require(data,'homestayId')
    if ctx['user']['role'] not in ('HOST','MANAGER','ADMIN'):raise AppError('Không có quyền xem ảnh bài đăng')
    h=can_access_homestay(ctx,data['homestayId'])
    return _read(h['id'],data)
