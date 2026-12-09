import secrets
import uuid
from datetime import timedelta
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.config import settings
from app.database import db_session
from app.deps import get_current_user
from app.routers.helpers import parse_json_body
from app.schemas.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.security import generate_token, hash_password, hash_token, utcnow, verify_password
from app.services.audit_service import log_audit


def _user_dict(row) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "is_active": bool(row["is_active"]),
        "preferred_language": row["preferred_language"],
        "facility_name": row["facility_name"],
        "specialty": row["specialty"],
        "created_at": row["created_at"],
    }


def _create_session(conn, user_id: str, user_agent: str | None) -> tuple[str, str]:
    raw_token = generate_token()
    now = utcnow()
    expires_at = (now + timedelta(hours=settings.session_ttl_hours)).isoformat()
    conn.execute(
        """
        INSERT INTO sessions (id, user_id, token_hash, expires_at, revoked_at, user_agent, created_at)
        VALUES (?, ?, ?, ?, NULL, ?, ?)
        """,
        (str(uuid.uuid4()), user_id, hash_token(raw_token), expires_at, user_agent, now.isoformat()),
    )
    return raw_token, expires_at


async def register(request: Request) -> JSONResponse:
    body = await parse_json_body(request, RegisterRequest)
    email = body.email.lower().strip()
    now = utcnow().isoformat()
    recovery_code = f"JC-{secrets.token_hex(4).upper()}"

    with db_session() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Email is already registered")

        user_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO users (
                id, email, full_name, password_hash, role, is_active,
                recovery_code_hash, preferred_language, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'patient', 1, ?, ?, ?, ?)
            """,
            (
                user_id,
                email,
                body.full_name.strip(),
                hash_password(body.password),
                hash_password(recovery_code),
                body.preferred_language,
                now,
                now,
            ),
        )
        token, expires_at = _create_session(conn, user_id, request.headers.get("user-agent"))
        log_audit(
            conn,
            actor_user_id=user_id,
            actor_role="patient",
            action="user_registered",
            resource_type="user",
            resource_id=user_id,
            ip_address=request.client.host if request.client else None,
        )
        user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    return JSONResponse(
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_at": expires_at,
            "user": _user_dict(user_row),
            "recovery_code": recovery_code,
        },
        status_code=201,
    )


async def login(request: Request) -> JSONResponse:
    body = await parse_json_body(request, LoginRequest)
    email = body.email.lower().strip()

    with db_session() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not verify_password(body.password, user["password_hash"]):
            log_audit(
                conn,
                actor_user_id=user["id"] if user else None,
                actor_role=user["role"] if user else "anonymous",
                action="login_failed",
                resource_type="session",
                outcome="denied",
                ip_address=request.client.host if request.client else None,
            )
            conn.commit()
            raise HTTPException(status_code=401, detail="Invalid email or password")

        if not user["is_active"]:
            raise HTTPException(status_code=403, detail="Account is deactivated")

        token, expires_at = _create_session(conn, user["id"], request.headers.get("user-agent"))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="user_login",
            resource_type="session",
            resource_id=user["id"],
            ip_address=request.client.host if request.client else None,
        )

    return JSONResponse(
        {
            "access_token": token,
            "token_type": "bearer",
            "expires_at": expires_at,
            "user": _user_dict(user),
        }
    )


async def logout(request: Request) -> JSONResponse:
    with db_session() as conn:
        user = get_current_user(request, conn)
        conn.execute(
            "UPDATE sessions SET revoked_at = ? WHERE id = ?",
            (utcnow().isoformat(), user["_session_id"]),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="user_logout",
            resource_type="session",
            resource_id=user["_session_id"],
        )
    return JSONResponse({"status": "logged_out"})


async def me(request: Request) -> JSONResponse:
    with db_session() as conn:
        user = get_current_user(request, conn)
        return JSONResponse(_user_dict(user))


async def change_password(request: Request) -> JSONResponse:
    body = await parse_json_body(request, ChangePasswordRequest)
    with db_session() as conn:
        user = get_current_user(request, conn)
        if not verify_password(body.current_password, user["password_hash"]):
            raise HTTPException(status_code=400, detail="Current password is incorrect")

        now = utcnow().isoformat()
        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (hash_password(body.new_password), now, user["id"]),
        )
        # Revoke other sessions
        conn.execute(
            "UPDATE sessions SET revoked_at = ? WHERE user_id = ? AND id != ? AND revoked_at IS NULL",
            (now, user["id"], user["_session_id"]),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="password_changed",
            resource_type="user",
            resource_id=user["id"],
        )
    return JSONResponse({"status": "password_updated"})


async def reset_password(request: Request) -> JSONResponse:
    body = await parse_json_body(request, ResetPasswordRequest)
    email = body.email.lower().strip()
    with db_session() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not user["recovery_code_hash"] or not verify_password(
            body.recovery_code.strip(), user["recovery_code_hash"]
        ):
            raise HTTPException(status_code=400, detail="Invalid email or recovery code")

        now = utcnow().isoformat()
        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (hash_password(body.new_password), now, user["id"]),
        )
        conn.execute("UPDATE sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, user["id"]))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="password_reset",
            resource_type="user",
            resource_id=user["id"],
        )
    return JSONResponse({"status": "password_reset_success"})


auth_routes = [
    Route("/api/v1/auth/register", register, methods=["POST"]),
    Route("/api/v1/auth/login", login, methods=["POST"]),
    Route("/api/v1/auth/logout", logout, methods=["POST"]),
    Route("/api/v1/auth/me", me, methods=["GET"]),
    Route("/api/v1/auth/change-password", change_password, methods=["POST"]),
    Route("/api/v1/auth/reset-password", reset_password, methods=["POST"]),
]
