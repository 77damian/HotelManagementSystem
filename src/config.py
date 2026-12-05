import os
from dotenv import load_dotenv

# ==============================================================================
# ŚCIEŻKI DO KATALOGÓW I PLIKÓW PROJEKTU
# ==============================================================================
# Katalog główny repozytorium
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Załadowanie zmiennych środowiskowych z pliku .env
load_dotenv(os.path.join(BASE_DIR, ".env"))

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
        "user": os.getenv("PG_ROLE_GOSC_USER", "rola_klient"),
        "password": os.getenv("PG_ROLE_GOSC_PASSWORD", "klient123"),
    },
    "RECEPCJA": {
        "user": os.getenv("PG_ROLE_RECEPCJA_USER", "rola_recepcja"),
        "password": os.getenv("PG_ROLE_RECEPCJA_PASSWORD", "recepcja123"),
    },
    "KIEROWNIK": {
        "user": os.getenv("PG_ROLE_KIEROWNIK_USER", "rola_kierownik"),
        "password": os.getenv("PG_ROLE_KIEROWNIK_PASSWORD", "kierownik123"),
    },
}

# ==============================================================================
# KONFIGURACJA POSTGRESQL
# Odczytuje wartości ze zmiennych środowiskowych systemu / pliku .env.
# ==============================================================================
PG_CONFIG = {
    "dbname": os.getenv("PG_DB", "hotel_db"),
    "user": os.getenv("PG_USER", "postgres"),
    "password": os.getenv("PG_PASSWORD", "postgres"),
    "host": os.getenv("PG_HOST", "localhost"),
    "port": int(os.getenv("PG_PORT", "5432")),
}
