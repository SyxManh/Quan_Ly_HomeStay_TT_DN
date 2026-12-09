"""Fail-closed scopes: ADMIN sees all; staff/police see assigned homestays."""
from server.database.connection import fetch_all

def scope_clause(ctx, column):
    # column is always a server-owned SQL identifier, never client input.
    role = ctx['user']['role']
    if role == 'ADMIN':
        return '1=1', []
    if role == 'HOST':
        return f'{column} IN (SELECT id FROM homestays WHERE host_id=%s)', [ctx['user']['id']]
    return f'{column} IN (SELECT homestay_id FROM user_homestays WHERE user_id=%s)', [ctx['user']['id']]

def scoped_rows(ctx, sql, column, args=(), order=''):
    clause, scope_args = scope_clause(ctx, column)
    return fetch_all(sql+' AND '+clause+order, tuple(args)+tuple(scope_args))
