import hashlib
import json
import uuid
from datetime import date
from pathlib import Path
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from app.config import settings
from app.database import db_session
from app.deps import get_current_user, get_owned_profile
from app.security import utcnow
from app.services.audit_service import log_audit
from app.services.doc_intelligence import ALLOWED_MIME_TYPES, run_document_pipeline, validate_file_magic


def _doc_dict(row) -> dict:
    return {
        "id": row["id"],
        "profile_id": row["profile_id"],
        "original_filename": row["original_filename"],
        "mime_type": row["mime_type"],
        "file_size_bytes": row["file_size_bytes"],
        "sha256_hash": row["sha256_hash"],
        "category": row["category"],
        "document_date": row["document_date"],
        "provider_name": row["provider_name"],
        "ocr_status": row["ocr_status"],
        "ocr_text": row["ocr_text"],
        "extraction": json.loads(row["extraction_json"]) if row["extraction_json"] else None,
        "extraction_confidence": row["extraction_confidence"],
        "duplicate_of_document_id": row["duplicate_of_document_id"],
        "created_at": row["created_at"],
    }


def _process_and_stage_records(conn, doc_row: dict) -> dict:
    existing_recs = [
        dict(r)
        for r in conn.execute(
            "SELECT id, title, event_date, record_type FROM health_records WHERE profile_id = ?",
            (doc_row["profile_id"],),
        ).fetchall()
    ]
    res = run_document_pipeline(
        file_path=Path(doc_row["stored_path"]),
        mime_type=doc_row["mime_type"],
        hint_category=doc_row["category"],
        existing_records=existing_recs,
    )
    doc_date = doc_row["document_date"] or res["document_date"]
    provider = doc_row["provider_name"] or res["provider_name"]
    category = res["category"] if doc_row["category"] == "other" else doc_row["category"]

    conn.execute(
        """
        UPDATE documents SET
            ocr_status = ?, ocr_text = ?, extraction_json = ?,
            extraction_confidence = ?, category = ?, document_date = ?, provider_name = ?
        WHERE id = ?
        """,
        (
            res["ocr_status"],
            res["ocr_text"],
            json.dumps(res["extraction"]),
            res["confidence"],
            category,
            doc_date,
            provider,
            doc_row["id"],
        ),
    )

    # Create an unverified ai_extracted draft health record if not already created for this document
    existing_draft = conn.execute(
        "SELECT id FROM health_records WHERE source_document_id = ?", (doc_row["id"],)
    ).fetchone()
    if not existing_draft:
        rec_id = str(uuid.uuid4())
        now = utcnow().isoformat()
        event_date = doc_date or date.today().isoformat()
        rec_type_map = {
            "prescription": "prescription",
            "lab_report": "lab_test",
            "discharge_summary": "hospitalisation",
            "consultation_note": "consultation",
            "imaging_report": "procedure",
            "vaccination_record": "vaccination",
            "referral_letter": "referral",
        }
        rec_type = rec_type_map.get(category, "observation")
        conflicts = res["extraction"].get("conflicts") or []
        v_status = "conflicting" if conflicts else "ai_extracted"
        summary = (res["ocr_text"] or "").strip()[:600] or res["extraction"]["notes"]

        conn.execute(
            """
            INSERT INTO health_records (
                id, profile_id, source_document_id, record_type, title, event_date,
                provider_name, summary_text, structured_data_json, verification_status,
                source_origin, conflict_notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ai', ?, ?, ?)
            """,
            (
                rec_id,
                doc_row["profile_id"],
                doc_row["id"],
                rec_type,
                f"{category.replace('_', ' ').title()}: {doc_row['original_filename']}",
                event_date,
                provider,
                summary,
                json.dumps(res["extraction"]),
                v_status,
                "; ".join(conflicts) if conflicts else None,
                now,
                now,
            ),
        )
        for lab in res["extraction"].get("lab_measurements", []):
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
                    doc_row["profile_id"],
                    lab["test_name"],
                    lab.get("value_numeric"),
                    lab["value_text"],
                    lab.get("unit"),
                    lab.get("reference_range"),
                    event_date,
                    v_status,
                ),
            )
    return conn.execute("SELECT * FROM documents WHERE id = ?", (doc_row["id"],)).fetchone()


