import os

# ==============================================================================
# ŚCIEŻKI DO KATALOGÓW I PLIKÓW PROJEKTU
# ==============================================================================
# Katalog główny repozytorium (jeden poziom wyżej niż folder 'src')
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SQLITE_DB_PATH = os.path.join(BASE_DIR, "hotel.db")
SCHEMA_SQL_PATH = os.path.join(BASE_DIR, "sql", "schema.sql")
SAMPLE_DATA_SQL_PATH = os.path.join(BASE_DIR, "sql", "sample_data.sql")
VIEWS_SQL_PATH = os.path.join(BASE_DIR, "sql", "views.sql")
TRIGGERS_SQL_PATH = os.path.join(BASE_DIR, "sql", "triggers.sql")
ROLES_SQL_PATH = os.path.join(BASE_DIR, "sql", "roles.sql")

# ==============================================================================
# POŚWIADCZENIA RÓL W BAZIE POSTGRESQL (Wymóg 12 - Poziom 5.0)
# Aplikacja łączy się jako dany użytkownik bazodanowy z jego uprawnieniami
# ==============================================================================
ROLES_CREDENTIALS = {
    "GOSC": {
        "user": "rola_klient",
        "password": "klient123"
    },
    "RECEPCJA": {
        "user": "rola_recepcja",
        "password": "recepcja123"
    },
    "KIEROWNIK": {
        "user": "rola_kierownik",
        "password": "kierownik123"
    }
}

# ==============================================================================
# PRZEŁĄCZNIK SILNIKA BAZY DANYCH
# True  -> Lokalny plik SQLite (hotel.db) - do testów bez instalacji serwera
# False -> PostgreSQL - docelowy silnik na zaliczenie u prowadzącego
# ==============================================================================
USE_SQLITE = os.getenv("USE_SQLITE", "True").lower() in ("true", "1", "t")

# ==============================================================================
# KONFIGURACJA POSTGRESQL
# Odczytuje wartości ze zmiennych środowiskowych systemu (lub pliku .env),
# a jeśli ich nie ma, używa podanych wartości domyślnych.
# ==============================================================================
PG_CONFIG = {
    "dbname": os.getenv("PG_DB", "hotel_db"),
    "user": os.getenv("PG_USER", "postgres"),
    "password": os.getenv("PG_PASSWORD", "postgres"),
    "host": os.getenv("PG_HOST", "localhost"),
    "port": int(os.getenv("PG_PORT", 5432))
}
