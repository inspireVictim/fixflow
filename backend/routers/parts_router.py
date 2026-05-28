from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import get_current_user, log_action
from ..database import db_session

router = APIRouter(prefix="/api/parts", tags=["parts"])


class PartIn(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=2, max_length=200)
    category_id: int
    supplier_id: Optional[int] = None
    price: float = Field(ge=0)
    quantity: int = Field(ge=0)
    min_quantity: int = Field(ge=0, default=1)


class StockChange(BaseModel):
    delta: int
    comment: Optional[str] = None


@router.get("")
def list_parts(q: Optional[str] = None, low_stock: bool = False,
               current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        sql = """
            SELECT p.*, c.category_name, s.name AS supplier_name
            FROM parts p
            JOIN part_categories c ON p.category_id = c.category_id
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE 1=1
        """
        params: list = []
        if q:
            sql += " AND (p.name LIKE ? OR p.sku LIKE ?)"
            params += [f"%{q}%", f"%{q}%"]
        if low_stock:
            sql += " AND p.quantity <= p.min_quantity"
        sql += " ORDER BY p.name"
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


@router.post("")
def create_part(data: PartIn, current_user: dict = Depends(get_current_user)):
    if current_user["role_code"] not in ("admin", "warehouse"):
        raise HTTPException(403, "Недостаточно прав")
    with db_session() as conn:
        try:
            cur = conn.execute(
                """INSERT INTO parts (sku, name, category_id, supplier_id, price, quantity, min_quantity)
                   VALUES (?,?,?,?,?,?,?)""",
                (data.sku, data.name, data.category_id, data.supplier_id, data.price,
                 data.quantity, data.min_quantity),
            )
            part_id = cur.lastrowid
        except Exception as e:
            raise HTTPException(400, f"Ошибка добавления: {e}")
    log_action(current_user["user_id"], "create", "parts", part_id, data.name)
    return {"part_id": part_id}


@router.put("/{part_id}")
def update_part(part_id: int, data: PartIn, current_user: dict = Depends(get_current_user)):
    if current_user["role_code"] not in ("admin", "warehouse"):
        raise HTTPException(403, "Недостаточно прав")
    with db_session() as conn:
        cur = conn.execute(
            """UPDATE parts SET sku=?, name=?, category_id=?, supplier_id=?, price=?, quantity=?, min_quantity=?
               WHERE part_id=?""",
            (data.sku, data.name, data.category_id, data.supplier_id, data.price,
             data.quantity, data.min_quantity, part_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Запчасть не найдена")
    log_action(current_user["user_id"], "update", "parts", part_id)
    return {"ok": True}


@router.post("/{part_id}/stock")
def change_stock(part_id: int, data: StockChange, current_user: dict = Depends(get_current_user)):
    if current_user["role_code"] not in ("admin", "warehouse"):
        raise HTTPException(403, "Недостаточно прав")
    with db_session() as conn:
        part = conn.execute("SELECT * FROM parts WHERE part_id=?", (part_id,)).fetchone()
        if not part:
            raise HTTPException(404, "Запчасть не найдена")
        new_qty = part["quantity"] + data.delta
        if new_qty < 0:
            raise HTTPException(400, "Остаток не может стать отрицательным")
        conn.execute("UPDATE parts SET quantity=? WHERE part_id=?", (new_qty, part_id))
    log_action(current_user["user_id"], "stock_change", "parts", part_id,
               f"delta={data.delta} comment={data.comment}")
    return {"ok": True, "quantity": new_qty}


@router.delete("/{part_id}")
def delete_part(part_id: int, current_user: dict = Depends(get_current_user)):
    if current_user["role_code"] not in ("admin", "warehouse"):
        raise HTTPException(403, "Недостаточно прав")
    with db_session() as conn:
        try:
            conn.execute("DELETE FROM parts WHERE part_id=?", (part_id,))
        except Exception as e:
            raise HTTPException(400, f"Невозможно удалить: {e}")
    log_action(current_user["user_id"], "delete", "parts", part_id)
    return {"ok": True}


@router.get("/meta/categories")
def get_categories(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM part_categories ORDER BY category_name").fetchall()
    return [dict(r) for r in rows]


@router.get("/meta/suppliers")
def get_suppliers(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    return [dict(r) for r in rows]
