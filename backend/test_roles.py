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
        from manage_teachers import add_teacher

        super().setUp()
        conn = db.get_db_connection()
        self.addCleanup(db.db_pool.putconn, conn, close=True)
        with conn, conn.cursor() as cursor:
            cursor.execute("SET search_path TO pg_temp")
            schema = Path(__file__).with_name("iam_test.sql").read_text()
            cursor.execute(schema.replace("CREATE TABLE", "CREATE TEMP TABLE"))
            for subject in ["a", "b"]:
                add_teacher(cursor, subject, subject + "@example.invalid", subject, "Test")
            cursor.execute("""
                INSERT INTO users (asgardeo_id,email,first_name,last_name,role)
                VALUES ('admin-user','admin@example.invalid','Legacy','Admin','admin');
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

    def test_restored_writes(self):
        path = "/api/students/1/status"
        data = {"status": "Present"}
        self.assertEqual(self.client.put(path, json=data).status_code, 401)
        for sub, expected in [("b", 404), ("a", 200), ("admin-user", 200)]:
            headers = self.headers(sub=sub)
            self.assertEqual(self.client.put(path, json=data, headers=headers).status_code, expected)
            notes = "/api/dashboard/announcements"
            response = self.client.post(notes, json={"title": "test"}, headers=headers)
            self.assertEqual(response.status_code, 200)
            item = notes + "/" + str(response.json["id"])
            self.assertEqual(self.client.put(item, json={"title": "new"}, headers=headers).status_code, 200)
            self.assertEqual(self.client.delete(item, headers=headers).status_code, 200)
        headers = self.headers(sub="a")
        self.assertEqual(self.client.post("/api/students/health", headers=headers,
                                          json={"id": 1, "allergies": "milk, nuts"}).status_code, 201)
        rows = self.client.get("/api/students/health-records", headers=headers).json
        self.assertEqual(rows[0]["allergies"], ["milk", "nuts"])

    def test_unlogged_medication_is_scoped(self):
        import db
        with db.get_db_connection() as conn, conn.cursor() as cursor:
            cursor.execute("INSERT INTO medication_schedules (student_id) VALUES (1)")
        path = "/api/medications/schedule-3/status"
        for sub, expected in [("b", 404), ("a", 200), ("a", 404)]:
            result = self.client.put(path, json={"status": "seen"}, headers=self.headers(sub=sub))
            self.assertEqual(result.status_code, expected)

    def test_legacy_speech_write_requires_fresh_visible_row(self):
        import db
        from flask import g
        with db.get_db_connection() as conn, conn.cursor() as cursor:
            cursor.execute("ALTER TABLE pg_temp.speech_assessments DROP COLUMN id")

        @self.client.application.before_request
        def legacy_schema():
            g.account["read_only"] = False

        path = "/api/speech-assessments"
        headers = self.headers(sub="a")
        key = self.client.get(path, headers=headers).json[0]["id"]
        item = path + "/" + key
        self.assertEqual(self.client.delete(item, headers=self.headers(sub="b")).status_code, 404)
        self.assertEqual(self.client.patch(item, headers=headers, json={"comments": "x"}).status_code, 200)
        self.assertEqual(self.client.delete(item, headers=headers).status_code, 404)
        fresh = self.client.get(path, headers=headers).json[0]["id"]
        self.assertEqual(self.client.delete(path + "/" + fresh, headers=headers).status_code, 200)

    def test_additional_admin_without_local_record(self):
        headers = self.headers(sub="second-admin", scope="mochi:access mochi:admin")
        for actor in (headers, self.headers(sub="admin-user")):
            self.assertEqual(len(self.client.get("/api/students", headers=actor).json), 3)
            self.assertEqual(self.client.put("/api/students/3/status", headers=actor,
                                             json={"status": "Present"}).status_code, 200)
        self.assertEqual(len(self.client.get("/api/students", headers=self.headers(sub="a")).json), 1)
        self.assertEqual(self.client.get("/api/students", headers=self.headers(sub="second-admin")).status_code, 403)
