import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decrypt_sensitive,
    encrypt_sensitive,
    get_current_user,
    hash_password,
    hash_token,
    log_audit,
    verify_password,
)
from app.models.user import RefreshToken, User, VerificationToken
from app.services.email_service import send_email

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    company: Optional[str] = Field(default=None, max_length=180)
    phone: Optional[str] = Field(default=None, max_length=40)
    country: str = Field(default="India", max_length=80)
    preferred_language: str = Field(default="en", pattern="^(en|hi|gu)$")
    preferred_currency: str = Field(default="INR", pattern="^(INR|USD)$")
    timezone: str = Field(default="Asia/Kolkata", max_length=64)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    company: Optional[str] = Field(default=None, max_length=180)
    phone: Optional[str] = Field(default=None, max_length=40)
    country: Optional[str] = Field(default=None, max_length=80)
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|hi|gu)$")
    preferred_currency: Optional[str] = Field(default=None, pattern="^(INR|USD)$")
    timezone: Optional[str] = Field(default=None, max_length=64)
    job_title: Optional[str] = Field(default=None, max_length=120)
    bio: Optional[str] = Field(default=None, max_length=1000)
    tax_id: Optional[str] = Field(default=None, max_length=64)


def serialize_user(user: User, include_sensitive: bool = False) -> dict:
    data = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "company": user.company,
        "phone": user.phone,
        "country": user.country,
        "preferred_language": user.preferred_language,
        "preferred_currency": user.preferred_currency,
        "timezone": user.timezone,
        "avatar_url": user.avatar_url,
        "job_title": user.job_title,
        "bio": user.bio,
        "is_active": user.is_active,
        "is_email_verified": user.is_email_verified,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }
    if include_sensitive:
        decrypted = decrypt_sensitive(user.encrypted_tax_id)
        data["tax_id_masked"] = f"****{decrypted[-4:]}" if decrypted and len(decrypted) >= 4 else ("set" if decrypted else None)
    return data


