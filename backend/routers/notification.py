"""Account-scoped notification inbox, payment reminders and local support receipts."""
import json
from datetime import datetime, time, timedelta, timezone
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, ValidationError

from backend.config import require_dev_mode
from backend.storage.auth_store import current_username_from_headers
from backend.storage.json_store import edit_user, load_user, reset_user

router = APIRouter(prefix="/notification", tags=["notification"])


def current_username(
    x_user_id: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> str:
    try:
        return current_username_from_headers(x_user_id, authorization)
    except Exception:
        raise HTTPException(status_code=401, detail="Unauthorized")


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _parse_iso(value: Any, *, end_of_day: bool = False) -> Optional[datetime]:
    """Read old ISO values, including date-only and naive timestamps, in UTC."""
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if end_of_day and len(value) == 10:
        dt = datetime.combine(dt.date(), time.max)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _sort_notifications(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(
        items,
        key=lambda n: (
            _parse_iso(n.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc),
            n.get("id", 0),
        ),
        reverse=True,
    )


def _allocate_id(data: Dict[str, Any], list_key: str, counter_key: str) -> int:
    highest = max((x["id"] for x in data.get(list_key, [])), default=0)
    next_id = max(highest + 1, data.get(counter_key, 1))
    data[counter_key] = next_id + 1
    return next_id


def _add_notification(data: Dict[str, Any], title: str, kind: str, meta: Dict[str, Any]) -> Dict[str, Any]:
    item = {
        "id": _allocate_id(data, "notifications", "next_notification_id"),
        "title": title,
        "type": kind,
        "created_at": _now().isoformat(),
        "read": False,
        "meta": meta,
    }
    data.setdefault("notifications", []).append(item)
    return item


class NotificationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    type: str = Field(default="other", min_length=1, max_length=40)
    meta: Dict[str, Any] = Field(default_factory=dict)


class ReadChange(BaseModel):
    id: StrictInt = Field(gt=0)
    read: StrictBool = True


class SupportInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=2000)
    category: Literal["course", "payment", "credentials", "technical", "other"] = "other"
    course_code: Optional[str] = Field(default=None, max_length=30)


@router.post("/dev/seed", dependencies=[Depends(require_dev_mode)])
def dev_seed(username: str = Depends(current_username)):
    data = reset_user(username)
    return {"ok": True, "username": username, "count": len(data["notifications"])}


@router.get("/", response_model=List[Dict[str, Any]])
def list_all(username: str = Depends(current_username)):
    return _sort_notifications(load_user(username).get("notifications", []))


@router.get("/unread", response_model=List[Dict[str, Any]])
def list_unread(username: str = Depends(current_username)):
    return [n for n in list_all(username) if not n.get("read")]


@router.get("/inbox")
def inbox(
    state: Literal["all", "unread", "read"] = "all",
    kind: Optional[str] = Query(None, max_length=40),
    q: str = Query("", max_length=200),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    username: str = Depends(current_username),
):
    """Return one server-filtered page and counts for the complete inbox."""
    notifications = list_all(username)
    unread = sum(not n.get("read") for n in notifications)
    needle = q.strip().casefold()
    filtered = []
    for item in notifications:
        if state != "all" and bool(item.get("read")) != (state == "read"):
            continue
        item_type = str(item.get("type") or "other")
        if kind and item_type.casefold() != kind.strip().casefold():
            continue
        meta = item.get("meta") if isinstance(item.get("meta"), dict) else {}
        searchable = " ".join((str(item.get("title", "")), str(item_type), str(meta.get("course_code", ""))))
        if needle and needle not in searchable.casefold():
            continue
        filtered.append(item)
    return {
        "items": filtered[offset:offset + limit],
        "total": len(filtered),
        "offset": offset,
        "limit": limit,
        "counts": {"all": len(notifications), "unread": unread, "read": len(notifications) - unread},
        "types": sorted({str(n.get("type") or "other") for n in notifications}),
    }


@router.post("/create", response_model=Dict[str, Any])
def create_notification(payload: NotificationCreate, username: str = Depends(current_username)):
    if len(json.dumps(payload.meta, ensure_ascii=False)) > 4000:
        raise HTTPException(status_code=422, detail="Notification metadata is too long")
    with edit_user(username) as data:
        return _add_notification(data, payload.title, payload.type.lower(), payload.meta)


@router.post("/mark-read")
def mark_read(payload: ReadChange, username: str = Depends(current_username)):
    """Set explicit read state. Existing callers omitting read still mark as read."""
    with edit_user(username) as data:
        for n in data.get("notifications", []):
            if n["id"] == payload.id:
                n["read"] = payload.read
                return {"ok": True, "id": payload.id, "read": payload.read}
        raise HTTPException(status_code=404, detail="Notification not found")


@router.post("/mark-all-read")
def mark_all_read(username: str = Depends(current_username)):
    with edit_user(username) as data:
        changed = 0
        for n in data.get("notifications", []):
            if not n.get("read"):
                n["read"] = True
                changed += 1
        return {"ok": True, "count": changed}


@router.delete("/{notif_id}")
def delete_notification(notif_id: int, username: str = Depends(current_username)):
    with edit_user(username) as data:
        items = data.get("notifications", [])
        remaining = [n for n in items if n["id"] != notif_id]
        if len(items) == len(remaining):
            raise HTTPException(status_code=404, detail="Notification not found")
        # Do not reuse a deleted identifier, even for legacy data with no counter.
        data["next_notification_id"] = max(
            data.get("next_notification_id", 1), max(n["id"] for n in items) + 1
        )
        data["notifications"] = remaining
        return {"ok": True}


@router.get("/recent")
def recent_alerts(days: int = Query(7, ge=1, le=30), username: str = Depends(current_username)):
    cutoff = _now() - timedelta(days=days)
    return [
        n for n in list_all(username)
        if (created := _parse_iso(n.get("created_at"))) and created >= cutoff
    ]


def _payment_deadlines(username: str, days: int, *, include_overdue: bool):
    now = _now()
    future = now + timedelta(days=days)
    items = []
    for p in load_user(username).get("payments", []):
        if p.get("status") != "Pending":
            continue
        due = _parse_iso(p.get("due_date"), end_of_day=True)
        if due is None or due > future or (due < now and not include_overdue):
            continue
        items.append({
            "payment_id": p["id"],
            "course_code": p.get("course_code"),
            "amount": p.get("amount"),
            "currency": p.get("currency", "AUD"),
            "due_date": p["due_date"],
            "due_at": due.isoformat(),
            "status": "overdue" if due < now else "upcoming",
            "description": p.get("description", ""),
            "payment_method": p.get("payment_method", ""),
        })
    return sorted(items, key=lambda n: n["due_at"])


@router.get("/upcoming-deadlines")
def upcoming_deadlines(days: int = Query(14, ge=1, le=60), username: str = Depends(current_username)):
    return _payment_deadlines(username, days, include_overdue=False)


@router.get("/deadlines")
def deadlines(days: int = Query(14, ge=1, le=60), username: str = Depends(current_username)):
    """Pending payment deadlines, oldest overdue first, then upcoming."""
    return _payment_deadlines(username, days, include_overdue=True)


@router.get("/support/history")
def support_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    username: str = Depends(current_username),
):
    items = _sort_notifications(load_user(username).get("support_requests", []))
    return {"items": items[offset:offset + limit], "total": len(items), "limit": limit, "offset": offset}


