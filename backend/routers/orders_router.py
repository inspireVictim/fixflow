from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import get_current_user, log_action
from ..database import db_session

router = APIRouter(prefix="/api/orders", tags=["orders"])


class OrderPartIn(BaseModel):
    part_id: int
    quantity: int = Field(gt=0)


class OrderIn(BaseModel):
    client_id: int
    device_id: Optional[int] = None
    device_type_id: Optional[int] = None
    brand: Optional[str] = None
    model: Optional[str] = None
    serial_number: Optional[str] = None
    accessories: Optional[str] = None
    declared_defect: str
    master_id: Optional[int] = None
    expected_end_date: Optional[str] = None
    labor_cost: float = 0


class OrderUpdate(BaseModel):
    diagnosis: Optional[str] = None
    work_description: Optional[str] = None
    labor_cost: Optional[float] = None
    master_id: Optional[int] = None
    expected_end_date: Optional[str] = None


class StatusChange(BaseModel):
    status_id: int
    comment: Optional[str] = None


def _generate_order_number(conn) -> str:
    year = datetime.utcnow().year
    row = conn.execute(
        "SELECT order_number FROM repair_orders WHERE order_number LIKE ? ORDER BY order_id DESC LIMIT 1",
        (f"{year}-%",),
    ).fetchone()
    if row:
        seq = int(row["order_number"].split("-")[1]) + 1
    else:
        seq = 1
    return f"{year}-{seq:05d}"


def _recalc_total(conn, order_id: int) -> None:
    parts_sum = conn.execute(
        "SELECT COALESCE(SUM(quantity * unit_price), 0) AS s FROM order_parts WHERE order_id=?",
        (order_id,),
    ).fetchone()["s"]
    labor = conn.execute("SELECT labor_cost FROM repair_orders WHERE order_id=?", (order_id,)).fetchone()["labor_cost"]
    total = (parts_sum or 0) + (labor or 0)
    conn.execute("UPDATE repair_orders SET total_cost=? WHERE order_id=?", (total, order_id))


