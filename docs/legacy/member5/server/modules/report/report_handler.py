def get_revenue_report(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    try:
        if start_date and end_date:
            cursor.execute("""
                SELECT COALESCE(SUM(quantity * unit_price), 0) AS service_revenue
                FROM service_requests
                WHERE status = 'COMPLETED' AND DATE(created_at) BETWEEN %s AND %s
            """, (start_date, end_date))
            service_rev = cursor.fetchone()["service_revenue"]

            cursor.execute("""
                SELECT COALESCE(SUM(compensation_fee), 0) AS incident_revenue
                FROM incidents
                WHERE DATE(created_at) BETWEEN %s AND %s
            """, (start_date, end_date))
            incident_rev = cursor.fetchone()["incident_revenue"]
        else:
            cursor.execute(
                "SELECT COALESCE(SUM(quantity * unit_price), 0) AS service_revenue FROM service_requests WHERE status = 'COMPLETED'"
            )
            service_rev = cursor.fetchone()["service_revenue"]

            cursor.execute("SELECT COALESCE(SUM(compensation_fee), 0) AS incident_revenue FROM incidents")
            incident_rev = cursor.fetchone()["incident_revenue"]

        return {
            "status": "success",
            "revenue": {
                "service_revenue": float(service_rev or 0),
                "incident_compensation_revenue": float(incident_rev or 0),
                "total_operation_revenue": float(service_rev or 0) + float(incident_rev or 0)
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()


def get_operation_report(data, db_conn):
    cursor = db_conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                COUNT(*) AS total_requests,
                SUM(CASE WHEN status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_requests,
                COALESCE(SUM(CASE WHEN status = 'COMPLETED' THEN quantity * unit_price ELSE 0 END), 0) AS total_service_revenue
            FROM service_requests
        """)
        service_stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_incidents,
                SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END) AS open_incidents,
                COALESCE(SUM(compensation_fee), 0) AS total_compensation
            FROM incidents
        """)
        incident_stats = cursor.fetchone()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_tasks,
                SUM(CASE WHEN status = 'DONE' THEN 1 ELSE 0 END) AS done_tasks
            FROM staff_tasks
        """)
        task_stats = cursor.fetchone()

        cursor.execute("SELECT COUNT(*) AS total_inspections FROM room_inspections")
        inspection_stats = cursor.fetchone()

        cursor.execute("SELECT COUNT(*) AS total_declarations FROM residence_declarations WHERE status = 'DECLARED'")
        residence_stats = cursor.fetchone()

        return {
            "status": "success",
            "report": {
                "service": {
                    "total_requests": int(service_stats["total_requests"] or 0),
                    "completed_requests": int(service_stats["completed_requests"] or 0),
                    "total_service_revenue": float(service_stats["total_service_revenue"] or 0)
                },
                "incidents": {
                    "total_incidents": int(incident_stats["total_incidents"] or 0),
                    "open_incidents": int(incident_stats["open_incidents"] or 0),
                    "total_compensation": float(incident_stats["total_compensation"] or 0)
                },
                "tasks": {
                    "total_tasks": int(task_stats["total_tasks"] or 0),
                    "done_tasks": int(task_stats["done_tasks"] or 0)
                },
                "inspections": {
                    "total_inspections": int(inspection_stats["total_inspections"] or 0)
                },
                "residence": {
                    "total_declarations": int(residence_stats["total_declarations"] or 0)
                }
            }
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        cursor.close()