@router.post("/feedback")
async def feedback(request: Request, username: str = Depends(current_username)):
    """Record a local support receipt, not an external ticket or dispatch."""
    content_type = request.headers.get("content-type", "").lower()
    try:
        if "application/json" in content_type:
            payload = await request.json()
        elif "form-urlencoded" in content_type or "multipart/form-data" in content_type:
            payload = dict(await request.form())
        else:
            raise ValueError("unsupported format")
        if not isinstance(payload, dict):
            raise ValueError("not an object")
        record = SupportInput.model_validate({
            "message": payload.get("message", payload.get("feedback")),
            "category": payload.get("category", "other"),
            "course_code": payload.get("course_code") or None,
        })
    except (ValueError, ValidationError):
        raise HTTPException(status_code=422, detail="Enter 1–2000 characters and a valid support category")

    with edit_user(username) as data:
        course_code = record.course_code.upper() if record.course_code else None
        if course_code and not any(c.get("course_code", "").upper() == course_code for c in data.get("courses", [])):
            raise HTTPException(status_code=422, detail="Choose a course in your account")
        receipt = {
            "id": _allocate_id(data, "support_requests", "next_support_id"),
            "message": record.message,
            "category": record.category,
            "course_code": course_code,
            "created_at": _now().isoformat(),
            "status": "recorded",
        }
        data.setdefault("support_requests", []).append(receipt)
        notification = _add_notification(
            data, f"Support request #{receipt['id']} recorded", "feedback",
            {"support_id": receipt["id"], "course_code": course_code},
        )
        return {
            "ok": True,
            "id": notification["id"],
            "receipt": receipt,
            "message": f"Request #{receipt['id']} recorded in your account.",
        }
