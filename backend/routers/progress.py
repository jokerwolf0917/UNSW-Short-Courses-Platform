# backend/routers/progress.py
from fastapi import APIRouter, Header, Depends, HTTPException
from typing import Optional, Dict, Any, List
from statistics import mean
from datetime import datetime, timezone, timedelta

from backend.storage.json_store import load_user
from backend.storage.auth_store import current_username_from_headers

router = APIRouter(prefix="/progress", tags=["progress"])

def current_username(x_user_id: Optional[str] = Header(None),
                     authorization: Optional[str] = Header(None)) -> str:
    try:
        return current_username_from_headers(x_user_id, authorization)
    except Exception:
        raise HTTPException(status_code=401, detail="Unauthorized")

PROGRESS_MAP = {
    "Complete": 100,
    "In progress": 60,
    "Enrolled": 10,
    "Not started": 0,
}

def _to_dt(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None

def _to_float(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v))
    except Exception:
        return None

def _norm_course(it: Dict[str, Any]) -> Dict[str, Any]:
    code = str(it.get("course_code") or it.get("code") or "").strip()
    name = str(it.get("course_name") or it.get("name") or "").strip()
    status = str(it.get("status") or "").strip()  # Complete/In progress/Enrolled/Not started
    term = str(it.get("term_registered") or it.get("term") or it.get("session") or "").strip()
    uoc = it.get("units_of_credit") or it.get("uoc") or 0
    mark = _to_float(it.get("mark"))

    progress = it.get("progress")
    if progress is None:
        progress = PROGRESS_MAP.get(status, 0)
    try:
        progress = int(round(float(progress)))
    except Exception:
        progress = 0

    return {
        "code": code or "N/A",
        "name": name or "Course",
        "status": status or ("Complete" if progress >= 100 else "In progress" if progress > 0 else "Not started"),
        "term": term,
        "units_of_credit": int(uoc) if str(uoc).isdigit() else 0,
        "mark": mark,
        "progress": max(0, min(100, progress)),
    }

@router.get("/summary")
def summary(username: str = Depends(current_username)) -> Dict[str, Any]:
    data = load_user(username) or {}
    courses = [_norm_course(c) for c in data.get("courses", [])]
    notifications = data.get("notifications", [])
    payments = data.get("payments", [])

    total = len(courses)
    completed = [c for c in courses if c["status"] == "Complete"]
    in_prog  = [c for c in courses if c["status"] == "In progress"]
    enrolled = [c for c in courses if c["status"] == "Enrolled"]
    not_start= [c for c in courses if c["status"] == "Not started"]

    overall = round(sum(c["progress"] for c in courses)/total, 1) if total else 0.0
    uoc_completed = sum(c["units_of_credit"] for c in completed)
    marks = [c["mark"] for c in completed if c["mark"] is not None]
    avg_mark = round(mean(marks), 1) if marks else None

    now = datetime.now(timezone.utc)
    recent_cut = now - timedelta(days=7)
    recent_alerts = sum(1 for n in notifications if _to_dt(n.get("created_at")) and _to_dt(n["created_at"]) >= recent_cut)

    upcoming_cut = now + timedelta(days=14)
    upcoming_deadlines = 0
    for p in payments:
        if p.get("status") != "Pending":
            continue
        due = _to_dt(p.get("due_date"))
        if due and now <= due <= upcoming_cut:
            upcoming_deadlines += 1

    return {
        "overall_progress": overall,
        "total_courses": total,
        "completed_courses": len(completed),
        "in_progress_courses": len(in_prog),
        "enrolled_courses": len(enrolled),
        "not_started_courses": len(not_start),
        "uoc_completed": uoc_completed,
        "avg_mark": avg_mark,
        "recent_alerts_count": recent_alerts,
        "upcoming_deadlines_count": upcoming_deadlines,
    }

@router.get("/courses")
def courses(username: str = Depends(current_username)) -> List[Dict[str, Any]]:
    data = load_user(username) or {}
    return [_norm_course(c) for c in data.get("courses", [])]

@router.get("/tiles")
def tiles(username: str = Depends(current_username)) -> List[Dict[str, Any]]:
    s = summary(username)
    items = [
        {"key":"overall","title":"Overall Progress","value":s["overall_progress"],"suffix":"%"},
        {"key":"active","title":"Active","value":s["in_progress_courses"]+s["enrolled_courses"]},
        {"key":"completed","title":"Completed","value":s["completed_courses"]},
        {"key":"uoc","title":"UoC Completed","value":s["uoc_completed"],"suffix":"UoC"},
        {"key":"deadlines","title":"Upcoming Deadlines (14d)","value":s["upcoming_deadlines_count"]},
    ]
    if s["avg_mark"] is not None:
        items.append({"key":"avgmark","title":"Average Mark","value":s["avg_mark"]})
    return items
