"""One-time Development setup. No table definitions or records are modified."""
import os
from pathlib import Path
import secrets

from dotenv import dotenv_values
import psycopg2
from psycopg2.extensions import make_dsn

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / ".env.mochi.local"

GRANTS = """
GRANT USAGE ON SCHEMA public TO mochi_app;
GRANT USAGE ON SEQUENCE public.announcements_id_seq, public.calendar_events_id_seq,
    public.timetable_slots_id_seq, public.weekly_notes_id_seq, public.emergency_contacts_id_seq,
    public.media_assets_id_seq, public.medication_schedules_schedule_id_seq,
    public.medication_logs_log_id_seq, public.revision_games_game_id_seq,
    public.revision_scores_score_id_seq, public.phonetic_dictionary_id_seq TO mochi_app;
GRANT SELECT (user_id) ON public.users TO mochi_app;
GRANT SELECT (teacher_id, user_id, inst_id) ON public.teachers TO mochi_app;
GRANT SELECT ON public.classrooms, public.reminders TO mochi_app;
GRANT SELECT, UPDATE(status) ON public.students TO mochi_app;
GRANT SELECT, INSERT, UPDATE(allergies, "Medicines") ON public.health_profiles TO mochi_app;
GRANT SELECT, INSERT, UPDATE(current_status) ON public.medication_schedules TO mochi_app;
GRANT SELECT, INSERT, UPDATE(status, seen_at, completed_at, administered_at)
    ON public.medication_logs TO mochi_app;
GRANT SELECT, INSERT, UPDATE(comments), DELETE ON public.speech_assessments TO mochi_app;
GRANT SELECT, INSERT ON public.revision_games, public.revision_scores,
    public.phonetic_dictionary TO mochi_app;
GRANT SELECT, INSERT, DELETE ON public.media_assets, public.lesson_items TO mochi_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.announcements, public.calendar_events,
    public.timetable_slots, public.weekly_notes, public.emergency_contacts, public.lesson_plan TO mochi_app;
"""


def provision():
    owner = dotenv_values(ROOT / ".env")["DATABASE_URL"]
    password = secrets.token_urlsafe(36)
    dsn = make_dsn(owner, user="mochi_app", password=password, sslmode="require")
    fd = os.open(PRIVATE, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "w") as file:
            file.write("MOCHI_APP_DATABASE_URL='" + dsn.replace("\\", "\\\\").replace("'", "\\'") + "'\n")
        with psycopg2.connect(owner, sslmode="require", connect_timeout=10) as conn, conn.cursor() as cur:
            # Neon requires the generated password over the TLS connection.
            cur.execute("CREATE ROLE mochi_app LOGIN NOINHERIT PASSWORD %s", (password,))
            cur.execute(GRANTS)
    except Exception:
        PRIVATE.unlink()
        raise


if __name__ == "__main__":
    provision()
