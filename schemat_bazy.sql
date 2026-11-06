-- 1. Typ pokoju  
CREATE TABLE typ_pokoju (
    id_typu     SERIAL PRIMARY KEY,
    nazwa       VARCHAR(30) NOT NULL,
    max_osob    INT NOT NULL CHECK (max_osob > 0) 
);

-- 2. Goście
CREATE TABLE gosc (
    id_goscia SERIAL PRIMARY KEY,
    imie      VARCHAR(50) NOT NULL,
    nazwisko  VARCHAR(50) NOT NULL,
    email     VARCHAR(100) UNIQUE,
    telefon   VARCHAR(20)
);

-- 3. Pokoje 
CREATE TABLE pokoj (
    id_pokoju    SERIAL PRIMARY KEY,
    numer_pokoju VARCHAR(10) NOT NULL UNIQUE,
    id_typu      INT NOT NULL REFERENCES typ_pokoju(id_typu),
    cena_za_dobe NUMERIC(7,2) NOT NULL CHECK (cena_za_dobe > 0),
    status       VARCHAR(15) NOT NULL DEFAULT 'DOSTĘPNY' 
                     CHECK (status IN ('DOSTĘPNY','ZAJĘTY','W_NAPRAWIE'))
);

-- 4. Rezerwacje (już bez id_gosci – relacja przechodzi przez tabelę łączącą)
CREATE TABLE rezerwacja (
    id_rezerwacji SERIAL PRIMARY KEY,
    id_pokoju     INT NOT NULL REFERENCES pokoj(id_pokoju),
    data_od       DATE NOT NULL,
    data_do       DATE NOT NULL,
    status        VARCHAR(20) NOT NULL CHECK (status IN ('AKTYWNA','ANULOWANA','ZAKOŃCZONA')),
    wartosc       NUMERIC(10,2) NOT NULL CHECK (wartosc >= 0),
    CONSTRAINT check_okres CHECK (data_do > data_od)
);

-- 5. Nowa tabela łącząca rezerwacja ↔ gość (relacja n-m)
CREATE TABLE rezerwacja_gosc (
    id_rezerwacji INT NOT NULL REFERENCES rezerwacja(id_rezerwacji) ON DELETE CASCADE,
    id_goscia     INT NOT NULL REFERENCES gosc(id_goscia) ON DELETE RESTRICT,
    PRIMARY KEY (id_rezerwacji, id_goscia)
);

-- 6. Usługi dodatkowe 
CREATE TABLE usluga (
    id_uslugi SERIAL PRIMARY KEY,
    nazwa_uslugi VARCHAR(50) NOT NULL,
    cena NUMERIC(7,2) NOT NULL CHECK (cena >= 0)
);

-- 7. Powiązanie rezerwacja ↔ usługa (relacja n-m)
CREATE TABLE rezerwacja_usluga (
    id_rezerwacji INT NOT NULL REFERENCES rezerwacja(id_rezerwacji) ON DELETE CASCADE,
    id_uslugi     INT NOT NULL REFERENCES usluga(id_uslugi) ON DELETE RESTRICT,
    PRIMARY KEY (id_rezerwacji, id_uslugi)
);

-- 8. Rachunek – relacja 1-1 z rezerwacją
CREATE TABLE rachunek (
    id_rachunku SERIAL PRIMARY KEY,
    id_rezerwacji INT NOT NULL UNIQUE REFERENCES rezerwacja(id_rezerwacji) ON DELETE CASCADE,
    kwota_calkowita NUMERIC(10,2) NOT NULL CHECK (kwota_calkowita >= 0),
    status_platnosci VARCHAR(20) NOT NULL CHECK (status_platnosci IN ('NIEOPŁACONY','OPŁACONY','ANULOWANY'))
);
