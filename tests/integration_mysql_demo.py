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
from pathlib import Path
from datetime import date,timedelta
import mysql.connector
from dotenv import load_dotenv

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
args=argparse.ArgumentParser(); args.add_argument('--env',required=True); args=args.parse_args()
load_dotenv(args.env)
db_name='homestay_test_'+uuid.uuid4().hex[:12]
assert re.fullmatch(r'homestay_test_[a-f0-9]{12}',db_name)
admin=mysql.connector.connect(host=os.getenv('DB_HOST','127.0.0.1'),port=int(os.getenv('DB_PORT','3306')),
    user=os.getenv('DB_USER','root'),password=os.getenv('DB_PASSWORD',''))
cur=admin.cursor(); server=None; clients=[]; created=False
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
    print(f'MYSQL_TCP_INTEGRATION_PASS: {checks} action assertions plus ledger and scope assertions')
finally:
    for client in clients: client.close()
    if server: server.shutdown(); server.server_close(); thread.join(3)
    if created:
        assert re.fullmatch(r'homestay_test_[a-f0-9]{12}',db_name)
        cur.execute(f'DROP DATABASE `{db_name}`')
        print('ISOLATED_TEST_DATABASE_REMOVED')
    cur.close(); admin.close()
