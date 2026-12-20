from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.database.connection import get_db
from app.models.audit_model import AuditLog
from app.models.user_model import User

router = APIRouter(prefix="/api/audit", tags=["Audit & Security"])


@router.get("/")
def list_audit_logs(
    action: Optional[str] = None,
    role: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    """Admin-only view of the critical-action audit trail."""
    query = db.query(AuditLog)
    if action and action.lower() != "all":
        query = query.filter(AuditLog.action == action)
    if role and role.lower() != "all":
        query = query.filter(AuditLog.user_role == role)
    rows = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
    return {
        "logs": [
            {
                "id": r.id,
                "user_email": r.user_email,
                "user_role": r.user_role,
                "action": r.action,
                "resource": r.resource,
                "status_code": r.status_code,
                "detail": r.detail,
                "ip_address": r.ip_address,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
        "total": len(rows),
    }


@router.get("/permissions-matrix")
def get_role_permissions_matrix():
    """Public capability summary explaining role boundaries without leaking secrets."""
    return {
        "roles": [
            {
                "role": "farmer",
                "label": "Farmer",
                "allowed": [
                    "View Live Sensors, STCR Recommendations, Telugu Report & Audio",
                    "Run Manual AI Analysis & Ask Voice Assistant",
                    "Connect Arduino USB / Capture Field Samples & Update Own Settings",
                ],
                "denied_403": [
                    "Verify Lab/Yield Feedback or Edit Soil Card Lab Baselines",
                    "Create, Edit, or Delete Crops / Safety Caps",
                    "Retrain ML Models, Clear Farm History, or View Admin Audit Logs",
                ],
            },
            {
                "role": "agri_officer",
                "label": "Agri Officer",
                "allowed": [
                    "All Farmer actions + Lab/Yield Feedback Verification",
                    "Add or Edit Crop Safety Caps & Soil Card Lab References",
                    "Retrain ML Feedback Model",
                ],
                "denied_403": [
                    "Delete Crops or Clear Entire Farm History",
                    "View Admin Audit Logs or Change User Roles",
                ],
            },
            {
                "role": "admin",
                "label": "Admin",
                "allowed": [
                    "Full System Governance + Delete Crops & Clear Farm History",
                    "View & Filter Security Audit Logs",
                    "Manage User Roles (Farmer / Agri Officer / Admin)",
                ],
                "denied_403": [],
            },
        ]
    }
