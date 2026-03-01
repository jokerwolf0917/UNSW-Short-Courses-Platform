from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.routers import user, course, notification, payment, credentials
from backend.routers import progress, recommendation

app = FastAPI(title="UNSW Short Courses Learner Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # 本地联调先放开；部署再收紧
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],   # ★ 让前端能读到文件名
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(user.router)
app.include_router(course.router)
app.include_router(notification.router)
app.include_router(payment.router)
app.include_router(credentials.router,     prefix="/credentials",    tags=["credentials"])
app.include_router(progress.router)
app.include_router(recommendation.router)

@app.get("/")
def read_root():
    return {"message": "Backend running successfully"}

@app.get("/health")
def health():
    return {"ok": True}


