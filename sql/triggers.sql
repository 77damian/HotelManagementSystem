-- 1. Blokada kolizji rezerwacji (Double-booking) przy INSERT

CREATE TRIGGER IF NOT EXISTS trg_blokada_kolizji_rezerwacji_insert
BEFORE INSERT ON rezerwacja
WHEN NEW.status = 'AKTYWNA' AND EXISTS (
    SELECT 1 FROM rezerwacja
    WHERE id_pokoju = NEW.id_pokoju
      AND status = 'AKTYWNA'
      AND (NEW.data_od < data_do AND NEW.data_do > data_od)
)
BEGIN
    SELECT RAISE(ABORT, 'Błąd: Ten pokój jest już zajęty w wybranym terminie!');
END;


-- 2. Blokada kolizji rezerwacji przy UPDATE terminu lub pokoju

CREATE TRIGGER IF NOT EXISTS trg_blokada_kolizji_rezerwacji_update
BEFORE UPDATE OF data_od, data_do, id_pokoju, status ON rezerwacja
WHEN NEW.status = 'AKTYWNA' AND EXISTS (
    SELECT 1 FROM rezerwacja
    WHERE id_pokoju = NEW.id_pokoju
      AND id_rezerwacji != NEW.id_rezerwacji
      AND status = 'AKTYWNA'
      AND (NEW.data_od < data_do AND NEW.data_do > data_od)
)
BEGIN
    SELECT RAISE(ABORT, 'Błąd: Ten pokój jest już zajęty w wybranym terminie!');
END;


-- 3. Zakaz rezerwacji pokoju wyłączonego z użytku (status W_NAPRAWIE)

CREATE TRIGGER IF NOT EXISTS trg_zakaz_w_naprawie_insert
BEFORE INSERT ON rezerwacja
WHEN NEW.status = 'AKTYWNA' AND (
    SELECT status FROM pokoj WHERE id_pokoju = NEW.id_pokoju
) = 'W_NAPRAWIE'
BEGIN
    SELECT RAISE(ABORT, 'Błąd: Nie można zarezerwować pokoju o statusie W_NAPRAWIE!');
END;


-- 4. Ochrona przed overbookingiem (limit gości w pokoju)

CREATE TRIGGER IF NOT EXISTS trg_limit_osob_pokoju_insert
BEFORE INSERT ON rezerwacja_gosc
WHEN (
    SELECT COUNT(*) FROM rezerwacja_gosc WHERE id_rezerwacji = NEW.id_rezerwacji
) + 1 > (
    SELECT tp.max_osob
    FROM rezerwacja r
    JOIN pokoj p ON r.id_pokoju = p.id_pokoju
    JOIN typ_pokoju tp ON p.id_typu = tp.id_typu
    WHERE r.id_rezerwacji = NEW.id_rezerwacji
)
BEGIN
    SELECT RAISE(ABORT, 'Błąd: Przekroczono maksymalną pojemność pokoju dla wybranego typu!');
END;


-- 5. Automatyczne wystawianie rachunku po utworzeniu rezerwacji

CREATE TRIGGER IF NOT EXISTS trg_auto_rachunek_insert
AFTER INSERT ON rezerwacja
BEGIN
    INSERT INTO rachunek (id_rezerwacji, kwota_calkowita, status_platnosci)
    VALUES (NEW.id_rezerwacji, NEW.wartosc, 'NIEOPŁACONY');
END;


-- 6. Automatyczne doliczanie ceny usługi dodatkowej do rachunku

CREATE TRIGGER IF NOT EXISTS trg_dolicz_usluge_insert
AFTER INSERT ON rezerwacja_usluga
BEGIN
    UPDATE rachunek
    SET kwota_calkowita = kwota_calkowita + (SELECT cena FROM usluga WHERE id_uslugi = NEW.id_uslugi)
    WHERE id_rezerwacji = NEW.id_rezerwacji;
END;


-- 7. Automatyczne odliczanie kwoty z rachunku w razie usunięcia usługi

CREATE TRIGGER IF NOT EXISTS trg_odlicz_usluge_delete
AFTER DELETE ON rezerwacja_usluga
BEGIN
    UPDATE rachunek
    SET kwota_calkowita = kwota_calkowita - (SELECT cena FROM usluga WHERE id_uslugi = OLD.id_uslugi)
    WHERE id_rezerwacji = OLD.id_rezerwacji;
END;


-- 8. Automatyczna zmiana statusu rachunku na ANULOWANY przy anulowaniu rezerwacji

CREATE TRIGGER IF NOT EXISTS trg_anuluj_rachunek_update
AFTER UPDATE OF status ON rezerwacja
WHEN NEW.status = 'ANULOWANA'
BEGIN
    UPDATE rachunek
    SET status_platnosci = 'ANULOWANY'
    WHERE id_rezerwacji = NEW.id_rezerwacji;
END;
