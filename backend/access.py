"""SQL fragments use only the account resolved from the verified subject."""
from flask import g


def scope_params():
    return (g.account["role"] == "admin", g.account["teacher_id"])


# Use a LEFT JOIN so admins can also see unassigned students.
VISIBLE_STUDENTS = """
    SELECT roster.* FROM students roster
    LEFT JOIN classrooms room ON room.classroom_id = roster.classroom_id
    WHERE %s OR room.teacher_id = %s
"""


def can_write_student(cursor, student_id):
    """Check assignment in the request snapshot and lock the student row."""
    if g.account["role"] == "admin":
        cursor.execute("SELECT 1 FROM students WHERE student_id = %s FOR SHARE", (student_id,))
    else:
        cursor.execute("""
            SELECT 1 FROM students s JOIN classrooms c USING (classroom_id)
            WHERE s.student_id = %s AND c.teacher_id = %s FOR SHARE OF s
        """, (student_id, g.account["teacher_id"]))
    return cursor.fetchone() is not None
