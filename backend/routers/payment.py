from fastapi import APIRouter, HTTPException, Header, Depends, Body
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime
from backend.storage.json_store import load_user, save_user, reset_user

router = APIRouter(prefix="/payment", tags=["payment"])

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


ALLOWED_STATUSES = {"Pending", "Completed", "Failed"}
FINAL_STATUSES = {"Completed", "Failed"}

class PaymentIn(BaseModel):
    amount: float
    currency: str = "AUD"
    status: str
    payment_method: str
    description: str = ""
    due_date: Optional[str] = None
    course_code: Optional[str] = ""

class PaymentOut(PaymentIn):
    id: int
    created_at: str

def _norm_status(s: str) -> str:
    return (s or "").strip().title()

def _next_id(lst): return (max([x["id"] for x in lst]) + 1) if lst else 1

@router.post("/dev/seed", dependencies=[Depends(require_dev_mode)])
def dev_seed(username: str = Depends(current_username)):
    data = reset_user(username)
    return {"ok": True, "username": username, "count": len(data["payments"])}

@router.get("", response_model=List[PaymentOut])
def list_all(username: str = Depends(current_username)):
    return load_user(username)["payments"]

@router.get("/{payment_id}", response_model=PaymentOut)
def get_one(payment_id: int, username: str = Depends(current_username)):
    for p in load_user(username)["payments"]:
        if p["id"] == payment_id:
            return p
    raise HTTPException(status_code=404, detail="Payment not found")

@router.get("/status/{status}", response_model=List[PaymentOut])
def list_by_status(status: str, username: str = Depends(current_username)):
    s = _norm_status(status)
    return [p for p in load_user(username)["payments"] if p["status"].lower() == s.lower()]

@router.get("/method/{method}", response_model=List[PaymentOut])
def list_by_method(method: str, username: str = Depends(current_username)):
    m = method.lower()
    return [p for p in load_user(username)["payments"] if p["payment_method"].lower() == m]

@router.post("", response_model=PaymentOut)
def create_payment(payload: PaymentIn, username: str = Depends(current_username)):
    s = _norm_status(payload.status)
    if s not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status: {s}")
    data = load_user(username)
    payments = data["payments"]
    rec = {**payload.dict(), "status": s, "id": _next_id(payments), "created_at": datetime.utcnow().replace(microsecond=0).isoformat()+"Z"}
    payments.append(rec)
    save_user(username, data)
    return rec

def _apply_transition(cur: str, new_s: str) -> str:
    if new_s not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status: {new_s}")
    if cur in FINAL_STATUSES:
        if cur == new_s: return cur
        raise HTTPException(status_code=409, detail=f"Payment already {cur}, cannot change")
    if cur == "Pending" and new_s in {"Completed", "Failed"}:
        return new_s
    raise HTTPException(status_code=400, detail=f"Invalid transition: {cur} → {new_s}")

@router.put("/{payment_id}/status", response_model=PaymentOut)
def update_status(payment_id: int, status: Optional[str] = None, payload: Optional[Dict[str, Any]] = Body(None), username: str = Depends(current_username)):
    new_s = status or (payload or {}).get("status") or (payload or {}).get("newStatus") or (payload or {}).get("state")
    if not new_s:
        raise HTTPException(status_code=400, detail="Missing 'status'")
    new_s = _norm_status(new_s)
    data = load_user(username)
    for p in data["payments"]:
        if p["id"] == payment_id:
            p["status"] = _apply_transition(p["status"], new_s)
            save_user(username, data)
            return p
    raise HTTPException(status_code=404, detail="Payment not found")

@router.delete("/{payment_id}")
def delete_payment(payment_id: int, username: str = Depends(current_username)):
    data = load_user(username)
    before = len(data["payments"])
    data["payments"] = [p for p in data["payments"] if p["id"] != payment_id]
    if len(data["payments"]) == before:
        raise HTTPException(status_code=404, detail="Payment not found")
    save_user(username, data)
    return {"ok": True}

@router.get("/summary/stats")
def summary_stats(username: str = Depends(current_username)):
    payments = load_user(username)["payments"]
    total = len(payments)
    completed = sum(1 for p in payments if p["status"] == "Completed")
    pending = sum(1 for p in payments if p["status"] == "Pending")
    failed = sum(1 for p in payments if p["status"] == "Failed")
    total_amount = round(sum(p["amount"] for p in payments if p["status"] == "Completed"), 2)
    pending_amount = round(sum(p["amount"] for p in payments if p["status"] == "Pending"), 2)
    return {
        "total_payments": total,
        "completed_payments": completed,
        "pending_payments": pending,
        "failed_payments": failed,
        "refunded_payments": 0,
        "total_amount_paid": total_amount,
        "pending_amount": pending_amount,
        "success_rate": (completed / total * 100) if total > 0 else 0.0,
    }
