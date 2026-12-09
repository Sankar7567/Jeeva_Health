import json
import uuid
from datetime import timedelta
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from app.database import db_session
from app.deps import get_current_user, get_owned_profile
from app.routers.helpers import parse_json_body
from app.schemas.schemas import ShareCreate
from app.security import utcnow
from app.services.audit_service import log_audit
from app.services.pdf_export import build_health_summary_pdf


async def export_profile_pdf(request: Request) -> Response:
    profile_id = request.path_params["profile_id"]
    selected_ids_param = request.query_params.get("record_ids")
    selected_ids = {s.strip() for s in selected_ids_param.split(",") if s.strip()} if selected_ids_param else None

    with db_session() as conn:
        user = get_current_user(request, conn)
        profile = get_owned_profile(conn, profile_id, user)
        rows = conn.execute(
            "SELECT * FROM health_records WHERE profile_id = ? ORDER BY event_date DESC",
            (profile_id,),
        ).fetchall()
        records = [dict(r) for r in rows]
        if selected_ids is not None:
            records = [r for r in records if r["id"] in selected_ids]

        verified = [r for r in records if r["verification_status"] in ("patient_confirmed", "clinician_verified", "patient_entered")]
        unverified = [r for r in records if r["verification_status"] in ("ai_extracted", "unverified", "conflicting")]

        sections: list[tuple[str, list[str]]] = [
            (
                "Patient Overview",
                [
                    f"Name: {profile['full_name']} | Relationship: {profile['relationship_type']}",
                    f"DOB: {profile['date_of_birth'] or 'Not documented'} | Blood Group: {profile['blood_group'] or 'Not documented'}",
                    f"Allergies: {', '.join(json.loads(profile['allergies_json'] or '[]')) or 'None documented'}",
                    f"Conditions: {', '.join(json.loads(profile['conditions_json'] or '[]')) or 'None documented'}",
                ],
            ),
            (
                "Confirmed & Patient-Entered Records",
                [
                    f"[{r['event_date']}] ({r['record_type']}) {r['title']} [{r['verification_status']}] - {r['summary_text'][:220]}"
                    for r in verified
                ]
                or ["No confirmed records in this selection."],
            ),
        ]
        if unverified:
            sections.append(
                (
                    "Unverified / AI-Extracted Records (Pending Review)",
                    [
                        f"[{r['event_date']}] ({r['record_type']}) {r['title']} [{r['verification_status']}] - {r['summary_text'][:220]}"
                        for r in unverified
                    ],
                )
            )

        pdf_bytes = build_health_summary_pdf(
            title="JeevaCare — Personal Health Summary",
            subtitle=f"Generated: {utcnow().strftime('%Y-%m-%d %H:%M UTC')} | Profile ID: {profile_id}",
            sections=sections,
            disclaimer="This export distinguishes confirmed records from unverified AI-extracted drafts. It is not a certified EMR.",
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="profile_pdf_exported",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
            details={"record_count": len(records)},
        )

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="jeevacare-summary-{profile_id[:8]}.pdf"'},
    )


async def list_clinicians(request: Request) -> JSONResponse:
    with db_session() as conn:
        get_current_user(request, conn)
        rows = conn.execute(
            "SELECT id, full_name, email, facility_name, specialty FROM users WHERE role = 'clinician' AND is_active = 1"
        ).fetchall()
        return JSONResponse([dict(r) for r in rows])


async def list_shares(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        rows = conn.execute(
            """
            SELECT cs.*, u.full_name AS clinician_name
            FROM consent_shares cs
            JOIN users u ON u.id = cs.clinician_user_id
            WHERE cs.profile_id = ?
            ORDER BY cs.created_at DESC
            """,
            (profile_id,),
        ).fetchall()
        return JSONResponse(
            [
                {
                    "id": r["id"],
                    "profile_id": r["profile_id"],
                    "clinician_user_id": r["clinician_user_id"],
                    "clinician_name": r["clinician_name"],
                    "allowed_record_ids": json.loads(r["allowed_record_ids_json"] or "[]"),
                    "purpose": r["purpose"],
                    "expires_at": r["expires_at"],
                    "revoked_at": r["revoked_at"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
        )


async def create_share(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    body = await parse_json_body(request, ShareCreate)
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)

        clinician = conn.execute(
            "SELECT id, full_name FROM users WHERE id = ? AND role = 'clinician' AND is_active = 1",
            (body.clinician_user_id,),
        ).fetchone()
        if not clinician:
            raise HTTPException(status_code=404, detail="Target clinician not found or inactive")

        # Verify all allowed_record_ids belong to this profile
        valid_ids = {
            r["id"]
            for r in conn.execute("SELECT id FROM health_records WHERE profile_id = ?", (profile_id,)).fetchall()
        }
        invalid = [rid for rid in body.allowed_record_ids if rid not in valid_ids]
        if invalid:
            raise HTTPException(status_code=400, detail="One or more record IDs do not belong to this profile")

        share_id = str(uuid.uuid4())
        now = utcnow()
        expires_at = (now + timedelta(hours=body.expires_in_hours)).isoformat()
        conn.execute(
            """
            INSERT INTO consent_shares (
                id, profile_id, granted_by_user_id, clinician_user_id,
                allowed_record_ids_json, purpose, expires_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                share_id,
                profile_id,
                user["id"],
                body.clinician_user_id,
                json.dumps(body.allowed_record_ids),
                body.purpose,
                expires_at,
                now.isoformat(),
            ),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="consent_share_granted",
            resource_type="consent_share",
            resource_id=share_id,
            profile_id=profile_id,
            details={"clinician_user_id": body.clinician_user_id, "record_count": len(body.allowed_record_ids)},
        )

    return JSONResponse(
        {
            "id": share_id,
            "profile_id": profile_id,
            "clinician_user_id": body.clinician_user_id,
            "clinician_name": clinician["full_name"],
            "allowed_record_ids": body.allowed_record_ids,
            "purpose": body.purpose,
            "expires_at": expires_at,
            "revoked_at": None,
            "created_at": now.isoformat(),
        },
        status_code=201,
    )


async def revoke_share(request: Request) -> JSONResponse:
    share_id = request.path_params["share_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        share = conn.execute("SELECT * FROM consent_shares WHERE id = ?", (share_id,)).fetchone()
        if not share:
            raise HTTPException(status_code=404, detail="Share grant not found")
        get_owned_profile(conn, share["profile_id"], user)
        now = utcnow().isoformat()
        conn.execute("UPDATE consent_shares SET revoked_at = ? WHERE id = ?", (now, share_id))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="consent_share_revoked",
            resource_type="consent_share",
            resource_id=share_id,
            profile_id=share["profile_id"],
        )
    return JSONResponse({"status": "revoked", "revoked_at": now})


share_routes = [
    Route("/api/v1/profiles/{profile_id}/export/pdf", export_profile_pdf, methods=["GET"]),
    Route("/api/v1/clinicians", list_clinicians, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/shares", list_shares, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/shares", create_share, methods=["POST"]),
    Route("/api/v1/shares/{share_id}/revoke", revoke_share, methods=["POST"]),
]
