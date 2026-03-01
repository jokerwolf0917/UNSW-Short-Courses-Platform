from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List
from threading import RLock

from backend.datasets.catalog import MASTER_COMP, UOC_DEFAULT, COURSE_BASE_FEE
from backend.datasets.utils import rotate_for_user, stable_mark, stable_fee_bump, iso_now, iso_days_from_now

_BASE = Path(__file__).resolve().parents[1]  # .../backend
DATA_ROOT = _BASE / "static" / "data" / "users"
DATA_ROOT.mkdir(parents=True, exist_ok=True)

_LOCK = RLock()  # 简单进程内锁

def _user_file(username: str) -> Path:
    safe = "".join(ch for ch in username if ch.isalnum() or ch in "-_@.")
    return DATA_ROOT / f"{safe}.json"

def _default_for_user(username: str) -> Dict[str, Any]:
    # 课程：旋转后取前 6
    rotated = rotate_for_user(username, MASTER_COMP)
    courses = []
    for i, c in enumerate(rotated[:6]):
        item = {
            "course_name": c["course_name"],
            "course_code": c["course_code"],
            "status": c["status"],
            "units_of_credit": UOC_DEFAULT,
            "term_registered": c["term_registered"],
            "mark": None,
        }
        if c["status"] == "Complete":
            item["mark"] = stable_mark(username, i)
        courses.append(item)

    # 支付：取前 4 门课生成账单；Pending 的给未来 7~14 天到期
    payments: List[Dict[str, Any]] = []
    now = iso_now()
    for i, c in enumerate(rotated[:4], start=1):
        code = c["course_code"]; name = c["course_name"]
        base = COURSE_BASE_FEE.get(code, 1500.0)
        amount = round(base + stable_fee_bump(username, code, 40), 2)
        status = ["Completed", "Pending", "Completed", "Failed"][i % 4] if i <= 4 else "Pending"
        due_date = iso_days_from_now(7 + (i % 8)) if status == "Pending" else None
        payments.append({
            "id": i,
            "amount": amount,
            "currency": "AUD",
            "status": status,
            "payment_method": ["Credit Card", "PayPal", "Bank Transfer"][i % 3],
            "description": f"UNSW Short Course - {code} {name}",
            "created_at": now,
            "due_date": due_date,
            "course_code": code,
        })

    notifications = [
        {"id": 1, "title": "System update tonight at 23:00", "type": "system", "created_at": iso_days_from_now(-2), "read": False, "meta": {}},
        {"id": 2, "title": f"New materials in {courses[2]['course_code']}", "type": "course", "created_at": iso_days_from_now(-1), "read": False, "meta": {"course_code": courses[2]["course_code"]}},
        {"id": 3, "title": f"Payment received for {payments[0]['course_code']}", "type": "payment", "created_at": iso_days_from_now(-5), "read": True, "meta": {"course_code": payments[0]["course_code"], "amount": payments[0]["amount"]}},
        {"id": 4, "title": "Your weekly progress report is ready", "type": "progress", "created_at": iso_days_from_now(-6), "read": True, "meta": {}},
    ]

    return {
        "username": username,
        "version": 1,
        "courses": courses,
        "payments": payments,
        "notifications": notifications,
        # 可扩展字段：profile / credentials / settings ...
    }

def load_user(username: str) -> Dict[str, Any]:
    fp = _user_file(username)
    with _LOCK:
        if not fp.exists():
            data = _default_for_user(username)
            fp.write_text(json.dumps(data, indent=2))
            return data
        return json.loads(fp.read_text())

def save_user(username: str, data: Dict[str, Any]) -> None:
    fp = _user_file(username)
    with _LOCK:
        fp.write_text(json.dumps(data, indent=2))

def reset_user(username: str) -> Dict[str, Any]:
    data = _default_for_user(username)
    save_user(username, data)
    return data

PROFILE_KEYS = [
    "display_name", "first_name", "last_name", "date_of_birth",
    "email", "phone", "country", "city"
]

def update_user_profile(username: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    """把 patch 写入 users/<username>.json 的 profile，同时把常用字段镜像到顶层。"""
    bundle = load_user(username) or {}
    profile = bundle.get("profile", {})
    for k, v in patch.items():
        if v is None:
            continue
        profile[k] = v
    bundle["profile"] = profile
    # 镜像常用字段
    for k in PROFILE_KEYS:
        if k in profile:
            bundle[k] = profile[k]
    save_user(username, bundle)
    return bundle
