from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import cors_origins
from backend.database import init_db

from backend.routers import user, course, notification, payment, credentials
from backend.routers import progress, recommendation

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="UNSW Short Courses Learner Dashboard", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],   # ★ 让前端能读到文件名
)

# Static data and credential files are private. Serve PDFs only via the
# authenticated credentials router; never mount the storage directory.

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


