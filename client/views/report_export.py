"""Portable CSV export of data already authorized and displayed by the Server."""
import csv
import json
from pathlib import Path
from client.views.presentation import label


def clean_value(value):
    if isinstance(value,dict):
        return {k:clean_value(v) for k,v in value.items() if not _private(k)}
    if isinstance(value,list):return [clean_value(v) for v in value]
    return value


def _private(key):
    key=str(key).lower().replace('_','')
    return 'password' in key or key in ('token','imagebase64','photo','photocount','expiresat')


def report_rows(data):
    data=clean_value(data)
    if isinstance(data,list):
        return [r if isinstance(r,dict) else {'value':r} for r in data]
    if not isinstance(data,dict):return [] if data is None else [{'value':data}]
    summary={k:v for k,v in data.items() if not isinstance(v,list)}
    rows=[{'section':'Tổng hợp',**summary}] if summary else []
    for key,value in data.items():
        if isinstance(value,list):
            rows.extend({'section':label(key),**(r if isinstance(r,dict) else {'value':r})} for r in value)
    return rows


def safe_cell(value):
    if value is None:return ''
    if isinstance(value,(dict,list)):value=json.dumps(value,ensure_ascii=False,default=str)
    if isinstance(value,str):
        # Quoting alone does not prevent spreadsheet formula execution.
        if value.lstrip().startswith(('=','+','-','@')) or value.startswith(('\t','\r','\n')):
            return "'"+value
        if value.startswith('0') and value.isdigit():return "'"+value
    return value


def write_csv(path,data):
    rows=report_rows(data)
    keys=list(dict.fromkeys(k for r in rows for k in r))
    if not keys:raise ValueError('Chưa có dữ liệu để xuất. Hãy tải một danh sách hoặc báo cáo trước.')
    with Path(path).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow([label(k) for k in keys])
        writer.writerows([[safe_cell(r.get(k)) for k in keys] for r in rows])
    return len(rows)
