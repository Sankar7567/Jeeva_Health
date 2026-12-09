import hashlib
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


async def export_backup(request: Request) -> JSONResponse:
    with db_session() as conn:
        user = get_current_user(request, conn)
        profiles = conn.execute(
            "SELECT * FROM patient_profiles WHERE account_user_id = ? ORDER BY created_at ASC",
            (user["id"],),
        ).fetchall()
        prof_list = []
        for p in profiles:
            recs = conn.execute(
                "SELECT id, record_type, title, event_date, provider_name, summary_text, verification_status, source_origin FROM health_records WHERE profile_id = ?",
                (p["id"],),
            ).fetchall()
            prof_list.append(
                {
                    "id": p["id"],
                    "full_name": p["full_name"],
                    "date_of_birth": p["date_of_birth"],
                    "relationship_type": p["relationship_type"],
                    "blood_group": p["blood_group"],
                    "allergies": json.loads(p["allergies_json"] or "[]"),
                    "conditions": json.loads(p["conditions_json"] or "[]"),
                    "records": [dict(r) for r in recs],
                }
            )
        payload = {"schema_version": 2, "exported_at": utcnow().isoformat(), "account_user_id": user["id"], "profiles": prof_list}
        canonical = json.dumps(payload, sort_keys=True)
        checksum = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        log_audit(conn, actor_user_id=user["id"], actor_role=user["role"], action="backup_exported", resource_type="backup")
        return JSONResponse({"sha256": checksum, "payload": payload})


async def restore_backup(request: Request) -> JSONResponse:
    try:
        body = await request.json()
        expected = body["sha256"]
        payload = body["payload"]
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid backup JSON structure")

    actual = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
    if expected != actual:
        raise HTTPException(status_code=400, detail="Backup integrity checksum mismatch")

    now = utcnow().isoformat()
    imported = 0
    with db_session() as conn:
        user = get_current_user(request, conn)
        existing_profs = {
            r["full_name"].lower(): r["id"]
            for r in conn.execute("SELECT id, full_name FROM patient_profiles WHERE account_user_id = ?", (user["id"],)).fetchall()
        }
        for po in payload.get("profiles", []):
            pname = po["full_name"]
            pid = existing_profs.get(pname.lower())
            if not pid:
                pid = str(uuid.uuid4())
                conn.execute(
                    """
                    INSERT INTO patient_profiles (id, account_user_id, full_name, date_of_birth, relationship_type, blood_group, allergies_json, conditions_json, surgeries_json, hospitalisations_json, is_demo_data, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, '[]', '[]', 0, ?, ?)
                    """,
                    (pid, user["id"], pname, po.get("date_of_birth"), po.get("relationship_type", "self"), po.get("blood_group"), json.dumps(po.get("allergies", [])), json.dumps(po.get("conditions", [])), now, now),
                )
            existing_recs = {r["id"] for r in conn.execute("SELECT id FROM health_records WHERE profile_id = ?", (pid,)).fetchall()}
            for ro in po.get("records", []):
                if ro["id"] not in existing_recs:
                    conn.execute(
                        """
                        INSERT INTO health_records (id, profile_id, record_type, title, event_date, provider_name, summary_text, structured_data_json, verification_status, source_origin, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, '{}', ?, ?, ?, ?)
                        """,
                        (ro["id"], pid, ro["record_type"], ro["title"], ro["event_date"], ro.get("provider_name"), ro.get("summary_text", ""), ro.get("verification_status", "patient_entered"), ro.get("source_origin", "patient"), now, now),
                    )
                    imported += 1
        log_audit(conn, actor_user_id=user["id"], actor_role=user["role"], action="backup_restored", resource_type="backup", details={"imported": imported})
    return JSONResponse({"status": "restored", "imported_records": imported})


share_routes = [
    Route("/api/v1/profiles/{profile_id}/export/pdf", export_profile_pdf, methods=["GET"]),
    Route("/api/v1/clinicians", list_clinicians, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/shares", list_shares, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/shares", create_share, methods=["POST"]),
    Route("/api/v1/shares/{share_id}/revoke", revoke_share, methods=["POST"]),
    Route("/api/v1/backup/export", export_backup, methods=["GET"]),
    Route("/api/v1/backup/restore", restore_backup, methods=["POST"]),
]