async def list_documents(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    q = (request.query_params.get("q") or "").strip().lower()
    category = request.query_params.get("category")
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        rows = conn.execute(
            "SELECT * FROM documents WHERE profile_id = ? ORDER BY created_at DESC",
            (profile_id,),
        ).fetchall()
        docs = [_doc_dict(r) for r in rows]
        if category:
            docs = [d for d in docs if d["category"] == category]
        if q:
            docs = [
                d
                for d in docs
                if q in d["original_filename"].lower()
                or q in (d["provider_name"] or "").lower()
                or q in (d["ocr_text"] or "").lower()
            ]
        return JSONResponse(docs)


async def upload_document(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        raise HTTPException(status_code=400, detail="Missing file field")

    content = await upload.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB limit")

    filename = Path(getattr(upload, "filename", "document") or "document").name
    declared_mime = getattr(upload, "content_type", "application/octet-stream") or "application/octet-stream"
    try:
        canonical_mime = validate_file_magic(content, declared_mime, filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    category = str(form.get("category") or "other")
    doc_date = str(form.get("document_date") or "").strip() or None
    provider_name = str(form.get("provider_name") or "").strip() or None
    client_upload_id = request.headers.get("Idempotency-Key") or str(form.get("client_upload_id") or "").strip() or None
    auto_process = str(form.get("auto_process") or "true").lower() == "true"

    sha256 = hashlib.sha256(content).hexdigest()

    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)

        if client_upload_id:
            idem = conn.execute(
                "SELECT * FROM documents WHERE profile_id = ? AND client_upload_id = ?",
                (profile_id, client_upload_id),
            ).fetchone()
            if idem:
                return JSONResponse(_doc_dict(idem), status_code=200)

        dup = conn.execute(
            "SELECT id FROM documents WHERE profile_id = ? AND sha256_hash = ?",
            (profile_id, sha256),
        ).fetchone()

        doc_id = str(uuid.uuid4())
        ext = ALLOWED_MIME_TYPES[canonical_mime]
        profile_dir = settings.upload_path / profile_id
        profile_dir.mkdir(parents=True, exist_ok=True)
        stored_path = profile_dir / f"{doc_id}{ext}"
        stored_path.write_bytes(content)

        now = utcnow().isoformat()
        conn.execute(
            """
            INSERT INTO documents (
                id, profile_id, uploaded_by_user_id, client_upload_id, original_filename,
                stored_path, mime_type, file_size_bytes, sha256_hash, category,
                document_date, provider_name, ocr_status, duplicate_of_document_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                doc_id,
                profile_id,
                user["id"],
                client_upload_id,
                filename,
                str(stored_path),
                canonical_mime,
                len(content),
                sha256,
                category,
                doc_date,
                provider_name,
                dup["id"] if dup else None,
                now,
            ),
        )
        doc_row = dict(conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone())
        if auto_process:
            doc_row = dict(_process_and_stage_records(conn, doc_row))

        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="document_uploaded",
            resource_type="document",
            resource_id=doc_id,
            profile_id=profile_id,
            details={"mime_type": canonical_mime, "size_bytes": len(content), "duplicate": bool(dup)},
        )

    return JSONResponse(_doc_dict(doc_row), status_code=201)


async def get_document(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        get_owned_profile(conn, doc["profile_id"], user)
        return JSONResponse(_doc_dict(doc))


async def download_document_file(request: Request):
    doc_id = request.path_params["doc_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        get_owned_profile(conn, doc["profile_id"], user)
        p = Path(doc["stored_path"])
        if not p.exists():
            raise HTTPException(status_code=404, detail="Stored file missing")
        return FileResponse(p, media_type=doc["mime_type"], filename=doc["original_filename"])


async def process_document(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        get_owned_profile(conn, doc["profile_id"], user)
        updated = _process_and_stage_records(conn, dict(doc))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="document_processed",
            resource_type="document",
            resource_id=doc_id,
            profile_id=doc["profile_id"],
        )
        return JSONResponse(_doc_dict(updated))


async def delete_document(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        get_owned_profile(conn, doc["profile_id"], user)
        p = Path(doc["stored_path"])
        if p.exists():
            p.unlink(missing_ok=True)
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="document_deleted",
            resource_type="document",
            resource_id=doc_id,
            profile_id=doc["profile_id"],
        )
    return JSONResponse({"status": "deleted"})


document_routes = [
    Route("/api/v1/profiles/{profile_id}/documents", list_documents, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/documents", upload_document, methods=["POST"]),
    Route("/api/v1/documents/{doc_id}", get_document, methods=["GET"]),
    Route("/api/v1/documents/{doc_id}/file", download_document_file, methods=["GET"]),
    Route("/api/v1/documents/{doc_id}/process", process_document, methods=["POST"]),
    Route("/api/v1/documents/{doc_id}", delete_document, methods=["DELETE"]),
]
