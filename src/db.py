import os
import sqlite3
from src.config import (
    USE_SQLITE,
    SQLITE_DB_PATH,
    PG_CONFIG,
    SCHEMA_SQL_PATH,
    SAMPLE_DATA_SQL_PATH,
    VIEWS_SQL_PATH,
    TRIGGERS_SQL_PATH,
    ROLES_SQL_PATH,
    ROLES_CREDENTIALS
)

# Bieżąca rola sesji użytkownika (GOSC, RECEPCJA, KIEROWNIK)
CURRENT_ROLE = "KIEROWNIK"


def set_active_role(role_key: str):
    """Zmienia bieżącą rolę bazy danych (Wymóg 12 - Poziom 5.0)."""
    global CURRENT_ROLE
    CURRENT_ROLE = role_key


def get_current_role():
    """Zwraca identyfikator aktualnej roli."""
    return CURRENT_ROLE


def get_connection(as_admin: bool = False):
    """
    Zwraca połączenie z bazą danych.
    W PostgreSQL łączy się kontem wybranej roli (Wymóg 12 - autoryzacja bazodanowa).
    Parametr as_admin=True wymusza konto administratora (np. do tworzenia tabel i ról).
    """
    if USE_SQLITE:
        conn = sqlite3.connect(SQLITE_DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    else:
        import psycopg2
        from psycopg2.extras import RealDictCursor
        pg_params = PG_CONFIG.copy()

        # Jeśli nie żądamy konta admina, łączymy się poświadczeniami wybranej roli
        if not as_admin and CURRENT_ROLE in ROLES_CREDENTIALS:
            pg_params["user"] = ROLES_CREDENTIALS[CURRENT_ROLE]["user"]
            pg_params["password"] = ROLES_CREDENTIALS[CURRENT_ROLE]["password"]

        return psycopg2.connect(**pg_params, cursor_factory=RealDictCursor)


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


def init_views():
    """Tworzy lub aktualizuje widoki w bazie danych na podstawie views.sql."""
    if not os.path.exists(VIEWS_SQL_PATH):
        return

    with open(VIEWS_SQL_PATH, "r", encoding="utf-8") as f:
        views_sql = f.read()

    conn = get_connection()
    try:
        cur = conn.cursor()
        if USE_SQLITE:
            cur.executescript(views_sql)
        else:
            cur.execute(views_sql)
            conn.commit()
    finally:
        conn.close()


def init_triggers():
    """Tworzy lub aktualizuje wyzwalacze w bazie danych na podstawie triggers.sql."""
    if not os.path.exists(TRIGGERS_SQL_PATH):
        return

    with open(TRIGGERS_SQL_PATH, "r", encoding="utf-8") as f:
        triggers_sql = f.read()

    conn = get_connection()
    try:
        cur = conn.cursor()
        if USE_SQLITE:
            cur.executescript(triggers_sql)
        else:
            cur.execute(triggers_sql)
            conn.commit()
    finally:
        conn.close()


def init_roles():
    """Tworzy role i uprawnienia w bazie danych PostgreSQL na podstawie roles.sql."""
    if USE_SQLITE or not os.path.exists(ROLES_SQL_PATH):
        return

    with open(ROLES_SQL_PATH, "r", encoding="utf-8") as f:
        roles_sql = f.read()

    # Role tworzy administrator z pełnymi uprawnieniami
    conn = get_connection(as_admin=True)
    try:
        cur = conn.cursor()
        cur.execute(roles_sql)
        conn.commit()
    finally:
        conn.close()


def init_database():
    """Tworzy strukturę tabel, widoki, wyzwalacze, role i ładuje dane testowe ze skryptów SQL."""
    if not os.path.exists(SCHEMA_SQL_PATH):
        raise FileNotFoundError(f"Nie znaleziono pliku: {SCHEMA_SQL_PATH}")

    with open(SCHEMA_SQL_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    if USE_SQLITE:
        schema_sql = schema_sql.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")

    # 1. Tworzenie schematu tabel
    conn = get_connection(as_admin=True)
    try:
        cur = conn.cursor()
        if USE_SQLITE:
            cur.executescript(schema_sql)
        else:
            cur.execute(schema_sql)
            conn.commit()
    finally:
        conn.close()

    # 2. Tworzenie widoków, wyzwalaczy i ról (muszą istnieć PRZED danymi, by triggery zadziałały)
    init_views()
    init_triggers()
    init_roles()

    # 3. Ładowanie danych początkowych (wyzwalacze automatycznie wystawią rachunki i doliczą usługi)
    if os.path.exists(SAMPLE_DATA_SQL_PATH):
        with open(SAMPLE_DATA_SQL_PATH, "r", encoding="utf-8") as f:
            data_sql = f.read()
        conn = get_connection(as_admin=True)
        try:
            cur = conn.cursor()
            if USE_SQLITE:
                cur.executescript(data_sql)
            else:
                cur.execute(data_sql)
                conn.commit()
        finally:
            conn.close()


def ensure_database_ready():
    """Upewnia się, że baza danych, widoki, wyzwalacze i role są gotowe do pracy."""
    if USE_SQLITE:
        if not os.path.exists(SQLITE_DB_PATH):
            init_database()
        else:
            init_views()
            init_triggers()
    else:
        init_views()
        init_triggers()
        init_roles()
