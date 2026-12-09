import json
import uuid
from datetime import datetime, timezone
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from app.database import db_session
from app.deps import get_active_clinician_share, get_current_user, require_role
from app.routers.helpers import parse_json_body
from app.schemas.schemas import ClinicianNoteCreate, ClinicianVerifyRequest
from app.security import utcnow
from app.services.audit_service import log_audit
from app.services.pdf_export import build_health_summary_pdf


def _is_active_share(row) -> bool:
    if row["revoked_at"] is not None:
        return False
    exp = datetime.fromisoformat(row["expires_at"])
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    return exp > utcnow()


async def list_shared_patients(request: Request) -> JSONResponse:
    with db_session() as conn:
        clinician = get_current_user(request, conn)
        require_role(clinician, "clinician")
        rows = conn.execute(
            """
            SELECT cs.*, pp.full_name AS patient_name, pp.blood_group, pp.date_of_birth
            FROM consent_shares cs
            JOIN patient_profiles pp ON pp.id = cs.profile_id
            WHERE cs.clinician_user_id = ?
            ORDER BY cs.created_at DESC
            """,
            (clinician["id"],),
        ).fetchall()
        active_list = []
        for r in rows:
            if _is_active_share(r):
                active_list.append(
                    {
                        "share_id": r["id"],
                        "profile_id": r["profile_id"],
                        "patient_name": r["patient_name"],
                        "blood_group": r["blood_group"],
                        "date_of_birth": r["date_of_birth"],
                        "purpose": r["purpose"],
                        "allowed_record_ids": json.loads(r["allowed_record_ids_json"] or "[]"),
                        "expires_at": r["expires_at"],
                    }
                )
        return JSONResponse(active_list)


