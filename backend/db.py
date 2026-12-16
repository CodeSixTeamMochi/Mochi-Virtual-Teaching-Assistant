import os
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
    return db_pool.getconn()


def release_db_connection(conn):
    db_pool.putconn(conn)
