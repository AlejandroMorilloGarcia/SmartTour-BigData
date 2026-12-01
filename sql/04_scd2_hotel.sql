CREATE OR REPLACE PROCEDURE sp_cambiar_dim_hotel_scd2(
    p_nregistro VARCHAR,
    p_nombre VARCHAR,
    p_direccion VARCHAR,
    p_telefono VARCHAR,
    p_estrellas SMALLINT,
    p_capacidad INTEGER,
    p_fecha_efectiva DATE
)
LANGUAGE plpgsql
AS $$
DECLARE
    hotel_actual dim_hotel%ROWTYPE;
BEGIN
    SELECT *
    INTO hotel_actual
    FROM dim_hotel
    WHERE nregistro = p_nregistro
      AND es_actual
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'No existe una versión actual para el hotel %',
            p_nregistro;
    END IF;

    IF p_fecha_efectiva <= hotel_actual.fecha_inicio THEN
        RAISE EXCEPTION
            'La fecha efectiva debe ser posterior a la fecha de inicio actual';
    END IF;

    IF hotel_actual.nombre IS NOT DISTINCT FROM p_nombre
       AND hotel_actual.direccion IS NOT DISTINCT FROM p_direccion
       AND hotel_actual.telefono IS NOT DISTINCT FROM p_telefono
       AND hotel_actual.estrellas IS NOT DISTINCT FROM p_estrellas
       AND hotel_actual.capacidad IS NOT DISTINCT FROM p_capacidad THEN
        RETURN;
    END IF;

    UPDATE dim_hotel
    SET fecha_fin = p_fecha_efectiva - 1,
        es_actual = FALSE
    WHERE hotel_key = hotel_actual.hotel_key;

    INSERT INTO dim_hotel (
        nregistro, nombre, direccion, telefono, estrellas, capacidad,
        fecha_inicio, fecha_fin, es_actual
    )
    VALUES (
        p_nregistro, p_nombre, p_direccion, p_telefono, p_estrellas,
        p_capacidad, p_fecha_efectiva, NULL, TRUE
    );
END;
$$;

-- Example:
-- CALL sp_cambiar_dim_hotel_scd2(
--     '05/000134', 'ANTIKA SNOGA', 'Calle REYES CATOLICOS 22',
--     '920211686', 3, 43, DATE '2027-01-01'
-- );
--
-- The previous row remains available under its original hotel_key.
-- Reservations before p_fecha_efectiva keep that key; new reservations
-- should use the hotel_key of the current row.
