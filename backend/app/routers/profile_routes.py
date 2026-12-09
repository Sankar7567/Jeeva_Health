import json
import uuid
from datetime import date
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.database import db_session
from app.deps import get_current_user, get_owned_profile, require_role
from app.routers.helpers import parse_json_body
from app.schemas.schemas import ProfileCreate, ProfileUpdate
from app.security import utcnow
from app.services.audit_service import log_audit


def _calc_age(dob_str: str | None) -> int | None:
    if not dob_str:
        return None
    try:
        dob = date.fromisoformat(dob_str)
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except ValueError:
        return None


def _profile_dict(row) -> dict:
    return {
        "id": row["id"],
        "account_user_id": row["account_user_id"],
        "full_name": row["full_name"],
        "date_of_birth": row["date_of_birth"],
        "age_years": _calc_age(row["date_of_birth"]),
        "relationship_type": row["relationship_type"],
        "gender": row["gender"],
        "contact_phone": row["contact_phone"],
        "emergency_contact": row["emergency_contact"],
        "blood_group": row["blood_group"],
        "allergies": json.loads(row["allergies_json"] or "[]"),
        "conditions": json.loads(row["conditions_json"] or "[]"),
        "surgeries": json.loads(row["surgeries_json"] or "[]"),
        "hospitalisations": json.loads(row["hospitalisations_json"] or "[]"),
        "notes": row["notes"],
        "is_demo_data": bool(row["is_demo_data"]),
        "created_at": row["created_at"],
    }


async def list_profiles(request: Request) -> JSONResponse:
    with db_session() as conn:
        user = get_current_user(request, conn)
        rows = conn.execute(
            "SELECT * FROM patient_profiles WHERE account_user_id = ? ORDER BY created_at ASC",
            (user["id"],),
        ).fetchall()
        return JSONResponse([_profile_dict(r) for r in rows])


async def create_profile(request: Request) -> JSONResponse:
    body = await parse_json_body(request, ProfileCreate)
    now = utcnow().isoformat()
    profile_id = str(uuid.uuid4())
    with db_session() as conn:
        user = get_current_user(request, conn)
        require_role(user, "patient")
        conn.execute(
            """
            INSERT INTO patient_profiles (
                id, account_user_id, full_name, date_of_birth, relationship_type,
                gender, contact_phone, emergency_contact, blood_group,
                allergies_json, conditions_json, surgeries_json, hospitalisations_json,
                notes, is_demo_data, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                profile_id,
                user["id"],
                body.full_name.strip(),
                body.date_of_birth.isoformat() if body.date_of_birth else None,
                body.relationship_type,
                body.gender,
                body.contact_phone,
                body.emergency_contact,
                body.blood_group,
                json.dumps(body.allergies),
                json.dumps(body.conditions),
                json.dumps(body.surgeries),
                json.dumps(body.hospitalisations),
                body.notes,
                1 if body.is_demo_data else 0,
                now,
                now,
            ),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="profile_created",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
        )
        row = conn.execute("SELECT * FROM patient_profiles WHERE id = ?", (profile_id,)).fetchone()
    return JSONResponse(_profile_dict(row), status_code=201)


async def get_profile(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        profile = get_owned_profile(conn, profile_id, user)
        return JSONResponse(_profile_dict(profile))


async def update_profile(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    body = await parse_json_body(request, ProfileUpdate)
    with db_session() as conn:
        user = get_current_user(request, conn)
        profile = get_owned_profile(conn, profile_id, user)
        updates = body.model_dump(exclude_unset=True)
        mapping = {
            "full_name": updates.get("full_name", profile["full_name"]),
            "date_of_birth": updates["date_of_birth"].isoformat()
            if updates.get("date_of_birth") is not None
            else (None if "date_of_birth" in updates else profile["date_of_birth"]),
            "relationship_type": updates.get("relationship_type", profile["relationship_type"]),
            "gender": updates.get("gender", profile["gender"]),
            "contact_phone": updates.get("contact_phone", profile["contact_phone"]),
            "emergency_contact": updates.get("emergency_contact", profile["emergency_contact"]),
            "blood_group": updates.get("blood_group", profile["blood_group"]),
            "allergies_json": json.dumps(updates["allergies"]) if "allergies" in updates else profile["allergies_json"],
            "conditions_json": json.dumps(updates["conditions"]) if "conditions" in updates else profile["conditions_json"],
            "surgeries_json": json.dumps(updates["surgeries"]) if "surgeries" in updates else profile["surgeries_json"],
            "hospitalisations_json": json.dumps(updates["hospitalisations"])
            if "hospitalisations" in updates
            else profile["hospitalisations_json"],
            "notes": updates.get("notes", profile["notes"]),
            "updated_at": utcnow().isoformat(),
        }
        conn.execute(
            """
            UPDATE patient_profiles SET
                full_name = :full_name,
                date_of_birth = :date_of_birth,
                relationship_type = :relationship_type,
                gender = :gender,
                contact_phone = :contact_phone,
                emergency_contact = :emergency_contact,
                blood_group = :blood_group,
                allergies_json = :allergies_json,
                conditions_json = :conditions_json,
                surgeries_json = :surgeries_json,
                hospitalisations_json = :hospitalisations_json,
                notes = :notes,
                updated_at = :updated_at
            WHERE id = :id
            """,
            {**mapping, "id": profile_id},
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="profile_updated",
            resource_type="patient_profile",
            resource_id=profile_id,
            profile_id=profile_id,
        )
        row = conn.execute("SELECT * FROM patient_profiles WHERE id = ?", (profile_id,)).fetchone()
    return JSONResponse(_profile_dict(row))


async def delete_profile(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        conn.execute("DELETE FROM patient_profiles WHERE id = ?", (profile_id,))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="profile_deleted",
            resource_type="patient_profile",
            resource_id=profile_id,
        )
    return JSONResponse({"status": "deleted"})


profile_routes = [
    Route("/api/v1/profiles", list_profiles, methods=["GET"]),
    Route("/api/v1/profiles", create_profile, methods=["POST"]),
    Route("/api/v1/profiles/{profile_id}", get_profile, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}", update_profile, methods=["PATCH"]),
    Route("/api/v1/profiles/{profile_id}", delete_profile, methods=["DELETE"]),
]
