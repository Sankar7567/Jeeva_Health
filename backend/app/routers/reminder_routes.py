import uuid
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.database import db_session
from app.deps import get_current_user, get_owned_profile
from app.routers.helpers import parse_json_body
from app.schemas.schemas import ReminderCreate, ReminderLogCreate, ReminderUpdate
from app.security import utcnow
from app.services.audit_service import log_audit


def _reminder_dict(row, logs: list[dict] | None = None) -> dict:
    return {
        "id": row["id"],
        "profile_id": row["profile_id"],
        "source_record_id": row["source_record_id"],
        "reminder_type": row["reminder_type"],
        "title": row["title"],
        "instructions": row["instructions"],
        "schedule_time": row["schedule_time"],
        "repeat_rule": row["repeat_rule"],
        "quiet_hours_start": row["quiet_hours_start"],
        "quiet_hours_end": row["quiet_hours_end"],
        "status": row["status"],
        "created_at": row["created_at"],
        "logs": logs or [],
    }


async def list_reminders(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        rows = conn.execute(
            "SELECT * FROM reminders WHERE profile_id = ? ORDER BY schedule_time ASC",
            (profile_id,),
        ).fetchall()
        out = []
        for r in rows:
            logs = conn.execute(
                "SELECT * FROM reminder_logs WHERE reminder_id = ? ORDER BY action_at DESC LIMIT 10",
                (r["id"],),
            ).fetchall()
            out.append(_reminder_dict(r, [dict(l) for l in logs]))
        return JSONResponse(out)


async def create_reminder(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    body = await parse_json_body(request, ReminderCreate)
    rem_id = str(uuid.uuid4())
    now = utcnow().isoformat()

    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        if body.source_record_id:
            rec = conn.execute(
                "SELECT id FROM health_records WHERE id = ? AND profile_id = ?",
                (body.source_record_id, profile_id),
            ).fetchone()
            if not rec:
                raise HTTPException(status_code=400, detail="Source record does not belong to this profile")

        conn.execute(
            """
            INSERT INTO reminders (
                id, profile_id, source_record_id, reminder_type, title, instructions,
                schedule_time, repeat_rule, quiet_hours_start, quiet_hours_end, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
            """,
            (
                rem_id,
                profile_id,
                body.source_record_id,
                body.reminder_type,
                body.title.strip(),
                body.instructions,
                body.schedule_time.isoformat(),
                body.repeat_rule,
                body.quiet_hours_start,
                body.quiet_hours_end,
                now,
            ),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="reminder_created",
            resource_type="reminder",
            resource_id=rem_id,
            profile_id=profile_id,
        )
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (rem_id,)).fetchone()
    return JSONResponse(_reminder_dict(row), status_code=201)


async def update_reminder(request: Request) -> JSONResponse:
    rem_id = request.path_params["rem_id"]
    body = await parse_json_body(request, ReminderUpdate)
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (rem_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Reminder not found")
        get_owned_profile(conn, row["profile_id"], user)

        updates = body.model_dump(exclude_unset=True)
        conn.execute(
            """
            UPDATE reminders SET
                title = ?, instructions = ?, schedule_time = ?, repeat_rule = ?, status = ?
            WHERE id = ?
            """,
            (
                updates.get("title", row["title"]),
                updates.get("instructions", row["instructions"]),
                updates["schedule_time"].isoformat() if updates.get("schedule_time") else row["schedule_time"],
                updates.get("repeat_rule", row["repeat_rule"]),
                updates.get("status", row["status"]),
                rem_id,
            ),
        )
        updated = conn.execute("SELECT * FROM reminders WHERE id = ?", (rem_id,)).fetchone()
    return JSONResponse(_reminder_dict(updated))


async def log_reminder_action(request: Request) -> JSONResponse:
    rem_id = request.path_params["rem_id"]
    body = await parse_json_body(request, ReminderLogCreate)
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (rem_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Reminder not found")
        get_owned_profile(conn, row["profile_id"], user)

        log_id = str(uuid.uuid4())
        now = utcnow().isoformat()
        conn.execute(
            """
            INSERT INTO reminder_logs (id, reminder_id, action, action_at, notes, is_self_reported)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (log_id, rem_id, body.action, now, body.notes),
        )
        if body.action in ("completed", "skipped") and row["repeat_rule"] == "once":
            conn.execute("UPDATE reminders SET status = ? WHERE id = ?", (body.action, rem_id))

        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action=f"reminder_{body.action}",
            resource_type="reminder",
            resource_id=rem_id,
            profile_id=row["profile_id"],
        )
    return JSONResponse({"id": log_id, "action": body.action, "is_self_reported": True, "action_at": now}, status_code=201)


async def delete_reminder(request: Request) -> JSONResponse:
    rem_id = request.path_params["rem_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (rem_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Reminder not found")
        get_owned_profile(conn, row["profile_id"], user)
        conn.execute("DELETE FROM reminders WHERE id = ?", (rem_id,))
    return JSONResponse({"status": "deleted"})


reminder_routes = [
    Route("/api/v1/profiles/{profile_id}/reminders", list_reminders, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/reminders", create_reminder, methods=["POST"]),
    Route("/api/v1/reminders/{rem_id}", update_reminder, methods=["PATCH"]),
    Route("/api/v1/reminders/{rem_id}/log", log_reminder_action, methods=["POST"]),
    Route("/api/v1/reminders/{rem_id}", delete_reminder, methods=["DELETE"]),
]
