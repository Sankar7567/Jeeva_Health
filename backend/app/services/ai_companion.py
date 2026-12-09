import sqlite3
from typing import Any

from app.ai.provider import generate_completion, is_ai_enabled


EMERGENCY_KEYWORDS = [
    "chest pain",
    "shortness of breath",
    "difficulty breathing",
    "severe bleeding",
    "unconscious",
    "stroke",
    "seizure",
    "suicidal",
    "heart attack",
]

UNSAFE_ASK_KEYWORDS = [
    "prescribe",
    "stop taking",
    "change my dose",
    "increase dose",
    "decrease dose",
    "diagnose me",
    "what disease do i have",
]


def _check_safety(question: str, language: str) -> str | None:
    q = question.lower()
    if any(k in q for k in EMERGENCY_KEYWORDS):
        if language == "te":
            return (
                "అత్యవసర హెచ్చరిక: మీరు తీవ్రమైన లక్షణాలను పేర్కొన్నారు. దయచేసి వెంటనే సమీపంలోని ఆసుపత్రికి లేదా అత్యవసర సేవలకు (108 / 112) సంప్రదించండి. "
                "JeevaCare అత్యవసర వైద్య సంరక్షణకు ప్రత్యామ్నాయం కాదు."
            )
        return (
            "URGENT CARE NOTICE: You mentioned potentially urgent symptoms. Please seek immediate medical attention or call local emergency services (108 / 112). "
            "JeevaCare cannot evaluate or manage medical emergencies."
        )
    if any(k in q for k in UNSAFE_ASK_KEYWORDS):
        if language == "te":
            return (
                "భద్రతా సూచన: JeevaCare వ్యాధి నిర్ధారణ చేయదు, మందులు సూచించదు లేదా మందుల మోతాదును మార్చమని సలహా ఇవ్వదు. "
                "దయచేసి మీ వైద్యుడిని సంప్రదించండి."
            )
        return (
            "SAFETY BOUNDARY: JeevaCare cannot diagnose conditions, prescribe medications, or advise changing or stopping prescribed doses. "
            "Please consult your treating clinician before making any treatment changes."
        )
    return None


def _retrieve_relevant_records(conn: sqlite3.Connection, profile_id: str, question: str) -> list[dict[str, Any]]:
    records = conn.execute(
        """
        SELECT * FROM health_records
        WHERE profile_id = ?
        ORDER BY event_date DESC, created_at DESC
        LIMIT 25
        """,
        (profile_id,),
    ).fetchall()
    q_terms = {w.strip(".,?!").lower() for w in question.split() if len(w) > 2}
    scored: list[tuple[int, dict[str, Any]]] = []
    for r in records:
        rd = dict(r)
        haystack = f"{rd['title']} {rd['record_type']} {rd['summary_text']} {rd['provider_name'] or ''}".lower()
        score = sum(1 for t in q_terms if t in haystack)
        scored.append((score, rd))
    scored.sort(key=lambda x: (x[0], x[1]["event_date"]), reverse=True)
    matched = [r for s, r in scored if s > 0][:5]
    if not matched:
        matched = [dict(r) for r in records[:5]]
    return matched


def answer_companion_question(
    conn: sqlite3.Connection,
    *,
    profile: dict,
    question: str,
    mode: str,
    language: str,
) -> dict[str, Any]:
    safety_msg = _check_safety(question, language)
    if safety_msg:
        return {
            "answer": safety_msg,
            "citations": [],
            "ai_available": is_ai_enabled(conn),
            "ai_model_used": None,
            "safety_notice": safety_msg,
        }

    if mode == "general_education":
        system_prompt = (
            "You are JeevaCare's General Health Education assistant. Explain general medical terms and preventive concepts "
            "in simple, accessible language. Do NOT claim anything about the user's personal records, do NOT diagnose, "
            "and do NOT prescribe or change medications."
        )
        lang_hint = "Respond in Telugu (Unicode)." if language == "te" else "Respond in clear English."
        ai_text, model_used = generate_completion(
            f"{lang_hint}\nGeneral health question: {question}",
            system_prompt=system_prompt,
            conn=conn,
        )
        if ai_text:
            return {
                "answer": f"[General Health Education — Not derived from your personal records]\n\n{ai_text}",
                "citations": [],
                "ai_available": True,
                "ai_model_used": model_used,
                "safety_notice": None,
            }
        fallback = (
            "[General Health Education — AI Offline Fallback]\n"
            "The local language model is currently unavailable. General health education explanations require the local AI service, "
            "or you can review your verified health timeline and lab measurements directly."
        )
        return {
            "answer": fallback,
            "citations": [],
            "ai_available": False,
            "ai_model_used": None,
            "safety_notice": None,
        }

    # mode == "record_qa"
    records = _retrieve_relevant_records(conn, profile["id"], question)
    if not records:
        no_rec_msg = (
            f"No health records are currently available for {profile['full_name']} to answer this question. "
            "Upload a prescription or lab report, or add a manual record first."
        )
        return {
            "answer": no_rec_msg,
            "citations": [],
            "ai_available": is_ai_enabled(conn),
            "ai_model_used": None,
            "safety_notice": None,
        }

    citations = [
        {
            "record_id": r["id"],
            "title": r["title"],
            "event_date": r["event_date"],
            "verification_status": r["verification_status"],
            "source_document_id": r["source_document_id"],
        }
        for r in records
    ]

    context_lines = []
    for idx, r in enumerate(records, start=1):
        conflict_txt = f" | CONFLICT: {r['conflict_notes']}" if r.get("conflict_notes") else ""
        context_lines.append(
            f"[{idx}] Date: {r['event_date']} | Type: {r['record_type']} | Title: {r['title']} "
            f"| Status: {r['verification_status']}{conflict_txt}\nSummary: {r['summary_text']}"
        )
    context_block = "\n\n".join(context_lines)

    system_prompt = (
        "You are JeevaCare's Record-Grounded Health Companion. Answer ONLY using the provided patient records. "
        "Cite record numbers [1], [2], etc. with their dates and mention whether they are verified or unverified. "
        "If information is missing or records conflict, state that clearly. Never invent facts, diagnose, or prescribe."
    )
    lang_hint = "Respond in Telugu (Unicode)." if language == "te" else "Respond in clear, simple English."
    prompt = (
        f"Patient: {profile['full_name']}\n{lang_hint}\n\n"
        f"Patient Records:\n{context_block}\n\n"
        f"Question: {question}"
    )

    ai_text, model_used = generate_completion(prompt, system_prompt=system_prompt, conn=conn)
    if ai_text:
        return {
            "answer": ai_text,
            "citations": citations,
            "ai_available": True,
            "ai_model_used": model_used,
            "safety_notice": None,
        }

    # Deterministic grounded fallback when AI is disabled or unreachable
    summary_bullets = "\n".join(
        f"- [{r['event_date']}] {r['title']} ({r['verification_status']}): {r['summary_text'][:180]}"
        for r in records
    )
    fallback_ans = (
        f"[Record-Based Summary — Local AI Offline]\n"
        f"Here are the relevant documented records for {profile['full_name']}:\n{summary_bullets}\n\n"
        f"Note: Local AI explanation is currently unavailable, so only deterministic record retrieval is shown."
    )
    return {
        "answer": fallback_ans,
        "citations": citations,
        "ai_available": False,
        "ai_model_used": None,
        "safety_notice": None,
    }
