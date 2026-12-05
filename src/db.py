import os
import psycopg2
from psycopg2.extras import RealDictCursor
from src.config import (
    PG_CONFIG,
    SCHEMA_SQL_PATH,
    SAMPLE_DATA_SQL_PATH,
    VIEWS_SQL_PATH,
    TRIGGERS_SQL_PATH,
    ROLES_SQL_PATH,
    ROLES_CREDENTIALS,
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
    Zwraca połączenie z bazą danych PostgreSQL.
    Łączy się kontem wybranej roli (Wymóg 12 - autoryzacja bazodanowa).
    Parametr as_admin=True wymusza konto administratora (np. do tworzenia tabel i ról).
    """
    pg_params = PG_CONFIG.copy()

    # Jeśli nie żądamy konta admina, łączymy się poświadczeniami wybranej roli
    if not as_admin and CURRENT_ROLE in ROLES_CREDENTIALS:
        pg_params["user"] = ROLES_CREDENTIALS[CURRENT_ROLE]["user"]
        pg_params["password"] = ROLES_CREDENTIALS[CURRENT_ROLE]["password"]

    return psycopg2.connect(**pg_params, cursor_factory=RealDictCursor)


def fetch_all(query: str, params=None):
    """Wykonuje zapytanie SELECT i zwraca listę wierszy (słowniki)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            rows = cur.fetchall()
            return [dict(row) for row in rows]
    finally:
        conn.close()


def fetch_one(query: str, params=None):
    """Wykonuje zapytanie SELECT i zwraca pojedynczy wiersz (lub None)."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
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
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            result = None
            if cur.description is not None:
                row = cur.fetchone()
                if row is not None:
                    result = next(iter(row.values()))
            conn.commit()
            return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def _execute_sql_file(file_path: str, as_admin: bool = True):
    """Wczytuje i wykonuje skrypt SQL w bazie PostgreSQL."""
    if not os.path.exists(file_path):
        return

    with open(file_path, "r", encoding="utf-8") as f:
        sql_script = f.read()

    if not sql_script.strip():
        return

    conn = get_connection(as_admin=as_admin)
    try:
        with conn.cursor() as cur:
            cur.execute(sql_script)
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_views():
    """Tworzy lub aktualizuje widoki w bazie danych na podstawie views.sql."""
    _execute_sql_file(VIEWS_SQL_PATH, as_admin=True)


def init_triggers():
    """Tworzy lub aktualizuje wyzwalacze w bazie danych na podstawie triggers.sql."""
    _execute_sql_file(TRIGGERS_SQL_PATH, as_admin=True)


def init_roles():
    """Tworzy role i uprawnienia w bazie danych PostgreSQL na podstawie roles.sql."""
    try:
        _execute_sql_file(ROLES_SQL_PATH, as_admin=True)
    except psycopg2.errors.InsufficientPrivilege:
        pass


def init_database():
    """Tworzy strukturę tabel, widoki, wyzwalacze, role i ładuje dane testowe ze skryptów SQL."""
    if not os.path.exists(SCHEMA_SQL_PATH):
        raise FileNotFoundError(f"Nie znaleziono pliku: {SCHEMA_SQL_PATH}")

    # 1. Tworzenie schematu tabel
    _execute_sql_file(SCHEMA_SQL_PATH, as_admin=True)

    # 2. Tworzenie widoków, wyzwalaczy i ról (muszą istnieć PRZED danymi, by triggery zadziałały)
    init_views()
    init_triggers()
    init_roles()

    # 3. Ładowanie danych początkowych (wyzwalacze automatycznie wystawią rachunki i doliczą usługi)
    _execute_sql_file(SAMPLE_DATA_SQL_PATH, as_admin=True)


def ensure_database_ready():
    """Upewnia się, że baza danych, widoki, wyzwalacze i role są gotowe do pracy."""
    conn = get_connection(as_admin=True)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass('typ_pokoju') AS tbl")
            row = cur.fetchone()
            schema_exists = row is not None and row["tbl"] is not None
    finally:
        conn.close()

    if not schema_exists:
        init_database()
    else:
        init_views()
        init_triggers()
        init_roles()
