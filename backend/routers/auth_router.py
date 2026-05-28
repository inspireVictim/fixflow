from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from ..auth import authenticate_user, create_access_token, get_current_user, log_action

router = APIRouter(prefix="/api/auth", tags=["auth"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/login", response_model=TokenResponse)
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        log_action(None, "login_failed", "users", details=form_data.username,
                   ip=request.client.host if request.client else None)
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    token = create_access_token({"sub": str(user["user_id"])})
    log_action(user["user_id"], "login", "users", user["user_id"],
               ip=request.client.host if request.client else None)
    return TokenResponse(
        access_token=token,
        user={
            "user_id": user["user_id"],
            "login": user["login"],
            "full_name": user["full_name"],
            "role_code": user["role_code"],
            "role_name": user["role_name"],
        },
    )


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user
