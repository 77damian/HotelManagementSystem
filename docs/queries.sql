-- Lista dostępnych pokoi wraz z ich typem, maksymalna liczbą osób i ceną za dobe.
-- Jakie pokoje są obecnie dostępne i w jakiej cenie za dobe można je zarezerwować?
SELECT
    p.numer_pokoju,
    tp.nazwa AS typ_pokoju,
    tp.max_osob,
    p.cena_za_dobe
FROM pokoj p
JOIN typ_pokoju tp ON p.id_typu = tp.id_typu
WHERE p.status = 'DOSTĘPNY'
ORDER BY p.cena_za_dobe ASC;


-- Liczba rezerwacji oraz łączny przychód w podziale na typ pokoju.
-- Ile rezerwacji przypadło na każdy typ pokoju i jaki wygenerowały łączny przychód?
SELECT
    tp.nazwa AS typ_pokoju,
    COUNT(r.id_rezerwacji) AS liczba_rezerwacji,
    COALESCE(SUM(r.wartosc), 0) AS laczny_przychod
FROM typ_pokoju tp
LEFT JOIN pokoj p ON tp.id_typu = p.id_typu
LEFT JOIN rezerwacja r ON p.id_pokoju = r.id_pokoju
    AND r.status IN ('AKTYWNA', 'ZAKOŃCZONA')
GROUP BY tp.id_typu, tp.nazwa
ORDER BY laczny_przychod DESC;


-- Nieopłacone rachunki wraz z danymi gości i numerem pokoju.
--  Którzy goście mają obecnie nieopłacone rachunki i na jaką kwote?
SELECT
    g.imie,
    g.nazwisko,
    g.telefon,
    p.numer_pokoju,
    r.data_od,
    r.data_do,
    rach.kwota_calkowita
FROM rachunek rach
JOIN rezerwacja r ON rach.id_rezerwacji = r.id_rezerwacji
JOIN pokoj p ON r.id_pokoju = p.id_pokoju
JOIN rezerwacja_gosc rg ON r.id_rezerwacji = rg.id_rezerwacji
JOIN gosc g ON rg.id_goscia = g.id_goscia
WHERE rach.status_platnosci = 'NIEOPŁACONY'
ORDER BY r.data_do ASC;
