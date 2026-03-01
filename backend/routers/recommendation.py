# backend/routers/recommendation.py
from fastapi import APIRouter, Depends, Header, HTTPException
from typing import Optional, List, Dict, Any
from backend.storage.json_store import load_user
from backend.datasets.catalog import MASTER_COMP

router = APIRouter(prefix="/recommendation", tags=["recommendation"])

from backend.storage.auth_store import current_username_from_headers

def current_username(
    x_user_id: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> str:
    try:
        return current_username_from_headers(x_user_id, authorization)
    except Exception:
        raise HTTPException(status_code=401, detail="Unauthorized")

@router.get("/", response_model=List[Dict[str, Any]])
def recommend(username: str = Depends(current_username)) -> List[Dict[str, Any]]:
    """简易推荐：挑未选课程的前 6 门作为推荐。"""
    data = load_user(username) or {}
    taken = {c.get("course_code") for c in data.get("courses", [])}
    items = []
    for c in MASTER_COMP:
        if c["course_code"] in taken:
            continue
        items.append({
            "code": c["course_code"],
            "name": c["course_name"],
            "title": c["course_name"],
            "subtitle": c.get("desc", "")[:120],
            "description": c.get("desc", ""),
            "image": c.get("image", None), 
        })
        if len(items) >= 6:
            break
    return items
