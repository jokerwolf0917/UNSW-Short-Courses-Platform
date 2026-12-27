# backend/routers/user.py
from fastapi import APIRouter, HTTPException, Header, Depends, Request
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
from backend.storage.auth_store import (
    register_user, user_exists, verify_user_password,
    create_token, current_username_from_headers, is_valid_username,
    get_user, update_user, revoke_token
)
from backend.storage.auth_store import update_user as auth_update_user
from backend.storage.json_store import reset_user, load_user, update_user_profile

router = APIRouter(prefix="/user", tags=["user"])

def _current_username(x_user_id: Optional[str] = Header(None), authorization: Optional[str] = Header(None)) -> str:
    try:
        return current_username_from_headers(x_user_id, authorization)
    except Exception:
        raise HTTPException(status_code=401, detail="Unauthorized")

def _valid_email(email: Optional[str]) -> bool:
    if not email:
        return True
    email = email.strip()
    return ("@" in email) and ("." in email.split("@")[-1])

def _pick(d: Dict[str, Any], keys) -> Optional[str]:
    for k in keys:
        v = d.get(k)
        if v is not None:
            return str(v)
    return None

async def _read_body(request: Request) -> Dict[str, Any]:
    body: Dict[str, Any] = {}
    try:
        j = await request.json()
        if isinstance(j, dict):
            body = j
    except Exception:
        body = {}
    if not body:
        try:
            form = await request.form()
            body = dict(form)
        except Exception:
            body = {}
    # 支持嵌套
    nested = {}
    for key in ("user", "values", "data", "payload"):
        if isinstance(body.get(key), dict):
            nested = body[key]
            break
    return {"body": body, "nested": nested}

@router.post("/register")
async def register(request: Request):
    data = await _read_body(request)
    body, nested = data["body"], data["nested"]

    username = _pick(body, ["username", "uname", "user"]) or _pick(nested, ["username", "uname"])
    password = _pick(body, ["password", "pass", "pwd"]) or _pick(nested, ["password", "pass", "pwd"])
    email    = _pick(body, ["email", "mail"]) or _pick(nested, ["email", "mail"])

    u = (username or "").strip()
    pw = (password or "")
    em = (email or "").strip() or None

    if not is_valid_username(u):
        raise HTTPException(
            status_code=400,
            detail="Username must be 3–64 letters, numbers or -_@. characters, including at least one letter or number.",
        )
    if len(pw) < 6:
        raise HTTPException(status_code=400, detail="Password too short (min 6).")
    if not _valid_email(em):
        raise HTTPException(status_code=400, detail="Invalid email format.")
    if user_exists(u):
        raise HTTPException(status_code=409, detail="User already exists")

    register_user(u, pw, em)
    reset_user(u)
    return {"ok": True, "username": u}

class TokenOut(BaseModel):
  access_token: str
  token_type: str = "bearer"

@router.post("/token", response_model=TokenOut)
async def token(request: Request):
    data = await _read_body(request)
    body, nested = data["body"], data["nested"]
    username = _pick(body, ["username", "uname", "user"]) or _pick(nested, ["username", "uname"])
    password = _pick(body, ["password", "pass", "pwd"]) or _pick(nested, ["password", "pass", "pwd"])
    u = (username or "").strip()
    pw = (password or "")

    if not u or not pw:
        raise HTTPException(status_code=400, detail="Missing username or password")
    if not verify_user_password(u, pw):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    tok = create_token(u, ttl_days=7)
    return {"access_token": tok, "token_type": "bearer"}

@router.get("/me")
def me(username: str = Depends(_current_username)):
    user = get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # 合并业务 JSON（课程/支付/通知等）
    bundle = load_user(username)
    return {
        "username": user["username"],
        "email": user.get("email") or "",
        "display_name": user.get("display_name") or user["username"],
        "created_at": user.get("created_at"),
        "active": user.get("active", True),
        **{k: v for k, v in bundle.items() if k not in ("username",)}
    }

class ProfileIn(BaseModel):
    display_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None  # 'YYYY-MM-DD'
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None

@router.put("/me")
def update_me(payload: ProfileIn, username: str = Depends(_current_username)):
    body = {k: v for k, v in payload.dict().items() if v is not None}

    # 账号存储（可选）
    try:
        auth_update_user(username, body)
    except Exception:
        pass

    # 用户 JSON：写入 profile + 顶层镜像
    bundle = update_user_profile(username, body)

    # 账户信息合并返回
    user = get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "username": user["username"],
        "display_name": bundle.get("display_name") or user.get("display_name") or user["username"],
        "first_name": bundle.get("first_name", ""),
        "last_name": bundle.get("last_name", ""),
        "date_of_birth": bundle.get("date_of_birth"),
        "email": bundle.get("email") or user.get("email") or "",
        "phone": bundle.get("phone", ""),
        "country": bundle.get("country", ""),
        "city": bundle.get("city", ""),
        **{k: v for k, v in bundle.items() if k not in ("username",)}
    }
@router.post("/logout")
def logout(username: str = Depends(_current_username), authorization: Optional[str] = Header(None)):
    # 尝试从 Bearer token 里吊销
    parts = (authorization or "").split(None, 1)
    token = parts[1].strip() if len(parts) == 2 else None
    if token:
        try:
            revoke_token(token)
        except Exception:
            pass
    return {"ok": True}
