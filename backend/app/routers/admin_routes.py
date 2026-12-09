import json
import shutil
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.ai.provider import check_ai_status
from app.config import settings
from app.database import db_session
from app.deps import get_current_user, require_role
from app.routers.helpers import parse_json_body
from app.schemas.schemas import AdminUserUpdate, SystemSettingsUpdate
from app.security import utcnow
from app.services.audit_service import log_audit


async def list_users(request: Request) -> JSONResponse:
    with db_session() as conn:
        admin = get_current_user(request, conn)
        require_role(admin, "admin")
        rows = conn.execute(
            "SELECT id, email, full_name, role, is_active, preferred_language, facility_name, specialty, created_at FROM users ORDER BY created_at DESC"
        ).fetchall()
        return JSONResponse([dict(r) for r in rows])


async def update_user(request: Request) -> JSONResponse:
    target_id = request.path_params["user_id"]
    body = await parse_json_body(request, AdminUserUpdate)
    with db_session() as conn:
        admin = get_current_user(request, conn)
        require_role(admin, "admin")
        target = conn.execute("SELECT * FROM users WHERE id = ?", (target_id,)).fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="User not found")
        updates = body.model_dump(exclude_unset=True)
        now = utcnow().isoformat()
        conn.execute(
            """
            UPDATE users SET
                role = ?, is_active = ?, facility_name = ?, specialty = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                updates.get("role", target["role"]),
                1 if updates.get("is_active", bool(target["is_active"])) else 0,
                updates.get("facility_name", target["facility_name"]),
                updates.get("specialty", target["specialty"]),
                now,
                target_id,
            ),
        )
        log_audit(
            conn,
            actor_user_id=admin["id"],
            actor_role=admin["role"],
            action="admin_updated_user",
            resource_type="user",
            resource_id=target_id,
            details=updates,
        )
        row = conn.execute(
            "SELECT id, email, full_name, role, is_active, preferred_language, facility_name, specialty, created_at FROM users WHERE id = ?",
            (target_id,),
        ).fetchone()
        return JSONResponse(dict(row))


async def list_audit_logs(request: Request) -> JSONResponse:
    limit = min(int(request.query_params.get("limit", "100")), 500)
    with db_session() as conn:
        admin = get_current_user(request, conn)
        require_role(admin, "admin")
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return JSONResponse(
            [
                {
                    **dict(r),
                    "details": json.loads(r["details_json"] or "{}"),
                }
                for r in rows
            ]
        )


async def system_metrics(request: Request) -> JSONResponse:
    with db_session() as conn:
        admin = get_current_user(request, conn)
        require_role(admin, "admin")
        users_count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        profiles_count = conn.execute("SELECT COUNT(*) AS c FROM patient_profiles").fetchone()["c"]
        docs_count = conn.execute("SELECT COUNT(*) AS c FROM documents").fetchone()["c"]
        records_count = conn.execute("SELECT COUNT(*) AS c FROM health_records").fetchone()["c"]
        ai_status = check_ai_status(conn)

    disk = shutil.disk_usage(settings.upload_path)
    return JSONResponse(
        {
            "counts": {
                "users": users_count,
                "profiles": profiles_count,
                "documents": docs_count,
                "health_records": records_count,
            },
            "storage": {
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
            },
            "ai": ai_status,
        }
    )


async def update_settings(request: Request) -> JSONResponse:
    body = await parse_json_body(request, SystemSettingsUpdate)
    with db_session() as conn:
        admin = get_current_user(request, conn)
        require_role(admin, "admin")
        now = utcnow().isoformat()
        if body.ai_enabled is not None:
            conn.execute(
                "INSERT INTO system_settings (key, value, updated_at) VALUES ('ai_enabled', ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
                ("true" if body.ai_enabled else "false", now),
            )
        if body.ollama_model is not None:
            conn.execute(
                "INSERT INTO system_settings (key, value, updated_at) VALUES ('ollama_model', ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
                (body.ollama_model.strip(), now),
            )
        log_audit(
            conn,
            actor_user_id=admin["id"],
            actor_role=admin["role"],
            action="admin_updated_settings",
            resource_type="system_settings",
            details=body.model_dump(exclude_unset=True),
        )
        return JSONResponse(check_ai_status(conn))


admin_routes = [
    Route("/api/v1/admin/users", list_users, methods=["GET"]),
    Route("/api/v1/admin/users/{user_id}", update_user, methods=["PATCH"]),
    Route("/api/v1/admin/audit-logs", list_audit_logs, methods=["GET"]),
    Route("/api/v1/admin/system-metrics", system_metrics, methods=["GET"]),
    Route("/api/v1/admin/settings", update_settings, methods=["PATCH"]),
]
