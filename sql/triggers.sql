-- double booking 
CREATE TRIGGER trg_blokada_kolizji_rezerwacji_insert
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

-- wywolanie
INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc)
VALUES (2, '2026-06-12', '2026-06-14', 'AKTYWNA', 560.00);



-- proba rezerwacji pokoju ktorego status to "W_NAPRAWIE"
CREATE TRIGGER trg_zakaz_w_naprawie_insert
BEFORE INSERT ON rezerwacja
WHEN NEW.status = 'AKTYWNA' AND (
    SELECT status FROM pokoj WHERE id_pokoju = NEW.id_pokoju
) = 'W_NAPRAWIE'
BEGIN
    SELECT RAISE(ABORT, 'Błąd: Nie można zarezerwować pokoju o statusie W_NAPRAWIE!');
END;
UPDATE pokoj SET status = 'W_NAPRAWIE' WHERE id_pokoju = 1

-- wywolanie
UPDATE pokoj SET status = 'W_NAPRAWIE' WHERE id_pokoju = 1;
INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc)
VALUES (1, '2026-07-01', '2026-07-05', 'AKTYWNA', 640.00);



-- overbooking 
CREATE TRIGGER trg_limit_osob_pokoju_insert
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
    SELECT RAISE(ABORT, 'Błąd: Przekroczono maksymalną pojemność pokoju!');
END;

-- wywolanie
UPDATE pokoj SET status = 'DOSTĘPNY' WHERE id_pokoju = 1;

INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc)
VALUES (1, '2026-08-01', '2026-08-03', 'AKTYWNA', 320.00);

INSERT INTO rezerwacja_gosc (id_rezerwacji, id_goscia)
VALUES ((SELECT MAX(id_rezerwacji) FROM rezerwacja), 1);

-- Próba dopisania DRUGIEGO gościa do pokoju jednoosobowego:
INSERT INTO rezerwacja_gosc (id_rezerwacji, id_goscia)
VALUES ((SELECT MAX(id_rezerwacji) FROM rezerwacja), 2);


-- automatyczne tworzenie rachunku po rezerwacji z poziomu bazy
CREATE TRIGGER trg_auto_rachunek_insert
AFTER INSERT ON rezerwacja
BEGIN
    INSERT INTO rachunek (id_rezerwacji, kwota_calkowita, status_platnosci)
    VALUES (NEW.id_rezerwacji, NEW.wartosc, 'NIEOPŁACONY');
END;

-- wywolanie
INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc)
VALUES (2, '2026-09-01', '2026-09-04', 'AKTYWNA', 840.00);

SELECT id_rachunku, id_rezerwacji, kwota_calkowita, status_platnosci
FROM rachunek 
WHERE id_rezerwacji = (SELECT MAX(id_rezerwacji) FROM rezerwacja);



-- automatyczne doliczenie ceny doadanej uslugi do rachunku z poziomu bazy
CREATE TRIGGER trg_dolicz_usluge_insert
AFTER INSERT ON rezerwacja_usluga
BEGIN
    UPDATE rachunek
    SET kwota_calkowita = kwota_calkowita + (SELECT cena FROM usluga WHERE id_uslugi = NEW.id_uslugi)
    WHERE id_rezerwacji = NEW.id_rezerwacji;
END;

-- wywolanie
INSERT INTO rezerwacja_usluga (id_rezerwacji, id_uslugi)
VALUES ((SELECT MAX(id_rezerwacji) FROM rezerwacja), 3);

SELECT 
    r.id_rezerwacji,
    r.wartosc AS cena_samego_pokoju,
    rach.kwota_calkowita AS do_zaplaty_lacznie
FROM rezerwacja r
JOIN rachunek rach ON r.id_rezerwacji = rach.id_rezerwacji
WHERE r.id_rezerwacji = (SELECT MAX(id_rezerwacji) FROM rezerwacja);