from datetime import date, datetime


def _serialize_rows(rows):
    for row in rows:
        for k, v in row.items():
            if isinstance(v, (date, datetime)):
                row[k] = str(v)
    return rows


def declare_residence(data, db_conn):
    booking_id = data.get("booking_id")
    guest_name = data.get("guest_name")
    cccd = data.get("cccd")
    declaration_type = data.get("declaration_type", "TAM_TRU")
    start_date = data.get("start_date")
    end_date = data.get("end_date")

    if not all([booking_id, guest_name, cccd, start_date, end_date]):
        return {"status": "error", "message": "Thieu thong tin khai bao bat buoc"}

    cursor = db_conn.cursor()
    sql = """
        INSERT INTO residence_declarations
        (booking_id, guest_name, cccd, declaration_type, start_date, end_date)
        VALUES (%s, %s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (booking_id, guest_name, cccd, declaration_type, start_date, end_date))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Khai bao tam tru/tam vang thanh cong",
            "declaration_id": cursor.lastrowid
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_residence_list(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    booking_id = data.get("booking_id")
    cccd = data.get("cccd")
    declaration_type = data.get("declaration_type")
    try:
        if booking_id:
            cursor.execute(
                "SELECT * FROM residence_declarations WHERE booking_id = %s ORDER BY created_at DESC",
                (booking_id,)
            )
        elif cccd:
            cursor.execute(
                "SELECT * FROM residence_declarations WHERE cccd = %s ORDER BY created_at DESC",
                (cccd,)
            )
        elif declaration_type:
            cursor.execute(
                "SELECT * FROM residence_declarations WHERE declaration_type = %s ORDER BY created_at DESC",
                (declaration_type,)
            )
        else:
            cursor.execute("SELECT * FROM residence_declarations ORDER BY created_at DESC")
        rows = cursor.fetchall()
        return {"status": "success", "data": _serialize_rows(rows)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def update_residence(data, db_conn):
    declaration_id = data.get("declaration_id")
    if not declaration_id:
        return {"status": "error", "message": "Thieu declaration_id"}

    cursor = db_conn.cursor()
    sql = """
        UPDATE residence_declarations
        SET guest_name = %s, cccd = %s, declaration_type = %s, start_date = %s, end_date = %s
        WHERE id = %s
    """
    values = (
        data.get("guest_name"),
        data.get("cccd"),
        data.get("declaration_type"),
        data.get("start_date"),
        data.get("end_date"),
        declaration_id
    )
    try:
        cursor.execute(sql, values)
        db_conn.commit()
        if cursor.rowcount == 0:
            return {"status": "error", "message": "Khong tim thay phieu khai bao"}
        return {"status": "success", "message": "Cap nhat khai bao thanh cong"}
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def cancel_residence(data, db_conn):
    declaration_id = data.get("declaration_id")
    cursor = db_conn.cursor()
    sql = "UPDATE residence_declarations SET status = 'CANCELLED' WHERE id = %s"
    try:
        cursor.execute(sql, (declaration_id,))
        db_conn.commit()
        if cursor.rowcount == 0:
            return {"status": "error", "message": "Khong tim thay phieu khai bao"}
        return {"status": "success", "message": "Da huy phieu khai bao"}
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()