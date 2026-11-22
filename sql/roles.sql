-- ==============================================================================
-- SYSTEM AUTORYZACJI I POZIOMY DOSTĘPU (ROLES & PERMISSIONS)
-- Wymóg 12 (Poziom 5.0): Różne poziomy dostępu do bazy danych: role i uprawnienia
-- ==============================================================================

-- 1. Tworzenie ról (użytkowników bazodanowych z hasłami)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'rola_klient') THEN
        CREATE ROLE rola_klient WITH LOGIN PASSWORD 'klient123';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'rola_recepcja') THEN
        CREATE ROLE rola_recepcja WITH LOGIN PASSWORD 'recepcja123';
    END IF;

    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'rola_kierownik') THEN
        CREATE ROLE rola_kierownik WITH LOGIN PASSWORD 'kierownik123';
    END IF;
END
$$;

-- Reset bazowych uprawnień przed ich nadaniem
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM rola_klient, rola_recepcja, rola_kierownik;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM rola_klient, rola_recepcja, rola_kierownik;


-- ==============================================================================
-- 2. ROLA: KLIENT / GOŚĆ (rola_klient)
-- Posiada minimalne uprawnienia: przegląd oferty pokoi/usług i dodanie rezerwacji.
-- Brak uprawnień do edycji cennika, usuwania danych czy raportów finansowych.
-- ==============================================================================
GRANT SELECT ON pokoj, typ_pokoju, usluga TO rola_klient;
GRANT INSERT, SELECT ON rezerwacja, rezerwacja_gosc, gosc TO rola_klient;
GRANT SELECT ON rachunek TO rola_klient;
GRANT USAGE, SELECT ON SEQUENCE rezerwacja_id_rezerwacji_seq, gosc_id_goscia_seq, rachunek_id_rachunku_seq TO rola_klient;


-- ==============================================================================
-- 3. ROLA: RECEPCJA (rola_recepcja)
-- Bieżąca obsługa rezerwacji, meldunku, bazy gości i rozliczania rachunków.
-- Brak dostępu do raportu zysków hotelu ani usuwania pokoi.
-- ==============================================================================
GRANT SELECT, INSERT, UPDATE ON gosc TO rola_recepcja;
GRANT SELECT, UPDATE ON pokoj TO rola_recepcja; -- np. zmiana statusu pokoju
GRANT SELECT, INSERT, UPDATE ON rezerwacja, rezerwacja_gosc, rezerwacja_usluga TO rola_recepcja;
GRANT SELECT, UPDATE ON rachunek TO rola_recepcja; -- oznaczanie rachunku jako OPŁACONY
GRANT SELECT ON typ_pokoju, usluga TO rola_recepcja;

-- Dostęp tylko do raportów operacyjnych (obłożenie i dłużnicy)
GRANT SELECT ON widok_oblozenie_pokoi, widok_nieoplacone_rachunki TO rola_recepcja;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO rola_recepcja;


-- ==============================================================================
-- 4. ROLA: KIEROWNIK / ADMINISTRATOR (rola_kierownik)
-- Pełne uprawnienia do wszystkich tabel, sekwencji, cenników i raportów finansowych.
-- ==============================================================================
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO rola_kierownik;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO rola_kierownik;
GRANT SELECT ON widok_oblozenie_pokoi, widok_przychody_wg_typu_pokoju, 
                widok_nieoplacone_rachunki, widok_popularnosc_uslug TO rola_kierownik;
