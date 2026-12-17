"""Run with python -m unittest test_iam inside backend. No live IAM required."""
import os
import time
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from flask import Flask, g

from auth_middleware import configure_auth


class SignedTokenTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.jwk = jwt.algorithms.RSAAlgorithm.to_jwk(cls.key.public_key(), as_dict=True)
        cls.jwk.update(kid="test", use="sig")

    def setUp(self):
        env = patch.dict(os.environ, IAM_ISSUER="https://iam.example",
                         IAM_JWKS_URL="https://iam.example/keys",
                         IAM_AUDIENCE="https://mochi-api.example.com", IAM_REQUIRED_SCOPE="mochi:access")
        env.start()
        self.addCleanup(env.stop)
        keys = patch("jwt.PyJWKClient.fetch_data", return_value={"keys": [self.jwk]})
        keys.start()
        self.addCleanup(keys.stop)

    def headers(self, **overrides):
        claims = dict(iss="https://iam.example", aud="https://mochi-api.example.com", sub="test-user",
                      exp=int(time.time()) + 120, scope="openid mochi:access")
        claims.update(overrides)
        token = jwt.encode(claims, self.key, algorithm="RS256", headers={"kid": "test"})
        return {"Authorization": "Bearer " + token}


class LoginTests(SignedTokenTestCase):
    def setUp(self):
        super().setUp()
        self.app = Flask(__name__)
        configure_auth(self.app)
        self.app.add_url_rule("/api/health", "health", lambda: "ok")
        self.app.add_url_rule("/api/private", "private", lambda: g.account)
        self.client = self.app.test_client()

    def test_public_and_protected(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        self.assertEqual(self.client.options("/api/private").status_code, 200)
        self.assertEqual(self.client.get("/api/private").status_code, 401)

    def test_invalid_tokens(self):
        for claims in [dict(exp=1), dict(iss="https://other.example"), dict(aud="spa"), dict(aud="http://localhost:5000"),
                       dict(sub=None), dict(sub=" "), dict(exp=None)]:
            with self.subTest(claims=claims):
                self.assertEqual(self.client.get("/api/private", headers=self.headers(**claims)).status_code, 401)
        headers = self.headers()
        headers["Authorization"] = headers["Authorization"].rsplit(".", 1)[0] + ".AAAA"
        self.assertEqual(self.client.get("/api/private", headers=headers).status_code, 401)

    @patch("auth_middleware.find_teacher")
    def test_approval(self, lookup):
        lookup.return_value = None
        self.assertEqual(self.client.get("/api/private", headers=self.headers(scope="openid")).status_code, 403)
        lookup.assert_not_called()
        self.assertEqual(self.client.get("/api/private", headers=self.headers()).status_code, 403)
        lookup.assert_called_once_with("test-user")
        lookup.return_value = {"teacher_id": 42, "role": "teacher"}
        self.assertEqual(self.client.get("/api/private", headers=self.headers()).json, lookup.return_value)


    @patch("auth_middleware.find_teacher")
    def test_admin_requires_both_exact_scopes(self, lookup):
        for role, scope, status in [
            ("admin", "mochi:access mochi:admin", 200),
            ("admin", "mochi:access", 403),
            ("admin", "mochi:access mochi:admin-extra", 403),
            ("admin", "mochi:admin", 403),
            ("admin", ["mochi:access", "mochi:admin"], 403),
            ("teacher", "mochi:access mochi:admin", 200),
            ("teacher", "mochi:access", 200),
        ]:
            with self.subTest(role=role, scope=scope):
                lookup.return_value = {"role": role, "teacher_id": 42}
                response = self.client.get("/api/private", headers=self.headers(scope=scope, role="admin"))
                self.assertEqual(response.status_code, status)
                if status == 200:
                    expected = "admin" if "mochi:admin" in scope.split() else "teacher"
                    self.assertEqual(response.json["role"], expected)

    @patch("auth_middleware.find_teacher")
    def test_admin_ignores_directory_and_rechecks_new_token(self, lookup):
        lookup.return_value = None
        headers = self.headers(scope="mochi:access mochi:admin", given_name="Sam")
        response = self.client.get("/api/private", headers=headers)
        self.assertEqual(response.json, dict(role="admin", first_name="Sam", teacher_id=None, user_id=None))
        lookup.assert_not_called()
        response = self.client.get("/api/private", headers=self.headers(role="admin"))
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
