from typing import Optional
from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit_model import AuditLog
from app.models.user_model import User


_SENSITIVE_MARKERS = (
    "password",
    "hashed_password",
    "secret_key",
    "bearer ",
    "esp32_api_key",
    "gemini_api_key",
    "openai_api_key",
)


def _sanitize_detail(detail: str) -> str:
    """Redact accidental secret/token strings before persisting audit details."""
    text = (detail or "").strip()
    lowered = text.lower()
    for marker in _SENSITIVE_MARKERS:
        if marker in lowered:
            return "[redacted sensitive detail]"
    return text[:500]


def extract_client_ip(request: Optional[Request]) -> str:
    if request is None:
        return "internal"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


def record_audit_log(
    db: Session,
    *,
    action: str,
    resource: str,
    status_code: int = 200,
    detail: str = "",
    user: Optional[User] = None,
    user_email: Optional[str] = None,
    user_role: Optional[str] = None,
    request: Optional[Request] = None,
) -> AuditLog:
    """Write a sanitized audit entry to the database without exposing secrets."""
    entry = AuditLog(
        user_email=(user.email if user else (user_email or "anonymous"))[:180],
        user_role=(getattr(user, "role", None) if user else (user_role or "anonymous"))[:30],
        action=action[:100],
        resource=resource[:140],
        status_code=int(status_code),
        detail=_sanitize_detail(detail),
        ip_address=extract_client_ip(request),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
