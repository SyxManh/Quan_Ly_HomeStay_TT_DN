"""Upload limits shared by the desktop, console and server."""
import base64
from pathlib import Path

MAX_UPLOAD_BYTES=10*1024*1024
MAX_SOURCE_PIXELS=64_000_000
MAX_DISPLAY_SIDE=2048
MAX_STORED_BYTES=2*1024*1024
PHOTO_HELP='JPG, PNG hoặc WebP tối đa 10 MB. Ảnh tự tối ưu để tải nhanh.'


def encode_photo_file(filename):
    path=Path(filename)
    try:
        if not path.is_file() or not 0<path.stat().st_size<=MAX_UPLOAD_BYTES:
            raise ValueError('Chọn ảnh JPG, PNG hoặc WebP không quá 10 MB.')
        raw=path.read_bytes()
    except OSError:
        raise ValueError('Không đọc được ảnh đã chọn. Hãy kiểm tra lại tệp.') from None
    if not 0<len(raw)<=MAX_UPLOAD_BYTES:raise ValueError('Ảnh vượt quá 10 MB.')
    return base64.b64encode(raw).decode('ascii')
