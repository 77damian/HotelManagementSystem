-- 1. Blokada kolizji rezerwacji (Double-booking) przy INSERT
CREATE OR REPLACE FUNCTION fn_blokada_kolizji_rezerwacji_insert()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'AKTYWNA' AND EXISTS (
        SELECT 1 FROM rezerwacja
        WHERE id_pokoju = NEW.id_pokoju
          AND status = 'AKTYWNA'
          AND (NEW.data_od < data_do AND NEW.data_do > data_od)
    ) THEN
        RAISE EXCEPTION 'Błąd: Ten pokój jest już zajęty w wybranym terminie!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_blokada_kolizji_rezerwacji_insert ON rezerwacja;
CREATE TRIGGER trg_blokada_kolizji_rezerwacji_insert
BEFORE INSERT ON rezerwacja
FOR EACH ROW
EXECUTE FUNCTION fn_blokada_kolizji_rezerwacji_insert();


-- 2. Blokada kolizji rezerwacji przy UPDATE terminu lub pokoju
CREATE OR REPLACE FUNCTION fn_blokada_kolizji_rezerwacji_update()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'AKTYWNA' AND EXISTS (
        SELECT 1 FROM rezerwacja
        WHERE id_pokoju = NEW.id_pokoju
          AND id_rezerwacji != NEW.id_rezerwacji
          AND status = 'AKTYWNA'
          AND (NEW.data_od < data_do AND NEW.data_do > data_od)
    ) THEN
        RAISE EXCEPTION 'Błąd: Ten pokój jest już zajęty w wybranym terminie!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_blokada_kolizji_rezerwacji_update ON rezerwacja;
CREATE TRIGGER trg_blokada_kolizji_rezerwacji_update
BEFORE UPDATE OF data_od, data_do, id_pokoju, status ON rezerwacja
FOR EACH ROW
EXECUTE FUNCTION fn_blokada_kolizji_rezerwacji_update();


-- 3. Zakaz rezerwacji pokoju wyłączonego z użytku (status W_NAPRAWIE)
CREATE OR REPLACE FUNCTION fn_zakaz_w_naprawie_insert()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'AKTYWNA' AND (
        SELECT status FROM pokoj WHERE id_pokoju = NEW.id_pokoju
    ) = 'W_NAPRAWIE' THEN
        RAISE EXCEPTION 'Błąd: Nie można zarezerwować pokoju o statusie W_NAPRAWIE!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_zakaz_w_naprawie_insert ON rezerwacja;
CREATE TRIGGER trg_zakaz_w_naprawie_insert
BEFORE INSERT ON rezerwacja
FOR EACH ROW
EXECUTE FUNCTION fn_zakaz_w_naprawie_insert();


-- 4. Ochrona przed overbookingiem (limit gości w pokoju)
CREATE OR REPLACE FUNCTION fn_limit_osob_pokoju_insert()
RETURNS TRIGGER AS $$
BEGIN
    IF (
        SELECT COUNT(*) FROM rezerwacja_gosc WHERE id_rezerwacji = NEW.id_rezerwacji
    ) + 1 > (
        SELECT tp.max_osob
        FROM rezerwacja r
        JOIN pokoj p ON r.id_pokoju = p.id_pokoju
        JOIN typ_pokoju tp ON p.id_typu = tp.id_typu
        WHERE r.id_rezerwacji = NEW.id_rezerwacji
    ) THEN
        RAISE EXCEPTION 'Błąd: Przekroczono maksymalną pojemność pokoju dla wybranego typu!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_limit_osob_pokoju_insert ON rezerwacja_gosc;
CREATE TRIGGER trg_limit_osob_pokoju_insert
BEFORE INSERT ON rezerwacja_gosc
FOR EACH ROW
EXECUTE FUNCTION fn_limit_osob_pokoju_insert();


-- 5. Automatyczne wystawianie rachunku po utworzeniu rezerwacji
CREATE OR REPLACE FUNCTION fn_auto_rachunek_insert()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO rachunek (id_rezerwacji, kwota_calkowita, status_platnosci)
    VALUES (NEW.id_rezerwacji, NEW.wartosc, 'NIEOPŁACONY');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS trg_auto_rachunek_insert ON rezerwacja;
CREATE TRIGGER trg_auto_rachunek_insert
AFTER INSERT ON rezerwacja
FOR EACH ROW
EXECUTE FUNCTION fn_auto_rachunek_insert();


-- 6. Automatyczne doliczanie ceny usługi dodatkowej do rachunku
CREATE OR REPLACE FUNCTION fn_dolicz_usluge_insert()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE rachunek
    SET kwota_calkowita = kwota_calkowita + (SELECT cena FROM usluga WHERE id_uslugi = NEW.id_uslugi)
    WHERE id_rezerwacji = NEW.id_rezerwacji;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS trg_dolicz_usluge_insert ON rezerwacja_usluga;
CREATE TRIGGER trg_dolicz_usluge_insert
AFTER INSERT ON rezerwacja_usluga
FOR EACH ROW
EXECUTE FUNCTION fn_dolicz_usluge_insert();


-- 7. Automatyczne odliczanie kwoty z rachunku w razie usunięcia usługi
CREATE OR REPLACE FUNCTION fn_odlicz_usluge_delete()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE rachunek
    SET kwota_calkowita = kwota_calkowita - (SELECT cena FROM usluga WHERE id_uslugi = OLD.id_uslugi)
    WHERE id_rezerwacji = OLD.id_rezerwacji;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS trg_odlicz_usluge_delete ON rezerwacja_usluga;
CREATE TRIGGER trg_odlicz_usluge_delete
AFTER DELETE ON rezerwacja_usluga
FOR EACH ROW
EXECUTE FUNCTION fn_odlicz_usluge_delete();


-- 8. Automatyczna zmiana statusu rachunku na ANULOWANY przy anulowaniu rezerwacji
CREATE OR REPLACE FUNCTION fn_anuluj_rachunek_update()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE rachunek
    SET status_platnosci = 'ANULOWANY'
    WHERE id_rezerwacji = NEW.id_rezerwacji;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS trg_anuluj_rachunek_update ON rezerwacja;
CREATE TRIGGER trg_anuluj_rachunek_update
AFTER UPDATE OF status ON rezerwacja
FOR EACH ROW
WHEN (NEW.status = 'ANULOWANA')
EXECUTE FUNCTION fn_anuluj_rachunek_update();
