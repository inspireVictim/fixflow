"""Модуль авторизации: JWT-токены и хеширование паролей bcrypt."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from .database import db_session

SECRET_KEY = "fixflow-secret-key-change-in-production-please"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 12

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_user(login: str, password: str) -> Optional[dict]:
    with db_session() as conn:
        row = conn.execute(
            """SELECT u.*, r.role_code, r.role_name
               FROM users u JOIN roles r ON u.role_id = r.role_id
               WHERE u.login = ? AND u.is_active = 1""",
            (login,),
        ).fetchone()
    if not row:
        return None
    if not verify_password(password, row["password_hash"]):
        return None
    return dict(row)


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось проверить учётные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("sub")
        if user_id is None:
            raise credentials_exc
    except JWTError:
        raise credentials_exc

    with db_session() as conn:
        row = conn.execute(
            """SELECT u.user_id, u.login, u.full_name, u.email, u.phone, u.is_active,
                      r.role_code, r.role_name
               FROM users u JOIN roles r ON u.role_id = r.role_id
               WHERE u.user_id = ?""",
            (int(user_id),),
        ).fetchone()
    if not row or not row["is_active"]:
        raise credentials_exc
    return dict(row)


def require_roles(*allowed: str):
    def checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role_code"] not in allowed and current_user["role_code"] != "admin":
            raise HTTPException(status_code=403, detail="Недостаточно прав")
        return current_user

    return checker


def log_action(user_id: Optional[int], action: str, entity: str,
               entity_id: Optional[int] = None, details: Optional[str] = None,
               ip: Optional[str] = None) -> None:
    with db_session() as conn:
        conn.execute(
            "INSERT INTO action_logs (user_id, action, entity, entity_id, details, ip_address) VALUES (?,?,?,?,?,?)",
            (user_id, action, entity, entity_id, details, ip),
        )
