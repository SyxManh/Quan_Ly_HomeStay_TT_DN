"""Read-only reports using the same ownership scope and payment ledger as operations."""
from datetime import date,datetime
from server.core.errors import AppError, ok
from server.core.scope import scope_clause
from server.database.connection import fetch_all, fetch_one
from common.form_rules import validate_fields


def overview(ctx, data):
    if ctx['user']['role'] not in ('HOST', 'MANAGER', 'ADMIN'):
        raise AppError('Bạn không có quyền xem báo cáo doanh thu')
    validate_fields(data)
    scope, scope_args = scope_clause(ctx, 'b.homestay_id')
    booking_where, booking_args = _period(scope, scope_args, 'b.created_at', data)
    statuses = fetch_all('SELECT b.booking_status,COUNT(*) AS count FROM bookings b WHERE '+
                         booking_where+' GROUP BY b.booking_status', tuple(booking_args))
    pay_where, pay_args = _period(scope+" AND p.status='SUCCESS'", scope_args, 'p.created_at', data)
    payment_join = ' FROM payments p JOIN bookings b ON b.id=p.booking_id WHERE '
    totals = fetch_all('SELECT p.payment_type,SUM(p.amount) AS total'+payment_join+
                       pay_where+' GROUP BY p.payment_type', tuple(pay_args))
    sums = {r['payment_type']: float(r['total'] or 0) for r in totals}
    end = date.fromisoformat(data['to']) if data.get('to') else date.today()
    index = end.year*12+end.month-1
    months = [f'{i//12:04d}-{i%12+1:02d}' for i in range(index-11,index+1)]
    monthly = fetch_all("SELECT DATE_FORMAT(p.created_at,'%Y-%m') AS month,p.payment_type,SUM(p.amount) AS total"+
                        payment_join+pay_where+" AND p.created_at>=%s AND p.created_at<%s GROUP BY month,p.payment_type",
                        tuple(pay_args)+(months[0]+'-01', _next_month(end)))
    grouped = {}
    for row in monthly:
        grouped.setdefault(row['month'], {})[row['payment_type']] = float(row['total'] or 0)
    series = []
    for month in months:
        amounts = grouped.get(month,{})
        deposit, remaining, refund = (amounts.get(k,0) for k in ('DEPOSIT','REMAINING','REFUND'))
        series.append({'month':month,'deposits':deposit,'remaining':remaining,'refunds':refund,
                       'netRevenue':deposit+remaining-refund})
    h_scope, h_args = scope_clause(ctx, 'id')
    homestays = fetch_one('SELECT COUNT(*) AS total,COALESCE(SUM(status=\'APPROVED\'),0) AS approved '+
                         'FROM homestays WHERE '+h_scope, tuple(h_args))
    result = {'totalBookings':sum(r['count'] for r in statuses),
              'assignedHomestays':homestays['total'], 'approvedHomestays':int(homestays['approved']),
              'deposits':sums.get('DEPOSIT',0),'remaining':sums.get('REMAINING',0),'refunds':sums.get('REFUND',0),
              'totalRevenue':sums.get('DEPOSIT',0)+sums.get('REMAINING',0)-sums.get('REFUND',0),
              'bookingStatuses':statuses,'monthlyRevenue':series,
              'period':{'from':data.get('from'),'to':data.get('to')},
              'chartPeriod':{'from':months[0]+'-01','to':str(end)},
              'generatedAt':datetime.now().isoformat(timespec='seconds')}
    if ctx['user']['role']=='ADMIN':
        result['users']=fetch_one('SELECT COUNT(*) AS n FROM users')['n']
        visits=fetch_one("SELECT meta_value FROM app_meta WHERE meta_key='visits'")
        result['visits']=visits['meta_value'] if visits else 0
    return ok(result)


def _period(scope, args, column, data):
    args = list(args)
    for key,op in (('from','>='),('to','<=')):
        if data.get(key):
            scope += f' AND DATE({column}){op}%s'
            args.append(data[key])
    return scope,args


def _next_month(value):
    return f'{value.year+int(value.month==12):04d}-{value.month%12+1:02d}-01'
