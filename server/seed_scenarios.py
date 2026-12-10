"""Add fictional demo scenarios without replacing existing records.
Run from the project: python -m server.seed_scenarios
"""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

MARKER = 'demo_scenarios_v1'

def seed():
    load_dotenv(Path(__file__).resolve().parents[1] / '.env')
    conn = mysql.connector.connect(host=os.getenv('DB_HOST','127.0.0.1'),
        port=int(os.getenv('DB_PORT','3306')), user=os.getenv('DB_USER','root'),
        password=os.getenv('DB_PASSWORD',''), database=os.getenv('DB_NAME','homestay_db'),
        charset='utf8mb4', connection_timeout=10)
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute('SELECT GET_LOCK(%s,10) AS acquired', (MARKER,))
        if cur.fetchone()['acquired'] != 1:
            raise RuntimeError('Another demo seed is running')
        conn.commit()
        conn.start_transaction()
        cur.execute('SELECT meta_value FROM app_meta WHERE meta_key=%s', (MARKER,))
        if cur.fetchone():
            conn.rollback()
            print('ALREADY_SEEDED: no records added')
            return
        ids = {}
        for role, email in [('HOST','host@homestay.vn'),('MANAGER','manager@homestay.vn'),
                            ('RECEPTIONIST','letan@homestay.vn'),('STAFF','nhanvien@homestay.vn'),
                            ('POLICE','congan@homestay.vn'),('CUSTOMER','customer@homestay.vn')]:
            cur.execute("SELECT id FROM users WHERE email=%s AND role=%s AND status='ACTIVE'", (email,role))
            user = cur.fetchone()
            if not user:
                raise RuntimeError('Missing active demo account: ' + role)
            ids[role] = user['id']

        def insert(table, **values):
            cols = ','.join(values)
            cur.execute(f"INSERT INTO {table} ({cols}) VALUES ({','.join(['%s']*len(values))})", tuple(values.values()))
            return cur.lastrowid

        today = datetime.now(timezone(timedelta(hours=7))).date()
        scenarios = [('WAITING_DEPOSIT',5,'Cho dat coc'), ('PENDING_APPROVAL',0,'Cho duyet don'),
                     ('APPROVED',0,'San sang check-in'), ('CHECKED_IN',0,'Dang luu tru'),
                     ('CHECKED_IN',0,'Da tra tien phong'), ('COMPLETED',-4,'Da hoan tat'),
                     ('REJECTED',7,'Tu choi va hoan coc')]
        summary = []
        for i,(state,offset,label) in enumerate(scenarios,1):
            arrival = today + timedelta(days=offset)
            departure = arrival + timedelta(days=2)
            hid = insert('homestays',host_id=ids['HOST'],title=f'[DEMO {i:02}] {label}',
                description='Du lieu gia lap phuc vu bao cao, khong phai co so thuc te.',
                address=f'Dia chi gia lap {i:02}, Da Nang',district='Hải Châu',price_per_night=500000,
                max_guests=4,deposit_percent=30,amenities='["Wifi","Bếp"]',nearby_landmarks='[]',status='APPROVED')
            for role in ('MANAGER','RECEPTIONIST','STAFF'):
                insert('user_homestays',user_id=ids[role],homestay_id=hid)
            laundry = insert('services',homestay_id=hid,service_name='Giat ui demo',price=50000,unit='luot',is_active=1)
            bike = insert('services',homestay_id=hid,service_name='Thue xe demo',price=100000,unit='ngay',is_active=1)
            subtotal = 1050000  # two nights plus one pre-booked laundry service
            deposit = 315000
            extra = 100000 if i == 4 else 0
            total = subtotal + extra
            paid_full = i in (5,6)
            payment_state = 'UNPAID' if i == 1 else ('PAID' if paid_full else 'DEPOSITED')
            bid = insert('bookings',customer_id=ids['CUSTOMER'],homestay_id=hid,check_in=arrival,
                check_out=departure,guest_count=2,subtotal=subtotal,discount_amount=0,total_amount=total,
                deposit_percent=30,deposit_amount=deposit,remaining_amount=0 if paid_full else total-deposit,
                booking_status=state,payment_status=payment_state,
                cancel_reason='Tu choi gia lap' if state=='REJECTED' else None,
                refund_amount=deposit if state=='REJECTED' else 0)
            guests = [(f'Khach demo {i:02} A',f'000000{i:04}01'),(f'Khach demo {i:02} B',f'000000{i:04}02')]
            for name,cccd in guests:
                insert('booking_guests',booking_id=bid,full_name=name,cccd=cccd)
            insert('booking_services',booking_id=bid,service_id=laundry,service_name='Giat ui demo',
                   quantity=1,unit_price=50000,total_price=50000)
            if i != 1:
                insert('payments',booking_id=bid,payment_type='DEPOSIT',method='VNPAY',amount=deposit,status='SUCCESS')
            if paid_full:
                insert('payments',booking_id=bid,payment_type='REMAINING',method='CASH',amount=total-deposit,
                       status='SUCCESS',received_by=ids['RECEPTIONIST'])
            if state=='REJECTED':
                insert('payments',booking_id=bid,payment_type='REFUND',method='AUTO',amount=deposit,status='SUCCESS')
            if state in ('APPROVED','CHECKED_IN','COMPLETED'):
                ended = datetime.combine(departure,datetime.min.time()).replace(hour=10) if state=='COMPLETED' else None
                did = insert('residence_declarations',booking_id=bid,homestay_id=hid,declaration_type='TAM_TRU',
                    date_from=arrival,date_to=departure,status='RECEIVED' if i in (4,6) else 'SENT',
                    note='Ho so gia lap',created_by=ids['RECEPTIONIST'],
                    received_by=ids['POLICE'] if i in (4,6) else None,ended_at=ended)
                for name,cccd in guests:
                    insert('declaration_people',declaration_id=did,full_name=name,cccd=cccd)
            if state in ('CHECKED_IN','COMPLETED'):
                insert('check_ins',booking_id=bid,receptionist_id=ids['RECEPTIONIST'],cccd_verified=1,
                       checked_in_at=datetime.combine(arrival,datetime.min.time()).replace(hour=9),note='Check-in gia lap')
            if state=='COMPLETED':
                insert('check_outs',booking_id=bid,receptionist_id=ids['RECEPTIONIST'],room_condition='Tot',
                       extra_fee=0,checked_out_at=ended,note='Check-out gia lap')
                insert('reviews',booking_id=bid,homestay_id=hid,customer_id=ids['CUSTOMER'],rating=5,comment='Danh gia demo')
            if i in (4,5):
                insert('service_requests',booking_id=bid,service_id=laundry,quantity=1,unit_price=50000,
                       total_price=50000,status='REQUESTED',note='Yeu cau gia lap cho xu ly')
            if i==4:
                insert('service_requests',booking_id=bid,service_id=bike,quantity=1,unit_price=100000,
                    total_price=100000,status='DONE',note='Da cong 100000 vao cong no',completed_at=datetime.now())
                insert('tasks',homestay_id=hid,staff_id=ids['STAFF'],task_type='CLEANING',target='Phong demo',
                       note='Don phong gia lap',status='ASSIGNED')
                insert('incidents',homestay_id=hid,incident_type='EQUIPMENT',content='Den hong gia lap',
                       reporter_id=ids['STAFF'],status='OPEN')
            # Verify each scenario before committing any of them.
            cur.execute("SELECT COALESCE(SUM(amount),0) AS paid FROM payments WHERE booking_id=%s AND payment_type IN ('DEPOSIT','REMAINING')",(bid,))
            paid = cur.fetchone()['paid']
            if state not in ('WAITING_DEPOSIT','REJECTED'):
                expected_due = 0 if paid_full else total-deposit
                if total-paid != expected_due:
                    raise RuntimeError('Demo ledger mismatch')
            summary.append({'bookingId':bid,'homestayId':hid,'scenario':label,'status':state,
                'checkIn':str(arrival),'checkOut':str(departure),'total':total,
                'remaining':0 if paid_full else total-deposit,'fakeCCCDs':[g[1] for g in guests]})
        insert('app_meta',meta_key=MARKER,meta_value=1)
        conn.commit()
        print(json.dumps({'demoDate':str(today),'createdBookings':summary},ensure_ascii=True,indent=2))
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.execute('SELECT RELEASE_LOCK(%s)',(MARKER,))
        cur.fetchone()
        cur.close()
        conn.close()

if __name__=='__main__':
    seed()
