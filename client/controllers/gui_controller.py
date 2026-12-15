from client.network.tcp_client import TCPClient
from client.models.session import Session
from common.form_rules import validate_fields
import base64
from pathlib import Path
from common.photo_rules import encode_photo_file

class GuiController:
    def __init__(self):
        self.client = None
        self.session = None

    def connect(self, host, port):
        self.disconnect()
        client = TCPClient(host, port)
        try:
            client.connect()
        except Exception:
            client.close()
            raise
        self.client = client

    def disconnect(self):
        if self.client:
            self.client.close()
        self.client = None
        self.session = None

    def request(self, action, data):
        if not self.client:
            raise ConnectionError('Hãy kết nối Server trước.')
        try:
            response = self.client.send(action, data)
            if response.get('success') and action in ('HOMESTAY_SEARCH','HOMESTAY_DETAIL','HOST_HOMESTAY_LIST','MANAGER_LISTING_PENDING','BOOKING_MY_LIST','BOOKING_DETAIL'):
                rows=response['data'] if isinstance(response.get('data'),list) else [response.get('data')]
                for row in rows:
                    if isinstance(row,dict) and row.get('id'):
                        booked=action in ('BOOKING_MY_LIST','BOOKING_DETAIL')
                        photo_action='BOOKING_ROOM_PHOTO' if booked else 'LISTING_PHOTO' if action in ('HOST_HOMESTAY_LIST','MANAGER_LISTING_PENDING') else 'HOMESTAY_PHOTO'
                        photo=self.client.send(photo_action,{'bookingId' if booked else 'homestayId':row['id'],'thumbnail':True})
                        if photo.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):
                            response=photo;break
                        if photo.get('success') and photo.get('data',{}).get('imageBase64'):
                            row['_photo']=photo['data']['imageBase64']
                            row['_photo_count']=photo['data'].get('photoCount',1)
        except Exception:
            self.disconnect()
            raise
        if response.get('success'):
            if action == 'AUTH_LOGIN':
                payload = response['data']
                self.client.token = payload['token']
                self.session = Session(payload['token'], payload['user'])
            elif action == 'AUTH_LOGOUT':
                self.client.token = None
                self.session = None
            elif action=='AUTH_UPDATE_PROFILE' and self.session:
                self.session.user.update(response.get('data') or {})
        elif response.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):
            self.client.token=None
            self.session=None
        return response


def parse_fields(fields, values):
    data = {}
    for key, label, kind, optional in fields:
        value = values[key].strip()
        if not value:
            if optional: continue
            raise ValueError(f'Vui lòng nhập {label}.')
        if kind == 'number':
            value = float(value) if '.' in value else int(value)
        elif kind == 'photo':
            value=encode_photo_file(value)
        elif kind == 'csv':
            value = [x.strip() for x in value.split(',') if x.strip()]
        elif kind == 'guests':
            guests = []
            for line in value.splitlines():
                name, sep, cccd = line.partition('|')
                if not sep or not name.strip() or not cccd.strip():
                    raise ValueError('Mỗi khách: Họ tên | CCCD (một người mỗi dòng).')
                guests.append({'fullName':name.strip(), 'cccd':cccd.strip()})
            value = guests
        data[key] = value
    validate_fields(data)
    return data
