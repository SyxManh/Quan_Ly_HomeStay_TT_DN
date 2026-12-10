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


def get_staff_list(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, username, full_name, role FROM users WHERE role = 'STAFF'")
        rows = cursor.fetchall()
        return {"status": "success", "data": rows}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def assign_staff_task(data, db_conn):
    staff_id = data.get("staff_id")
    room_id = data.get("room_id")
    task_type = data.get("task_type")
    description = data.get("description", "")

    if not all([staff_id, room_id, task_type]):
        return {"status": "error", "message": "Thieu thong tin giao viec"}

    cursor = db_conn.cursor()
    sql = """
        INSERT INTO staff_tasks (staff_id, room_id, task_type, description)
        VALUES (%s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (staff_id, room_id, task_type, description))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Giao viec cho nhan vien thanh cong",
            "task_id": cursor.lastrowid
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_staff_tasks(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    staff_id = data.get("staff_id")
    status = data.get("status")
    try:
        if staff_id and status:
            cursor.execute(
                "SELECT * FROM staff_tasks WHERE staff_id = %s AND status = %s ORDER BY assigned_at DESC",
                (staff_id, status)
            )
        elif staff_id:
            cursor.execute(
                "SELECT * FROM staff_tasks WHERE staff_id = %s ORDER BY assigned_at DESC",
                (staff_id,)
            )
        else:
            cursor.execute("SELECT * FROM staff_tasks ORDER BY assigned_at DESC")
        rows = cursor.fetchall()
        return {"status": "success", "data": _serialize_rows(rows)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def update_task_status(data, db_conn):
    task_id = data.get("task_id")
    status = data.get("status")
    valid_statuses = ("TODO", "DOING", "DONE")

    if status not in valid_statuses:
        return {"status": "error", "message": "Trang thai cong viec khong hop le"}

    cursor = db_conn.cursor()
    sql = "UPDATE staff_tasks SET status = %s WHERE id = %s"
    try:
        cursor.execute(sql, (status, task_id))
        db_conn.commit()
        if cursor.rowcount == 0:
            return {"status": "error", "message": "Khong tim thay cong viec"}
        return {"status": "success", "message": "Cap nhat tien do cong viec thanh cong"}
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def inspect_room(data, db_conn):
    room_id = data.get("room_id")
    booking_id = data.get("booking_id")
    inspector_id = data.get("inspector_id")
    condition_status = data.get("condition_status", "CLEAN")
    note = data.get("note", "")

    if not room_id or not inspector_id:
        return {"status": "error", "message": "Thieu room_id hoac inspector_id"}

    cursor = db_conn.cursor()
    sql = """
        INSERT INTO room_inspections (room_id, booking_id, inspector_id, condition_status, note)
        VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (room_id, booking_id, inspector_id, condition_status, note))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Luu phieu kiem tra phong thanh cong",
            "inspection_id": cursor.lastrowid
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_room_inspections(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    room_id = data.get("room_id")
    try:
        if room_id:
            cursor.execute(
                "SELECT * FROM room_inspections WHERE room_id = %s ORDER BY inspected_at DESC",
                (room_id,)
            )
        else:
            cursor.execute("SELECT * FROM room_inspections ORDER BY inspected_at DESC")
        rows = cursor.fetchall()
        return {"status": "success", "data": _serialize_rows(rows)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def report_incident(data, db_conn):
    room_id = data.get("room_id")
    booking_id = data.get("booking_id")
    description = data.get("description")
    compensation_fee = data.get("compensation_fee", 0)
    reported_by = data.get("reported_by")

    if not all([room_id, description, reported_by]):
        return {"status": "error", "message": "Thieu thong tin bao cao su co"}

    cursor = db_conn.cursor()
    sql = """
        INSERT INTO incidents (room_id, booking_id, description, compensation_fee, reported_by)
        VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (room_id, booking_id, description, compensation_fee, reported_by))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Ghi nhan su co thanh cong",
            "incident_id": cursor.lastrowid
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_incidents(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    room_id = data.get("room_id")
    status = data.get("status")
    try:
        if room_id:
            cursor.execute(
                "SELECT * FROM incidents WHERE room_id = %s ORDER BY created_at DESC",
                (room_id,)
            )
        elif status:
            cursor.execute(
                "SELECT * FROM incidents WHERE status = %s ORDER BY created_at DESC",
                (status,)
            )
        else:
            cursor.execute("SELECT * FROM incidents ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return {"status": "success", "data": _serialize_rows(rows)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def resolve_incident(data, db_conn):
    incident_id = data.get("incident_id")
    compensation_fee = data.get("compensation_fee", 0)

    cursor = db_conn.cursor()
    sql = "UPDATE incidents SET status = 'RESOLVED', compensation_fee = %s WHERE id = %s"
    try:
        cursor.execute(sql, (compensation_fee, incident_id))
        db_conn.commit()
        if cursor.rowcount == 0:
            return {"status": "error", "message": "Khong tim thay su co"}
        return {"status": "success", "message": "Da xu ly xong su co"}
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()