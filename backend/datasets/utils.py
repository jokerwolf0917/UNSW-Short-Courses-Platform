import hashlib
from datetime import datetime, timedelta, timezone

def rotate_for_user(username: str, arr):
    if not arr:
        return arr
    h = int(hashlib.sha256(username.encode()).hexdigest()[:2], 16)
    k = h % len(arr)
    return arr[k:] + arr[:k]

def stable_mark(username: str, index: int) -> str:
    hh = int(hashlib.sha256(f"{username}:{index}".encode()).hexdigest()[:2], 16)
    return str(70 + (hh % 16))  # 70~85

def stable_fee_bump(username: str, key: str, spread: int = 40) -> int:
    h = hashlib.sha256(f"{username}:{key}".encode()).hexdigest()
    v = int(h[:2], 16) % (2 * spread + 1)
    return v - spread

def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

def iso_days_from_now(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat()
