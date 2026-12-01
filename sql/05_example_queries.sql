SELECT *
FROM vw_reservas_por_municipio
ORDER BY total_reservas DESC;

SELECT *
FROM vw_turistas_por_provincia
ORDER BY total_turistas DESC;

SELECT *
FROM vw_ingresos_mensuales_hoteles
ORDER BY anio, mes;

SELECT *
FROM vw_ocupacion_estancia_por_hotel
ORDER BY total_reservas DESC;

SELECT *
FROM vw_oficinas_mas_visitadas
ORDER BY total_visitas DESC;

SELECT *
FROM vw_visitas_oficinas_municipio
ORDER BY total_visitas DESC;

SELECT *
FROM vw_visitas_mensuales_oficinas
ORDER BY anio, mes;

SELECT *
FROM vw_monumentos_mas_visitados
ORDER BY total_visitas DESC;

SELECT *
FROM vw_ingresos_por_monumento
ORDER BY ingresos_entradas DESC;

SELECT *
FROM vw_visitas_mensuales_monumentos
ORDER BY anio, mes;

SELECT *
FROM vw_comparativa_mensual_turismo
ORDER BY anio, mes, provincia, municipio;
