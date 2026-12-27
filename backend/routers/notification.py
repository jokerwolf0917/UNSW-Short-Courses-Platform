from fastapi import APIRouter, HTTPException, Header, Depends, Form, Body, Query, Request
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, timezone
from backend.storage.json_store import load_user, save_user, reset_user

router = APIRouter(prefix="/notification", tags=["notification"])

from backend.config import require_dev_mode
from backend.storage.auth_store import current_username_from_headers

def current_username(
    x_user_id: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> str:
    try:
        return current_username_from_headers(x_user_id, authorization)
    except Exception:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="Unauthorized")


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)

def _to_iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat()

def _next_id(lst): return (max([x["id"] for x in lst]) + 1) if lst else 1

@router.post("/dev/seed", dependencies=[Depends(require_dev_mode)])
def dev_seed(username: str = Depends(current_username)):
    data = reset_user(username)
    return {"ok": True, "username": username, "count": len(data["notifications"])}

@router.get("/", response_model=List[Dict[str, Any]])
def list_all(username: str = Depends(current_username)):
    data = load_user(username)["notifications"]
    return sorted(data, key=lambda x: x["created_at"], reverse=True)

@router.get("/unread", response_model=List[Dict[str, Any]])
def list_unread(username: str = Depends(current_username)):
    data = [n for n in load_user(username)["notifications"] if not n.get("read")]
    return sorted(data, key=lambda x: x["created_at"], reverse=True)

@router.post("/create", response_model=Dict[str, Any])
def create_notification(payload: Dict[str, Any] = Body(...), username: str = Depends(current_username)):
    title = (payload.get("title") or "").strip()
    ntype = (payload.get("type") or "other").strip()
    meta = payload.get("meta") or {}
    if not title:
        raise HTTPException(status_code=400, detail="Missing 'title'")
    data = load_user(username)
    item = {"id": _next_id(data["notifications"]), "title": title, "type": ntype, "created_at": _to_iso(_now()), "read": False, "meta": meta}
    data["notifications"].append(item)
    save_user(username, data)
    return item

@router.post("/mark-read")
def mark_read(payload: Dict[str, Any] = Body(...), username: str = Depends(current_username)):
    nid = payload.get("id")
    if not isinstance(nid, int):
        raise HTTPException(status_code=400, detail="Missing 'id'")
    data = load_user(username)
    for n in data["notifications"]:
        if n["id"] == nid:
            n["read"] = True
            save_user(username, data)
            return {"ok": True}
    raise HTTPException(status_code=404, detail="Notification not found")

@router.post("/mark-all-read")
def mark_all_read(username: str = Depends(current_username)):
    data = load_user(username)
    for n in data["notifications"]:
        n["read"] = True
    save_user(username, data)
    return {"ok": True, "count": len(data["notifications"])}

@router.delete("/{notif_id}")
def delete_notification(notif_id: int, username: str = Depends(current_username)):
    data = load_user(username)
    before = len(data["notifications"])
    data["notifications"] = [n for n in data["notifications"] if n["id"] != notif_id]
    if len(data["notifications"]) == before:
        raise HTTPException(status_code=404, detail="Notification not found")
    save_user(username, data)
    return {"ok": True}

# ======= 新增：Recent Alerts / Upcoming Deadlines（账号独立、由真实数据推导） =======

@router.get("/recent")
def recent_alerts(days: int = Query(7, ge=1, le=30), username: str = Depends(current_username)):
    """最近N天内的通知（降序）"""
    cutoff = _now() - timedelta(days=days)
    notifs = load_user(username)["notifications"]
    def parse_iso(s: str) -> datetime:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    recent = [n for n in notifs if parse_iso(n["created_at"]) >= cutoff]
    return sorted(recent, key=lambda x: x["created_at"], reverse=True)

@router.get("/upcoming-deadlines")
def upcoming_deadlines(days: int = Query(14, ge=1, le=60), username: str = Depends(current_username)):
    """
    从该账号的 Pending payments 里挑出 due_date 在未来 N 天内的项目。
    返回: [{payment_id, course_code, amount, due_date, description}]
    """
    data = load_user(username)
    def parse_iso(s: str) -> datetime:
        return datetime.fromisoformat((s or "").replace("Z", "+00:00"))
    now = _now()
    future = now + timedelta(days=days)
    items = []
    for p in data["payments"]:
        if p["status"] != "Pending" or not p.get("due_date"):
            continue
        due = parse_iso(p["due_date"])
        if now <= due <= future:
            items.append({
                "payment_id": p["id"],
                "course_code": p.get("course_code"),
                "amount": p.get("amount"),
                "currency": p.get("currency", "AUD"),
                "due_date": p["due_date"],
                "description": p.get("description", ""),
                "payment_method": p.get("payment_method", ""),
            })
    items.sort(key=lambda x: x["due_date"])
    return items

@router.post("/feedback")
async def feedback(request: Request, username: str = Depends(current_username)):
    """
    接受任意提交方式：
    - JSON: {"message": "...", "course_code": "..."}
    - 表单: message=...
    - 空提交也不报错
    """
    payload: Dict[str, Any] = {}
    # 优先尝试 JSON
    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            payload = {}
    except Exception:
        # 尝试表单
        try:
            form = await request.form()
            payload = dict(form)
        except Exception:
            payload = {}

    bundle = load_user(username) or {}
    lst: List[Dict[str, Any]] = bundle.get("notifications", [])
    nid = (max([n.get("id", 0) for n in lst]) + 1) if lst else 1
    item = {
        "id": nid,
        "title": payload.get("title") or "Feedback received",
        "type": "feedback",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "read": False,
        "meta": payload,
    }
    lst.insert(0, item)
    bundle["notifications"] = lst
    save_user(username, bundle)
    return {"ok": True, "id": nid}