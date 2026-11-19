-- 1. Typy pokoi
INSERT INTO typ_pokoju (nazwa, max_osob) VALUES 
('Jednoosobowy', 1),
('Dwuosobowy', 2),
('Apartament Rodzinny', 4);

-- 2. Goście (uwaga: e-mail pierwszego gościa pasuje do testowego konta)
INSERT INTO gosc (imie, nazwisko, email, telefon) VALUES 
('Jan', 'Kowalski', 'jan.kowalski@example.com', '123456789'),
('Anna', 'Nowak', 'anna.nowak@example.com', '987654321'),
('Piotr', 'Zieliński', 'piotr.zielinski@example.com', '555666777');

-- 3. Pokoje
INSERT INTO pokoj (numer_pokoju, id_typu, cena_za_dobe, status) VALUES 
('101', 1, 160.00, 'DOSTĘPNY'),
('102', 2, 280.00, 'DOSTĘPNY'),
('201', 3, 550.00, 'ZAJĘTY');

-- 4. Rezerwacje
INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc) VALUES 
(2, '2026-06-10', '2026-06-15', 'AKTYWNA', 1400.00), -- Pokój 102 na 5 dni (5 * 280)
(3, '2026-06-12', '2026-06-18', 'AKTYWNA', 3300.00); -- Apartament na 6 dni (6 * 550)

-- 5. Powiązanie rezerwacja ↔ gość (kto jest w pokoju)
INSERT INTO rezerwacja_gosc (id_rezerwacji, id_goscia) VALUES 
(1, 1), -- Rezerwację 1 dzieli Jan Kowalski...
(1, 2), -- ...wraz z Anną Nowak
(2, 3); -- Rezerwacja 2 należy do Piotra Zielińskiego

-- 6. Usługi dodatkowe
INSERT INTO usluga (nazwa_uslugi, cena) VALUES 
('Śniadanie bufetowe', 50.00),
('Parking podziemny', 60.00),
('Masaż relaksacyjny', 180.00);

-- 7. Powiązanie rezerwacja ↔ usługa
INSERT INTO rezerwacja_usluga (id_rezerwacji, id_uslugi) VALUES 
(1, 1), -- Rezerwacja 1 dokupiła śniadanie
(1, 2), -- Rezerwacja 1 dokupiła parking
(2, 3); -- Rezerwacja 2 dokupiła masaż

-- 8. Rachunki
INSERT INTO rachunek (id_rezerwacji, kwota_calkowita, status_platnosci) VALUES 
(1, 1510.00, 'OPŁACONY'), -- Wartość pobytu + usługi
(2, 3480.00, 'NIEOPŁACONY');
