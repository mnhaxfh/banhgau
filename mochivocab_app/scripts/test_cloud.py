"""API and database isolation checks using a disposable PostgreSQL database."""

import os
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

ADMIN_URL = os.getenv("BANHGAU_TEST_DATABASE_URL")
MIGRATION = Path(__file__).resolve().parents[2] / "deploy/migrations/001_learning.sql"
ISSUER = "https://banhgau-test.supabase.co"

if ADMIN_URL:
    import jwt
    import psycopg
    from cryptography.hazmat.primitives.asymmetric import ec
    from fastapi.testclient import TestClient
    from psycopg import sql
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    from app import database, notebook, web_api
    from app.cloud import CloudConfig, LearnerDatabase
    from scripts.build_open_dictionary import OUTPUT, build
    from scripts.test_all_features import FixedClock


@unittest.skipUnless(ADMIN_URL, "Set BANHGAU_TEST_DATABASE_URL to enable PostgreSQL integration tests")
class HostedApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        options = conninfo_to_dict(ADMIN_URL)
        if options.get("dbname") != "banhgau_test":
            raise ValueError("Integration tests require the disposable banhgau_test database")
        password = uuid4().hex
        with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
            conn.execute(MIGRATION.read_text(encoding="utf-8"))
            conn.execute(sql.SQL("ALTER ROLE banhgau_app PASSWORD {}").format(sql.Literal(password)))
        cls.app_url = make_conninfo(ADMIN_URL, user="banhgau_app", password=password)
        if not OUTPUT.is_file():
            build(OUTPUT)
        cls.signing_key = ec.generate_private_key(ec.SECP256R1())

    def setUp(self):
        issuer_keys = jwt.algorithms.ECAlgorithm.to_jwk(self.signing_key.public_key(), as_dict=True)
        issuer_keys.update({"kid": "test", "alg": "ES256", "use": "sig"})
        config = CloudConfig(self.app_url, ISSUER, "sb_publishable_test", "127.0.0.1")
        self.enterContext(patch.object(web_api, "CLOUD", config))
        self.enterContext(patch.object(web_api, "LearnerDatabase", lambda url: LearnerDatabase(url, sslmode="disable")))
        self.enterContext(patch.object(jwt.PyJWKClient, "fetch_data", return_value={"keys": [issuer_keys]}))
        self.enterContext(patch.object(database, "DICTIONARY_DB_PATH", OUTPUT))
        self.enterContext(patch.object(database, "DICTIONARY_READ_ONLY", False))
        self.a, self.b = (self.token(uuid4().hex) for _ in range(2))

    def token(self, subject, **overrides):
        claims = {"iss": ISSUER + "/auth/v1", "sub": subject, "aud": "authenticated",
                  "exp": int(time.time()) + 300, "role": "authenticated",
                  "app_metadata": {"provider": "google"}, **overrides}
        signed = jwt.encode(claims, self.signing_key, algorithm="ES256", headers={"kid": "test"})
        return {"Authorization": f"Bearer {signed}"}

    def test_accounts_and_redeployment(self):
        with TestClient(web_api.app, base_url="http://127.0.0.1") as client:
            self.assertEqual(client.get("/api/health").status_code, 200)
            self.assertEqual(client.get("/api/config").json()["publishable_key"], "sb_publishable_test")
            self.assertEqual(client.get("/api/notebook").status_code, 401)
            expired = self.token(uuid4().hex, exp=1)
            wrong_project = self.token(uuid4().hex, iss="https://wrong.supabase.co/auth/v1")
            unsupported = self.token(uuid4().hex, app_metadata={"provider": "email"})
            for headers in (expired, wrong_project, unsupported):
                self.assertEqual(client.get("/api/notebook", headers=headers).status_code, 401)

            for owner in (self.a, self.b):
                self.assertEqual(client.get("/api/notebook", headers=owner).json()["words"], [])
                self.assertEqual(client.post("/api/notebook", json={"word": "apple"}, headers=owner).status_code, 201)

            original = client.get("/api/notebook?sort=accuracy", headers=self.a).json()["words"][0]
            other = client.get("/api/notebook", headers=self.b).json()["words"][0]
            self.assertNotEqual(original["word_id"], other["word_id"])
            self.assertEqual(client.delete(f"/api/notebook/{original['word_id']}", headers=self.b).status_code, 404)

            config = client.get("/api/settings", headers=self.a).json()
            config["theme"] = "dark"
            self.assertEqual(client.put("/api/settings", json=config, headers=self.a).status_code, 200)
            self.assertEqual(client.get("/api/settings", headers=self.b).json()["theme"], "light")

            created = client.post("/api/reviews", json={"stage": 1}, headers=self.a)
            self.assertEqual(created.status_code, 201, created.text)
            session = created.json()
            path = f"/api/reviews/{session['id']}"
            question_id = session["question"]["id"]
            self.assertEqual(client.get(path, headers=self.b).status_code, 404)
            self.assertEqual(client.post(path, json={"action": "reveal", "question_id": question_id}, headers=self.b).status_code, 404)
            self.assertEqual(client.post(path, json={"action": "reveal", "question_id": question_id}, headers=self.a).status_code, 200)
            answer = {"action": "answer", "question_id": question_id, "answer": "remembered"}
            for _ in range(2):
                graded = client.post(path, json=answer, headers=self.a)
                self.assertEqual(graded.status_code, 200, graded.text)
                self.assertEqual(graded.json()["feedback"]["stage_after"], 2)
            own = client.get("/api/stats", headers=self.a).json()["overall"]
            other = client.get("/api/stats", headers=self.b).json()["overall"]
            self.assertEqual((own["total_reviews_count"], other["total_reviews_count"]), (1, 0))

        with TestClient(web_api.app, base_url="http://127.0.0.1") as restarted:
            self.assertEqual(restarted.get(path, headers=self.a).status_code, 404)
            self.assertEqual(restarted.get("/api/notebook", headers=self.a).json()["words"][0]["stage"], 2)
            self.assertEqual(restarted.get("/api/notebook", headers=self.b).json()["words"][0]["stage"], 1)
            self.assertEqual(restarted.get("/api/settings", headers=self.a).json()["theme"], "dark")
            seeded = restarted.post("/api/settings/samples", headers=self.a)
            self.assertEqual(seeded.status_code, 200, seeded.text)
            self.assertEqual(restarted.post("/api/settings/samples", headers=self.a).json()["added"], 0)
            self.assertEqual(len(restarted.get("/api/notebook", headers=self.b).json()["words"]), 1)

            for stage, answer in [(2, "efficient"), (3, "determine"), (4, "fascinate"), (5, "harmony")]:
                created = restarted.post("/api/reviews", json={"stage": stage}, headers=self.a)
                self.assertEqual(created.status_code, 201, created.text)
                session = created.json()
                path = f"/api/reviews/{session['id']}"
                question_id = session["question"]["id"]
                if stage == 3:
                    self.assertIn(answer, session["question"]["options"])
                    self.assertEqual(restarted.post(path, json={"action": "heard", "question_id": question_id}, headers=self.a).status_code, 200)
                graded = restarted.post(path, json={"action": "answer", "question_id": question_id, "answer": answer}, headers=self.a)
                self.assertEqual(graded.status_code, 200, graded.text)
                self.assertTrue(graded.json()["feedback"]["correct"], (stage, graded.text))

    def test_rescheduling_is_atomic_and_scoped_to_the_account(self):
        self.enterContext(patch.object(web_api, "datetime", FixedClock))
        self.enterContext(patch.object(notebook, "datetime", FixedClock))
        self.enterContext(patch.object(FixedClock, "value", datetime(2026, 11, 27, 23, 58)))
        with TestClient(web_api.app, base_url="http://127.0.0.1") as client:
            for owner in (self.a, self.b):
                self.assertEqual(client.post("/api/notebook", json={"word": "apple"}, headers=owner).status_code, 201)
                session = client.post("/api/reviews", json={"stage": 1}, headers=owner).json()
                path = f"/api/reviews/{session['id']}"
                question_id = session["question"]["id"]
                self.assertEqual(client.post(path, json={"action": "reveal", "question_id": question_id}, headers=owner).status_code, 200)
                answer = {"action": "answer", "question_id": question_id, "answer": "remembered"}
                self.assertEqual(client.post(path, json=answer, headers=owner).status_code, 200)

            FixedClock.value += timedelta(minutes=2)
            url = "/api/settings"
            default = client.get(url, headers=self.a).json()
            self.assertEqual(default["stage_intervals"][1], {"value": 1, "unit": "day"})
            updates = {**default, "stage_intervals": list(default["stage_intervals"])}
            for invalid in (0, 1.5, 30 * 24 * 60 + 1):
                updates["stage_intervals"][1] = {"value": invalid, "unit": "minute"}
                self.assertEqual(client.put(url, json=updates, headers=self.a).status_code, 422)

            updates["stage_intervals"][1] = {"value": 1, "unit": "minute"}
            updates["stage_intervals"][2] = {"value": 2, "unit": "hour"}
            with patch.object(notebook, "reschedule_pending_reviews", side_effect=OSError):
                self.assertEqual(client.put(url, json=updates, headers=self.a).status_code, 503)
            self.assertEqual(client.get(url, headers=self.a).json(), default)
            old_word = client.get("/api/notebook", headers=self.a).json()["words"][0]
            self.assertFalse(old_word["due"])

            saved = client.put(url, json=updates, headers=self.a)
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(saved.json()["stage_intervals"], updates["stage_intervals"])
            word = client.get("/api/notebook?due=true", headers=self.a).json()["words"][0]
            self.assertEqual((word["stage"], word["review_count"]), (2, 1))
            self.assertEqual(word["next_review_at"], "2026-11-27T23:59:00")
            other = client.get("/api/notebook", headers=self.b).json()["words"][0]
            self.assertEqual(other["next_review_at"], old_word["next_review_at"])
            self.assertFalse(other["due"])
            self.assertEqual(client.get(url, headers=self.b).json(), default)

            old_client = {key: value for key, value in default.items() if key != "stage_intervals"}
            old_client["theme"] = "dark"
            saved = client.put(url, json=old_client, headers=self.a)
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(saved.json()["stage_intervals"], updates["stage_intervals"])

        with TestClient(web_api.app, base_url="http://127.0.0.1") as restarted:
            self.assertEqual(restarted.get(url, headers=self.a).json()["stage_intervals"], updates["stage_intervals"])
            self.assertEqual(restarted.get("/api/notebook?due=true", headers=self.a).json()["words"][0]["word"], "apple")


if __name__ == "__main__":
    unittest.main()