@router.get("")
def list_orders(status: Optional[str] = None, q: Optional[str] = None,
                current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        sql = """
            SELECT o.*, c.full_name AS client_name, c.phone AS client_phone,
                   d.brand, d.model, d.serial_number,
                   dt.type_name AS device_type,
                   s.status_code, s.status_name, s.color_hex, s.is_final,
                   um.full_name AS master_name,
                   uacc.full_name AS accepted_by_name
            FROM repair_orders o
            JOIN clients c        ON o.client_id = c.client_id
            JOIN devices d        ON o.device_id = d.device_id
            JOIN device_types dt  ON d.device_type_id = dt.device_type_id
            JOIN repair_statuses s ON o.status_id = s.status_id
            LEFT JOIN users um    ON o.master_id = um.user_id
            JOIN users uacc       ON o.accepted_by_id = uacc.user_id
            WHERE 1=1
        """
        params: list = []
        if status:
            sql += " AND s.status_code = ?"
            params.append(status)
        if q:
            sql += " AND (o.order_number LIKE ? OR c.full_name LIKE ? OR d.model LIKE ? OR o.declared_defect LIKE ?)"
            like = f"%{q}%"
            params += [like, like, like, like]
        sql += " ORDER BY o.order_id DESC"
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


@router.get("/{order_id}")
def get_order(order_id: int, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        row = conn.execute(
            """SELECT o.*, c.full_name AS client_name, c.phone AS client_phone, c.email AS client_email,
                      d.brand, d.model, d.serial_number, d.accessories,
                      dt.type_name AS device_type,
                      s.status_code, s.status_name, s.color_hex, s.is_final,
                      um.full_name AS master_name, uacc.full_name AS accepted_by_name
               FROM repair_orders o
               JOIN clients c ON o.client_id = c.client_id
               JOIN devices d ON o.device_id = d.device_id
               JOIN device_types dt ON d.device_type_id = dt.device_type_id
               JOIN repair_statuses s ON o.status_id = s.status_id
               LEFT JOIN users um ON o.master_id = um.user_id
               JOIN users uacc ON o.accepted_by_id = uacc.user_id
               WHERE o.order_id = ?""",
            (order_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Заявка не найдена")

        parts = conn.execute(
            """SELECT op.*, p.name, p.sku
               FROM order_parts op JOIN parts p ON op.part_id = p.part_id
               WHERE op.order_id = ?""",
            (order_id,),
        ).fetchall()

        history = conn.execute(
            """SELECT h.*, s.status_name, s.color_hex, u.full_name AS user_name
               FROM order_status_history h
               JOIN repair_statuses s ON h.status_id = s.status_id
               JOIN users u ON h.changed_by_id = u.user_id
               WHERE h.order_id = ? ORDER BY h.changed_at""",
            (order_id,),
        ).fetchall()

    return {
        **dict(row),
        "parts": [dict(p) for p in parts],
        "history": [dict(h) for h in history],
    }


@router.post("")
def create_order(data: OrderIn, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        device_id = data.device_id
        if not device_id:
            if not (data.device_type_id and data.brand and data.model):
                raise HTTPException(400, "Укажите устройство или параметры нового устройства")
            cur = conn.execute(
                "INSERT INTO devices (client_id, device_type_id, brand, model, serial_number, accessories) VALUES (?,?,?,?,?,?)",
                (data.client_id, data.device_type_id, data.brand, data.model, data.serial_number, data.accessories),
            )
            device_id = cur.lastrowid

        new_status = conn.execute("SELECT status_id FROM repair_statuses WHERE status_code='new'").fetchone()["status_id"]
        order_number = _generate_order_number(conn)
        cur = conn.execute(
            """INSERT INTO repair_orders
                 (order_number, client_id, device_id, status_id, accepted_by_id, master_id,
                  declared_defect, labor_cost, expected_end_date)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (order_number, data.client_id, device_id, new_status, current_user["user_id"],
             data.master_id, data.declared_defect, data.labor_cost, data.expected_end_date),
        )
        order_id = cur.lastrowid

        conn.execute(
            "INSERT INTO order_status_history (order_id, status_id, changed_by_id, comment) VALUES (?,?,?,?)",
            (order_id, new_status, current_user["user_id"], "Заявка принята"),
        )
        _recalc_total(conn, order_id)
    log_action(current_user["user_id"], "create", "repair_orders", order_id, order_number)
    return {"order_id": order_id, "order_number": order_number}


@router.put("/{order_id}")
def update_order(order_id: int, data: OrderUpdate, current_user: dict = Depends(get_current_user)):
    fields, values = [], []
    for k, v in data.dict(exclude_unset=True).items():
        fields.append(f"{k}=?")
        values.append(v)
    if not fields:
        return {"ok": True}
    values.append(order_id)
    with db_session() as conn:
        cur = conn.execute(f"UPDATE repair_orders SET {', '.join(fields)} WHERE order_id=?", values)
        if cur.rowcount == 0:
            raise HTTPException(404, "Заявка не найдена")
        _recalc_total(conn, order_id)
    log_action(current_user["user_id"], "update", "repair_orders", order_id)
    return {"ok": True}


@router.post("/{order_id}/status")
def change_status(order_id: int, data: StatusChange, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        st = conn.execute("SELECT * FROM repair_statuses WHERE status_id=?", (data.status_id,)).fetchone()
        if not st:
            raise HTTPException(400, "Неизвестный статус")
        order = conn.execute("SELECT * FROM repair_orders WHERE order_id=?", (order_id,)).fetchone()
        if not order:
            raise HTTPException(404, "Заявка не найдена")
        conn.execute("UPDATE repair_orders SET status_id=? WHERE order_id=?", (data.status_id, order_id))
        if st["is_final"]:
            conn.execute("UPDATE repair_orders SET closed_at=datetime('now') WHERE order_id=?", (order_id,))
        conn.execute(
            "INSERT INTO order_status_history (order_id, status_id, changed_by_id, comment) VALUES (?,?,?,?)",
            (order_id, data.status_id, current_user["user_id"], data.comment),
        )
    log_action(current_user["user_id"], "status_change", "repair_orders", order_id, st["status_name"])
    return {"ok": True}


@router.post("/{order_id}/parts")
def add_part(order_id: int, item: OrderPartIn, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        part = conn.execute("SELECT * FROM parts WHERE part_id=?", (item.part_id,)).fetchone()
        if not part:
            raise HTTPException(404, "Запчасть не найдена")
        if part["quantity"] < item.quantity:
            raise HTTPException(400, f"На складе только {part['quantity']} ед.")

        existing = conn.execute(
            "SELECT * FROM order_parts WHERE order_id=? AND part_id=?",
            (order_id, item.part_id),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE order_parts SET quantity = quantity + ? WHERE order_part_id=?",
                (item.quantity, existing["order_part_id"]),
            )
        else:
            conn.execute(
                "INSERT INTO order_parts (order_id, part_id, quantity, unit_price) VALUES (?,?,?,?)",
                (order_id, item.part_id, item.quantity, part["price"]),
            )
        conn.execute("UPDATE parts SET quantity = quantity - ? WHERE part_id=?",
                     (item.quantity, item.part_id))
        _recalc_total(conn, order_id)
    log_action(current_user["user_id"], "add_part", "repair_orders", order_id, part["name"])
    return {"ok": True}


@router.delete("/{order_id}/parts/{order_part_id}")
def remove_part(order_id: int, order_part_id: int, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM order_parts WHERE order_part_id=? AND order_id=?",
                           (order_part_id, order_id)).fetchone()
        if not row:
            raise HTTPException(404, "Позиция не найдена")
        conn.execute("UPDATE parts SET quantity = quantity + ? WHERE part_id=?",
                     (row["quantity"], row["part_id"]))
        conn.execute("DELETE FROM order_parts WHERE order_part_id=?", (order_part_id,))
        _recalc_total(conn, order_id)
    log_action(current_user["user_id"], "remove_part", "repair_orders", order_id)
    return {"ok": True}


@router.get("/meta/statuses")
def get_statuses(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM repair_statuses ORDER BY sort_order").fetchall()
    return [dict(r) for r in rows]


@router.get("/meta/device-types")
def get_device_types(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM device_types ORDER BY type_name").fetchall()
    return [dict(r) for r in rows]


@router.get("/meta/masters")
def get_masters(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute(
            """SELECT u.user_id, u.full_name, r.role_code
               FROM users u JOIN roles r ON u.role_id = r.role_id
               WHERE r.role_code IN ('master','admin') AND u.is_active = 1"""
        ).fetchall()
    return [dict(r) for r in rows]
