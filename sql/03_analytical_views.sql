CREATE OR REPLACE VIEW vw_reservas_por_municipio AS
SELECT
    m.municipio_key,
    m.nombre AS municipio,
    m.provincia,
    COUNT(*) AS total_reservas,
    SUM(r.turistas) AS total_turistas
FROM fact_reservas_hotel AS r
JOIN dim_municipio AS m
    ON m.municipio_key = r.municipio_key
GROUP BY m.municipio_key, m.nombre, m.provincia;

CREATE OR REPLACE VIEW vw_turistas_por_provincia AS
SELECT
    m.provincia,
    SUM(r.turistas) AS total_turistas
FROM fact_reservas_hotel AS r
JOIN dim_municipio AS m
    ON m.municipio_key = r.municipio_key
GROUP BY m.provincia;

CREATE OR REPLACE VIEW vw_ingresos_mensuales_hoteles AS
SELECT
    d.anio,
    d.mes,
    d.nombre_mes,
    SUM(r.importe) AS ingresos
FROM fact_reservas_hotel AS r
JOIN dim_fecha AS d
    ON d.fecha_key = r.fecha_reserva_key
GROUP BY d.anio, d.mes, d.nombre_mes;

CREATE OR REPLACE VIEW vw_ocupacion_estancia_por_hotel AS
SELECT
    h.hotel_key,
    h.nregistro,
    h.nombre AS hotel,
    h.estrellas,
    h.capacidad,
    COUNT(*) AS total_reservas,
    SUM(r.turistas) AS total_turistas,
    SUM(r.noches) AS noches_totales,
    SUM(r.turistas * r.noches) AS total_turista_noches,
    ROUND(
        SUM(r.noches)::NUMERIC / NULLIF(SUM(r.num_reservas), 0),
        2
    ) AS estancia_media_noches,
    SUM(r.importe) AS ingresos
FROM fact_reservas_hotel AS r
JOIN dim_hotel AS h
    ON h.hotel_key = r.hotel_key
GROUP BY
    h.hotel_key, h.nregistro, h.nombre, h.estrellas, h.capacidad;

CREATE OR REPLACE VIEW vw_oficinas_mas_visitadas AS
SELECT
    o.oficina_key,
    o.nombre AS oficina,
    o.provincia,
    o.localidad,
    SUM(f.num_visitas) AS total_visitas,
    SUM(f.num_grupos) AS total_grupos,
    SUM(f.num_consultas) AS total_consultas
FROM fact_visitas_oficinas AS f
JOIN dim_oficina_turismo AS o
    ON o.oficina_key = f.oficina_key
GROUP BY o.oficina_key, o.nombre, o.provincia, o.localidad;

CREATE OR REPLACE VIEW vw_visitas_oficinas_municipio AS
SELECT
    m.municipio_key,
    m.nombre AS municipio,
    m.provincia,
    SUM(f.num_visitas) AS total_visitas,
    SUM(f.num_consultas) AS total_consultas
FROM fact_visitas_oficinas AS f
JOIN dim_municipio AS m
    ON m.municipio_key = f.municipio_key
GROUP BY m.municipio_key, m.nombre, m.provincia;

CREATE OR REPLACE VIEW vw_visitas_mensuales_oficinas AS
SELECT
    d.anio,
    d.mes,
    d.nombre_mes,
    SUM(f.num_visitas) AS total_visitas,
    SUM(f.num_grupos) AS total_grupos,
    SUM(f.num_consultas) AS total_consultas
FROM fact_visitas_oficinas AS f
JOIN dim_fecha AS d
    ON d.fecha_key = f.fecha_key
GROUP BY d.anio, d.mes, d.nombre_mes;

CREATE OR REPLACE VIEW vw_monumentos_mas_visitados AS
SELECT
    m.monumento_key,
    m.id_monumento,
    m.nombre AS monumento,
    m.tipo,
    SUM(f.num_visitas) AS total_visitas,
    SUM(f.num_entradas) AS total_entradas,
    SUM(f.num_visitas_gratuitas) AS visitas_gratuitas
