import os
import re
import uuid
from pathlib import Path
from typing import Tuple

import cloudinary
import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv",
    ".png", ".jpg", ".jpeg", ".webp", ".svg",
    ".txt", ".md", ".json", ".zip", ".mp4",
}

ALLOWED_MIME_PREFIXES = (
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument",
    "application/vnd.ms-excel",
    "application/json",
    "application/zip",
    "text/",
    "image/",
    "video/mp4",
)


def _sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "file")
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return safe[:120] or "upload"


async def save_uploaded_file(file: UploadFile, folder: str = "aivoryx") -> Tuple[str, str, str, int]:
    """
    Validate and upload file to Cloudinary if configured, else safe local storage.
    Returns: (file_url, safe_filename, storage_provider, size_bytes)
    """
    settings = get_settings()
    safe_name = _sanitize_filename(file.filename or "document")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension '{ext}' is not allowed.",
        )

    content_type = (file.content_type or "").lower()
    if content_type and not any(content_type.startswith(p) for p in ALLOWED_MIME_PREFIXES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"MIME type '{content_type}' is not allowed.",
        )

    data = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    if (
        settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
    ):
        cloudinary.config(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
            secure=True,
        )
        result = cloudinary.uploader.upload(
            data,
            folder=folder,
            resource_type="auto",
            public_id=f"{uuid.uuid4().hex}_{Path(safe_name).stem}",
        )
        return result["secure_url"], safe_name, "cloudinary", len(data)

    upload_root = Path(settings.LOCAL_UPLOAD_DIR) / folder
    upload_root.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{safe_name}"
    target = upload_root / stored_name
    target.write_bytes(data)
    return f"/uploads/{folder}/{stored_name}", safe_name, "local", len(data)
