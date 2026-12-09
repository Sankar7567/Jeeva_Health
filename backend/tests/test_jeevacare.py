import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from starlette.testclient import TestClient

# Isolate test database and upload storage before importing app
_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DIR.name}/test_jeevacare.db"
os.environ["UPLOAD_DIR"] = f"{_TMP_DIR.name}/uploads"
os.environ["AI_ENABLED"] = "false"  # Deterministic offline test mode

from app.database import db_session, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.security import hash_password, utcnow  # noqa: E402


class JeevaCareBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        # Seed a clinician and an admin for RBAC/sharing tests
        with db_session() as conn:
            now = utcnow().isoformat()
            conn.execute(
                """
                INSERT INTO users (id, email, full_name, password_hash, role, is_active, preferred_language, facility_name, specialty, created_at, updated_at)
                VALUES ('clin-1', 'doc@local', 'Dr. Rao', ?, 'clinician', 1, 'en', 'AP Clinic', 'Medicine', ?, ?)
                """,
                (hash_password("Clinician@123"), now, now),
            )
            conn.execute(
                """
                INSERT INTO users (id, email, full_name, password_hash, role, is_active, preferred_language, created_at, updated_at)
                VALUES ('adm-1', 'admin@local', 'Admin', ?, 'admin', 1, 'en', ?, ?)
                """,
                (hash_password("Admin@123"), now, now),
            )

    def _register_patient(self, email: str, name: str = "Test Patient") -> tuple[str, dict]:
        resp = self.client.post(
            "/api/v1/auth/register",
            json={"email": email, "full_name": name, "password": "Password@123", "preferred_language": "en"},
        )
        self.assertEqual(resp.status_code, 201, resp.text)
        data = resp.json()
        return data["access_token"], data

    def _auth_header(self, token: str) -> dict:
        return {"Authorization": f"Bearer {token}"}

    def test_01_auth_and_session_lifecycle(self):
        token, reg = self._register_patient("p1@local", "Sita")
        me = self.client.get("/api/v1/auth/me", headers=self._auth_header(token))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], "p1@local")

        # Logout revokes session
        out = self.client.post("/api/v1/auth/logout", headers=self._auth_header(token))
        self.assertEqual(out.status_code, 200)
        me_after = self.client.get("/api/v1/auth/me", headers=self._auth_header(token))
        self.assertEqual(me_after.status_code, 401)

        # Password reset via recovery code
        reset = self.client.post(
            "/api/v1/auth/reset-password",
            json={"email": "p1@local", "recovery_code": reg["recovery_code"], "new_password": "NewPassword@123"},
        )
        self.assertEqual(reset.status_code, 200)

        login = self.client.post("/api/v1/auth/login", json={"email": "p1@local", "password": "NewPassword@123"})
        self.assertEqual(login.status_code, 200)

    def test_02_family_isolation_and_cross_patient_security(self):
        t1, _ = self._register_patient("fam1@local", "Family One")
        t2, _ = self._register_patient("fam2@local", "Family Two")

        p1 = self.client.post(
            "/api/v1/profiles",
            headers=self._auth_header(t1),
            json={"full_name": "Self 1", "relationship_type": "self", "blood_group": "B+"},
        ).json()
        p2 = self.client.post(
            "/api/v1/profiles",
            headers=self._auth_header(t1),
            json={"full_name": "Child 1", "relationship_type": "child", "blood_group": "O+"},
        ).json()

        # User 2 cannot access User 1's profile
        denied = self.client.get(f"/api/v1/profiles/{p1['id']}", headers=self._auth_header(t2))
        self.assertEqual(denied.status_code, 403)

        # Records added to p1 do not leak to p2
        self.client.post(
            f"/api/v1/profiles/{p1['id']}/records",
            headers=self._auth_header(t1),
            json={
                "record_type": "observation",
                "title": "BP Check",
                "event_date": "2026-12-01",
                "summary_text": "120/80 mmHg",
            },
        )
        p2_recs = self.client.get(f"/api/v1/profiles/{p2['id']}/records", headers=self._auth_header(t1)).json()
        self.assertEqual(len(p2_recs), 0)

    def test_03_document_upload_validation_extraction_review_and_confirm(self):
        token, _ = self._register_patient("docuser@local", "Doc User")
        profile = self.client.post(
            "/api/v1/profiles",
            headers=self._auth_header(token),
            json={"full_name": "Doc Patient", "relationship_type": "self"},
        ).json()

        # Reject invalid file magic bytes (e.g. fake .pdf)
        bad = self.client.post(
            f"/api/v1/profiles/{profile['id']}/documents",
            headers=self._auth_header(token),
            files={"file": ("malware.pdf", b"MZ\x90\x00not_a_pdf", "application/pdf")},
        )
        self.assertEqual(bad.status_code, 400)

        # Upload valid text lab report
        report_txt = (
            b"Apollo Diagnostics Vijayawada\n"
            b"Date: 2026-12-05\n"
            b"HbA1c: 6.5 % (Ref: 4.0 - 5.6 %)\n"
            b"Fasting Glucose: 112 mg/dL (Ref: 70 - 100 mg/dL)\n"
        )
        up = self.client.post(
            f"/api/v1/profiles/{profile['id']}/documents",
            headers={**self._auth_header(token), "Idempotency-Key": "idem-123"},
            files={"file": ("lab_report.txt", report_txt, "text/plain")},
            data={"category": "other", "auto_process": "true"},
        )
        self.assertEqual(up.status_code, 201, up.text)
        doc = up.json()
        self.assertEqual(doc["category"], "lab_report")
        self.assertEqual(doc["ocr_status"], "completed")
        self.assertGreaterEqual(len(doc["extraction"]["lab_measurements"]), 2)

        # Idempotent retry returns same doc
        up_retry = self.client.post(
            f"/api/v1/profiles/{profile['id']}/documents",
            headers={**self._auth_header(token), "Idempotency-Key": "idem-123"},
            files={"file": ("lab_report.txt", report_txt, "text/plain")},
        )
        self.assertEqual(up_retry.json()["id"], doc["id"])

        # Timeline has ai_extracted draft; confirm it and verify revision audit
        recs = self.client.get(f"/api/v1/profiles/{profile['id']}/records", headers=self._auth_header(token)).json()
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["verification_status"], "ai_extracted")

        conf = self.client.post(f"/api/v1/records/{recs[0]['id']}/confirm", headers=self._auth_header(token))
        self.assertEqual(conf.status_code, 200)
        self.assertEqual(conf.json()["verification_status"], "patient_confirmed")

        revs = self.client.get(f"/api/v1/records/{recs[0]['id']}/revisions", headers=self._auth_header(token)).json()
        self.assertGreaterEqual(len(revs), 1)

    def test_04_ai_companion_disabled_fallback_and_safety_guardrails(self):
        token, _ = self._register_patient("aiuser@local", "AI User")
        profile = self.client.post(
            "/api/v1/profiles",
            headers=self._auth_header(token),
            json={"full_name": "AI Patient", "relationship_type": "self"},
        ).json()
        self.client.post(
            f"/api/v1/profiles/{profile['id']}/records",
            headers=self._auth_header(token),
            json={
                "record_type": "lab_test",
                "title": "Lipid Profile",
                "event_date": "2026-12-01",
                "summary_text": "Total Cholesterol 195 mg/dL",
            },
        )

        # AI disabled fallback still returns grounded citations
        with patch("app.services.ai_companion.generate_completion", return_value=(None, None)):
            qa = self.client.post(
                f"/api/v1/profiles/{profile['id']}/ai/ask",
                headers=self._auth_header(token),
                json={"question": "What does my lipid profile say?", "mode": "record_qa", "language": "en"},
            )
            self.assertEqual(qa.status_code, 200)
            self.assertFalse(qa.json()["ai_available"])
            self.assertEqual(len(qa.json()["citations"]), 1)

        # Emergency guardrail triggers immediately
        emerg = self.client.post(
            f"/api/v1/profiles/{profile['id']}/ai/ask",
            headers=self._auth_header(token),
            json={"question": "I have severe chest pain right now", "mode": "record_qa", "language": "en"},
        )
        self.assertIn("108", emerg.json()["answer"])

    def test_05_sharing_clinician_portal_revocation_pdf_and_admin_rbac(self):
        token, _ = self._register_patient("shareuser@local", "Share Patient")
        profile = self.client.post(
            "/api/v1/profiles",
            headers=self._auth_header(token),
            json={"full_name": "Share Patient", "relationship_type": "self", "blood_group": "AB+"},
        ).json()

        r1 = self.client.post(
            f"/api/v1/profiles/{profile['id']}/records",
            headers=self._auth_header(token),
            json={"record_type": "prescription", "title": "Shared Rx", "event_date": "2026-12-02", "summary_text": "Tab. Paracetamol 500mg"},
        ).json()
        r2 = self.client.post(
            f"/api/v1/profiles/{profile['id']}/records",
            headers=self._auth_header(token),
            json={"record_type": "observation", "title": "Private Note", "event_date": "2026-12-03", "summary_text": "Should not be shared"},
        ).json()

        # PDF export
        pdf = self.client.get(f"/api/v1/profiles/{profile['id']}/export/pdf", headers=self._auth_header(token))
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF-1.4"))

        # Share ONLY r1 with clin-1
        share = self.client.post(
            f"/api/v1/profiles/{profile['id']}/shares",
            headers=self._auth_header(token),
            json={"clinician_user_id": "clin-1", "allowed_record_ids": [r1["id"]], "purpose": "Consult", "expires_in_hours": 24},
        )
        self.assertEqual(share.status_code, 201)
        share_id = share.json()["id"]

        clin_tok = self.client.post("/api/v1/auth/login", json={"email": "doc@local", "password": "Clinician@123"}).json()["access_token"]

        # Clinician sees ONLY r1, not r2
        tl = self.client.get(f"/api/v1/clinician/patients/{profile['id']}/timeline", headers=self._auth_header(clin_tok))
        self.assertEqual(tl.status_code, 200)
        rec_ids = [r["id"] for r in tl.json()["records"]]
        self.assertEqual(rec_ids, [r1["id"]])

        # Clinician verifies r1 and exports handover PDF
        ver = self.client.post(
            f"/api/v1/clinician/records/{r1['id']}/verify",
            headers=self._auth_header(clin_tok),
            json={"verification_status": "clinician_verified", "reason": "Verified against Rx"},
        )
        self.assertEqual(ver.status_code, 200)
        self.assertEqual(ver.json()["verification_status"], "clinician_verified")

        handover = self.client.get(f"/api/v1/clinician/patients/{profile['id']}/handover", headers=self._auth_header(clin_tok))
        self.assertEqual(handover.status_code, 200)
        self.assertTrue(handover.content.startswith(b"%PDF-1.4"))

        # Patient revokes share -> clinician immediately loses access
        rev = self.client.post(f"/api/v1/shares/{share_id}/revoke", headers=self._auth_header(token))
        self.assertEqual(rev.status_code, 200)
        tl_after = self.client.get(f"/api/v1/clinician/patients/{profile['id']}/timeline", headers=self._auth_header(clin_tok))
        self.assertEqual(tl_after.status_code, 403)

        # Patient cannot access admin endpoints (role escalation check)
        adm_denied = self.client.get("/api/v1/admin/audit-logs", headers=self._auth_header(token))
        self.assertEqual(adm_denied.status_code, 403)

        # Admin can view audit logs
        adm_tok = self.client.post("/api/v1/auth/login", json={"email": "admin@local", "password": "Admin@123"}).json()["access_token"]
        logs = self.client.get("/api/v1/admin/audit-logs", headers=self._auth_header(adm_tok))
        self.assertEqual(logs.status_code, 200)
        self.assertGreater(len(logs.json()), 0)

        # Backup export & checksum-verified restore
        bak = self.client.get("/api/v1/backup/export", headers=self._auth_header(token))
        self.assertEqual(bak.status_code, 200)
        rest = self.client.post("/api/v1/backup/restore", headers=self._auth_header(token), json=bak.json())
        self.assertEqual(rest.status_code, 200)


if __name__ == "__main__":
    unittest.main()
