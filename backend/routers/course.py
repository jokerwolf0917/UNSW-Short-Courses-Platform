from fastapi import APIRouter, HTTPException, Header, Depends, Body
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from backend.storage.json_store import load_user, edit_user, reset_user

router = APIRouter(prefix="/course", tags=["course"])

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


class Course(BaseModel):
    course_name: str
    course_code: str
    mark: Optional[str]
    status: str
    units_of_credit: int
    term_registered: str

@router.post("/dev/seed", dependencies=[Depends(require_dev_mode)])
def dev_seed(username: str = Depends(current_username)):
    data = reset_user(username)
    return {"ok": True, "username": username, "count": len(data["courses"])}

@router.get("", response_model=List[Course])
def list_courses(username: str = Depends(current_username)):
    return load_user(username)["courses"]

@router.get("/{course_code}", response_model=Course)
def get_course(course_code: str, username: str = Depends(current_username)):
    data = load_user(username)
    for c in data["courses"]:
        if c["course_code"].upper() == course_code.upper():
            return c
    raise HTTPException(status_code=404, detail="Course not found")

@router.get("/status/{status}", response_model=List[Course])
def by_status(status: str, username: str = Depends(current_username)):
    s = status.lower()
    return [c for c in load_user(username)["courses"] if c["status"].lower() == s]

@router.post("", response_model=Course)
def add_course(course: Course, username: str = Depends(current_username)):
    with edit_user(username) as data:
        courses = data["courses"]
        if any(c["course_code"].upper() == course.course_code.upper() for c in courses):
            raise HTTPException(status_code=400, detail="Course already exists")
        item = course.dict()
        courses.append(item)
        return item


@router.put("/{course_code}", response_model=Course)
def update_course(course_code: str, payload: Dict[str, Any] = Body(...), username: str = Depends(current_username)):
    with edit_user(username) as data:
        for c in data["courses"]:
            if c["course_code"].upper() == course_code.upper():
                for k in ["course_name", "mark", "status", "units_of_credit", "term_registered"]:
                    if k in payload:
                        c[k] = payload[k]
                return c
        raise HTTPException(status_code=404, detail="Course not found")
