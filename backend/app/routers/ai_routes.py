import json
import uuid
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.database import db_session
from app.deps import get_current_user, get_owned_profile
from app.routers.helpers import parse_json_body
from app.schemas.schemas import AIAskRequest
from app.security import utcnow
from app.services.ai_companion import answer_companion_question
from app.services.audit_service import log_audit


async def get_ai_history(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        rows = conn.execute(
            "SELECT * FROM ai_conversations WHERE profile_id = ? ORDER BY created_at ASC",
            (profile_id,),
        ).fetchall()
        out = [
            {
                "id": r["id"],
                "profile_id": r["profile_id"],
                "mode": r["mode"],
                "user_message": r["user_message"],
                "assistant_response": r["assistant_response"],
                "cited_record_ids": json.loads(r["cited_record_ids_json"] or "[]"),
                "ai_model_used": r["ai_model_used"],
                "ai_available": bool(r["ai_available"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
        return JSONResponse(out)


async def ask_ai(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    body = await parse_json_body(request, AIAskRequest)
    with db_session() as conn:
        user = get_current_user(request, conn)
        profile = get_owned_profile(conn, profile_id, user)
        res = answer_companion_question(
            conn,
            profile=profile,
            question=body.question,
            mode=body.mode,
            language=body.language,
        )
        conv_id = str(uuid.uuid4())
        now = utcnow().isoformat()
        cited_ids = [c["record_id"] for c in res["citations"]]
        conn.execute(
            """
            INSERT INTO ai_conversations (
                id, profile_id, user_id, mode, user_message, assistant_response,
                cited_record_ids_json, ai_model_used, ai_available, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                conv_id,
                profile_id,
                user["id"],
                body.mode,
                body.question,
                res["answer"],
                json.dumps(cited_ids),
                res["ai_model_used"],
                1 if res["ai_available"] else 0,
                now,
            ),
        )
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="ai_companion_queried",
            resource_type="ai_conversation",
            resource_id=conv_id,
            profile_id=profile_id,
            details={"mode": body.mode, "ai_available": res["ai_available"]},
        )

    return JSONResponse(
        {
            "conversation_id": conv_id,
            "mode": body.mode,
            "answer": res["answer"],
            "citations": res["citations"],
            "ai_available": res["ai_available"],
            "ai_model_used": res["ai_model_used"],
            "safety_notice": res["safety_notice"],
        }
    )


async def clear_ai_history(request: Request) -> JSONResponse:
    profile_id = request.path_params["profile_id"]
    with db_session() as conn:
        user = get_current_user(request, conn)
        get_owned_profile(conn, profile_id, user)
        conn.execute("DELETE FROM ai_conversations WHERE profile_id = ?", (profile_id,))
        log_audit(
            conn,
            actor_user_id=user["id"],
            actor_role=user["role"],
            action="ai_history_cleared",
            resource_type="ai_conversation",
            profile_id=profile_id,
        )
    return JSONResponse({"status": "cleared"})


ai_routes = [
    Route("/api/v1/profiles/{profile_id}/ai/history", get_ai_history, methods=["GET"]),
    Route("/api/v1/profiles/{profile_id}/ai/ask", ask_ai, methods=["POST"]),
    Route("/api/v1/profiles/{profile_id}/ai/history", clear_ai_history, methods=["DELETE"]),
]