def _issue_tokens(db: Session, user: User) -> dict:
    access = create_access_token(user.id, user.role, user.email)
    raw_refresh, expires_at = create_refresh_token(user.id)
    db.add(RefreshToken(user_id=user.id, token_hash=hash_token(raw_refresh), expires_at=expires_at))
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "access_token": access,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "user": serialize_user(user, include_sensitive=True),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role="client",  # Self-registration is strictly client role
        company=payload.company,
        phone=payload.phone,
        country=payload.country,
        preferred_language=payload.preferred_language,
        preferred_currency=payload.preferred_currency,
        timezone=payload.timezone,
        is_email_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    raw_verify = secrets.token_urlsafe(32)
    db.add(
        VerificationToken(
            user_id=user.id,
            token_hash=hash_token(raw_verify),
            purpose="email_verify",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        )
    )
    db.commit()

    settings = get_settings()
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_verify}"
    email_status = send_email(
        to_email=user.email,
        subject="Verify your AIVORYX AI STUDIO account",
        html_body=f"<p>Welcome to AIVORYX AI STUDIO, {user.full_name}.</p><p><a href='{verify_url}'>Verify Email</a></p>",
        text_body=f"Verify your email: {verify_url}",
    )

    log_audit(db, "user.register", "user", user.id, user_id=user.id, request=request, details={"role": user.role})
    tokens = _issue_tokens(db, user)
    tokens["email_verification"] = {
        "sent": email_status.get("sent", False),
        "smtp_configured": email_status.get("configured", False),
        "message": (
            "Verification email sent."
            if email_status.get("sent")
            else "SMTP is not configured; email verification link could not be dispatched automatically."
        ),
    }
    return tokens


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password or ""):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account has been deactivated.")
    log_audit(db, "user.login", "user", user.id, user_id=user.id, request=request)
    return _issue_tokens(db, user)


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.refresh_token)
    stored = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash, RefreshToken.revoked == False)
        .first()
    )
    if not stored:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")
    exp = stored.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        stored.revoked = True
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired.")

    user = db.get(User, stored.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable.")

    stored.revoked = True
    db.commit()
    return _issue_tokens(db, user)


@router.post("/logout")
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    stored = db.query(RefreshToken).filter(RefreshToken.token_hash == hash_token(payload.refresh_token)).first()
    if stored:
        stored.revoked = True
        db.commit()
    return {"message": "Signed out successfully."}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return serialize_user(user, include_sensitive=True)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    if "tax_id" in data:
        tax_id = data.pop("tax_id")
        user.encrypted_tax_id = encrypt_sensitive(tax_id) if tax_id else None
    for field, value in data.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    log_audit(db, "user.profile_update", "user", user.id, user_id=user.id, request=request)
    return serialize_user(user, include_sensitive=True)


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.token)
    vt = (
        db.query(VerificationToken)
        .filter(
            VerificationToken.token_hash == token_hash,
            VerificationToken.purpose == "email_verify",
            VerificationToken.used == False,
        )
        .first()
    )
    if not vt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or already used verification token.")
    exp = vt.expires_at if vt.expires_at.tzinfo else vt.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification token expired.")
    user = db.get(User, vt.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    user.is_email_verified = True
    vt.used = True
    db.commit()
    return {"message": "Email verified successfully."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    settings = get_settings()
    email_sent = False
    smtp_configured = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)
    if user:
        raw_reset = secrets.token_urlsafe(32)
        db.add(
            VerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw_reset),
                purpose="password_reset",
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
            )
        )
        db.commit()
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_reset}"
        res = send_email(
            to_email=user.email,
            subject="Reset your AIVORYX AI STUDIO password",
            html_body=f"<p>Click to reset your password (expires in 1 hour): <a href='{reset_url}'>Reset Password</a></p>",
            text_body=f"Reset password: {reset_url}",
        )
        email_sent = res.get("sent", False)
    return {
        "message": "If an account exists for that email, password reset instructions have been prepared.",
        "smtp_configured": smtp_configured,
        "email_sent": email_sent,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.token)
    vt = (
        db.query(VerificationToken)
        .filter(
            VerificationToken.token_hash == token_hash,
            VerificationToken.purpose == "password_reset",
            VerificationToken.used == False,
        )
        .first()
    )
    if not vt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")
    exp = vt.expires_at if vt.expires_at.tzinfo else vt.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token expired.")
    user = db.get(User, vt.user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    user.hashed_password = hash_password(payload.new_password)
    vt.used = True
    # Revoke active refresh tokens after password reset
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"revoked": True})
    db.commit()
    log_audit(db, "user.password_reset", "user", user.id, user_id=user.id, request=request)
    return {"message": "Password reset successfully. Please sign in with your new password."}


@router.get("/google/login")
def google_oauth_login():
    settings = get_settings()
    if not (settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env.",
        )
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account",
    }
    return {"authorization_url": f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"}


@router.get("/google/callback")
async def google_oauth_callback(code: str, db: Session = Depends(get_db)):
    settings = get_settings()
    if not (settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Google OAuth is not configured.")
    async with httpx.AsyncClient(timeout=15.0) as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to exchange Google OAuth code.")
        access_token = token_resp.json().get("access_token")
        info_resp = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if info_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to retrieve Google user profile.")
        profile = info_resp.json()

    email = profile.get("email", "").lower().strip()
    if not email:
        raise HTTPException(status_code=400, detail="Google account did not return an email address.")
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            full_name=profile.get("name") or email.split("@")[0],
            google_id=profile.get("sub"),
            avatar_url=profile.get("picture"),
            role="client",
            is_email_verified=bool(profile.get("email_verified")),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        user.google_id = user.google_id or profile.get("sub")
        user.avatar_url = user.avatar_url or profile.get("picture")
        user.is_email_verified = user.is_email_verified or bool(profile.get("email_verified"))
        db.commit()
    return _issue_tokens(db, user)
