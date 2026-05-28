from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..database import db_session

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/dashboard")
def dashboard(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        kpi = {
            "total_orders": conn.execute("SELECT COUNT(*) c FROM repair_orders").fetchone()["c"],
            "open_orders": conn.execute(
                """SELECT COUNT(*) c FROM repair_orders o
                   JOIN repair_statuses s ON o.status_id = s.status_id
                   WHERE s.is_final = 0"""
            ).fetchone()["c"],
            "clients": conn.execute("SELECT COUNT(*) c FROM clients").fetchone()["c"],
            "low_stock": conn.execute(
                "SELECT COUNT(*) c FROM parts WHERE quantity <= min_quantity"
            ).fetchone()["c"],
            "revenue_total": conn.execute(
                """SELECT COALESCE(SUM(total_cost), 0) AS s FROM repair_orders o
                   JOIN repair_statuses s ON o.status_id = s.status_id
                   WHERE s.status_code = 'closed'"""
            ).fetchone()["s"],
        }

        by_status = conn.execute(
            """SELECT s.status_name, s.color_hex, COUNT(o.order_id) AS cnt
               FROM repair_statuses s
               LEFT JOIN repair_orders o ON o.status_id = s.status_id
               GROUP BY s.status_id ORDER BY s.sort_order"""
        ).fetchall()

        recent = conn.execute(
            """SELECT o.order_id, o.order_number, o.accepted_at,
                      c.full_name AS client_name,
                      d.brand, d.model,
                      s.status_name, s.color_hex
               FROM repair_orders o
               JOIN clients c ON o.client_id = c.client_id
               JOIN devices d ON o.device_id = d.device_id
               JOIN repair_statuses s ON o.status_id = s.status_id
               ORDER BY o.order_id DESC LIMIT 8"""
        ).fetchall()

        low = conn.execute(
            """SELECT p.*, c.category_name FROM parts p
               JOIN part_categories c ON p.category_id = c.category_id
               WHERE p.quantity <= p.min_quantity
               ORDER BY p.quantity LIMIT 8"""
        ).fetchall()

    return {
        "kpi": kpi,
        "by_status": [dict(r) for r in by_status],
        "recent_orders": [dict(r) for r in recent],
        "low_stock_parts": [dict(r) for r in low],
    }


@router.get("/logs")
def logs(current_user: dict = Depends(get_current_user), limit: int = 50):
    if current_user["role_code"] != "admin":
        return []
    with db_session() as conn:
        rows = conn.execute(
            """SELECT l.*, u.full_name AS user_name
               FROM action_logs l LEFT JOIN users u ON l.user_id = u.user_id
               ORDER BY l.log_id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
