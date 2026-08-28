import os
import re
import logging
from uuid import UUID

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import Base, engine, get_db
from models import User
import minio_client

# ---------- Logging sederhana ----------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("api")

# ---------- Init DB & Bucket ----------
Base.metadata.create_all(bind=engine)
minio_client.ensure_bucket()

app = FastAPI(title="User CRUD Microservice", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Konfigurasi validasi ----------
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 5))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_email(email: str):
    if not EMAIL_REGEX.match(email):
        raise HTTPException(status_code=400, detail="Format email tidak valid")


def validate_photo(photo: UploadFile):
    if photo.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Tipe file harus JPEG, PNG, WEBP, atau GIF",
        )
    photo.file.seek(0, 2)
    size = photo.file.tell()
    photo.file.seek(0)
    if size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"Ukuran file maksimal {MAX_FILE_SIZE_MB}MB",
        )


def user_to_dict(user: User):
    return {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "photo_url": user.photo_url,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


# ---------- CREATE ----------
@app.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    name: str = Form(...),
    email: str = Form(...),
    photo: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    name = name.strip()
    email = email.strip().lower()

    if not name:
        raise HTTPException(status_code=400, detail="Nama tidak boleh kosong")
    validate_email(email)

    photo_filename = None
    photo_url = None
    if photo is not None and photo.filename:
        validate_photo(photo)
        photo_filename, photo_url = minio_client.upload_photo(photo, photo.content_type)

    user = User(name=name, email=email, photo_filename=photo_filename, photo_url=photo_url)
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        if photo_filename:
            minio_client.delete_photo(photo_filename)
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")

    logger.info(f"User dibuat: {user.id}")
    return user_to_dict(user)


# ---------- READ (list) ----------
@app.get("/users")
def list_users(db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [user_to_dict(u) for u in users]


# ---------- READ (detail) ----------
@app.get("/users/{user_id}")
def get_user(user_id: UUID, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")
    return user_to_dict(user)


# ---------- UPDATE ----------
@app.put("/users/{user_id}")
def update_user(
    user_id: UUID,
    name: str = Form(None),
    email: str = Form(None),
    photo: UploadFile = File(None),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")

    if name is not None and name.strip():
        user.name = name.strip()

    if email is not None and email.strip():
        email = email.strip().lower()
        validate_email(email)
        user.email = email

    if photo is not None and photo.filename:
        validate_photo(photo)
        old_filename = user.photo_filename
        new_filename, new_url = minio_client.upload_photo(photo, photo.content_type)
        user.photo_filename = new_filename
        user.photo_url = new_url
        if old_filename:
            minio_client.delete_photo(old_filename)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")

    logger.info(f"User diperbarui: {user.id}")
    return user_to_dict(user)


# ---------- DELETE ----------
@app.delete("/users/{user_id}")
def delete_user(user_id: UUID, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")

    if user.photo_filename:
        minio_client.delete_photo(user.photo_filename)

    db.delete(user)
    db.commit()
    logger.info(f"User dihapus: {user_id}")
    return {"message": "User berhasil dihapus"}
