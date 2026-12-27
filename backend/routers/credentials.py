from fastapi import APIRouter, Depends, HTTPException, Header, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
from html import escape

from backend.config import require_dev_mode
from backend.database import get_db
from backend import models
from backend.schemas import CredentialOut
from typing import List, Optional, Dict, Any

router = APIRouter()
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
FILES_DIR = STATIC_DIR / "files"

# --- Shared authentication boundary ---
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
    root = FILES_DIR.resolve()
    d = (root / username).resolve()
    if d != root / username:
        raise HTTPException(status_code=400, detail="Invalid credential directory")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _pdf_filename(filename: str | None) -> str:
    if (not filename or not filename.lower().endswith(".pdf")
            or "/" in filename or "\\" in filename or "\0" in filename):
        raise HTTPException(status_code=400, detail="A PDF filename is required")
    return filename


def _credential_path(username: str, pdf_path: str) -> Path:
    """Only a user's own PDFs or top-level shared sample PDFs are accessible."""
    root = FILES_DIR.resolve()
    target = (BASE_DIR / pdf_path).resolve()
    if (target.suffix.lower() != ".pdf"
            or target.parent not in (root, root / username)):
        raise HTTPException(status_code=404, detail="PDF file missing")
    return target


def _new_pdf_path(username: str, filename: str) -> Path:
    filename = _pdf_filename(filename)
    target = (_user_dir(username) / filename).resolve()
    if target.parent != FILES_DIR.resolve() / username:
        raise HTTPException(status_code=400, detail="Invalid PDF filename")
    return target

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
        out.append(CredentialOut(
            id=cred.id,
            title=cred.title,
            issuer=cred.issuer,
            issueDate=cred.issue_date,
            pdfUrl=f"/credentials/{cred.id}/pdf",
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
    pdf_path = _credential_path(username, link.credential.pdf_path)
    if not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="PDF file missing")
    return FileResponse(str(pdf_path), media_type="application/pdf", filename=pdf_path.name)

# --- Dev-only seed: quickly bind a PDF to a user ---
@router.post("/dev/seed", dependencies=[Depends(require_dev_mode)])
def dev_seed(username: str, title: str, pdf_path: str, issuer: str | None = None,
             issue_date: str | None = None, authenticated_user: str = Depends(current_username),
             db: Session = Depends(get_db)):
    if username != authenticated_user:
        raise HTTPException(status_code=403, detail="Forbidden")
    if not _credential_path(username, pdf_path).is_file():
        raise HTTPException(status_code=404, detail="PDF file missing")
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

    safe_name = _pdf_filename(file.filename)
    target_path = _new_pdf_path(username, safe_name)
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

    filename = _pdf_filename(filename)
    target_path = _new_pdf_path(username, filename)

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(target_path), pagesize=A4)
    story = [
        Spacer(1, 200),
        Paragraph(f"<b>{escape(title)}</b>", styles["Title"]),
        Spacer(1, 20),
        Paragraph(f"This certificate is awarded to <b>{escape(username)}</b>.", styles["Normal"]),
        Spacer(1, 10),
        Paragraph(f"Issued by {escape(issuer)} on {escape(issue_date)}.", styles["Normal"]),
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
