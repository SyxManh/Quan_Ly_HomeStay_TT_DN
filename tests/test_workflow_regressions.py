"""Offline workflow tests with real SQL storage; not a MySQL concurrency test."""
import sqlite3
import unittest
from contextlib import contextmanager, ExitStack
from datetime import date, timedelta
from unittest.mock import patch

from server.core.errors import AppError
from server.modules.booking import service as booking
from server.modules.checkin import service as checkin
from server.modules.checkout import service as checkout
from server.modules.payment import service as payment
from server.modules.service import service as services


class Cursor:
    def __init__(self, db):
        self.cur = db.cursor()

    def execute(self, sql, args=()):
        self.cur.execute(sql.replace('%s', '?').replace(' FOR UPDATE', ''), args)

    def fetchone(self):
        row = self.cur.fetchone()
        return dict(row) if row else None

    def fetchall(self):
        return [dict(row) for row in self.cur.fetchall()]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.create_function('NOW', 0, lambda: '2026-12-08 12:00:00')
        self.db.create_function('IF', 3, lambda condition, yes, no: yes if condition else no)
        self.db.executescript('''
            CREATE TABLE bookings(id INTEGER PRIMARY KEY, customer_id INT, homestay_id INT,
                booking_status TEXT, payment_status TEXT, total_amount NUMERIC,
                deposit_amount NUMERIC, remaining_amount NUMERIC, guest_count INT,
                check_in TEXT, check_out TEXT, updated_at TEXT, cancel_reason TEXT, refund_amount NUMERIC);
            CREATE TABLE payments(id INTEGER PRIMARY KEY, booking_id INT, payment_type TEXT,
                method TEXT, amount NUMERIC, status TEXT, received_by INT);
            CREATE TABLE service_requests(id INTEGER PRIMARY KEY, booking_id INT, status TEXT,
                total_price NUMERIC, completed_at TEXT);
            CREATE TABLE booking_guests(booking_id INT, full_name TEXT, cccd TEXT);
            CREATE TABLE check_ins(booking_id INT UNIQUE, receptionist_id INT, cccd_verified INT, note TEXT);
            CREATE TABLE check_outs(booking_id INT UNIQUE, receptionist_id INT, room_condition TEXT,
                extra_fee NUMERIC, note TEXT);
            CREATE TABLE residence_declarations(id INTEGER PRIMARY KEY, booking_id INT,
                declaration_type TEXT, ended_at TEXT);
        ''')
        self.db.execute('INSERT INTO bookings VALUES(1,7,2,?,?,1000000,300000,700000,1,?,?,NULL,NULL,0)',
                        ('CHECKED_IN','DEPOSITED',str(date.today()),str(date.today()+timedelta(days=2))))
        self.db.execute("INSERT INTO payments VALUES(1,1,'DEPOSIT','VNPAY',300000,'SUCCESS',NULL)")
        self.db.execute("INSERT INTO booking_guests VALUES(1,'Demo','000000000001')")
        self.db.commit()
        self.stack = ExitStack()
        self.addCleanup(self.db.close)
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch('server.modules.common.can_access_homestay'))
        for module in (booking, checkin, checkout, payment, services):
            self.stack.enter_context(patch.object(module, 'transaction', self.transaction))
            self.stack.enter_context(patch.object(module, 'fetch_one', self.one))
            if hasattr(module, 'can_access_homestay'):
                self.stack.enter_context(patch.object(module, 'can_access_homestay'))
        self.customer = {'user': {'id': 7, 'role': 'CUSTOMER'}}
        self.staff = {'user': {'id': 4, 'role': 'RECEPTIONIST'}}

    @contextmanager
    def transaction(self):
        with self.db:
            yield self.db, Cursor(self.db)

    def one(self, sql, args=()):
        # collect_remaining's homestay join only supplies the booking row.
        sql = sql.replace('SELECT b.* FROM bookings b JOIN homestays h ON h.id=b.homestay_id WHERE b.id=%s',
                          'SELECT * FROM bookings WHERE id=%s')
        cur = Cursor(self.db)
        cur.execute(sql, args)
        return cur.fetchone()

    def current(self):
        return self.one('SELECT * FROM bookings WHERE id=1')

    def finish_service(self):
        self.db.execute("INSERT INTO service_requests VALUES(1,1,'REQUESTED',100000,NULL)")
        self.db.commit()
        services.update_request(self.staff, {'requestId': 1, 'status': 'DONE'})

    def test_paid_then_service_collects_only_new_cost_and_checkout_clears_debt(self):
        payment.pay_remaining_customer(self.customer, {'bookingId': 1, 'method': 'ONLINE'})
        self.assertEqual(self.current()['remaining_amount'], 0)
        self.finish_service()
        self.assertEqual(self.current()['remaining_amount'], 100000)
        result = payment.collect_remaining(self.staff, {'bookingId': 1, 'method': 'CASH'})
        self.assertEqual(result['data']['receiptAmount'], 100000)
        checkout.checkout(self.staff, {'bookingId': 1, 'roomCondition': 'OK', 'extraFee': 50000})
        row = self.current()
        self.assertEqual((row['booking_status'],row['remaining_amount']), ('COMPLETED',0))
        self.assertEqual(row['total_amount'], self.one('SELECT SUM(amount) AS amount FROM payments')['amount'])

    def test_legacy_paid_balance_does_not_get_charged_again(self):
        self.db.execute("UPDATE bookings SET payment_status='PAID'")
        self.db.execute("INSERT INTO payments VALUES(2,1,'REMAINING','CASH',700000,'SUCCESS',4)")
        self.db.commit()
        self.finish_service()
        self.assertEqual(self.current()['remaining_amount'], 100000)

    def test_service_cannot_be_charged_twice(self):
        self.finish_service()
        with self.assertRaises(AppError):
            services.update_request(self.staff, {'requestId': 1, 'status': 'DONE'})
        self.assertEqual(self.current()['total_amount'], 1100000)

    def test_stale_cancel_or_reject_cannot_refund_twice(self):
        for operation in ('cancel', 'reject'):
            with self.subTest(operation=operation):
                self.db.execute('DELETE FROM payments WHERE payment_type="REFUND"')
                self.db.execute("UPDATE bookings SET booking_status='PENDING_APPROVAL',check_in=?",
                                (str(date.today()+timedelta(days=3)),))
                self.db.commit()
                stale = self.current()
                module = booking if operation == 'cancel' else checkin
                helper = '_my_booking' if operation == 'cancel' else '_booking_for_staff'
                with patch.object(module, helper, return_value=stale):
                    getattr(module, operation)(self.customer if operation == 'cancel' else self.staff,
                                               {'bookingId': 1, 'reason': 'Demo'})
                    with self.assertRaises(AppError):
                        getattr(module, operation)(self.customer if operation == 'cancel' else self.staff,
                                                   {'bookingId': 1, 'reason': 'Demo'})
                self.assertEqual(self.one("SELECT COUNT(*) AS n FROM payments WHERE payment_type='REFUND'")['n'], 1)

    def test_stale_approval_cannot_restore_cancelled_booking(self):
        stale = dict(self.current(), booking_status='PENDING_APPROVAL')
        self.db.execute("UPDATE bookings SET booking_status='CANCELLED'")
        self.db.commit()
        with patch.object(checkin, '_booking_for_staff', return_value=stale):
            with self.assertRaises(AppError):
                checkin.approve(self.staff, {'bookingId': 1})
        self.assertEqual(self.current()['booking_status'], 'CANCELLED')

    def test_checkin_rejects_early_and_expired_dates(self):
        for arrival, departure in ((1, 3), (-3, 0)):
            with self.subTest(arrival=arrival):
                self.db.execute("UPDATE bookings SET booking_status='APPROVED',check_in=?,check_out=?",
                                (str(date.today()+timedelta(days=arrival)),str(date.today()+timedelta(days=departure))))
                self.db.commit()
                with self.assertRaises(AppError):
                    checkin.checkin(self.staff, {'bookingId': 1, 'cccds': ['000000000001']})
                self.assertEqual(self.one('SELECT COUNT(*) AS n FROM check_ins')['n'], 0)

    def test_checkin_today_succeeds_only_once(self):
        self.db.execute("UPDATE bookings SET booking_status='APPROVED'")
        self.db.commit()
        checkin.checkin(self.staff, {'bookingId': 1, 'cccds': ['000000000001']})
        with self.assertRaises(AppError):
            checkin.checkin(self.staff, {'bookingId': 1, 'cccds': ['000000000001']})

    def test_checkout_rejects_paid_flag_with_unpaid_ledger(self):
        self.db.execute("UPDATE bookings SET payment_status='PAID'")
        self.db.commit()
        with self.assertRaises(AppError):
            checkout.checkout(self.staff, {'bookingId': 1, 'roomCondition': 'OK'})


if __name__ == '__main__':
    unittest.main()
