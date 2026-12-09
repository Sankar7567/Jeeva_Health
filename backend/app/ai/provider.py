import logging
import sqlite3
import httpx

from app.config import settings

logger = logging.getLogger("jeevacare.ai")


def is_ai_enabled(conn: sqlite3.Connection | None = None) -> bool:
    if conn is not None:
        row = conn.execute("SELECT value FROM system_settings WHERE key = 'ai_enabled'").fetchone()
        if row is not None:
            return row["value"].lower() == "true"
    return settings.ai_enabled


def get_configured_model(conn: sqlite3.Connection | None = None) -> str:
    if conn is not None:
        row = conn.execute("SELECT value FROM system_settings WHERE key = 'ollama_model'").fetchone()
        if row is not None and row["value"]:
            return row["value"]
    return settings.ollama_model


def check_ai_status(conn: sqlite3.Connection | None = None) -> dict:
    enabled = is_ai_enabled(conn)
    model_name = get_configured_model(conn)
    if not enabled:
        return {
            "ai_enabled": False,
            "ai_available": False,
            "model": model_name,
            "provider": "ollama",
            "reason": "AI is disabled in system settings",
        }

    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get(f"{settings.ollama_base_url}/api/tags")
            if resp.status_code != 200:
                return {
                    "ai_enabled": True,
                    "ai_available": False,
                    "model": model_name,
                    "provider": "ollama",
                    "reason": f"Ollama returned HTTP {resp.status_code}",
                }
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            has_model = any(m == model_name or m.startswith(f"{model_name}:") for m in models)
            return {
                "ai_enabled": True,
                "ai_available": has_model,
                "model": model_name,
                "installed_models": models,
                "provider": "ollama",
                "reason": None if has_model else f"Model '{model_name}' not pulled in Ollama",
            }
    except Exception as exc:
        return {
            "ai_enabled": True,
            "ai_available": False,
            "model": model_name,
            "provider": "ollama",
            "reason": f"Ollama unreachable: {type(exc).__name__}",
        }


def generate_completion(
    prompt: str,
    *,
    system_prompt: str = "",
    conn: sqlite3.Connection | None = None,
    timeout: int | None = None,
) -> tuple[str | None, str | None]:
    """Run bounded local SLM inference. Returns (response_text, model_used) or (None, None)."""
    status = check_ai_status(conn)
    if not status["ai_available"]:
        return None, None

    model_name = status["model"]
    req_timeout = timeout or settings.ai_timeout_seconds
    payload = {
        "model": model_name,
        "prompt": prompt,
        "system": system_prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 380,
        },
    }
    try:
        timeout_cfg = httpx.Timeout(connect=3.0, read=float(req_timeout), write=10.0, pool=5.0)
        with httpx.Client(timeout=timeout_cfg) as client:
            resp = client.post(f"{settings.ollama_base_url}/api/generate", json=payload)
            if resp.status_code == 200:
                text = (resp.json().get("response") or "").strip()
                if text:
                    return text, model_name
            else:
                logger.warning("Ollama /api/generate returned HTTP %s: %s", resp.status_code, resp.text[:200])
    except Exception as exc:
        logger.warning("Ollama /api/generate failed (%s): %s", type(exc).__name__, exc)
        return None, None
    return None, None
