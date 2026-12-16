"""Local administrator commands. No password or IAM token is stored."""
import argparse
from pathlib import Path

from db import get_db_connection, release_db_connection


def add_account(cursor, subject, email, first_name, last_name, role):
    cursor.execute("""
        INSERT INTO users (asgardeo_id, email, first_name, last_name, role)
        VALUES (%s, %s, %s, %s, %s) RETURNING user_id
    """, (subject, email, first_name, last_name, role))
    if role == "admin":
        return
    cursor.execute("INSERT INTO teachers (user_id, full_name) VALUES (%s, %s)",
                   (cursor.fetchone()[0], f"{first_name} {last_name}"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="Initialize an empty test database once")
    teacher = commands.add_parser("add")
    teacher.add_argument("--role", choices=["teacher", "admin"], default="teacher")
    for field in ("subject", "email", "first-name", "last-name"):
        teacher.add_argument("--" + field, required=True)
    args = parser.parse_args()
    conn = get_db_connection()
    try:
        with conn, conn.cursor() as cursor:
            if args.command == "init":
                cursor.execute(Path(__file__).with_name("iam_test.sql").read_text())
            else:
                add_account(cursor, args.subject, args.email, args.first_name, args.last_name, args.role)
    finally:
        release_db_connection(conn)


if __name__ == "__main__":
    main()
