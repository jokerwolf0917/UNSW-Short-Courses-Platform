# backend/storage/auth_store.py
from __future__ import annotations
import json, os, secrets, hashlib
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from backend.config import dev_auth_enabled

_BASE = Path(__file__).resolve().parents[1]
AUTH_DIR = _BASE / "static" / "data" / "auth"
AUTH_DIR.mkdir(parents=True, exist_ok=True)
USERS_FILE = AUTH_DIR / "users.json"
TOKENS_FILE = AUTH_DIR / "tokens.json"

def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)

def _iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat()

def _parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

def _load_json(p: Path) -> Dict[str, Any]:
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}

def _save_json(p: Path, obj: Dict[str, Any]) -> None:
    p.write_text(json.dumps(obj, indent=2))

# ---- password hashing ----
_ITER = 200_000
def _hash_password(password: str, salt: Optional[bytes] = None) -> Dict[str, Any]:
    if salt is None:
        salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITER)
    return {"salt": salt.hex(), "hash": dk.hex(), "iters": _ITER, "alg": "pbkdf2-sha256"}

def _verify_password(password: str, stored: Dict[str, Any]) -> bool:
    salt = bytes.fromhex(stored["salt"])
    iters = int(stored.get("iters", _ITER))
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
    return secrets.compare_digest(dk.hex(), stored["hash"])

# ---- users ----
def is_valid_username(username: str) -> bool:
    # Match the safe characters used by JSON storage and credential directories.
    return 3 <= len(username) <= 64 and any(ch.isalnum() for ch in username) and all(
        ch.isalnum() or ch in "-_@." for ch in username
    )


def register_user(username: str, password: str, email: Optional[str] = None) -> None:
    if not is_valid_username(username):
        raise ValueError("Invalid username")
    users = _load_json(USERS_FILE)
    if username in users:
        raise ValueError("User already exists")
    users[username] = {
        "username": username,
        "email": email or "",
        "display_name": username,
        "password": _hash_password(password),
        "created_at": _iso(_utcnow()),
        "active": True,
    }
    _save_json(USERS_FILE, users)

def get_user(username: str) -> Optional[Dict[str, Any]]:
    users = _load_json(USERS_FILE)
    u = users.get(username)
    if not u or not u.get("active", True):
        return None
    return u

def update_user(username: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    users = _load_json(USERS_FILE)
    if username not in users or not users[username].get("active", True):
        raise ValueError("User not found")
    for k in ["email", "display_name"]:
        if k in fields and isinstance(fields[k], str):
            users[username][k] = fields[k]
    _save_json(USERS_FILE, users)
    return users[username]

def user_exists(username: str) -> bool:
    users = _load_json(USERS_FILE)
    return username in users and users[username].get("active", True)

def verify_user_password(username: str, password: str) -> bool:
    users = _load_json(USERS_FILE)
    u = users.get(username)
    if not u or not u.get("active", True):
        return False
    return _verify_password(password, u["password"])

# ---- tokens ----
def create_token(username: str, ttl_days: int = 7) -> str:
    tokens = _load_json(TOKENS_FILE)
    token = secrets.token_hex(32)
    exp = _utcnow() + timedelta(days=ttl_days)
    tokens[token] = {
        "username": username,
        "issued_at": _iso(_utcnow()),
        "expires_at": _iso(exp),
        "active": True,
    }
    _save_json(TOKENS_FILE, tokens)
    return token

def get_username_from_token(token: str) -> Optional[str]:
    tokens = _load_json(TOKENS_FILE)
    info = tokens.get(token)
    if not info or not info.get("active", True):
        return None
    try:
        if _utcnow() > _parse_iso(info["expires_at"]):
            return None
    except Exception:
        return None
    return info["username"]

def revoke_token(token: str) -> None:
    tokens = _load_json(TOKENS_FILE)
    if token in tokens:
        tokens[token]["active"] = False
        _save_json(TOKENS_FILE, tokens)

def current_username_from_headers(x_user_id: Optional[str], authorization: Optional[str]) -> str:
    username = None
    if authorization:
        parts = authorization.split(None, 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise ValueError("Unauthorized")
        token = parts[1].strip()
        if token.startswith("devtoken:"):
            if dev_auth_enabled():
                username = token.split("devtoken:", 1)[1]
        else:
            username = get_username_from_token(token)
    elif x_user_id and dev_auth_enabled():
        username = x_user_id

    # An invalid or expired bearer token never falls back to a dev header.
    if username and is_valid_username(username) and user_exists(username):
        return username
    raise ValueError("Unauthorized")
