# SmartTour Big Data

Proyecto académico de análisis Big Data aplicado al turismo.

## Objetivo

Crear una plataforma para analizar datos turísticos.

## Tecnologías

- Python
- Docker
- JupyterLab
- GitHub

## Estructura

datasets:
Datos utilizados en el proyecto.

scripts:
Programas Python.

notebooks:
Análisis realizados.

docs:
Documentación.

## Data Warehouse SmartTour

Desde la raíz del proyecto, genera los CSV de dimensiones y hechos:

```bash
python scripts/generate_datawarehouse_csvs.py
```

Los hechos son datos sintéticos reproducibles (semilla fija), con al menos
1000 filas en cada proceso. Las claves de municipio se resuelven desde los
CSV fuente usando provincia y municipio/localidad; las filas sin asociación
geográfica válida no se usan para generar hechos.

En pgAdmin, conectado a `smarttour_db`, ejecuta los scripts en este orden:

1. `sql/01_datawarehouse_schema.sql`
2. `sql/02_load_datawarehouse.sql`
3. `sql/03_analytical_views.sql`
4. `sql/04_scd2_hotel.sql`
5. Opcionalmente, `sql/05_example_queries.sql`

El script de carga lee los archivos desde `/smarttour/datasets/datawarehouse`,
ruta compartida con el contenedor PostgreSQL. **Al ejecutarlo de nuevo,
`02_load_datawarehouse.sql` vacía y recarga únicamente las tablas del
Data Warehouse.**

Se usa una constelación de hechos: las tres tablas comparten `dim_fecha` y
`dim_municipio`, y cada proceso se relaciona con su propia dimensión de hotel,
oficina o monumento. Los registros de hechos generados son datos de ejemplo,
no mediciones reales de reservas o visitas.