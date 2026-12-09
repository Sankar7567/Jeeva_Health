import os
import tempfile
import unittest
from unittest.mock import patch
from starlette.testclient import TestClient

_TMP_DIR = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DIR.name}/test_ai.db"
os.environ["UPLOAD_DIR"] = f"{_TMP_DIR.name}/uploads"
os.environ["AI_ENABLED"] = "true"

from app.database import init_db  # noqa: E402
from app.main import app  # noqa: E402


class AICompanionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        cls.client = TestClient(app)
        reg = cls.client.post(
            "/api/v1/auth/register",
            json={"email": "aitest@local", "full_name": "AI Tester", "password": "Password@123", "preferred_language": "en"},
        ).json()
        cls.headers = {"Authorization": f"Bearer {reg['access_token']}"}
        cls.profile = cls.client.post(
            "/api/v1/profiles",
            headers=cls.headers,
            json={"full_name": "Raju (Demo)", "relationship_type": "self"},
        ).json()
        cls.client.post(
            f"/api/v1/profiles/{cls.profile['id']}/records",
            headers=cls.headers,
            json={
                "record_type": "lab_test",
                "title": "Thyroid Profile",
                "event_date": "2026-11-10",
                "summary_text": "TSH: 3.2 mIU/L (Ref: 0.4 - 4.5)",
                "verification_status": "ai_extracted",
            },
        )

    def test_grounded_ai_response_when_model_available(self):
        with patch("app.services.ai_companion.generate_completion", return_value=("Based on [1] (2026-11-10, ai_extracted), your documented TSH is 3.2 mIU/L.", "qwen2.5:0.5b")):
            resp = self.client.post(
                f"/api/v1/profiles/{self.profile['id']}/ai/ask",
                headers=self.headers,
                json={"question": "What is my TSH?", "mode": "record_qa", "language": "en"},
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data["ai_available"])
            self.assertEqual(data["ai_model_used"], "qwen2.5:0.5b")
            self.assertEqual(len(data["citations"]), 1)

    def test_telugu_safety_guardrail(self):
        resp = self.client.post(
            f"/api/v1/profiles/{self.profile['id']}/ai/ask",
            headers=self.headers,
            json={"question": "Should I stop taking my tablets?", "mode": "record_qa", "language": "te"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("భద్రతా సూచన", resp.json()["answer"])

    def test_clear_ai_history(self):
        self.client.post(
            f"/api/v1/profiles/{self.profile['id']}/ai/ask",
            headers=self.headers,
            json={"question": "Hello", "mode": "general_education", "language": "en"},
        )
        hist = self.client.get(f"/api/v1/profiles/{self.profile['id']}/ai/history", headers=self.headers).json()
        self.assertGreater(len(hist), 0)
        clr = self.client.delete(f"/api/v1/profiles/{self.profile['id']}/ai/history", headers=self.headers)
        self.assertEqual(clr.status_code, 200)
        hist_after = self.client.get(f"/api/v1/profiles/{self.profile['id']}/ai/history", headers=self.headers).json()
        self.assertEqual(len(hist_after), 0)


if __name__ == "__main__":
    unittest.main()
