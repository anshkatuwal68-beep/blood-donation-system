"""Database connection helpers for PostgreSQL."""
import os

import psycopg2
import psycopg2.extras

# Local settings (edit these to match your DBeaver connection).
DB_CONFIG = {
    "dbname": os.environ.get("DB_NAME", "blood_donation_system"),
    "user": os.environ.get("DB_USER", "postgres"),
    "password": os.environ.get("DB_PASSWORD", "postgres"),
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": os.environ.get("DB_PORT", "5432"),
}

# When the site is hosted (Render, Neon, Supabase...), the host gives one
# connection string. If DATABASE_URL is set, it is used instead of DB_CONFIG.
DATABASE_URL = os.environ.get("DATABASE_URL")


def _connect():
    factory = psycopg2.extras.RealDictCursor
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL, cursor_factory=factory)
    return psycopg2.connect(**DB_CONFIG, cursor_factory=factory)


def query(sql, params=None):
    """Run a SELECT and return a list of dict rows."""
    conn = _connect()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def execute(sql, params=None, returning=False):
    """Run an INSERT / UPDATE / DELETE.

    If returning=True the first returned row is given back (use with
    INSERT ... RETURNING). Otherwise the number of affected rows is returned.
    """
    conn = _connect()
    try:
        with conn:  # commits on success, rolls back on error
            with conn.cursor() as cur:
                cur.execute(sql, params)
                if returning:
                    return cur.fetchone()
                return cur.rowcount
    finally:
        conn.close()