FROM fact_visitas_monumentos AS f
JOIN dim_monumento AS m
    ON m.monumento_key = f.monumento_key
GROUP BY m.monumento_key, m.id_monumento, m.nombre, m.tipo;

CREATE OR REPLACE VIEW vw_ingresos_por_monumento AS
SELECT
    m.monumento_key,
    m.id_monumento,
    m.nombre AS monumento,
    SUM(f.importe_entradas) AS ingresos_entradas,
    SUM(f.num_entradas) AS entradas_vendidas
FROM fact_visitas_monumentos AS f
JOIN dim_monumento AS m
    ON m.monumento_key = f.monumento_key
GROUP BY m.monumento_key, m.id_monumento, m.nombre;

CREATE OR REPLACE VIEW vw_visitas_mensuales_monumentos AS
SELECT
    d.anio,
    d.mes,
    d.nombre_mes,
    SUM(f.num_visitas) AS total_visitas,
    SUM(f.num_entradas) AS total_entradas,
    SUM(f.importe_entradas) AS ingresos_entradas
FROM fact_visitas_monumentos AS f
JOIN dim_fecha AS d
    ON d.fecha_key = f.fecha_key
GROUP BY d.anio, d.mes, d.nombre_mes;

CREATE OR REPLACE VIEW vw_comparativa_mensual_turismo AS
WITH reservas AS (
    SELECT
        r.municipio_key,
        d.anio,
        d.mes,
        SUM(r.turistas) AS turistas_reservas,
        SUM(r.importe) AS ingresos_reservas
    FROM fact_reservas_hotel AS r
    JOIN dim_fecha AS d
        ON d.fecha_key = r.fecha_reserva_key
    GROUP BY r.municipio_key, d.anio, d.mes
),
oficinas AS (
    SELECT
        f.municipio_key,
        d.anio,
        d.mes,
        SUM(f.num_visitas) AS visitas_oficinas
    FROM fact_visitas_oficinas AS f
    JOIN dim_fecha AS d
        ON d.fecha_key = f.fecha_key
    GROUP BY f.municipio_key, d.anio, d.mes
),
monumentos AS (
    SELECT
        f.municipio_key,
        d.anio,
        d.mes,
        SUM(f.num_visitas) AS visitas_monumentos,
        SUM(f.importe_entradas) AS ingresos_monumentos
    FROM fact_visitas_monumentos AS f
    JOIN dim_fecha AS d
        ON d.fecha_key = f.fecha_key
    GROUP BY f.municipio_key, d.anio, d.mes
),
claves AS (
    SELECT municipio_key, anio, mes FROM reservas
    UNION
    SELECT municipio_key, anio, mes FROM oficinas
    UNION
    SELECT municipio_key, anio, mes FROM monumentos
)
SELECT
    c.anio,
    c.mes,
    m.municipio_key,
    m.nombre AS municipio,
    m.provincia,
    COALESCE(r.turistas_reservas, 0) AS turistas_reservas,
    COALESCE(r.ingresos_reservas, 0) AS ingresos_reservas,
    COALESCE(o.visitas_oficinas, 0) AS visitas_oficinas,
    COALESCE(x.visitas_monumentos, 0) AS visitas_monumentos,
    COALESCE(x.ingresos_monumentos, 0) AS ingresos_monumentos
FROM claves AS c
JOIN dim_municipio AS m
    ON m.municipio_key = c.municipio_key
LEFT JOIN reservas AS r
    ON r.municipio_key = c.municipio_key
    AND r.anio = c.anio
    AND r.mes = c.mes
LEFT JOIN oficinas AS o
    ON o.municipio_key = c.municipio_key
    AND o.anio = c.anio
    AND o.mes = c.mes
LEFT JOIN monumentos AS x
    ON x.municipio_key = c.municipio_key
    AND x.anio = c.anio
    AND x.mes = c.mes;
