import sqlite3
from datetime import datetime, timezone
from starlette.exceptions import HTTPException
from starlette.requests import Request

from app.security import hash_token, utcnow
from app.services.audit_service import log_audit


def _parse_iso(dt_str: str) -> datetime:
    dt = datetime.fromisoformat(dt_str)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_current_user(request: Request, conn: sqlite3.Connection) -> dict:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")

    token = auth_header.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")

    token_h = hash_token(token)
    session = conn.execute(
        "SELECT * FROM sessions WHERE token_hash = ?", (token_h,)
    ).fetchone()
    now = utcnow()
    if not session or session["revoked_at"] is not None or _parse_iso(session["expires_at"]) <= now:
        raise HTTPException(status_code=401, detail="Invalid or expired session")

    user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if not user or not user["is_active"]:
        raise HTTPException(status_code=401, detail="User account inactive or missing")

    user_dict = dict(user)
    user_dict["_session_id"] = session["id"]
    return user_dict


def require_role(user: dict, *roles: str) -> None:
    if user["role"] not in roles:
        raise HTTPException(status_code=403, detail="Insufficient role permissions")


def get_owned_profile(conn: sqlite3.Connection, profile_id: str, user: dict) -> dict:
    profile = conn.execute("SELECT * FROM patient_profiles WHERE id = ?", (profile_id,)).fetchone()
    if not profile:
        raise HTTPException(status_code=404, detail="Patient profile not found")
    if profile["account_user_id"] != user["id"]:
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="profile_access_denied",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
            outcome="denied",
        )
        conn.commit()
        raise HTTPException(status_code=403, detail="Access denied to this profile")
    return dict(profile)


def get_active_clinician_share(conn: sqlite3.Connection, profile_id: str, clinician: dict) -> dict:
    now = utcnow()
    rows = conn.execute(
        """
        SELECT * FROM consent_shares
        WHERE profile_id = ? AND clinician_user_id = ? AND revoked_at IS NULL
        ORDER BY created_at DESC
        """,
        (profile_id, clinician["id"]),
    ).fetchall()
    active = [dict(r) for r in rows if _parse_iso(r["expires_at"]) > now]
    if not active:
        log_audit(
            conn,
            actor_user_id=clinician["id"],
            actor_role=clinician["role"],
            action="clinician_share_denied",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
            outcome="denied",
        )
        conn.commit()
        raise HTTPException(status_code=403, detail="No active patient consent for this profile")
    return active[0]
