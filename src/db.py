import os
import sqlite3
from src.config import (
    USE_SQLITE,
    SQLITE_DB_PATH,
    PG_CONFIG,
    SCHEMA_SQL_PATH,
    SAMPLE_DATA_SQL_PATH
)


def get_connection():
    """Zwraca połączenie z bazą danych w zależności od ustawień w config.py."""
    if USE_SQLITE:
        conn = sqlite3.connect(SQLITE_DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    else:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        return psycopg2.connect(**PG_CONFIG, cursor_factory=RealDictCursor)


def _prepare_query(query: str) -> str:
    """
    Dostosowuje placeholdery parametrów:
    W SQLite używamy '?', w PostgreSQL '%s'.
    """
    if USE_SQLITE:
        return query.replace("%s", "?")
    else:
        return query.replace("?", "%s")


def fetch_all(query: str, params=None):
    """Wykonuje czyste zapytanie SELECT i zwraca listę wierszy (słowniki)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        prepared_query = _prepare_query(query)
        cur.execute(prepared_query, params or ())
        rows = cur.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def fetch_one(query: str, params=None):
    """Wykonuje czyste zapytanie SELECT i zwraca pojedynczy wiersz (lub None)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        prepared_query = _prepare_query(query)
        cur.execute(prepared_query, params or ())
        row = cur.fetchone()
        if row is None:
            return None
        return dict(row)
    finally:
        conn.close()


def execute_query(query: str, params=None):
    """Wykonuje INSERT, UPDATE, DELETE z automatycznym COMMITem."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        prepared_query = _prepare_query(query)
        cur.execute(prepared_query, params or ())
        conn.commit()

        if USE_SQLITE:
            return cur.lastrowid
        else:
            try:
                result = cur.fetchone()
                return result[0] if result else None
            except Exception:
                return None
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_database():
    """Tworzy strukturę tabel i ładuje dane testowe ze skryptów SQL."""
    if not os.path.exists(SCHEMA_SQL_PATH):
        raise FileNotFoundError(f"Nie znaleziono pliku: {SCHEMA_SQL_PATH}")

    with open(SCHEMA_SQL_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    if USE_SQLITE:
        schema_sql = schema_sql.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")

    conn = get_connection()
    try:
        cur = conn.cursor()
        if USE_SQLITE:
            cur.executescript(schema_sql)
        else:
            cur.execute(schema_sql)
            conn.commit()

        if os.path.exists(SAMPLE_DATA_SQL_PATH):
            with open(SAMPLE_DATA_SQL_PATH, "r", encoding="utf-8") as f:
                data_sql = f.read()
            if USE_SQLITE:
                cur.executescript(data_sql)
            else:
                cur.execute(data_sql)
                conn.commit()
    finally:
        conn.close()
