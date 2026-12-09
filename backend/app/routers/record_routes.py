import json
import uuid
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.database import db_session
from app.deps import get_current_user, get_owned_profile
from app.routers.helpers import parse_json_body
from app.schemas.schemas import HealthRecordCreate, HealthRecordUpdate
from app.security import utcnow
from app.services.audit_service import log_audit


def _record_dict(row) -> dict:
    return {
        "id": row["id"],
        "profile_id": row["profile_id"],
        "source_document_id": row["source_document_id"],
        "record_type": row["record_type"],
        "title": row["title"],
        "event_date": row["event_date"],
        "provider_name": row["provider_name"],
        "summary_text": row["summary_text"],
        "structured_data": json.loads(row["structured_data_json"] or "{}"),
        "verification_status": row["verification_status"],
        "source_origin": row["source_origin"],
        "conflict_notes": row["conflict_notes"],
        "verified_by_user_id": row["verified_by_user_id"],
        "verified_at": row["verified_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


async def list_records(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    record_type = request.query_params.get("record_type")
    status_filter = request.query_params.get("verification_status")
    date_from = request.query_params.get("date_from")
    date_to = request.query_params.get("date_to")
    q = (request.query_params.get("q") or "").strip().lower()

    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        rows = conn.execute(
            "SELECT * FROM health_records WHERE profile_id = ? ORDER BY event_date DESC, created_at DESC",
            (profile_id,),
        ).fetchall()
        items = [_record_dict(r) for r in rows]
        if record_type:
            items = [i for i in items if i["record_type"] == record_type]
        if status_filter:
            items = [i for i in items if i["verification_status"] == status_filter]
        if date_from:
            items = [i for i in items if i["event_date"] >= date_from]
        if date_to:
            items = [i for i in items if i["event_date"] <= date_to]
        if q:
            items = [
                i
                for i in items
                if q in i["title"].lower()
                or q in i["summary_text"].lower()
                or q in (i["provider_name"] or "").lower()
            ]
        return JSONResponse(items)


async def create_record(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    body = await parse_json_body(request, HealthRecordCreate)
    now = utcnow().isoformat()
    rec_id = str(uuid.uuid4())

    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        conn.execute(
            """
            INSERT INTO health_records (
                id, profile_id, source_document_id, record_type, title, event_date,
                provider_name, summary_text, structured_data_json, verification_status,
                source_origin, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec_id,
                profile_id,
                body.source_document_id,
                body.record_type,
                body.title.strip(),
                body.event_date.isoformat(),
                body.provider_name,
                body.summary_text,
                json.dumps(body.structured_data),
                body.verification_status,
                body.source_origin,
                now,
                now,
            ),
        )
        for lab in body.lab_measurements:
            conn.execute(
                """
                INSERT INTO lab_measurements (
                    id, record_id, profile_id, test_name, value_numeric,
                    value_text, unit, reference_range, measured_at, verification_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    rec_id,
                    profile_id,
                    lab.test_name,
                    lab.value_numeric,
                    lab.value_text,
                    lab.unit,
                    lab.reference_range,
                    body.event_date.isoformat(),
                    body.verification_status,
                ),
            )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="record_created",
            resource_type="health_record",
            resource_id=rec_id,
            profile_id=profile_id,
        )
        row = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
    return JSONResponse(_record_dict(row), status_code=201)


async def get_record(request: Request) -> JSONResponse:
    rec_id = request.path_params["rec_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Health record not found")
        get_owned_profile(conn, row["profile_id"], user)
        return JSONResponse(_record_dict(row))


async def update_record(request: Request) -> JSONResponse:
    rec_id = request.path_params["rec_id"]
    body = await parse_json_body(request, HealthRecordUpdate)
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Health record not found")
        get_owned_profile(conn, row["profile_id"], user)

        now = utcnow().isoformat()
        updates = body.model_dump(exclude_unset=True)
        fields = {
            "title": updates.get("title", row["title"]),
            "event_date": updates["event_date"].isoformat() if "event_date" in updates and updates["event_date"] else row["event_date"],
            "provider_name": updates.get("provider_name", row["provider_name"]),
            "summary_text": updates.get("summary_text", row["summary_text"]),
            "structured_data_json": json.dumps(updates["structured_data"]) if "structured_data" in updates else row["structured_data_json"],
        }

        for fname, new_val in fields.items():
            old_val = row[fname]
            if str(old_val) != str(new_val):
                conn.execute(
                    """
                    INSERT INTO record_revisions (
                        id, record_id, field_name, previous_value, new_value,
                        edited_by_user_id, verification_status_after, reason, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        rec_id,
                        fname,
                        str(old_val) if old_val is not None else None,
                        str(new_val) if new_val is not None else None,
                        user["id"],
                        row["verification_status"],
                        body.reason or "Patient edit",
                        now,
                    ),
                )

        conn.execute(
            """
            UPDATE health_records SET
                title = :title, event_date = :event_date, provider_name = :provider_name,
                summary_text = :summary_text, structured_data_json = :structured_data_json,
                updated_at = :updated_at
            WHERE id = :id
            """,
            {**fields, "updated_at": now, "id": rec_id},
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="record_updated",
            resource_type="health_record",
            resource_id=rec_id,
            profile_id=row["profile_id"],
        )
        updated = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
    return JSONResponse(_record_dict(updated))


async def confirm_record(request: Request) -> JSONResponse:
    rec_id = request.path_params["rec_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Health record not found")
        get_owned_profile(conn, row["profile_id"], user)

        now = utcnow().isoformat()
        conn.execute(
            """
            INSERT INTO record_revisions (
                id, record_id, field_name, previous_value, new_value,
                edited_by_user_id, verification_status_after, reason, created_at
            ) VALUES (?, ?, 'verification_status', ?, 'patient_confirmed', ?, 'patient_confirmed', 'Patient confirmed extracted record', ?)
            """,
            (str(uuid.uuid4()), rec_id, row["verification_status"], user["id"], now),
        )
        conn.execute(
            "UPDATE health_records SET verification_status = 'patient_confirmed', verified_by_user_id = ?, verified_at = ?, updated_at = ? WHERE id = ?",
            (user["id"], now, now, rec_id),
        )
        conn.execute(
            "UPDATE lab_measurements SET verification_status = 'patient_confirmed' WHERE record_id = ?",
            (rec_id,),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="record_patient_confirmed",
            resource_type="health_record",
            resource_id=rec_id,
            profile_id=row["profile_id"],
        )
        updated = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
    return JSONResponse(_record_dict(updated))


async def list_revisions(request: Request) -> JSONResponse:
    rec_id = request.path_params["rec_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        row = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Health record not found")
        get_owned_profile(conn, row["profile_id"], user)
        revs = conn.execute(
            "SELECT * FROM record_revisions WHERE record_id = ? ORDER BY created_at DESC",
            (rec_id,),
        ).fetchall()
        return JSONResponse([dict(r) for r in revs])


async def get_insights(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        profile = get_owned_profile(conn, profile_id, user)

        labs = conn.execute(
            "SELECT * FROM lab_measurements WHERE profile_id = ? ORDER BY measured_at ASC",
            (profile_id,),
        ).fetchall()
        series: dict[str, list[dict]] = {}
        for l in labs:
            series.setdefault(l["test_name"], []).append(
                {
                    "measured_at": l["measured_at"],
                    "value_numeric": l["value_numeric"],
                    "value_text": l["value_text"],
                    "unit": l["unit"],
                    "reference_range": l["reference_range"],
                    "verification_status": l["verification_status"],
                }
            )

        meds = conn.execute(
            "SELECT id, title, event_date, provider_name, summary_text, verification_status FROM health_records WHERE profile_id = ? AND record_type IN ('prescription', 'medication') ORDER BY event_date DESC",
            (profile_id,),
        ).fetchall()
        follow_ups = conn.execute(
            "SELECT id, title, schedule_time, status FROM reminders WHERE profile_id = ? AND reminder_type IN ('appointment', 'follow_up', 'investigation') AND status = 'active' ORDER BY schedule_time ASC",
            (profile_id,),
        ).fetchall()
        unverified_count = conn.execute(
            "SELECT COUNT(*) AS c FROM health_records WHERE profile_id = ? AND verification_status IN ('ai_extracted', 'unverified', 'conflicting')",
            (profile_id,),
        ).fetchone()["c"]

        missing_indicators: list[str] = []
        if not profile["blood_group"]:
            missing_indicators.append("Blood group not documented")
        if not profile["emergency_contact"]:
            missing_indicators.append("Emergency contact not documented")
        if unverified_count > 0:
            missing_indicators.append(f"{unverified_count} record(s) awaiting review/confirmation")

        return JSONResponse(
            {
                "lab_series": series,
                "medication_history": [dict(m) for m in meds],
                "upcoming_follow_ups": [dict(f) for f in follow_ups],
                "missing_or_incomplete_indicators": missing_indicators,
                "note": "Measurement series reflect documented values only; trends are not a clinical diagnosis.",
            }
        )


record_routes = [
    Route("/api/v1/profiles/{profile_id}/records", list_records, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/records", create_record, methods=["POST"]),
    Route("/api/v1/records/{rec_id}", get_record, methods=["GET"]),
    Route("/api/v1/records/{rec_id}", update_record, methods=["PATCH"]),
    Route("/api/v1/records/{rec_id}/confirm", confirm_record, methods=["POST"]),
    Route("/api/v1/records/{rec_id}/revisions", list_revisions, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/insights", get_insights, methods=["GET"]),
]
