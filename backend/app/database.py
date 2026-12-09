import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import settings


def _sqlite_path() -> str:
    url = settings.database_url
    if url.startswith("sqlite:///"):
        raw = url.replace("sqlite:///", "", 1)
        if raw != ":memory:":
            Path(raw).parent.mkdir(parents=True, exist_ok=True)
        return raw
    return "./data/jeevacare.db"


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'patient',
    is_active INTEGER NOT NULL DEFAULT 1,
    recovery_code_hash TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'en',
    facility_name TEXT,
    specialty TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT UNIQUE NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    user_agent TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS patient_profiles (
    id TEXT PRIMARY KEY,
    account_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    date_of_birth TEXT,
    relationship_type TEXT NOT NULL DEFAULT 'self',
    gender TEXT,
    contact_phone TEXT,
    emergency_contact TEXT,
    blood_group TEXT,
    allergies_json TEXT NOT NULL DEFAULT '[]',
    conditions_json TEXT NOT NULL DEFAULT '[]',
    surgeries_json TEXT NOT NULL DEFAULT '[]',
    hospitalisations_json TEXT NOT NULL DEFAULT '[]',
    notes TEXT,
    is_demo_data INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    uploaded_by_user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    client_upload_id TEXT,
    original_filename TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    sha256_hash TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'other',
    document_date TEXT,
    provider_name TEXT,
    ocr_status TEXT NOT NULL DEFAULT 'pending',
    ocr_text TEXT,
    extraction_json TEXT,
    extraction_confidence REAL,
    duplicate_of_document_id TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS health_records (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    source_document_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
    record_type TEXT NOT NULL,
    title TEXT NOT NULL,
    event_date TEXT NOT NULL,
    provider_name TEXT,
    summary_text TEXT NOT NULL DEFAULT '',
    structured_data_json TEXT NOT NULL DEFAULT '{}',
    verification_status TEXT NOT NULL DEFAULT 'patient_entered',
    source_origin TEXT NOT NULL DEFAULT 'patient',
    conflict_notes TEXT,
    verified_by_user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    verified_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS record_revisions (
    id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL REFERENCES health_records(id) ON DELETE CASCADE,
    field_name TEXT NOT NULL,
    previous_value TEXT,
    new_value TEXT,
    edited_by_user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    verification_status_after TEXT NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lab_measurements (
    id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL REFERENCES health_records(id) ON DELETE CASCADE,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    test_name TEXT NOT NULL,
    value_numeric REAL,
    value_text TEXT NOT NULL,
    unit TEXT,
    reference_range TEXT,
    measured_at TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'unverified'
);

CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    source_record_id TEXT REFERENCES health_records(id) ON DELETE SET NULL,
    reminder_type TEXT NOT NULL,
    title TEXT NOT NULL,
    instructions TEXT,
    schedule_time TEXT NOT NULL,
    repeat_rule TEXT NOT NULL DEFAULT 'once',
    quiet_hours_start TEXT,
    quiet_hours_end TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reminder_logs (
    id TEXT PRIMARY KEY,
    reminder_id TEXT NOT NULL REFERENCES reminders(id) ON DELETE CASCADE,
    action TEXT NOT NULL,
    action_at TEXT NOT NULL,
    notes TEXT,
    is_self_reported INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS consent_shares (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    granted_by_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    clinician_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    allowed_record_ids_json TEXT NOT NULL DEFAULT '[]',
    purpose TEXT NOT NULL DEFAULT 'Clinical consultation',
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clinician_notes (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    clinician_user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
    consent_share_id TEXT NOT NULL REFERENCES consent_shares(id) ON DELETE CASCADE,
    note_text TEXT NOT NULL,
    follow_up_date TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_conversations (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mode TEXT NOT NULL DEFAULT 'record_qa',
    user_message TEXT NOT NULL,
    assistant_response TEXT NOT NULL,
    cited_record_ids_json TEXT NOT NULL DEFAULT '[]',
    ai_model_used TEXT,
    ai_available INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,
    actor_user_id TEXT,
    actor_role TEXT NOT NULL DEFAULT 'anonymous',
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    profile_id TEXT,
    outcome TEXT NOT NULL DEFAULT 'success',
    details_json TEXT NOT NULL DEFAULT '{}',
    ip_address TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS system_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(_sqlite_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)
