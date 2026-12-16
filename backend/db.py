import os
from flask import g, has_request_context
from psycopg2 import pool
from dotenv import load_dotenv

# Load the hidden variables from the .env file
load_dotenv()

# A separate DSN keeps this local IAM rollout off the shared Neon database.
database_url = os.getenv("MOCHI_TEST_DATABASE_URL")
if not database_url or database_url == os.getenv("DATABASE_URL"):
    raise RuntimeError("Set MOCHI_TEST_DATABASE_URL to an isolated test database")

db_pool = pool.ThreadedConnectionPool(1, 10, dsn=database_url)


def get_db_connection():
    if has_request_context() and "preview_connection" in g:
        return g.preview_connection
    return db_pool.getconn()


def release_db_connection(conn):
    # The preview transaction is owned by the Flask request.
    if has_request_context() and conn is g.get("preview_connection"):
        return
    db_pool.putconn(conn)
