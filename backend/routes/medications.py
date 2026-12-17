# backend/routes/medications.py

from contextlib import contextmanager
from flask import Blueprint, request, jsonify
from access import scope_params, VISIBLE_STUDENTS, can_write_student
from db import get_db_connection, release_db_connection

medications_bp = Blueprint('medications', __name__)

@contextmanager
def medication_cursor():
    conn = get_db_connection()
    try:
        with conn, conn.cursor() as cursor:
            yield cursor
    finally:
        release_db_connection(conn)


@medications_bp.route('/api/medications', methods=['GET'])
def get_medications():
    with medication_cursor() as cursor:
        # LEFT JOIN so schedules without a log entry are still returned.
        # Column indices:
        #   0: log_id          (None if no log yet)
        #   1: schedule_id
        #   2: administered_at
        #   3: status          (None if no log yet → defaults to 'pending')
        #   4: seen_at
        #   5: completed_at
        #   6: notes           (from medication_logs)
        #   7: student_id
        #   8: medication_name
        #   9: dosage
        #  10: time_of_day
        #  11: student_name
        cursor.execute(f"""
            SELECT m.log_id, ms.schedule_id, m.administered_at, m.status,
                   m.seen_at, m.completed_at, m.notes,
                   ms.student_id, ms.medication_name, ms.dosage, ms.time_of_day,
                   s.name as student_name
            FROM medication_schedules ms
            JOIN ({VISIBLE_STUDENTS}) s ON ms.student_id = s.student_id
            LEFT JOIN medication_logs m ON ms.schedule_id = m.schedule_id
            ORDER BY ms.time_of_day
        """, scope_params())

        medications = cursor.fetchall()

    return jsonify([{
        'id': str(row[0]) if row[0] else f"schedule-{row[1]}",
        'scheduleId': row[1],
        'administeredAt': row[2].isoformat() if row[2] else None,
        'status': row[3] or 'pending',
        'seenAt': row[4].isoformat() if row[4] else None,
        'completedAt': row[5].isoformat() if row[5] else None,
        'notes': row[6],
        'studentId': row[7],
        'medicationName': row[8],
        'dosage': row[9],
        'time': row[10].isoformat() if hasattr(row[10], "isoformat") else row[10],
        'studentName': row[11]
    } for row in medications])


@medications_bp.route('/api/medications', methods=['POST'])
def add_medication():
    data = request.json
    with medication_cursor() as cursor:
        if not can_write_student(cursor, data.get('studentId')):
            return jsonify(error="Student not found"), 404

        # Check if schedule already exists to avoid duplicates
        cursor.execute("""
            SELECT schedule_id FROM medication_schedules
            WHERE student_id = %s AND medication_name = %s AND time_of_day = %s
        """, (data['studentId'], data['medicationName'], data['time']))

        result = cursor.fetchone()

        if result:
            schedule_id = result[0]
        else:
            cursor.execute("""
                INSERT INTO medication_schedules (student_id, medication_name, dosage, time_of_day)
                VALUES (%s, %s, %s, %s)
                RETURNING schedule_id
            """, (data['studentId'], data['medicationName'], data['dosage'], data['time']))
            schedule_id = cursor.fetchone()[0]

        # Notes live in medication_logs only
        cursor.execute("""
            INSERT INTO medication_logs (schedule_id, status, notes)
            VALUES (%s, 'pending', %s)
            RETURNING log_id
        """, (schedule_id, data.get('notes', '')))

        log_id = cursor.fetchone()[0]

        # FIX: Look up the student name so the POST response matches the GET response.
        # Without this, the frontend adds the card with no studentName until page refresh.
        cursor.execute("""
            SELECT name FROM students WHERE student_id = %s
        """, (data['studentId'],))

        student_row = cursor.fetchone()
        student_name = student_row[0] if student_row else ''

    return jsonify({
        'id': str(log_id),
        'scheduleId': schedule_id,
        'studentId': data['studentId'],
        'studentName': student_name,        # FIX: now included so UI renders name immediately
        'medicationName': data['medicationName'],
        'dosage': data['dosage'],
        'time': data['time'],
        'notes': data.get('notes', ''),
        'status': 'pending',
        'seenAt': None,
        'completedAt': None,
        'message': 'Medication added successfully'
    }), 201


@medications_bp.route('/api/medications/<int:medication_id>/status', methods=['PUT'])
@medications_bp.put('/api/medications/schedule-<int:schedule_id>/status')
def update_medication_status(medication_id=None, schedule_id=None):
    data = request.json
    status = data.get('status')

    if status not in ['pending', 'seen', 'completed']:
        return jsonify({'error': 'Invalid status'}), 400

    with medication_cursor() as cursor:
        if schedule_id is not None:
            # A schedule ID must never be treated as another student's log ID.
            cursor.execute(f"""
                SELECT ms.schedule_id FROM medication_schedules ms
                JOIN ({VISIBLE_STUDENTS}) s USING (student_id)
                WHERE ms.schedule_id = %s AND NOT EXISTS (
                    SELECT 1 FROM medication_logs WHERE schedule_id = ms.schedule_id
                ) FOR UPDATE OF ms
            """, (*scope_params(), schedule_id))
            if not cursor.fetchone():
                return jsonify(error="Schedule unavailable. Refresh medications."), 404
            cursor.execute("""
                INSERT INTO medication_logs (schedule_id, status, notes)
                VALUES (%s, 'pending', '') RETURNING log_id
            """, (schedule_id,))
            medication_id = cursor.fetchone()[0]
        cursor.execute(f"""
            UPDATE medication_logs m
            SET status = change.status,
                seen_at = CASE WHEN change.status = 'seen' THEN NOW() WHEN change.status = 'pending' THEN NULL ELSE seen_at END,
                completed_at = CASE WHEN change.status = 'completed' THEN NOW() WHEN change.status = 'pending' THEN NULL ELSE completed_at END,
                administered_at = CASE WHEN change.status = 'completed' THEN NOW() WHEN change.status = 'pending' THEN NULL ELSE administered_at END
            FROM (VALUES (%s::text)) AS change(status),
                 medication_schedules ms JOIN ({VISIBLE_STUDENTS}) s USING (student_id)
            WHERE m.schedule_id = ms.schedule_id AND m.log_id = %s
            RETURNING m.log_id, m.status, m.seen_at, m.completed_at, ms.schedule_id
        """, (status, *scope_params(), medication_id))
        result = cursor.fetchone()
        if not result:
            return jsonify(error="Medication not found"), 404
        if status == 'completed':
            cursor.execute("""
                UPDATE medication_schedules SET current_status = 'completed'
                WHERE schedule_id = %s
            """, (result[4],))

    return jsonify({
        'message': 'Status updated successfully',
        'id': result[0],
        'status': result[1],
        'seenAt': result[2].isoformat() if result[2] else None,
        'completedAt': result[3].isoformat() if result[3] else None
    })
