BEGIN;

TRUNCATE TABLE
    fact_reservas_hotel,
    fact_visitas_oficinas,
    fact_visitas_monumentos,
    dim_hotel,
    dim_municipio,
    dim_oficina_turismo,
    dim_monumento,
    dim_fecha;

COPY dim_fecha (
    fecha_key, fecha, dia, mes, nombre_mes, trimestre, anio,
    dia_semana, nombre_dia, es_fin_semana, temporada_turistica
)
FROM '/smarttour/datasets/datawarehouse/dim_fecha.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY dim_municipio (
    municipio_key, cod_municipio, cod_provincia, nombre, provincia,
    poblacion, longitud, latitud
)
FROM '/smarttour/datasets/datawarehouse/dim_municipio.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY dim_hotel (
    hotel_key, nregistro, nombre, direccion, telefono, estrellas,
    capacidad, fecha_inicio, fecha_fin, es_actual
)
FROM '/smarttour/datasets/datawarehouse/dim_hotel.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY dim_oficina_turismo (
    oficina_key, id_oficina, nombre, provincia, localidad, tipo
)
FROM '/smarttour/datasets/datawarehouse/dim_oficina_turismo.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY dim_monumento (
    monumento_key, id_monumento, nombre, tipo, descripcion, longitud, latitud
)
FROM '/smarttour/datasets/datawarehouse/dim_monumento.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY fact_reservas_hotel (
    reserva_id, fecha_reserva_key, fecha_entrada_key, fecha_salida_key,
    hotel_key, municipio_key, turistas, noches, importe, num_reservas
)
FROM '/smarttour/datasets/datawarehouse/fact_reservas_hotel.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY fact_visitas_oficinas (
    fecha_key, oficina_key, municipio_key, num_visitas, num_grupos,
    num_consultas, num_visitas_individuales
)
FROM '/smarttour/datasets/datawarehouse/fact_visitas_oficinas.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

COPY fact_visitas_monumentos (
    fecha_key, monumento_key, municipio_key, num_visitas, num_entradas,
    importe_entradas, num_visitas_gratuitas
)
FROM '/smarttour/datasets/datawarehouse/fact_visitas_monumentos.csv'
WITH (FORMAT CSV, HEADER true, ENCODING 'UTF8');

SELECT setval(
    pg_get_serial_sequence('dim_municipio', 'municipio_key'),
    COALESCE(MAX(municipio_key), 1),
    COUNT(*) > 0
)
FROM dim_municipio;

SELECT setval(
    pg_get_serial_sequence('dim_hotel', 'hotel_key'),
    COALESCE(MAX(hotel_key), 1),
    COUNT(*) > 0
)
FROM dim_hotel;

SELECT setval(
    pg_get_serial_sequence('dim_oficina_turismo', 'oficina_key'),
    COALESCE(MAX(oficina_key), 1),
    COUNT(*) > 0
)
FROM dim_oficina_turismo;

SELECT setval(
    pg_get_serial_sequence('dim_monumento', 'monumento_key'),
    COALESCE(MAX(monumento_key), 1),
    COUNT(*) > 0
)
FROM dim_monumento;

COMMIT;
