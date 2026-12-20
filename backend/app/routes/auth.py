from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.security import (
    VALID_ROLES,
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.database.connection import get_db
from app.models.user_model import User
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    farm_name: str = "Green Valley Precision Farm"
    location: str = "Telangana, India"
    default_area_ha: float = Field(default=1.0, gt=0.01, le=500.0)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RoleUpdate(BaseModel):
    role: str = Field(..., pattern="^(farmer|agri_officer|admin)$")


class SettingsUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    farm_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    default_area_ha: Optional[float] = Field(default=None, gt=0.01, le=500.0)
    unit_preference: Optional[str] = Field(default=None, pattern="^(ha|acre)$")
    esp32_device_id: Optional[str] = Field(default=None, min_length=2, max_length=80)
    heavy_rain_threshold_mm: Optional[float] = Field(default=None, ge=10.0, le=300.0)
    auto_safety_caps: Optional[bool] = None


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": (user.role or "farmer"),
        "farm_name": user.farm_name,
        "location": user.location,
        "default_area_ha": user.default_area_ha,
        "unit_preference": user.unit_preference,
        "esp32_device_id": user.esp32_device_id,
        "heavy_rain_threshold_mm": user.heavy_rain_threshold_mm,
        "auto_safety_caps": user.auto_safety_caps,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def seed_demo_user(db: Session) -> None:
    seed_accounts = [
        {
            "full_name": "Rakesh Kumar",
            "email": "rakesh@agrosense.ai",
            "password": "agrosense123",
            "role": "farmer",
            "farm_name": "Deccan Precision Agri Farm",
            "location": "Hyderabad, Telangana",
        },
        {
            "full_name": "Dr. Kavitha Rao",
            "email": "officer@agrosense.ai",
            "password": "officer123",
            "role": "agri_officer",
            "farm_name": "Telangana Krishi Vigyan Kendra",
            "location": "Rajendranagar, Telangana",
        },
        {
            "full_name": "Srinivas Reddy",
            "email": "admin@agrosense.ai",
            "password": "admin123",
            "role": "admin",
            "farm_name": "AgroSense Governance Hub",
            "location": "Hyderabad, Telangana",
        },
    ]
    changed = False
    for acc in seed_accounts:
        existing = db.query(User).filter(User.email == acc["email"]).first()
        if not existing:
            db.add(
                User(
                    full_name=acc["full_name"],
                    email=acc["email"],
                    hashed_password=hash_password(acc["password"]),
                    role=acc["role"],
                    farm_name=acc["farm_name"],
                    location=acc["location"],
                    default_area_ha=1.0,
                    unit_preference="ha",
                    esp32_device_id="ESP32-FIELD-01",
                    heavy_rain_threshold_mm=50.0,
                    auto_safety_caps=True,
                )
            )
            changed = True
        elif not existing.role:
            existing.role = acc["role"]
            changed = True
    if changed:
        db.commit()


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists.",
        )

    # Public self-registration is always restricted to 'farmer' to prevent privilege escalation.
    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        hashed_password=hash_password(payload.password),
        role="farmer",
        farm_name=payload.farm_name.strip(),
        location=payload.location.strip(),
        default_area_ha=payload.default_area_ha,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    record_audit_log(
        db,
        user=user,
        action="USER_REGISTERED",
        resource="/api/auth/register",
        status_code=201,
        detail="New farmer account created",
        request=request,
    )

    token = create_access_token({"sub": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": user_to_dict(user)}


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        record_audit_log(
            db,
            user_email=email,
            user_role=user.role if user else "unknown",
            action="LOGIN_FAILED",
            resource="/api/auth/login",
            status_code=401,
            detail="Invalid login credentials",
            request=request,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    role = (user.role or "farmer").lower()
    record_audit_log(
        db,
        user=user,
        action="USER_LOGIN",
        resource="/api/auth/login",
        status_code=200,
        detail=f"Signed in as role '{role}'",
        request=request,
    )
    token = create_access_token({"sub": user.email, "role": role})
    return {"access_token": token, "token_type": "bearer", "user": user_to_dict(user)}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return user_to_dict(current_user)


@router.put("/settings")
def update_settings(
    payload: SettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    record_audit_log(
        db,
        user=current_user,
        action="UPDATE_FARM_SETTINGS",
        resource="/api/auth/settings",
        status_code=200,
        detail=f"Updated settings fields: {', '.join(sorted(updates.keys()))}",
        request=request,
    )
    return user_to_dict(current_user)


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return {"users": [user_to_dict(u) for u in users], "valid_roles": list(VALID_ROLES)}


@router.put("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: RoleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    old_role = target.role or "farmer"
    target.role = payload.role
    db.commit()
    db.refresh(target)
    record_audit_log(
        db,
        user=current_user,
        action="CHANGE_USER_ROLE",
        resource=f"/api/auth/users/{user_id}/role",
        status_code=200,
        detail=f"Changed {target.email} role from {old_role} to {target.role}",
        request=request,
    )
    return user_to_dict(target)


@router.get("/rate-limit-probe")
def rate_limit_probe():
    """Lightweight endpoint with strict 5 req/min bucket to test HTTP 429 handling."""
    return {"status": "ok", "message": "Request allowed within rate limit."}
