"""Input rules shared by desktop forms and the TCP boundary."""
import math
import re
from datetime import date

DATE_KEYS = {'checkIn','checkOut','startDate','endDate','expiryDate','date','from','to'}

def valid_email(value):
    text=str(value or '').strip()
    return len(text)<=190 and bool(re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',text))

def validate_fields(data):
    if not isinstance(data, dict):
        raise ValueError('Dữ liệu yêu cầu phải là một đối tượng.')
    for key, value in data.items():
        if value in (None, ''):
            continue
        if key=='email' and not valid_email(value):
            raise ValueError('Email không hợp lệ. Cần có @ và tên miền, ví dụ tenban@gmail.com.')
        if key in DATE_KEYS:
            text = str(value)
            try:
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',text):
                    raise ValueError()
                date.fromisoformat(text)
            except ValueError:
                raise ValueError(f'{key}: nhập ngày hợp lệ theo YYYY-MM-DD, ví dụ 2026-12-08.') from None
        if key in ('price','pricePerNight','maxGuests','guestCount','quantity','discountPercent',
                   'maxDiscount','usageLimit','extraFee','rating','minPrice','maxPrice'):
            try:
                number = float(value)
            except (TypeError,ValueError):
                raise ValueError(f'{key}: phải là một số hợp lệ.') from None
            if not math.isfinite(number) or number < 0:
                raise ValueError(f'{key}: không được âm, NaN hoặc vô cực.')
            if key in ('pricePerNight','maxGuests','guestCount','quantity','discountPercent','usageLimit','rating') and number <= 0:
                raise ValueError(f'{key}: phải lớn hơn 0.')
            if key in ('maxGuests','guestCount','quantity','usageLimit','rating') and not number.is_integer():
                raise ValueError(f'{key}: phải là số nguyên.')
            if key == 'discountPercent' and number > 100:
                raise ValueError('Phần trăm giảm không được vượt quá 100%.')
            if key == 'rating' and number > 5:
                raise ValueError('Đánh giá phải từ 1 đến 5 sao.')
    for start,end,strict in [('checkIn','checkOut',True),('startDate','endDate',True),('from','to',False)]:
        if data.get(start) and data.get(end):
            if data[end] < data[start] or (strict and data[end] == data[start]):
                raise ValueError(f'{end} phải sau {start}.' if strict else f'{end} không được trước {start}.')
    if data.get('minPrice') not in (None,'') and data.get('maxPrice') not in (None,''):
        if float(data['minPrice']) > float(data['maxPrice']):
            raise ValueError('Giá tối đa phải lớn hơn hoặc bằng giá tối thiểu.')
