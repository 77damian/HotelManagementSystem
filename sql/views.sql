-- 1. Raport 1: Obłożenie pokoi wg kategorii i dynamicznego statusu (COUNT, SUM, CASE, GROUP BY)
DROP VIEW IF EXISTS widok_oblozenie_pokoi;
CREATE VIEW widok_oblozenie_pokoi AS
SELECT 
    tp.nazwa AS typ_pokoju,
    tp.max_osob,
    COUNT(p.id_pokoju) AS lacznie_pokoi,
    COALESCE(SUM(CASE 
        WHEN p.id_pokoju IS NULL THEN 0
        WHEN p.status = 'W_NAPRAWIE' THEN 0 
        WHEN EXISTS (
            SELECT 1 FROM rezerwacja r 
            WHERE r.id_pokoju = p.id_pokoju 
              AND r.status = 'AKTYWNA' 
              AND DATE('now') >= r.data_od 
              AND DATE('now') < r.data_do
        ) THEN 0 
        ELSE 1 
    END), 0) AS dostepne,
    COALESCE(SUM(CASE 
        WHEN p.id_pokoju IS NOT NULL AND p.status != 'W_NAPRAWIE' AND EXISTS (
            SELECT 1 FROM rezerwacja r 
            WHERE r.id_pokoju = p.id_pokoju 
              AND r.status = 'AKTYWNA' 
              AND DATE('now') >= r.data_od 
              AND DATE('now') < r.data_do
        ) THEN 1 
        ELSE 0 
    END), 0) AS zajete,
    COALESCE(SUM(CASE WHEN p.status = 'W_NAPRAWIE' THEN 1 ELSE 0 END), 0) AS w_naprawie
FROM typ_pokoju tp
LEFT JOIN pokoj p ON tp.id_typu = p.id_typu
GROUP BY tp.id_typu, tp.nazwa, tp.max_osob;


-- 2. Raport 2: Przychody i rentowność typów pokoi (COUNT, SUM, AVG, GROUP BY, HAVING)
DROP VIEW IF EXISTS widok_przychody_wg_typu_pokoju;
CREATE VIEW widok_przychody_wg_typu_pokoju AS
SELECT 
    tp.nazwa AS typ_pokoju,
    COUNT(r.id_rezerwacji) AS liczba_rezerwacji,
    COALESCE(SUM(r.wartosc), 0.0) AS suma_wartosci_pobytow,
    COALESCE(AVG(r.wartosc), 0.0) AS srednia_wartosc_rezerwacji
FROM typ_pokoju tp
JOIN pokoj p ON tp.id_typu = p.id_typu
LEFT JOIN rezerwacja r ON p.id_pokoju = r.id_pokoju AND r.status != 'ANULOWANA'
GROUP BY tp.id_typu, tp.nazwa
HAVING COUNT(r.id_rezerwacji) >= 0;


-- 3. Raport 3: Zestawienie nieopłaconych rachunków (filtrowanie i złączenia JOIN)
DROP VIEW IF EXISTS widok_nieoplacone_rachunki;
CREATE VIEW widok_nieoplacone_rachunki AS
SELECT 
    rach.id_rachunku,
    rach.id_rezerwacji,
    p.numer_pokoju,
    r.data_od,
    r.data_do,
    rach.kwota_calkowita
FROM rachunek rach
JOIN rezerwacja r ON rach.id_rezerwacji = r.id_rezerwacji
JOIN pokoj p ON r.id_pokoju = p.id_pokoju
WHERE rach.status_platnosci = 'NIEOPŁACONY';


-- 4. Raport 4: Popularność i obrót z usług dodatkowych (COUNT, SUM, GROUP BY, HAVING)
DROP VIEW IF EXISTS widok_popularnosc_uslug;
CREATE VIEW widok_popularnosc_uslug AS
SELECT 
    u.id_uslugi,
    u.nazwa_uslugi,
    u.cena,
    COUNT(ru.id_rezerwacji) AS liczba_zamowien,
    COALESCE(SUM(u.cena), 0.0) AS laczny_obrot
FROM usluga u
LEFT JOIN rezerwacja_usluga ru ON u.id_uslugi = ru.id_uslugi
GROUP BY u.id_uslugi, u.nazwa_uslugi, u.cena
HAVING COUNT(ru.id_rezerwacji) >= 0;
