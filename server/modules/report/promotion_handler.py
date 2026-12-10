from datetime import date


def create_promotion(data, db_conn):
    code = data.get("code", "").upper().strip()
    discount_percent = data.get("discount_percent")
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    quantity = data.get("quantity", 100)

    if not all([code, discount_percent, start_date, end_date]):
        return {"status": "error", "message": "Thieu thong tin ma khuyen mai"}

    cursor = db_conn.cursor()
    sql = """
        INSERT INTO promotions (code, discount_percent, start_date, end_date, quantity)
        VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (code, discount_percent, start_date, end_date, quantity))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Tao ma khuyen mai thanh cong",
            "promotion_id": cursor.lastrowid
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_promotions(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM promotions ORDER BY id DESC")
        rows = cursor.fetchall()
        for row in rows:
            if isinstance(row.get("start_date"), date):
                row["start_date"] = str(row["start_date"])
            if isinstance(row.get("end_date"), date):
                row["end_date"] = str(row["end_date"])
        return {"status": "success", "data": rows}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def apply_promotion(data, db_conn):
    code = data.get("code", "").upper().strip()
    if not code:
        return {"status": "error", "message": "Vui long nhap ma khuyen mai"}

    today = str(date.today())
    cursor = db_conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM promotions WHERE code = %s AND quantity > 0 AND start_date <= %s AND end_date >= %s",
            (code, today, today)
        )
        promo = cursor.fetchone()
        if not promo:
            return {"status": "error", "message": "Ma khuyen mai khong hop le hoac da het han"}
        cursor.execute("UPDATE promotions SET quantity = quantity - 1 WHERE id = %s", (promo["id"],))
        db_conn.commit()
        return {
            "status": "success",
            "message": "Ap dung ma khuyen mai thanh cong",
            "discount_percent": promo["discount_percent"]
        }
    except Exception as e:
        db_conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()