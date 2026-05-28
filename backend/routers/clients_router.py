from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import get_current_user, log_action
from ..database import db_session

router = APIRouter(prefix="/api/clients", tags=["clients"])


class ClientIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=5, max_length=30)
    email: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None


@router.get("")
def list_clients(q: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        if q:
            rows = conn.execute(
                """SELECT * FROM clients
                   WHERE full_name LIKE ? OR phone LIKE ? OR email LIKE ?
                   ORDER BY client_id DESC""",
                (f"%{q}%", f"%{q}%", f"%{q}%"),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM clients ORDER BY client_id DESC").fetchall()
    return [dict(r) for r in rows]


@router.get("/{client_id}")
def get_client(client_id: int, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM clients WHERE client_id = ?", (client_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Клиент не найден")
        devices = conn.execute(
            """SELECT d.*, dt.type_name FROM devices d
               JOIN device_types dt ON d.device_type_id = dt.device_type_id
               WHERE d.client_id = ?""",
            (client_id,),
        ).fetchall()
    return {**dict(row), "devices": [dict(d) for d in devices]}


@router.post("")
def create_client(data: ClientIn, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "INSERT INTO clients (full_name, phone, email, address, notes) VALUES (?,?,?,?,?)",
            (data.full_name, data.phone, data.email, data.address, data.notes),
        )
        client_id = cur.lastrowid
    log_action(current_user["user_id"], "create", "clients", client_id, data.full_name)
    return {"client_id": client_id, **data.dict()}


@router.put("/{client_id}")
def update_client(client_id: int, data: ClientIn, current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        cur = conn.execute(
            "UPDATE clients SET full_name=?, phone=?, email=?, address=?, notes=? WHERE client_id=?",
            (data.full_name, data.phone, data.email, data.address, data.notes, client_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Клиент не найден")
    log_action(current_user["user_id"], "update", "clients", client_id)
    return {"ok": True}


@router.delete("/{client_id}")
def delete_client(client_id: int, current_user: dict = Depends(get_current_user)):
    if current_user["role_code"] not in ("admin", "manager"):
        raise HTTPException(403, "Недостаточно прав")
    with db_session() as conn:
        try:
            conn.execute("DELETE FROM clients WHERE client_id=?", (client_id,))
        except Exception as e:
            raise HTTPException(400, f"Невозможно удалить: {e}")
    log_action(current_user["user_id"], "delete", "clients", client_id)
    return {"ok": True}
