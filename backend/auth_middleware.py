"""Default-deny authentication for the unified Flask application."""
import os

import jwt
from flask import g, jsonify, request
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError


def find_teacher(subject):
    from db import get_db_connection, release_db_connection

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT u.user_id, u.first_name, t.teacher_id
                FROM users u JOIN teachers t ON t.user_id = u.user_id
                WHERE u.asgardeo_id = %s AND lower(u.role) = 'teacher'
            """, (subject,))
            row = cursor.fetchone()
            if row:
                return dict(user_id=row[0], first_name=row[1], teacher_id=row[2])
    finally:
        release_db_connection(conn)


def configure_auth(app):
    issuer = os.getenv("IAM_ISSUER")
    audience = os.getenv("IAM_AUDIENCE")
    jwks = os.getenv("IAM_JWKS_URL")
    scope = os.getenv("IAM_REQUIRED_SCOPE", "mochi:access")
    if not (issuer and issuer.startswith("https://") and audience and
            jwks and jwks.startswith("https://") and scope):
        raise RuntimeError("Configure IAM_ISSUER, IAM_JWKS_URL, IAM_AUDIENCE and IAM_REQUIRED_SCOPE")
    keys = PyJWKClient(jwks, timeout=5)

    @app.before_request
    def authenticate():
        if request.method == "OPTIONS" or request.endpoint in ("health", "home"):
            return
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token:
            return jsonify(error="Sign in required"), 401
        try:
            key = keys.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token, key.key, algorithms=["RS256"], issuer=issuer, audience=audience,
                options={"require": ["exp", "sub", "iss", "aud"]},
            )
        except PyJWKClientConnectionError:
            return jsonify(error="Identity service unavailable"), 503
        except (jwt.PyJWTError, ValueError, TypeError):
            return jsonify(error="Invalid or expired access token"), 401

        permissions = claims.get("scope", "")
        if not isinstance(permissions, str) or scope not in permissions.split():
            return jsonify(error="Missing Mochi permission"), 403
        try:
            g.teacher = find_teacher(claims["sub"])
        except Exception:
            app.logger.exception("Teacher lookup failed")
            return jsonify(error="Teacher directory unavailable"), 503
        if not g.teacher:
            return jsonify(error="Teacher approval required"), 403
