"""No real connections. Check request boundaries with a fake Neon pool."""
import os
from unittest.mock import patch

from flask import Flask, g
from neon_preview import configure_preview
from auth_middleware import configure_auth
from test_iam import SignedTokenTestCase


class PreviewTests(SignedTokenTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ, MOCHI_NEON_PREVIEW="1", MOCHI_NEON_WRITES="0",
                                     DATABASE_URL="unused", PREVIEW_TEACHER_SUB="teacher",
                                     PREVIEW_TEACHER_ID="7",
                                     PREVIEW_INSTITUTE_ID="9"))
        self.pool = self.enterContext(patch("neon_preview.pool.ThreadedConnectionPool")).return_value
        self.conn = self.pool.getconn.return_value
        self.conn.closed = False
        self.lookup = self.enterContext(patch("auth_middleware.find_teacher"))
        self.lookup.return_value = {"role": "teacher", "teacher_id": 42}
        app = Flask(__name__)
        configure_auth(app)
        configure_preview(app)
        app.add_url_rule("/data", "data", lambda: g.account,
                         methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
        self.client = app.test_client()

    def test_write_requests_never_checkout_a_connection(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            for sub, scope in [("teacher", "mochi:access"), ("admin", "mochi:access mochi:admin")]:
                r = self.client.open("/data", method=method, headers=self.headers(sub=sub, scope=scope))
                self.assertEqual(r.status_code, 405)
        self.pool.getconn.assert_not_called()

    def test_local_mapping_requires_an_available_teacher(self):
        cursor = self.conn.cursor.return_value.__enter__.return_value
        cursor.fetchone.side_effect = [(7,), None]
        headers = self.headers(sub="teacher")
        response = self.client.get("/data", headers=headers)
        self.assertEqual(response.json["teacher_id"], 7)
        self.assertTrue(response.json["read_only"])
        self.conn.set_session.assert_called_once_with(readonly=True, isolation_level="REPEATABLE READ")
        self.conn.rollback.assert_called_once()
        self.assertEqual(self.client.get("/data", headers=headers).status_code, 403)
        self.assertEqual(self.pool.putconn.call_count, 2)

    def test_unmapped_subject_denied(self):
        self.assertEqual(self.client.get("/data", headers=self.headers(sub="other")).status_code, 403)
        self.pool.getconn.assert_not_called()

    def test_admin_is_read_only_without_teacher_assignment(self):
        r = self.client.get("/data", headers=self.headers(sub="admin", scope="mochi:access mochi:admin"))
        self.assertEqual(r.json, {"role": "admin", "teacher_id": None, "user_id": None, "first_name": "Admin", "read_only": True})
        self.conn.set_session.assert_called_once_with(readonly=True, isolation_level="REPEATABLE READ")

    def test_iam_admin_never_uses_teacher_assignment(self):
        for sub in ("admin2", "teacher"):
            headers = self.headers(sub=sub, scope="mochi:access mochi:admin")
            response = self.client.get("/data", headers=headers)
            self.assertEqual(response.json["role"], "admin")
            self.assertIsNone(response.json["teacher_id"])
        self.lookup.assert_not_called()
        self.conn.cursor.assert_not_called()

    def test_base_scope_cannot_grant_neon_admin(self):
        self.assertEqual(self.client.get("/data", headers=self.headers(sub="admin2")).status_code, 403)
        self.pool.getconn.assert_not_called()

    def test_writable_requests_require_app_login_and_matching_identity(self):
        with patch.dict(os.environ, MOCHI_NEON_WRITES="1", MOCHI_APP_DATABASE_URL="user=owner"):
            with self.assertRaises(RuntimeError):
                configure_preview(Flask(__name__))
        app = Flask(__name__)
        configure_auth(app)
        with patch.dict(os.environ, MOCHI_NEON_WRITES="1", MOCHI_APP_DATABASE_URL="user=mochi_app"):
            configure_preview(app)
        app.add_url_rule("/data", "data", lambda: g.account, methods=["GET", "POST"])
        client = app.test_client()
        self.assertEqual(client.post("/data").status_code, 401)
        self.assertEqual(client.post("/data", headers=self.headers(sub="other")).status_code, 403)
        self.pool.getconn.assert_not_called()
        headers = self.headers(sub="teacher")
        self.assertEqual(client.post("/data", headers=headers).json,
                         {"role": "teacher", "teacher_id": 7, "read_only": False})
        self.conn.set_session.assert_called_with(readonly=False, isolation_level="REPEATABLE READ")
        client.get("/data", headers=headers)
        self.conn.set_session.assert_called_with(readonly=True, isolation_level="REPEATABLE READ")

        for sub in ("admin", "admin2"):
            admin = self.headers(sub=sub, scope="mochi:access mochi:admin")
            self.assertEqual(client.post("/data", headers=admin).json,
                             {"role": "admin", "teacher_id": None, "user_id": None, "first_name": "Admin", "read_only": False})
            self.conn.set_session.assert_called_with(readonly=False, isolation_level="REPEATABLE READ")
