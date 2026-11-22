
-- not used

CREATE OR REPLACE FUNCTION zarezerwuj_pokoj(
    p_id_pokoju INT,
    p_id_goscia INT,
    p_data_od DATE,
    p_data_do DATE
) RETURNS INT AS $$
DECLARE
    v_status_pokoju VARCHAR(15);
    v_cena_za_dobe NUMERIC(7,2);
    v_liczba_dni INT;
    v_wartosc NUMERIC(10,2);
    v_id_rezerwacji INT;
BEGIN
    IF p_data_do <= p_data_od THEN
        RAISE EXCEPTION 'Błąd rezerwacji: Data końcowa (%) musi być późniejsza niż data początkowa (%).', 
            p_data_do, p_data_od;
    END IF;

    SELECT status, cena_za_dobe 
    INTO v_status_pokoju, v_cena_za_dobe
    FROM pokoj 
    WHERE id_pokoju = p_id_pokoju;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Błąd rezerwacji: Pokój o ID % nie istnieje.', p_id_pokoju;
    END IF;

    IF v_status_pokoju = 'W_NAPRAWIE' THEN
        RAISE EXCEPTION 'Błąd: Nie można zarezerwować pokoju o ID % – pokój jest wyłączony z użytku (status: W_NAPRAWIE).', 
            p_id_pokoju;
    END IF;

    v_liczba_dni := p_data_do - p_data_od;
    v_wartosc := v_liczba_dni * v_cena_za_dobe;

    INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc)
    VALUES (p_id_pokoju, p_data_od, p_data_do, 'AKTYWNA', v_wartosc)
    RETURNING id_rezerwacji INTO v_id_rezerwacji;

    INSERT INTO rezerwacja_gosc (id_rezerwacji, id_goscia)
    VALUES (v_id_rezerwacji, p_id_goscia);

    RETURN v_id_rezerwacji;
END;
$$ LANGUAGE plpgsql;