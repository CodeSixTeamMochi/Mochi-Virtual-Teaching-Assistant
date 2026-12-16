"""Optional, read-only data source for two explicitly mapped Development users."""
import os

from flask import g, jsonify, request
from psycopg2 import pool


def configure_preview(app):
    if os.getenv("MOCHI_NEON_PREVIEW", "0") != "1":
        return

    teacher = os.environ["PREVIEW_TEACHER_SUB"]
    admin = os.environ["PREVIEW_ADMIN_SUB"]
    teacher_id = int(os.environ["PREVIEW_TEACHER_ID"])
    institute_id = int(os.environ["PREVIEW_INSTITUTE_ID"])
    if not teacher or not admin or teacher == admin:
        raise RuntimeError("Two distinct preview subjects are required")
    data = pool.ThreadedConnectionPool(1, 10, dsn=os.environ["DATABASE_URL"],
                                      connect_timeout=8, sslmode="require")
    app.config["NEON_PREVIEW"] = True

    # Registered after authentication. The local directory still checks the
    # account and the signed IAM scopes before any Neon data is accessible.
    @app.before_request
    def preview():
        if request.method == "OPTIONS" or request.endpoint in ("health", "home"):
            return
        if request.method != "GET":
            return jsonify(error="Neon preview is read-only"), 405, {"Allow": "GET, OPTIONS"}
        if (g.subject, g.account["role"]) not in ((teacher, "teacher"), (admin, "admin")):
            return jsonify(error="No preview assignment"), 403
        g.account["read_only"] = True
        g.account["teacher_id"] = None
        try:
            conn = data.getconn()
            g.preview_connection = conn
            conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
            if g.subject == teacher:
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
