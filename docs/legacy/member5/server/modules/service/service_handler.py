from datetime import datetime
from decimal import Decimal


def _serialize_rows(rows):
    for row in rows:
        for k, v in row.items():
            if isinstance(v, datetime):
                row[k] = v.strftime("%Y-%m-%d %H:%M:%S")
            elif isinstance(v, Decimal):
                row[k] = float(v)
    return rows


def request_room_service(data, db_conn):
    booking_id = data.get("booking_id")
    service_name = data.get("service_name")
    quantity = data.get("quantity", 1)
    unit_price = data.get("unit_price", 0)

    if not booking_id or not service_name:
        return {"status": "error", "message": "Thieu thong tin booking_id hoac service_name"}

    cursor = db_conn.cursor()
    sql = """
        INSERT INTO service_requests (booking_id, service_name, quantity, unit_price)
        VALUES (%s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (booking_id, service_name, quantity, unit_price))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Gui yeu cau dich vu thanh cong",
            "request_id": cursor.lastrowid
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_service_requests(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    booking_id = data.get("booking_id")
    status = data.get("status")
    try:
        if booking_id:
            cursor.execute(
                "SELECT * FROM service_requests WHERE booking_id = %s ORDER BY created_at DESC",
                (booking_id,)
            )
        elif status:
            cursor.execute(
                "SELECT * FROM service_requests WHERE status = %s ORDER BY created_at DESC",
                (status,)
            )
        else:
            cursor.execute("SELECT * FROM service_requests ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return {"status": "success", "data": _serialize_rows(rows)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def update_service_status(data, db_conn):
    request_id = data.get("request_id")
    status = data.get("status")
    valid_statuses = ("PENDING", "IN_PROGRESS", "COMPLETED", "CANCELLED")

    if status not in valid_statuses:
        return {"status": "error", "message": "Trang thai khong hop le"}

    cursor = db_conn.cursor()
    sql = "UPDATE service_requests SET status = %s WHERE id = %s"
    try:
        cursor.execute(sql, (status, request_id))
        db_conn.commit()
        if cursor.rowcount == 0:
            return {"status": "error", "message": "Khong tim thay yeu cau dich vu"}
        return {"status": "success", "message": "Cap nhat trang thai dich vu thanh cong"}
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_booking_service_total(data, db_conn):
    booking_id = data.get("booking_id")
    if not booking_id:
        return {"status": "error", "message": "Thieu booking_id"}

    cursor = db_conn.cursor(dictionary=True)
    sql = """
        SELECT COALESCE(SUM(quantity * unit_price), 0) AS total_service_fee
        FROM service_requests
        WHERE booking_id = %s AND status = 'COMPLETED'
    """
    try:
        cursor.execute(sql, (booking_id,))
        row = cursor.fetchone()
        return {"status": "success", "total_service_fee": float(row["total_service_fee"])}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()