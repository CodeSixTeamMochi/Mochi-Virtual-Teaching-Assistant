"""Development Neon access for the mapped teacher and IAM Admins."""
import os

from flask import g, jsonify, request
from psycopg2 import pool
from psycopg2.extensions import parse_dsn
from dotenv import dotenv_values
from pathlib import Path


def application_dsn():
    private = Path(__file__).with_name(".env.mochi.local")
    dsn = os.getenv("MOCHI_APP_DATABASE_URL") or dotenv_values(private).get("MOCHI_APP_DATABASE_URL")
    if not dsn or parse_dsn(dsn).get("user") != "mochi_app":
        raise RuntimeError("Neon writes require the dedicated mochi_app login")
    return dsn


def configure_preview(app):
    if os.getenv("MOCHI_NEON_PREVIEW", "0") != "1":
        return

    teacher = os.environ["PREVIEW_TEACHER_SUB"]
    teacher_id = int(os.environ["PREVIEW_TEACHER_ID"])
    institute_id = int(os.environ["PREVIEW_INSTITUTE_ID"])
    if not teacher.strip():
        raise RuntimeError("A preview teacher subject is required")
    writable = os.getenv("MOCHI_NEON_WRITES") == "1"
    dsn = application_dsn() if writable else os.environ["DATABASE_URL"]
    data = pool.ThreadedConnectionPool(1, 10, dsn=dsn,
                                      connect_timeout=8, sslmode="require")
    app.config["NEON_PREVIEW"] = True
    app.config["NEON_WRITES"] = writable

    # Registered after configure_auth resolves the signed scopes and role.
    @app.before_request
    def preview():
        if request.method == "OPTIONS" or request.endpoint in ("health", "home"):
            return
        mutation = request.method not in ("GET", "HEAD")
        if mutation and not writable:
            return jsonify(error="Neon preview is read-only"), 405, {"Allow": "GET, OPTIONS"}
        is_teacher = g.account["role"] == "teacher"
        if g.account["role"] != "admin" and not (is_teacher and g.subject == teacher):
            return jsonify(error="No preview assignment"), 403
        g.account["read_only"] = not writable
        g.account["teacher_id"] = None
        try:
            conn = data.getconn()
            g.preview_connection = conn
            conn.set_session(readonly=not mutation, isolation_level="REPEATABLE READ")
            if is_teacher:
                # Check for a newly linked owner in the same snapshot as the
                # data queries. Never silently choose a different teacher.
                with conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT t.teacher_id FROM teachers t
                        WHERE t.teacher_id = %s AND t.inst_id = %s
                          AND NOT EXISTS (SELECT 1 FROM users u WHERE u.user_id = t.user_id)
                          AND NOT EXISTS (
                            SELECT 1 FROM classrooms c LEFT JOIN students s USING (classroom_id)
                            WHERE c.teacher_id = t.teacher_id AND
                              (c.inst_id IS DISTINCT FROM t.inst_id OR
                               (s.student_id IS NOT NULL AND s.inst_id IS DISTINCT FROM t.inst_id))
                          )
                    """, (teacher_id, institute_id))
                    if not cursor.fetchone():
                        return jsonify(error="Preview assignment unavailable"), 403
                g.account["teacher_id"] = teacher_id
        except Exception:
            app.logger.exception("Preview connection failed")
            return jsonify(error="Preview unavailable"), 503

    @app.get("/api/reminders")
    def preview_reminders():
        # Legacy reminders have no classroom or institute ownership.
        if g.account["role"] != "admin":
            return jsonify(error="Admin required"), 403
        with g.preview_connection.cursor() as cursor:
            cursor.execute("SELECT id, title, message, status FROM reminders ORDER BY created_at DESC")
            return jsonify([dict(id=i, title=t, message=m, status=s) for i,t,m,s in cursor.fetchall()])

    @app.teardown_request
    def close_preview(_error):
        conn = g.pop("preview_connection", None)
        if conn is not None:
            try:
                if not conn.closed:
                    conn.rollback()
            finally:
                data.putconn(conn, close=bool(conn.closed))

    @app.after_request
    def private_response(response):
        response.headers["Cache-Control"] = "private, no-store"
        return response
