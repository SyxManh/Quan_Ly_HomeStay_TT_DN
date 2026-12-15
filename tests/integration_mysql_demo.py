"""Explicit integration run in an isolated, uniquely named MySQL test database.
Usage: python -B tests/integration_mysql_demo.py --env PATH_TO_ENV
Requires permission to CREATE/DROP the temporary test database. Never uses DB_NAME as a target.
"""
import sys
import os
import re
import uuid
import argparse
import threading
import logging
import tempfile
from pathlib import Path
from datetime import date,timedelta
import mysql.connector
from dotenv import load_dotenv

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
args=argparse.ArgumentParser(); args.add_argument('--env',required=True);args.add_argument('--gui',action='store_true');args=args.parse_args()
load_dotenv(args.env)
db_name='homestay_test_'+uuid.uuid4().hex[:12]
assert re.fullmatch(r'homestay_test_[a-f0-9]{12}',db_name)
admin=mysql.connector.connect(host=os.getenv('DB_HOST','127.0.0.1'),port=int(os.getenv('DB_PORT','3306')),
    user=os.getenv('DB_USER','root'),password=os.getenv('DB_PASSWORD',''))
cur=admin.cursor(); server=None; clients=[]; created=False;photo_storage=None;original_photo_dir=None
checks=0
try:
    cur.execute(f'CREATE DATABASE `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'); created=True
    cur.execute(f'USE `{db_name}`')
    schema=(Path(__file__).resolve().parents[1]/'database/schema.sql').read_text(encoding='utf-8')
    schema=schema[schema.index('CREATE TABLE'):]
    schema=re.sub(r'--[^\n]*','',schema)
    for sql in schema.split(';'):
        if sql.strip(): cur.execute(sql)
    admin.commit()
    os.environ['DB_NAME']=db_name
    from server.seed_demo import seed
    seed()
    from server.modules.homestay import photos as cover_store
    original_photo_dir=cover_store.PHOTO_DIR
    photo_storage=tempfile.TemporaryDirectory(prefix='homestay_photos_test_')
    cover_store.PHOTO_DIR=Path(photo_storage.name)
    from server.network.tcp_server import ThreadedTCPServer,ClientHandler
    from client.network.tcp_client import TCPClient
    server=ThreadedTCPServer(('127.0.0.1',0),ClientHandler)
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    logging.getLogger().setLevel(logging.CRITICAL)
    def call(client,action,data=None,success=True):
        global checks
        response=client.send(action,data or {})
        assert bool(response.get('success'))==success,(action,response)
        checks+=1
        return response.get('data')
    accounts={}
    for role,email in [('customer','customer'),('host','host'),('manager','manager'),('reception','letan'),('police','congan'),('admin','admin'),('staff','nhanvien')]:
        client=TCPClient(*server.server_address); client.connect(); clients.append(client)
        login=call(client,'AUTH_LOGIN',{'account':email+'@homestay.vn','password':'123456'})
        client.token=login['token']; accounts[role]=client
    customer,host,manager,reception,police,root=[accounts[k] for k in ('customer','host','manager','reception','police','admin')]
    h=call(host,'HOST_HOMESTAY_LIST')[0]['id']
    call(host,'HOST_HOMESTAY_UPDATE',{'homestayId':h,'pricePerNight':-1},False)
    svc=call(host,'HOST_SERVICE_LIST',{'homestayId':h})[0]['id']
    call(host,'HOST_SERVICE_UPDATE',{'serviceId':svc,'price':-100},False)
    call(manager,'MANAGER_PROMO_UPDATE',{'code':'DANANG10','discountPercent':101},False)
    call(manager,'MANAGER_PROMO_CREATE',{'code':'BAD','discountPercent':10,'maxDiscount':1000,'expiryDate':'2026-02-30'},False)
    call(customer,'BOOKING_CREATE',{'homestayId':h,'checkIn':'08/12/2026','checkOut':'2026-12-20','guestCount':1},False)
    future=date.today()+timedelta(days=10)
    payload={'homestayId':h,'checkIn':str(future),'checkOut':str(future+timedelta(days=2)),'guestCount':1,'promoCode':'DANANG10'}
    call(customer,'BOOKING_CREATE',{**payload,'serviceIds':[999999]},False)
    call(customer,'HOMESTAY_PROMOTIONS')
    bid=call(customer,'BOOKING_CREATE',payload)['bookingId']
    def used():
        admin.commit(); cur.execute("SELECT used_count FROM promotions WHERE code='DANANG10'"); return cur.fetchone()[0]
    assert used()==1
    call(customer,'BOOKING_CANCEL',{'bookingId':bid}); assert used()==0
    call(customer,'BOOKING_CANCEL',{'bookingId':bid},False); assert used()==0
    bid=call(customer,'BOOKING_CREATE',payload)['bookingId']; assert used()==1
    call(customer,'BOOKING_PAY_DEPOSIT',{'bookingId':bid,'method':'VNPAY'})
    call(reception,'RECEPTION_BOOKING_REJECT',{'bookingId':bid,'reason':'Test'}); assert used()==0
    call(reception,'RECEPTION_BOOKING_REJECT',{'bookingId':bid,'reason':'Test'},False); assert used()==0
    call(manager,'MANAGER_REPORT_SEND',{'homestayId':h,'kind':'OPERATION','content':'TEST REPORT'})
    assert call(host,'HOST_REPORT_LIST')[0]['content']=='TEST REPORT'
    # New unassigned listing: manager must not see, approve, or operate on it.
    hidden=call(host,'HOST_HOMESTAY_CREATE',{'title':'Hidden test','address':'Demo','district':'Demo','pricePerNight':100000,'maxGuests':2})['homestayId']
    assert all(r['id']!=hidden for r in call(manager,'MANAGER_LISTING_PENDING'))
    call(manager,'MANAGER_LISTING_APPROVE',{'homestayId':hidden},False)
    call(manager,'MANAGER_INCIDENT_RECORD',{'homestayId':hidden,'type':'COMPLAINT','content':'Hidden'},False)
    # Build a real residence record and test police scope before and after assignment.
    bid=call(customer,'BOOKING_CREATE',{**payload,'promoCode':''})['bookingId']
    call(customer,'BOOKING_DECLARE_GUESTS',{'bookingId':bid,'guests':[{'fullName':'Test guest','cccd':'000000009999'}]})
    call(customer,'BOOKING_PAY_DEPOSIT',{'bookingId':bid,'method':'VIETQR'})
    call(reception,'RECEPTION_BOOKING_APPROVE',{'bookingId':bid})
    did=call(reception,'RECEPTION_DECLARE_RESIDENCE',{'bookingId':bid})['declarationId']
    assert call(police,'POLICE_LIST')==[]
    call(police,'POLICE_DETAIL',{'declarationId':did},False)
    users=call(root,'ADMIN_USER_LIST'); police_id=next(u['id'] for u in users if u['role']=='POLICE')
    manager_id=next(u['id'] for u in users if u['role']=='MANAGER')
    call(root,'ADMIN_SCOPE_ASSIGN',{'userId':police_id,'homestayId':h,'action':'ASSIGN'})
    assert len(call(police,'POLICE_LIST'))==1
    call(police,'POLICE_DETAIL',{'declarationId':did})
    assert call(police,'POLICE_STATS')[0]['declarations']==1
    call(police,'POLICE_RECEIVE',{'declarationId':did})
    call(root,'ADMIN_SCOPE_ASSIGN',{'userId':manager_id,'homestayId':h,'action':'REMOVE'})
    assert call(manager,'MANAGER_FINANCE_VIEW')['payments']==[]
    assert call(manager,'MANAGER_COMMISSION')['rows']==[]
    assert call(manager,'MANAGER_STATS')['totalBookings']==0
    assert call(manager,'MANAGER_FINANCE_RECONCILE')['reconciled']==0
    assert call(manager,'MANAGER_TODAY_GUESTS')['arrivals']==[]
    opts=call(customer,'UI_OPTIONS',{'targetAction':'BOOKING_CREATE','field':'homestayId'})
    assert any(r['id']==h for r in opts) and all(r['id']!=hidden for r in opts)
    call(customer,'UI_OPTIONS',{'targetAction':'ADMIN_USER_LOCK','field':'userId'},False)
    call(police,'UI_OPTIONS',{'targetAction':'POLICE_DETAIL','field':'declarationId'})
    # Full lifecycle across all five member branches on a separate listing.
    staff=accounts['staff']
    full=call(host,'HOST_HOMESTAY_CREATE',{'title':'Integration lifecycle','address':'Demo only',
        'district':'Hải Châu','pricePerNight':650000,'maxGuests':4})['homestayId']
    for email,role in [('manager','MANAGER'),('letan','RECEPTIONIST'),('nhanvien','STAFF')]:
        call(host,'HOST_STAFF_ASSIGN',{'homestayId':full,'email':email+'@homestay.vn','role':role})
    call(root,'ADMIN_SCOPE_ASSIGN',{'userId':police_id,'homestayId':full,'action':'ASSIGN'})
    call(manager,'MANAGER_LISTING_APPROVE',{'homestayId':full})
    service_id=call(host,'HOST_SERVICE_CREATE',{'homestayId':full,'serviceName':'Test laundry','price':80000,'unit':'lượt'})['serviceId']
    guests=[{'fullName':'Demo guest one','cccd':'000000000051'},{'fullName':'Demo guest two','cccd':'000000000052'}]
    full_bid=call(customer,'BOOKING_CREATE',{'homestayId':full,'checkIn':str(date.today()),
        'checkOut':str(date.today()+timedelta(days=1)),'guestCount':2,'serviceIds':[service_id]})['bookingId']
    call(customer,'BOOKING_DECLARE_GUESTS',{'bookingId':full_bid,'guests':guests})
    call(customer,'BOOKING_PAY_DEPOSIT',{'bookingId':full_bid,'method':'VIETQR'})
    call(reception,'RECEPTION_BOOKING_APPROVE',{'bookingId':full_bid})
    call(reception,'RECEPTION_CHECKIN',{'bookingId':full_bid,'cccds':[g['cccd'] for g in guests]},False)
    declaration=call(reception,'RECEPTION_DECLARE_RESIDENCE',{'bookingId':full_bid})['declarationId']
    call(police,'POLICE_RECEIVE',{'declarationId':declaration})
    call(reception,'RECEPTION_CHECKIN',{'bookingId':full_bid,'cccds':[g['cccd'] for g in guests]})
    call(reception,'RECEPTION_DECLARE_ABSENCE',{'cccd':guests[0]['cccd'],'reason':'Demo only',
        'from':str(date.today()),'to':str(date.today()+timedelta(days=1))})
    call(customer,'BOOKING_PAY_REMAINING',{'bookingId':full_bid,'method':'ONLINE'})
    request_id=call(customer,'SERVICE_REQUEST_CREATE',{'bookingId':full_bid,'serviceId':service_id,'quantity':2})['requestId']
    call(staff,'SERVICE_REQUEST_UPDATE',{'requestId':request_id,'status':'IN_PROGRESS'})
    call(staff,'SERVICE_REQUEST_UPDATE',{'requestId':request_id,'status':'DONE'})
    call(staff,'SERVICE_REQUEST_UPDATE',{'requestId':request_id,'status':'DONE'},False)
    assert call(customer,'BOOKING_DEBT',{'bookingId':full_bid})['remainingAmount']==160000
    receipt=call(reception,'RECEPTION_COLLECT_REMAINING',{'bookingId':full_bid,'method':'CASH'})
    assert receipt['receiptAmount']==160000
    call(reception,'RECEPTION_COLLECT_REMAINING',{'bookingId':full_bid,'method':'CASH'},False)
    task_id=call(manager,'MANAGER_TASK_ASSIGN',{'homestayId':full,'staffEmail':'nhanvien@homestay.vn',
        'type':'CLEANING','target':'Integration room'})['taskId']
    assert any(t['id']==task_id for t in call(staff,'STAFF_TASK_LIST'))
    call(staff,'STAFF_TASK_DETAIL',{'taskId':task_id})
    call(staff,'STAFF_TASK_UPDATE',{'taskId':task_id,'status':'IN_PROGRESS'})
    call(staff,'STAFF_TASK_UPDATE',{'taskId':task_id,'status':'DONE'})
    assert call(manager,'MANAGER_ROOM_CHECK',{'homestayId':full,'room':'Integration room',
        'clean':True,'equipmentOk':True})['result']=='READY'
    incident=call(staff,'STAFF_INCIDENT_REPORT',{'homestayId':full,'description':'Demo incident'})['incidentId']
    assert any(i['id']==incident for i in call(manager,'MANAGER_INCIDENT_LIST'))
    call(manager,'MANAGER_INCIDENT_RESOLVE',{'incidentId':incident,'resolution':'Test resolved'})
    call(manager,'MANAGER_REPORT_SEND',{'homestayId':full,'kind':'OPERATION','content':'LIFECYCLE PASS'})
    assert any(r['content']=='LIFECYCLE PASS' for r in call(host,'HOST_REPORT_LIST'))
    assert any(p['booking_id']==full_bid for p in call(manager,'MANAGER_FINANCE_VIEW')['payments'])
    assert call(manager,'MANAGER_FINANCE_RECONCILE')['reconciled']>=3
    assert call(manager,'MANAGER_STATS')['totalBookings']>=1
    call(reception,'RECEPTION_CHECKOUT',{'bookingId':full_bid,'roomCondition':'OK','extraFee':0})
    assert float(call(customer,'BOOKING_DETAIL',{'bookingId':full_bid})['remaining_amount'])==0
    call(customer,'REVIEW_CREATE',{'bookingId':full_bid,'rating':5,'comment':'Integration test'})
    assert call(customer,'HOMESTAY_DETAIL',{'homestayId':full})['averageRating']==5

    # Two TCP clients race for the same dates, then for the same deposit.
    from concurrent.futures import ThreadPoolExecutor
    racers=[]
    for _ in range(2):
        racer=TCPClient(*server.server_address);racer.connect();racer.token=customer.token
        racers.append(racer);clients.append(racer)
    race_date=date.today()+timedelta(days=40)
    race_data={'homestayId':full,'checkIn':str(race_date),'checkOut':str(race_date+timedelta(days=2)),'guestCount':1}
    def race(action,data):
        barrier=threading.Barrier(2)
        def send(client):
            barrier.wait(timeout=5)
            return client.send(action,data)
        with ThreadPoolExecutor(max_workers=2) as pool:return list(pool.map(send,racers))
    responses=race('BOOKING_CREATE',race_data);checks+=2
    assert sum(bool(r['success']) for r in responses)==1,responses
    race_bid=next(r['data']['bookingId'] for r in responses if r['success'])
    admin.commit();cur.execute('SELECT COUNT(*) FROM bookings WHERE homestay_id=%s AND check_in=%s',(full,str(race_date)))
    assert cur.fetchone()[0]==1
    responses=race('BOOKING_PAY_DEPOSIT',{'bookingId':race_bid,'method':'VIETQR'});checks+=2
    assert sum(bool(r['success']) for r in responses)==1,responses
    admin.commit();cur.execute("SELECT COUNT(*) FROM payments WHERE booking_id=%s AND payment_type='DEPOSIT'",(race_bid,))
    assert cur.fetchone()[0]==1
    call(customer,'BOOKING_CANCEL',{'bookingId':race_bid})

    # Charts and exports must reflect scoped, successful ledger entries and exact date filters.
    admin.commit()
    cur.execute("SELECT SUM(CASE WHEN payment_type='REFUND' THEN -amount ELSE amount END) FROM payments WHERE booking_id=%s AND status='SUCCESS'",(full_bid,))
    net=float(cur.fetchone()[0])
    cur.execute("INSERT INTO payments(booking_id,payment_type,method,amount,status,created_at) VALUES(%s,'REMAINING','ONLINE',99999999,'FAILED','2000-01-01')",(full_bid,));admin.commit()
    period={'from':str(date.today()),'to':str(date.today())}
    report=call(manager,'MANAGER_STATS',period)
    assert report['totalRevenue']==net and sum(r['netRevenue'] for r in report['monthlyRevenue'])==net
    assert len(report['monthlyRevenue'])==12
    assert sum(r['count'] for r in report['bookingStatuses'])==report['totalBookings']
    empty_period=call(manager,'MANAGER_STATS',{'from':'2000-01-01','to':'2000-01-01'})
    assert empty_period['totalBookings']==0 and empty_period['totalRevenue']==0
    finance=call(manager,'MANAGER_FINANCE_VIEW')
    assert finance['deposits']+finance['remaining']-finance['refunds']==net
    assert any(p['status']=='FAILED' for p in finance['payments'])
    assert call(host,'HOST_REVENUE',period)['totalRevenue']>=net
    assert call(root,'ADMIN_VIEW_STATS',period)['totalRevenue']>=net
    call(staff,'ADMIN_VIEW_STATS',{},False)

    # Password changes revoke other clients; lock/unlock or role changes never resurrect an old token.
    account={'fullName':'Session test','email':'session-test@example.test','phone':'0900099999','cccd':'000000008888','password':'test-old-123'}
    uid=call(customer,'AUTH_REGISTER',account)['id']
    sessions=[]
    for _ in range(2):
        client=TCPClient(*server.server_address);client.connect();clients.append(client);sessions.append(client)
        client.token=call(client,'AUTH_LOGIN',{'account':account['email'],'password':account['password']})['token']
    one,two=sessions
    call(one,'AUTH_CHANGE_PASSWORD',{'oldPassword':account['password'],'newPassword':'test-new-123'})
    call(one,'BOOKING_MY_LIST')
    denied=two.send('BOOKING_MY_LIST',{});checks+=1
    assert not denied['success'] and denied['code']=='SESSION_EXPIRED'
    call(root,'ADMIN_USER_LOCK',{'userId':uid})
    call(root,'ADMIN_USER_UNLOCK',{'userId':uid})
    call(one,'BOOKING_MY_LIST',{},False)
    one.token=call(one,'AUTH_LOGIN',{'account':account['email'],'password':'test-new-123'})['token']
    call(root,'ADMIN_USER_SET_ROLE',{'userId':uid,'role':'HOST'})
    call(one,'BOOKING_MY_LIST',{},False)
    login=call(one,'AUTH_LOGIN',{'account':account['email'],'password':'test-new-123'})
    one.token=login['token'];assert login['user']['role']=='HOST'
    assert call(one,'HOST_HOMESTAY_LIST')==[]
    from server.core import security
    security._sessions[one.token]['expires_at']=0
    denied=one.send('HOST_HOMESTAY_LIST',{});checks+=1
    assert not denied['success'] and denied['code']=='SESSION_EXPIRED'
    admin.commit();cur.execute("SELECT id FROM users WHERE role='ADMIN' AND status='ACTIVE'")
    admins=cur.fetchall();assert len(admins)==1
    call(root,'ADMIN_USER_SET_ROLE',{'userId':admins[0][0],'role':'CUSTOMER'},False)

    # A new host listing carries a real cover larger than the old 180 KB/1 MB limits.
    import io,base64
    from PIL import Image
    picture=Image.effect_noise((1700,1200),100).convert('RGB')
    stream=io.BytesIO();picture.save(stream,format='PNG',compress_level=0)
    cover_bytes=stream.getvalue();assert 1024*1024<len(cover_bytes)<10*1024*1024
    cover_encoded=base64.b64encode(cover_bytes).decode('ascii')
    payload={'title':'Cover and manager review test','address':'123 Bạch Đằng, Hải Châu, Đà Nẵng',
             'district':'Hải Châu','pricePerNight':450000,'maxGuests':3,'imageBase64':cover_encoded}
    result=call(host,'HOST_HOMESTAY_CREATE',payload)
    listing_id=result['homestayId'];assert result['coverSaved'] and result['status']=='PENDING'
    assert (cover_store.PHOTO_DIR/f'{listing_id}.jpg').is_file()
    assert listing_id not in {r['id'] for r in call(customer,'HOMESTAY_SEARCH')}
    call(customer,'HOMESTAY_PHOTO',{'homestayId':listing_id},False)
    call(customer,'LISTING_PHOTO',{'homestayId':listing_id},False)
    call(staff,'LISTING_PHOTO',{'homestayId':listing_id},False)
    call(manager,'LISTING_PHOTO',{'homestayId':listing_id},False)
    assert call(host,'LISTING_PHOTO',{'homestayId':listing_id,'thumbnail':True})['imageBase64']
    call(root,'LISTING_PHOTO',{'homestayId':listing_id},False)
    call(root,'ADMIN_LISTING_PENDING',{},False)
    call(root,'ADMIN_LISTING_APPROVE',{'homestayId':listing_id},False)
    call(root,'ADMIN_LISTING_REJECT',{'homestayId':listing_id,'reason':'Not permitted'},False)
    for actor in (root,customer,host,reception,police,staff):
        call(actor,'MANAGER_LISTING_PENDING',{},False)
        call(actor,'MANAGER_LISTING_APPROVE',{'homestayId':listing_id},False)
        call(actor,'MANAGER_LISTING_REJECT',{'homestayId':listing_id,'reason':'Not permitted'},False)
    call(manager,'MANAGER_LISTING_APPROVE',{'homestayId':listing_id},False)
    call(root,'UI_OPTIONS',{'targetAction':'MANAGER_LISTING_APPROVE','field':'homestayId'},False)
    call(root,'UI_OPTIONS',{'targetAction':'ADMIN_LISTING_APPROVE','field':'homestayId'},False)
    assert listing_id not in {r['id'] for r in call(manager,'MANAGER_LISTING_PENDING')}
    call(host,'HOST_STAFF_ASSIGN',{'homestayId':listing_id,'email':'manager@homestay.vn','role':'MANAGER'})
    assert call(manager,'LISTING_PHOTO',{'homestayId':listing_id})['imageBase64']
    assert listing_id in {r['id'] for r in call(manager,'MANAGER_LISTING_PENDING')}
    call(manager,'MANAGER_LISTING_REJECT',{'homestayId':listing_id},False)
    call(manager,'MANAGER_LISTING_REJECT',{'homestayId':listing_id,'reason':'Add clearer description'})
    call(manager,'MANAGER_LISTING_APPROVE',{'homestayId':listing_id},False)
    assert listing_id not in {r['id'] for r in call(manager,'MANAGER_LISTING_PENDING')}
    assert listing_id not in {r['id'] for r in call(manager,'UI_OPTIONS',{'targetAction':'MANAGER_LISTING_APPROVE','field':'homestayId'})}
    call(host,'HOST_HOMESTAY_UPDATE',{'homestayId':listing_id,'description':'Completed description'})
    assert listing_id in {r['id'] for r in call(manager,'UI_OPTIONS',{'targetAction':'MANAGER_LISTING_APPROVE','field':'homestayId'})}
    call(manager,'MANAGER_LISTING_APPROVE',{'homestayId':listing_id})
    call(manager,'MANAGER_LISTING_APPROVE',{'homestayId':listing_id},False)
    assert listing_id not in {r['id'] for r in call(manager,'MANAGER_LISTING_PENDING')}
    assert listing_id in {r['id'] for r in call(customer,'HOMESTAY_SEARCH')}
    delivered=call(customer,'HOMESTAY_PHOTO',{'homestayId':listing_id})
    with Image.open(io.BytesIO(base64.b64decode(delivered['imageBase64']))) as image:
        assert image.format=='JPEG' and max(image.size)<=2048
    booked=call(customer,'BOOKING_CREATE',{'homestayId':listing_id,'checkIn':str(date.today()+timedelta(days=5)),
        'checkOut':str(date.today()+timedelta(days=7)),'guestCount':2})
    own=call(customer,'BOOKING_DETAIL',{'bookingId':booked['bookingId']})
    assert own['homestay_id']==listing_id and own['room']['id']==listing_id and own['cancellation']['allowed']
    assert call(customer,'BOOKING_ROOM_PHOTO',{'bookingId':booked['bookingId'],'homestayId':999999})['imageBase64']
    other_registration={'fullName':'Review scope test','email':'review-scope@example.test','phone':'0900077777','cccd':'000000007777','password':'review-test-123'}
    call(customer,'AUTH_REGISTER',other_registration)
    other=TCPClient(*server.server_address);other.connect();clients.append(other)
    other.token=call(other,'AUTH_LOGIN',{'account':other_registration['email'],'password':other_registration['password']})['token']
    call(other,'BOOKING_DETAIL',{'bookingId':booked['bookingId']},False)
    call(other,'BOOKING_ROOM_PHOTO',{'bookingId':booked['bookingId']},False)
    call(root,'BOOKING_ROOM_PHOTO',{'bookingId':booked['bookingId']},False)
    admin.commit();cur.execute("UPDATE homestays SET status='NEEDS_REVISION' WHERE id=%s",(listing_id,));admin.commit()
    call(customer,'HOMESTAY_DETAIL',{'homestayId':listing_id},False)
    call(customer,'HOMESTAY_PHOTO',{'homestayId':listing_id},False)
    assert call(customer,'BOOKING_DETAIL',{'bookingId':booked['bookingId']})['room']['title']==payload['title']
    assert call(customer,'BOOKING_ROOM_PHOTO',{'bookingId':booked['bookingId']})['imageBase64']
    admin.commit();cur.execute("UPDATE homestays SET status='APPROVED' WHERE id=%s",(listing_id,));admin.commit()
    call(host,'HOST_HOMESTAY_CREATE',{**payload,'title':'Bad image must not create a row','imageBase64':'aGVsbG8='},False)
    admin.commit();cur.execute("SELECT COUNT(*) FROM homestays WHERE title='Bad image must not create a row'");assert cur.fetchone()[0]==0
    print('COVER_APPROVAL_BOOKING_PASS: >1 MB cover, assigned Manager approve/reject/resubmit, Admin forbidden, Customer books chosen listing')

    if args.gui:
        # Exercise the actual desktop controller + worker queue + TCP + MySQL together.
        import time,gc,tempfile,csv
        from unittest.mock import patch
        from client.views.guided_view import ClientView
        app=ClientView();app.withdraw()
        def idle():
            deadline=time.monotonic()+20
            while app.busy:
                assert time.monotonic()<deadline,'Desktop request timed out'
                app.update();time.sleep(.01)
            app.update()
        try:
            app.controller.connect(*server.server_address);app.connected()
            app.inputs['account'].insert(0,'host@homestay.vn');app.inputs['password'].insert(0,'123456')
            app.submit_request();idle()
            assert app.controller.session.role=='HOST'
            app.navigate('HOST_REVENUE')
            for key in ('from','to'):app.inputs[key].insert(0,str(date.today()))
            app.submit_request();idle()
            assert app.tabs.select()==str(app.analytics)
            assert app.analytics.data['totalRevenue']>=net
            with tempfile.TemporaryDirectory() as folder:
                report_path=str(Path(folder)/'report.csv')
                with patch('client.views.guided_view.filedialog.asksaveasfilename',return_value=report_path),\
                     patch('client.views.guided_view.messagebox.showinfo'):
                    app.export_current()
                with open(report_path,encoding='utf-8-sig',newline='') as stream:assert len(list(csv.reader(stream)))>12
            app.navigate('AUTH_LOGOUT');app.submit_request();idle()
            assert app.controller.session is None and app.analytics.data is None
            for index,(action,role) in enumerate((('AUTH_REGISTER','CUSTOMER'),('AUTH_REGISTER_HOST','HOST')),1):
                registration={'fullName':'GUI registration '+role,'email':f'gui-{role.lower()}@example.test',
                              'phone':f'090008880{index}','cccd':f'00000000880{index}','password':'gui-test-123'}
                app.navigate(action)
                for key,value in registration.items():app.inputs[key].insert(0,value)
                app.submit_request();idle()
                assert app.current[1]=='AUTH_LOGIN' and app.inputs['account'].get()==registration['email']
                assert app.inputs['password'].get()=='' and app.result_label.winfo_manager()=='pack'
                app.inputs['password'].insert(0,registration['password']);app.submit_request();idle()
                assert app.controller.session.role==role
                app.navigate('AUTH_LOGOUT');app.submit_request();idle()
                app.navigate('AUTH_LOGIN')
                app.inputs['account'].insert(0,registration['phone'])
                app.inputs['password'].insert(0,registration['password']);app.submit_request();idle()
                assert app.controller.session.role==role
                app.navigate('AUTH_LOGOUT');app.submit_request();idle()
            print('REGISTRATION_LOGIN_PASS: Customer and Host register via GUI, redirect, then login by email and phone with correct roles')
            cover_path=Path(photo_storage.name)/'large-source.png';cover_path.write_bytes(cover_bytes)
            def gui_login(email):
                app.navigate('AUTH_LOGIN');app.inputs['account'].insert(0,email)
                app.inputs['password'].insert(0,'123456');app.submit_request();idle()
            def gui_logout():
                app.navigate('AUTH_LOGOUT');app.submit_request();idle()
            gui_login('host@homestay.vn');app.navigate('HOST_HOMESTAY_CREATE')
            gui_listing={'title':'GUI cover approval booking','address':'Test address, Đà Nẵng','district':'Hải Châu',
                         'pricePerNight':'350000','maxGuests':'3','imageBase64':str(cover_path)}
            for key,value in gui_listing.items():app.inputs[key].insert(0,value)
            app.submit_request();idle()
            row=next(r for r in app.row_data.values() if r['title']==gui_listing['title'])
            gui_hid=row['id'];assert row['status']=='PENDING' and row.get('_photo')
            app.navigate('HOST_STAFF_ASSIGN')
            app.selected['homestayId']=gui_hid;app.load_choices();idle()
            app.inputs['homestayId'].set(next(text for text,value in app.maps['homestayId'].items() if value==str(gui_hid)))
            app.inputs['email'].insert(0,'manager@homestay.vn');app.inputs['role'].set('MANAGER')
            app.submit_request();idle()
            gui_logout();gui_login('admin@homestay.vn')
            assert app.current[1]=='ADMIN_USER_LIST'
            assert not any('_LISTING_' in item[1] for item in app.nodes.values())
            gui_logout();gui_login('manager@homestay.vn')
            assert app.current[1]=='MANAGER_LISTING_PENDING'
            row=next(r for r in app.row_data.values() if r['id']==gui_hid);assert row.get('_photo')
            app.moderate_room(row);idle();assert app.values()['homestayId']==str(gui_hid)
            with patch('client.views.guided_view.messagebox.askyesno',return_value=True):app.submit_request();idle()
            assert gui_hid not in {r['id'] for r in app.row_data.values()}
            gui_logout();gui_login('customer@homestay.vn')
            row=next(r for r in app.row_data.values() if r['id']==gui_hid)
            gui_service=call(host,'HOST_SERVICE_CREATE',{'homestayId':gui_hid,'serviceName':'GUI laundry','price':50000,'unit':'lượt'})['serviceId']
            app.card_booking_buttons[gui_hid].invoke();idle()
            dialog=app.booking_dialog
            assert dialog.loaded and dialog.room_id==gui_hid and 'homestayId' not in dialog.inputs
            for key,value in {'checkIn':str(date.today()+timedelta(days=15)),
                              'checkOut':str(date.today()+timedelta(days=16)),'guestCount':'2'}.items():dialog.vars[key].set(value)
            dialog.toggle_extras();dialog.service_vars[str(gui_service)].set(True);dialog.vars['promoCode'].set('DANANG10')
            dialog.confirm.invoke();dialog.confirm.invoke();idle()
            assert dialog.result['bookingId'] and dialog.result['totalAmount']==360000 and dialog.result['depositAmount']==108000
            gui_bid=dialog.result['bookingId']
            admin.commit();cur.execute('SELECT COUNT(*) FROM bookings WHERE homestay_id=%s',(gui_hid,));assert cur.fetchone()[0]==1
            detail=call(customer,'BOOKING_DETAIL',{'bookingId':gui_bid})
            assert detail['homestay_id']==gui_hid and len(detail['services'])==1
            dialog.next_button.invoke();idle()
            assert app.current[1]=='BOOKING_PAY_DEPOSIT' and app.values()['bookingId']==str(gui_bid)
            app.inputs['method'].set('VIETQR');app.submit_request();idle()
            assert call(customer,'BOOKING_DETAIL',{'bookingId':gui_bid})['booking_status']=='PENDING_APPROVAL'
            app.navigate('BOOKING_MY_LIST');idle()
            assert app.trip_buttons[gui_bid]['room'] and next(r for r in app.gallery_rows if r['id']==gui_bid).get('_photo')
            additional=cover_store.PHOTO_DIR/str(gui_hid);additional.mkdir()
            Image.new('RGB',(6,4),'green').save(additional/'02.png')
            app.trip_buttons[gui_bid]['room'].invoke();idle()
            assert app.detail_data['id']==gui_hid and app.booked_room_context['id']==gui_bid
            assert app.detail_photo_action=='BOOKING_ROOM_PHOTO' and app.detail_photo_count==2
            app.photo_next.invoke();idle();assert app.detail_photo_index==1
            next(w for w in app.detail_actions.winfo_children() if hasattr(w,'invoke') and w.cget('text')=='Về chi tiết đơn').invoke();idle()
            assert app.detail_data['id']==gui_bid and float(app.detail_data['total_amount'])==360000
            next(w for w in app.detail_actions.winfo_children() if hasattr(w,'invoke') and w.cget('text')=='Đặt nhầm? Hủy đơn').invoke();idle()
            assert app.values()['bookingId']==str(gui_bid)
            with patch('client.views.guided_view.messagebox.askyesno',return_value=False) as confirm:app.submit_request();idle()
            assert '108.000' in confirm.call_args.args[1]
            assert call(customer,'BOOKING_DETAIL',{'bookingId':gui_bid})['booking_status']=='PENDING_APPROVAL'
            with patch('client.views.guided_view.messagebox.askyesno',return_value=True):app.submit_request();idle()
            assert app.current[1]=='BOOKING_MY_LIST' and 'cancel' not in app.trip_buttons[gui_bid]
            app.trip_buttons[gui_bid]['room'].invoke();idle();assert app.detail_data['id']==gui_hid
            admin.commit();cur.execute("SELECT COUNT(*),SUM(amount) FROM payments WHERE booking_id=%s AND payment_type='REFUND' AND status='SUCCESS'",(gui_bid,))
            count,refund=cur.fetchone();assert count==1 and float(refund)==108000
            call(customer,'BOOKING_CANCEL',{'bookingId':gui_bid},False)
            gui_logout()
            print('BOOKED_ROOM_REVIEW_PASS: own trip photos, correct room/order, private gallery after unpublish, wrong customer denied, cancellation confirmation and one correct refund')
            print('DESKTOP_COVER_APPROVAL_BOOKING_PASS: Host photo -> assigned Manager approval -> Customer card/dialog, dates, services, voucher, one booking, correct deposit and payment; Admin has no review menu')
            print('DESKTOP_MYSQL_PASS: real login, scoped dashboard, CSV export and logout through GUI worker/TCP')
        finally:
            app.controller.disconnect();app.destroy();del app;gc.collect()
    # A dedicated location row verifies MySQL collation and literal LIKE patterns in CI.
    admin.commit()
    cur.execute("SELECT id FROM users WHERE email='host@homestay.vn'")
    owner=cur.fetchone()[0]
    cur.execute("""INSERT INTO homestays(host_id,title,address,district,price_per_night,max_guests,nearby_landmarks,status)
        VALUES(%s,'Location regression','123 Bạch Đằng, Hải Châu, Đà Nẵng','Hải Châu',500000,4,%s,'APPROVED')""",
        (owner,'["Chợ Hàn","Cầu Rồng"]'))
    search_id=cur.lastrowid;admin.commit()
    for query in ({'district':'Đà Nẵng'},{'district':'da nang'},{'district':'Quận Hải Châu'},
                  {'landmark':'Bạch Đằng'},{'landmark':'bach dang'},{'landmark':'đường Bạch Đằng'},
                  {'landmark':'cau rong'},{'district':'da nang','landmark':'cho han'}):
        assert search_id in {r['id'] for r in call(customer,'HOMESTAY_SEARCH',query)},query
    assert not call(customer,'HOMESTAY_SEARCH',{'landmark':'%'})
    assert not call(customer,'HOMESTAY_SEARCH',{'district':"' OR 1=1 --"})
    assert search_id not in {r['id'] for r in call(customer,'HOMESTAY_SEARCH',{'district':'Thanh Khê','landmark':'Bạch Đằng'})}
    print('LOCATION_SEARCH_PASS: city, district, street, accents, prefixes and literal wildcard inputs')
    print('CONCURRENCY_PASS: 2 clients, 1 booking and 1 deposit; scoped/date-filtered reports and session revocation passed')
    print(f'MYSQL_TCP_INTEGRATION_PASS: {checks} action assertions plus ledger and scope assertions')
finally:
    for client in clients: client.close()
    if server: server.shutdown(); server.server_close(); thread.join(3)
    if created:
        assert re.fullmatch(r'homestay_test_[a-f0-9]{12}',db_name)
        cur.execute(f'DROP DATABASE `{db_name}`')
        print('ISOLATED_TEST_DATABASE_REMOVED')
    cur.close(); admin.close()
    if photo_storage:
        cover_store.PHOTO_DIR=original_photo_dir
        photo_storage.cleanup()