async def get_shared_timeline(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        clinician = get_current_user(request, conn)
        require_role(clinician, "clinician")
        share = get_active_clinician_share(conn, profile_id, clinician)
        allowed_ids = set(json.loads(share["allowed_record_ids_json"] or "[]"))

        profile = conn.execute("SELECT * FROM patient_profiles WHERE id = ?", (profile_id,)).fetchone()
        all_records = conn.execute(
            "SELECT * FROM health_records WHERE profile_id = ? ORDER BY event_date DESC",
            (profile_id,),
        ).fetchall()
        shared_records = [
            {
                "id": r["id"],
                "source_document_id": r["source_document_id"],
                "record_type": r["record_type"],
                "title": r["title"],
                "event_date": r["event_date"],
                "provider_name": r["provider_name"],
                "summary_text": r["summary_text"],
                "verification_status": r["verification_status"],
                "source_origin": r["source_origin"],
                "conflict_notes": r["conflict_notes"],
            }
            for r in all_records
            if r["id"] in allowed_ids
        ]
        notes = conn.execute(
            "SELECT * FROM clinician_notes WHERE profile_id = ? ORDER BY created_at DESC",
            (profile_id,),
        ).fetchall()

        log_audit(
            conn,
            actor_user_id=clinician["id"],
            actor_role=clinician["role"],
            action="clinician_viewed_shared_timeline",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
            details={"shared_record_count": len(shared_records)},
        )

        return JSONResponse(
            {
                "patient": {
                    "id": profile["id"],
                    "full_name": profile["full_name"],
                    "date_of_birth": profile["date_of_birth"],
                    "blood_group": profile["blood_group"],
                    "allergies": json.loads(profile["allergies_json"] or "[]"),
                    "conditions": json.loads(profile["conditions_json"] or "[]"),
                },
                "share": {
                    "id": share["id"],
                    "purpose": share["purpose"],
                    "expires_at": share["expires_at"],
                },
                "records": shared_records,
                "clinician_notes": [dict(n) for n in notes],
            }
        )


async def verify_record(request: Request) -> JSONResponse:
    rec_id = request.path_params["rec_id"]
    body = await parse_json_body(request, ClinicianVerifyRequest)
    with db_session() as conn:
        clinician = get_current_user(request, conn)
        require_role(clinician, "clinician")
        rec = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
        if not rec:
            raise HTTPException(status_code=404, detail="Health record not found")

        share = get_active_clinician_share(conn, rec["profile_id"], clinician)
        allowed_ids = set(json.loads(share["allowed_record_ids_json"] or "[]"))
        if rec_id not in allowed_ids:
            raise HTTPException(status_code=403, detail="This record was not shared by the patient")

        now = utcnow().isoformat()
        new_title = body.corrected_title or rec["title"]
        new_summary = body.corrected_summary if body.corrected_summary is not None else rec["summary_text"]

        for field, old_v, new_v in [
            ("title", rec["title"], new_title),
            ("summary_text", rec["summary_text"], new_summary),
            ("verification_status", rec["verification_status"], body.verification_status),
        ]:
            if str(old_v) != str(new_v):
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
                        field,
                        str(old_v),
                        str(new_v),
                        clinician["id"],
                        body.verification_status,
                        body.reason or "Clinician review",
                        now,
                    ),
                )

        conn.execute(
            """
            UPDATE health_records SET
                title = ?, summary_text = ?, verification_status = ?,
                verified_by_user_id = ?, verified_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_title, new_summary, body.verification_status, clinician["id"], now, now, rec_id),
        )
        conn.execute(
            "UPDATE lab_measurements SET verification_status = ? WHERE record_id = ?",
            (body.verification_status, rec_id),
        )
        log_audit(
            conn,
            actor_user_id=clinician["id"],
            actor_role=clinician["role"],
            action="clinician_verified_record",
            resource_type="health_record",
            resource_id=rec_id,
            profile_id=rec["profile_id"],
            details={"status": body.verification_status},
        )
        updated = conn.execute("SELECT * FROM health_records WHERE id = ?", (rec_id,)).fetchone()
    return JSONResponse(dict(updated))


async def add_clinician_note(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    body = await parse_json_body(request, ClinicianNoteCreate)
    with db_session() as conn:
        clinician = get_current_user(request, conn)
        require_role(clinician, "clinician")
        share = get_active_clinician_share(conn, profile_id, clinician)
        note_id = str(uuid.uuid4())
        now = utcnow().isoformat()
        follow_up = body.follow_up_date.isoformat() if body.follow_up_date else None
        conn.execute(
            """
            INSERT INTO clinician_notes (
                id, profile_id, clinician_user_id, consent_share_id, note_text, follow_up_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (note_id, profile_id, clinician["id"], share["id"], body.note_text, follow_up, now),
        )
        log_audit(
            conn,
            actor_user_id=clinician["id"],
            actor_role=clinician["role"],
            action="clinician_note_added",
            resource_type="clinician_note",
            resource_id=note_id,
            profile_id=profile_id,
        )
    return JSONResponse(
        {
            "id": note_id,
            "profile_id": profile_id,
            "note_text": body.note_text,
            "follow_up_date": follow_up,
            "created_at": now,
        },
        status_code=201,
    )


async def export_handover_pdf(request: Request) -> Response:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        clinician = get_current_user(request, conn)
        require_role(clinician, "clinician")
        share = get_active_clinician_share(conn, profile_id, clinician)
        allowed_ids = set(json.loads(share["allowed_record_ids_json"] or "[]"))

        profile = conn.execute("SELECT * FROM patient_profiles WHERE id = ?", (profile_id,)).fetchone()
        records = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM health_records WHERE profile_id = ? ORDER BY event_date DESC",
                (profile_id,),
            ).fetchall()
            if r["id"] in allowed_ids
        ]
        notes = [
            dict(n)
            for n in conn.execute(
                "SELECT * FROM clinician_notes WHERE profile_id = ? ORDER BY created_at DESC",
                (profile_id,),
            ).fetchall()
        ]

        sections = [
            (
                "Patient Summary (Consent-Scoped)",
                [
                    f"Patient: {profile['full_name']} | DOB: {profile['date_of_birth'] or 'N/A'} | Blood Group: {profile['blood_group'] or 'N/A'}",
                    f"Reviewing Clinician: {clinician['full_name']} ({clinician['facility_name'] or 'Local Clinic'})",
                ],
            ),
            (
                "Reviewed Shared Records",
                [
                    f"[{r['event_date']}] {r['title']} ({r['verification_status']}): {r['summary_text'][:200]}"
                    for r in records
                ]
                or ["No shared records."],
            ),
            (
                "Clinician Notes & Follow-ups",
                [
                    f"[{n['created_at'][:10]}] {n['note_text']} (Follow-up: {n['follow_up_date'] or 'None'})"
                    for n in notes
                ]
                or ["No clinician notes recorded."],
            ),
        ]
        pdf_bytes = build_health_summary_pdf(
            title="JeevaCare — Clinician Handover Summary",
            subtitle=f"Generated: {utcnow().strftime('%Y-%m-%d %H:%M UTC')} | Share ID: {share['id'][:8]}",
            sections=sections,
            disclaimer="Generated from patient-consented records in JeevaCare prototype. Not a certified EMR.",
        )
        log_audit(
            conn,
            actor_user_id=clinician["id"],
            actor_role=clinician["role"],
            action="clinician_handover_exported",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
        )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="jeevacare-handover-{profile_id[:8]}.pdf"'},
    )


clinician_routes = [
    Route("/api/v1/clinician/shares", list_shared_patients, methods=["GET"]),
    Route("/api/v1/clinician/patients/{profile_id}/timeline", get_shared_timeline, methods=["GET"]),
    Route("/api/v1/clinician/records/{rec_id}/verify", verify_record, methods=["POST"]),
    Route("/api/v1/clinician/patients/{profile_id}/notes", add_clinician_note, methods=["POST"]),
    Route("/api/v1/clinician/patients/{profile_id}/handover", export_handover_pdf, methods=["GET"]),
]
