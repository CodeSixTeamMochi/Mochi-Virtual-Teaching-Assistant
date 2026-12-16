"""Opt in with MOCHI_ROLE_TESTS=1 on the isolated local PostgreSQL database."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import test_iam


@unittest.skipUnless(os.getenv("MOCHI_ROLE_TESTS") == "1", "requires local PostgreSQL")
class RoleTests(test_iam.SignedTokenTestCase):
    def setUp(self):
        import db
        from app import create_app
        from manage_teachers import add_account

        super().setUp()
        conn = db.get_db_connection()
        self.addCleanup(db.db_pool.putconn, conn, close=True)
        with conn, conn.cursor() as cursor:
            cursor.execute("SET search_path TO pg_temp")
            schema = Path(__file__).with_name("iam_test.sql").read_text()
            cursor.execute(schema.replace("CREATE TABLE", "CREATE TEMP TABLE"))
            for subject in ["a", "b", "admin-user"]:
                add_account(cursor, subject, subject + "@example.invalid", subject, "Test",
                            "admin" if subject == "admin-user" else "teacher")
            cursor.execute("""
                INSERT INTO classrooms (teacher_id) VALUES (1),(2);
                INSERT INTO students (name,classroom_id) VALUES ('A',1),('B',2),('C',NULL);
                INSERT INTO health_profiles (student_id) VALUES (1),(2);
                INSERT INTO speech_assessments (student_id,comments) VALUES (1,'a'),(2,'b');
                INSERT INTO medication_schedules (student_id) VALUES (1),(2);
                INSERT INTO medication_logs (schedule_id) VALUES (1),(2);
                INSERT INTO revision_games (teacher_id) VALUES (1),(2);
                INSERT INTO media_assets (file_url,student_id) VALUES ('a',1),('b',2),('shared',NULL);
            """)
        self.enterContext(patch.object(db.db_pool, "getconn", return_value=conn))
        self.enterContext(patch.object(db.db_pool, "putconn", side_effect=lambda c: c.rollback()))
        with patch.dict(os.environ, MOCHI_NEON_PREVIEW="0"):
            self.client = create_app().test_client()

    def headers(self, sub, **overrides):
        if sub == "admin-user":
            overrides.setdefault("scope", "mochi:access mochi:admin")
        return super().headers(sub=sub, **overrides)

    def test_database_promotion_alone_is_denied(self):
        import db
        headers = self.headers(sub="a")
        self.assertEqual(self.client.get("/api/students", headers=headers).status_code, 200)
        with db.get_db_connection() as conn, conn.cursor() as cursor:
            cursor.execute("UPDATE users SET role = 'admin' WHERE asgardeo_id = 'a'")
        self.assertEqual(self.client.get("/api/students", headers=headers).status_code, 403)
        self.assertEqual(self.client.post("/api/students/health", headers=headers,
                                          json={"id": 2}).status_code, 403)

    def test_reads(self):
        for sub, ids in [("a", [1]), ("b", [2]), ("admin-user", [1, 2, 3])]:
            def get(path):
                response = self.client.get("/api/" + path, headers=self.headers(sub=sub, role="admin"))
                self.assertEqual(response.status_code, 200, (path, response.json))
                return response.json

            self.assertEqual(get("auth/me")["role"], "admin" if sub == "admin-user" else "teacher")
            self.assertEqual([s["id"] for s in get("students")], ids)
            self.assertEqual(get("dashboard/stats")["totalStudents"], len(ids))
            self.assertEqual(get("dashboard/teacher-stats")["total_students"], len(ids))
            for path in ["classrooms", "students/health-records", "medications",
                         "speech-assessments", "revision/activities/recent", "library"]:
                expected = (2 if sub == "admin-user" else 1) + (path == "library")
                self.assertEqual(len(get(path)), expected, path)

    def test_writes(self):
        for method, path, data, status in [
            ("POST", "students/health", {"id": 2}, 201),
            ("POST", "medications", {"studentId": 2, "medicationName": "test",
                                     "time": "12:00", "dosage": "test"}, 201),
            ("PUT", "medications/2/status", {"status": "completed"}, 200),
            ("POST", "speech-assessments", {"student_id": 2}, 201),
            ("PATCH", "speech-assessments/2", {"comments": "test"}, 200),
            ("DELETE", "speech-assessments/2", {}, 200),
            ("POST", "revision/progress", {"student_id": 2, "game_id": 2, "score": 5}, 201),
            ("POST", "revision/progress", {"student_id": 1, "game_id": 2, "score": 5}, 201),
        ]:
            for sub in ["a", "admin-user"]:
                response = self.client.open("/api/" + path, method=method, json=data,
                                            headers=self.headers(sub=sub))
                self.assertEqual(response.status_code, 404 if sub == "a" else status,
                                 (path, sub, response.json))
        self.assertEqual(self.client.post("/api/revision/activities", json={"name": "sample"},
                                          headers=self.headers(sub="admin-user")).status_code, 201)
