"""Seed synthetic demonstration data for JeevaCare (NO real patient data)."""
import json
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.database import db_session, init_db
from app.security import hash_password, utcnow


def seed_all() -> None:
    init_db()
    now = utcnow()
    now_iso = now.isoformat()

    with db_session() as conn:
        if conn.execute("SELECT id FROM users WHERE email = 'patient@jeevacare.local'").fetchone():
            print("Demo data already seeded.")
            return

        patient_user_id = str(uuid.uuid4())
        clinician_user_id = str(uuid.uuid4())
        admin_user_id = str(uuid.uuid4())

        users = [
            (patient_user_id, "patient@jeevacare.local", "Ramesh Rao (Demo Patient)", hash_password("DemoPatient@123"), "patient", "en", None, None),
            (clinician_user_id, "clinician@jeevacare.local", "Dr. Anitha Devi (Demo Clinician)", hash_password("DemoClinician@123"), "clinician", "en", "Vijayawada Community Health Clinic (Demo)", "General Medicine"),
            (admin_user_id, "admin@jeevacare.local", "JeevaCare System Admin", hash_password("DemoAdmin@123"), "admin", "en", "JeevaCare Local Node", None),
        ]
        for uid, email, name, pw_h, role, lang, fac, spec in users:
            conn.execute(
                """
                INSERT INTO users (id, email, full_name, password_hash, role, is_active, preferred_language, facility_name, specialty, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                """,
                (uid, email, name, pw_h, role, lang, fac, spec, now_iso, now_iso),
            )

        # Family Profiles
        ramesh_profile_id = str(uuid.uuid4())
        lakshmi_profile_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO patient_profiles (
                id, account_user_id, full_name, date_of_birth, relationship_type, gender,
                contact_phone, emergency_contact, blood_group, allergies_json, conditions_json,
                surgeries_json, hospitalisations_json, notes, is_demo_data, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'self', 'Male', '+91-90000-00001', 'Lakshmi Rao (+91-90000-00002)', 'O+', ?, ?, '[]', '[]', ?, 1, ?, ?)
            """,
            (
                ramesh_profile_id,
                patient_user_id,
                "Ramesh Rao (Demo)",
                "1978-05-14",
                json.dumps(["Penicillin (rash)"]),
                json.dumps(["Type 2 Diabetes Mellitus", "Mild Hypertension"]),
                "Synthetic demonstration profile for Innovision AP 2026.",
                now_iso,
                now_iso,
            ),
        )
        conn.execute(
            """
            INSERT INTO patient_profiles (
                id, account_user_id, full_name, date_of_birth, relationship_type, gender,
                contact_phone, emergency_contact, blood_group, allergies_json, conditions_json,
                surgeries_json, hospitalisations_json, notes, is_demo_data, created_at, updated_at
            ) VALUES (?, ?, ?, ?, 'parent', 'Female', '+91-90000-00002', 'Ramesh Rao (+91-90000-00001)', 'A+', '[]', ?, '[]', '[]', ?, 1, ?, ?)
            """,
            (
                lakshmi_profile_id,
                patient_user_id,
                "Lakshmi Rao (Demo Dependent)",
                "1953-11-02",
                json.dumps(["Osteoarthritis"]),
                "Separate dependent profile — never mix with Ramesh Rao.",
                now_iso,
                now_iso,
            ),
        )

        # Synthetic health records + lab measurements for Ramesh
        rec1_id = str(uuid.uuid4())
        rec2_id = str(uuid.uuid4())
        rec3_id = str(uuid.uuid4())
        conn.execute(
            """
            INSERT INTO health_records (
                id, profile_id, record_type, title, event_date, provider_name, summary_text,
                structured_data_json, verification_status, source_origin, created_at, updated_at
            ) VALUES (?, ?, 'lab_test', 'Baseline HbA1c & Fasting Glucose (Demo)', '2026-06-10', 'Guntur Diagnostic Lab (Demo)',
            'HbA1c: 7.4 % (Ref: 4.0 - 5.6 %); Fasting Glucose: 138 mg/dL (Ref: 70 - 100 mg/dL)', '{}', 'clinician_verified', 'clinician', ?, ?)
            """,
            (rec1_id, ramesh_profile_id, now_iso, now_iso),
        )
        conn.execute(
            """
            INSERT INTO health_records (
                id, profile_id, record_type, title, event_date, provider_name, summary_text,
                structured_data_json, verification_status, source_origin, created_at, updated_at
            ) VALUES (?, ?, 'lab_test', 'Follow-up HbA1c & Fasting Glucose (Demo)', '2026-11-15', 'Guntur Diagnostic Lab (Demo)',
            'HbA1c: 6.7 % (Ref: 4.0 - 5.6 %); Fasting Glucose: 116 mg/dL (Ref: 70 - 100 mg/dL)', '{}', 'patient_confirmed', 'ai', ?, ?)
            """,
            (rec2_id, ramesh_profile_id, now_iso, now_iso),
        )
        conn.execute(
            """
            INSERT INTO health_records (
                id, profile_id, record_type, title, event_date, provider_name, summary_text,
                structured_data_json, verification_status, source_origin, created_at, updated_at
            ) VALUES (?, ?, 'prescription', 'Outpatient Prescription — Metformin & Amlodipine (Demo)', '2026-11-18', 'Dr. Anitha Devi (Demo)',
            'Tab. Metformin 500 mg twice daily after meals; Tab. Amlodipine 5 mg once daily morning.', '{}', 'patient_confirmed', 'patient', ?, ?)
            """,
            (rec3_id, ramesh_profile_id, now_iso, now_iso),
        )

        labs = [
            (rec1_id, ramesh_profile_id, "HbA1c", 7.4, "7.4", "%", "4.0 - 5.6 %", "2026-06-10", "clinician_verified"),
            (rec1_id, ramesh_profile_id, "Fasting Glucose", 138.0, "138", "mg/dL", "70 - 100 mg/dL", "2026-06-10", "clinician_verified"),
            (rec2_id, ramesh_profile_id, "HbA1c", 6.7, "6.7", "%", "4.0 - 5.6 %", "2026-11-15", "patient_confirmed"),
            (rec2_id, ramesh_profile_id, "Fasting Glucose", 116.0, "116", "mg/dL", "70 - 100 mg/dL", "2026-11-15", "patient_confirmed"),
        ]
        for rid, pid, tname, vnum, vtxt, unit, ref, m_at, vstat in labs:
            conn.execute(
                """
                INSERT INTO lab_measurements (id, record_id, profile_id, test_name, value_numeric, value_text, unit, reference_range, measured_at, verification_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), rid, pid, tname, vnum, vtxt, unit, ref, m_at, vstat),
            )

        # Reminder
        conn.execute(
            """
            INSERT INTO reminders (id, profile_id, source_record_id, reminder_type, title, instructions, schedule_time, repeat_rule, status, created_at)
            VALUES (?, ?, ?, 'medication', 'Metformin 500 mg (Evening)', 'Take after dinner as documented in prescription', ?, 'daily', 'active', ?)
            """,
            (str(uuid.uuid4()), ramesh_profile_id, rec3_id, (now + timedelta(hours=2)).isoformat(), now_iso),
        )

        # Active consent share for clinician demo
        conn.execute(
            """
            INSERT INTO consent_shares (id, profile_id, granted_by_user_id, clinician_user_id, allowed_record_ids_json, purpose, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?, 'Follow-up diabetes review (Demo)', ?, ?)
            """,
            (
                str(uuid.uuid4()),
                ramesh_profile_id,
                patient_user_id,
                clinician_user_id,
                json.dumps([rec1_id, rec2_id, rec3_id]),
                (now + timedelta(hours=72)).isoformat(),
                now_iso,
            ),
        )

        # Ensure upload dir exists
        settings.upload_path.mkdir(parents=True, exist_ok=True)

    print("Seeded synthetic JeevaCare demo accounts:")
    print("  Patient:   patient@jeevacare.local / DemoPatient@123")
    print("  Clinician: clinician@jeevacare.local / DemoClinician@123")
    print("  Admin:     admin@jeevacare.local / DemoAdmin@123")


if __name__ == "__main__":
    seed_all()
