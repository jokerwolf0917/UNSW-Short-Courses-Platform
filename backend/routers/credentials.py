from fastapi import APIRouter, Depends, HTTPException, Header, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
import os

from backend.database import get_db
from backend import models
from backend.schemas import CredentialOut
from typing import List, Optional, Dict, Any

router = APIRouter()
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

# --- auth shim: read username from header X-User-Id (frontend sets it) ---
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

def _user_dir(username: str) -> Path:
    d = STATIC_DIR / "files" / username
    d.mkdir(parents=True, exist_ok=True)  # lazy-mkdir
    return d

@router.get("/", response_model=list[CredentialOut])
def list_credentials(username: str = Depends(current_username), db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(username=username).first()
    if not user:
        return []
    rows = (
        db.query(models.UserCredential)
          .filter_by(user_id=user.id)
          .join(models.Credential, models.UserCredential.credential_id == models.Credential.id)
          .all()
    )
    out: list[CredentialOut] = []
    for link in rows:
        cred = link.credential
        rel = cred.pdf_path.lstrip("./").replace("\\", "/")
        out.append(CredentialOut(
            id=cred.id,
            title=cred.title,
            issuer=cred.issuer,
            issueDate=cred.issue_date,
            pdfUrl=f"/{rel}",
        ))
    return out

@router.get("/{cred_id}/pdf")
def download_pdf(cred_id: int, username: str = Depends(current_username), db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(username=username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    link = (
        db.query(models.UserCredential)
          .filter_by(user_id=user.id, credential_id=cred_id)
          .join(models.Credential, models.UserCredential.credential_id == models.Credential.id)
          .first()
    )
    if not link:
        raise HTTPException(status_code=404, detail="Credential not found for this user")
    pdf_path = (BASE_DIR / link.credential.pdf_path).resolve()
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF file missing")
    return FileResponse(str(pdf_path), media_type="application/pdf", filename=pdf_path.name)

# --- Dev-only seed: quickly bind a PDF to a user ---
@router.post("/dev/seed")
def dev_seed(username: str, title: str, pdf_path: str, issuer: str | None = None, issue_date: str | None = None, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(username=username).first()
    if not user:
        user = models.User(username=username)
        db.add(user); db.commit(); db.refresh(user)
    cred = db.query(models.Credential).filter_by(title=title, pdf_path=pdf_path).first()
    if not cred:
        cred = models.Credential(title=title, issuer=issuer, issue_date=issue_date, pdf_path=pdf_path)
        db.add(cred); db.commit(); db.refresh(cred)
    link = db.query(models.UserCredential).filter_by(user_id=user.id, credential_id=cred.id).first()
    if not link:
        link = models.UserCredential(user_id=user.id, credential_id=cred.id)
        db.add(link); db.commit(); db.refresh(link)
    return {"ok": True, "user": user.username, "credential_id": cred.id, "pdf_path": pdf_path}

# --- Upload a certificate PDF (lazy mkdir) ---
@router.post("/upload")
async def upload_credential_pdf(
    username: str = Depends(current_username),
    db: Session = Depends(get_db),
    title: str = Form(...),
    issuer: str = Form("UNSW Short Courses"),
    issue_date: str = Form(""),
    file: UploadFile = File(...),
):
    user = db.query(models.User).filter_by(username=username).first()
    if not user:
        user = models.User(username=username)
        db.add(user); db.commit(); db.refresh(user)

    user_dir = _user_dir(username)
    safe_name = os.path.basename(file.filename)
    target_path = user_dir / safe_name
    data = await file.read()
    with open(target_path, "wb") as f:
        f.write(data)

    rel_path = f"static/files/{username}/{safe_name}"
    cred = db.query(models.Credential).filter_by(title=title, pdf_path=rel_path).first()
    if not cred:
        cred = models.Credential(title=title, issuer=issuer, issue_date=issue_date, pdf_path=rel_path)
        db.add(cred); db.commit(); db.refresh(cred)
    link = db.query(models.UserCredential).filter_by(user_id=user.id, credential_id=cred.id).first()
    if not link:
        link = models.UserCredential(user_id=user.id, credential_id=cred.id)
        db.add(link); db.commit(); db.refresh(link)

    return {"ok": True, "credential_id": cred.id, "pdf_path": rel_path}

# --- Generate a simple certificate PDF on the server (no upload) ---
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

@router.post("/generate")
def generate_credential_pdf(
    username: str = Depends(current_username),
    db: Session = Depends(get_db),
    title: str = Form(...),
    issuer: str = Form("UNSW Short Courses"),
    issue_date: str = Form(""),
    filename: str = Form("certificate.pdf"),
):
    user = db.query(models.User).filter_by(username=username).first()
    if not user:
        user = models.User(username=username)
        db.add(user); db.commit(); db.refresh(user)

    user_dir = _user_dir(username)
    target_path = user_dir / filename

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(target_path), pagesize=A4)
    story = [
        Spacer(1, 200),
        Paragraph(f"<b>{title}</b>", styles["Title"]),
        Spacer(1, 20),
        Paragraph(f"This certificate is awarded to <b>{username}</b>.", styles["Normal"]),
        Spacer(1, 10),
        Paragraph(f"Issued by {issuer} on {issue_date}.", styles["Normal"]),
    ]
    doc.build(story)

    rel_path = f"static/files/{username}/{filename}"
    cred = db.query(models.Credential).filter_by(title=title, pdf_path=rel_path).first()
    if not cred:
        cred = models.Credential(title=title, issuer=issuer, issue_date=issue_date, pdf_path=rel_path)
        db.add(cred); db.commit(); db.refresh(cred)
    link = db.query(models.UserCredential).filter_by(user_id=user.id, credential_id=cred.id).first()
    if not link:
        link = models.UserCredential(user_id=user.id, credential_id=cred.id)
        db.add(link); db.commit(); db.refresh(link)

    return {"ok": True, "credential_id": cred.id, "pdf_path": rel_path}
