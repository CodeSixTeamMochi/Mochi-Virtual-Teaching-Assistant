from flask import g, Blueprint, jsonify, request
from access import scope_params, VISIBLE_STUDENTS, can_write_student
from db import get_db_connection, release_db_connection

students_bp = Blueprint('students', __name__)

# GET all students WITH health profiles (for display in health records)
@students_bp.route('/api/students/health-records', methods=['GET'])
def get_health_records():
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"""
            SELECT 
                s.student_id,
                s.name,
                COALESCE(hp.emergency_contact, '') as parent_phone,
                COALESCE(c.room_number, 'Not Assigned') as class_group,
                COALESCE(hp.allergies, '') as allergies,
                COALESCE(to_jsonb(hp)->>'Medicines', '')
            FROM ({VISIBLE_STUDENTS}) s
            LEFT JOIN classrooms c ON s.classroom_id = c.classroom_id
            INNER JOIN health_profiles hp ON s.student_id = hp.student_id
            ORDER BY s.name
        """, scope_params())
        records = cursor.fetchall()
        cursor.close()
        
        records_list = []
        for record in records:
            # Parse allergies from comma-separated string
            allergies_str = record[4] or ""
            allergies = [a.strip() for a in allergies_str.split(',') if a.strip()]
            
            records_list.append({
                "id": str(record[0]),
                "name": record[1],
                "parentPhone": record[2] or "",
                "classGroup": record[3] or "Not Assigned",
                "allergies": allergies,
                "medicines": [m.strip() for m in record[5].split(",") if m.strip()]
            })
        
        return jsonify(records_list), 200
        
    except Exception as e:
        print(f"Error in get_health_records: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500
    finally:
        release_db_connection(conn)


# POST add student health profile
@students_bp.route('/api/students/health', methods=['POST'])
def add_health_record():
    conn = get_db_connection()
    try:
        data = request.json
        student_id = data.get('id')
        allergies = data.get("allergies", [])
        if isinstance(allergies, list):
            allergies = ", ".join(allergies)
        medicines = data.get("medicines")
        if isinstance(medicines, list):
            medicines = ", ".join(medicines)
        
        cursor = conn.cursor()
        
        if not can_write_student(cursor, student_id):
            return jsonify(error="Student not found"), 404
        cursor.execute("""
            INSERT INTO health_profiles (student_id, allergies, emergency_contact)
            VALUES (%s, %s, '')
            ON CONFLICT (student_id) DO UPDATE
            SET allergies = EXCLUDED.allergies
            RETURNING student_id
        """, (student_id, allergies))
        
        if "read_only" in g.account and medicines is not None:
            cursor.execute('UPDATE health_profiles SET "Medicines" = %s WHERE student_id = %s',
                           (medicines, student_id))
        conn.commit()
        cursor.close()
        
        return jsonify({"message": "Health record added successfully", "id": student_id}), 201
        
    except Exception as e:
        print(f"Error in add_health_record: {str(e)}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        release_db_connection(conn)


@students_bp.put('/api/students/<int:student_id>/status')
def set_attendance(student_id):
    status = (request.get_json(silent=True) or {}).get("status")
    if status not in ("Present", "Absent"):
        return jsonify(error="Invalid attendance status"), 400
    conn = get_db_connection()
    try:
        with conn, conn.cursor() as cursor:
            cursor.execute(f"""
                UPDATE students SET status = %s WHERE student_id = %s
                AND student_id IN (SELECT student_id FROM ({VISIBLE_STUDENTS}) s)
                RETURNING student_id
            """, (status, student_id, *scope_params()))
            if not cursor.fetchone():
                return jsonify(error="Student not found"), 404
        return jsonify(id=student_id, status=status)
    finally:
        release_db_connection(conn)
