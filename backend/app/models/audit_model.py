from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, String, Text

from app.database.connection import Base


class AuditLog(Base):
    """Immutable audit trail for critical farm, auth, and admin actions."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String(180), nullable=False, index=True)
    user_role = Column(String(30), nullable=False, index=True)
    action = Column(String(100), nullable=False, index=True)
    resource = Column(String(140), nullable=False)
    status_code = Column(Integer, nullable=False, default=200)
    detail = Column(Text, default="")
    ip_address = Column(String(64), default="unknown")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
