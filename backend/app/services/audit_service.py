import json
import sqlite3
import uuid
from typing import Any

from app.security import utcnow


def log_audit(
    conn: sqlite3.Connection,
    *,
    actor_user_id: str | None,
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    profile_id: str | None = None,
    outcome: str = "success",
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> str:
    """Persist an audit log entry without sensitive payloads."""
    safe_details: dict[str, Any] = {}
    if details:
        forbidden = {"password", "password_hash", "token", "access_token", "ocr_text", "recovery_code"}
        safe_details = {k: v for k, v in details.items() if k.lower() not in forbidden}

    audit_id = str(uuid.uuid4())
    conn.execute(
        """
        INSERT INTO audit_logs (
            id, actor_user_id, actor_role, action, resource_type,
            resource_id, profile_id, outcome, details_json, ip_address, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            audit_id,
            actor_user_id,
            actor_role,
            action,
            resource_type,
            resource_id,
            profile_id,
            outcome,
            json.dumps(safe_details),
            ip_address,
            utcnow().isoformat(),
        ),
    )
    return audit_id
