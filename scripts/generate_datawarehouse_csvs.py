"""Generate deterministic dimension and synthetic fact CSVs for SmartTour."""

import csv
import random
import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASETS = ROOT / "datasets"
OUTPUT = DATASETS / "datawarehouse"
RANDOM_SEED = 2026
DATE_START = date(2024, 1, 1)
FACT_DATE_END = date(2026, 12, 31)
DATE_END = date(2030, 12, 31)
ARTICLE_WORDS = {"el", "la", "los", "las"}
MONTH_NAMES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)
WEEKDAY_NAMES = (
    "lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo",
)


def read_csv(path, encoding, delimiter=";"):
    with path.open(encoding=encoding, newline="") as source:
        return list(csv.DictReader(source, delimiter=delimiter))


def text(value):
    value = (value or "").strip()
    return value or None


def integer(value):
    value = text(value)
    if value is None:
        return None
    try:
        return int(Decimal(value.replace(",", ".").replace("#", "")))
    except (InvalidOperation, ValueError):
        return None


def decimal(value):
    value = text(value)
    if value is None:
        return None
    try:
        return Decimal(value.replace(",", ".").replace("#", ""))
    except InvalidOperation:
        return None


def normalize(value):
    value = unicodedata.normalize("NFKD", (value or "").strip().casefold())
    return " ".join(
        "".join(char for char in value if not unicodedata.combining(char)).split()
    )


def location_candidates(value):
    value = text(value)
    if value is None:
        return []

    candidates = [normalize(value)]
    match = re.fullmatch(r"(.+?)\s*\(([^()]*)\)", value)
    if match:
        root = match.group(1).strip()
        suffix = match.group(2).strip()
        candidates.append(normalize(root))
        if normalize(suffix) in ARTICLE_WORDS:
            candidates.append(normalize(f"{suffix} {root}"))
        elif suffix:
            candidates.append(normalize(suffix))
    return list(dict.fromkeys(candidate for candidate in candidates if candidate))


def write_csv(filename, fields, records):
    path = OUTPUT / filename
    with path.open("w", encoding="utf-8", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    return path


def build_municipalities():
    source = read_csv(
        DATASETS / "municipios" / "MunicipiosJCyL.csv",
        encoding="cp1252",
    )
    source.sort(
        key=lambda row: (
            integer(row.get("Cod_Provincia")) or 0,
            integer(row.get("Cod_Municipio")) or 0,
        )
    )

    dimension = []
    key_by_codes = {}
    key_by_name = {}
    for key, row in enumerate(source, start=1):
        municipality_code = integer(row.get("Cod_Municipio"))
        province_code = integer(row.get("Cod_Provincia"))
        if municipality_code is None or province_code is None:
            raise ValueError(f"Municipality row has invalid codes: {row!r}")

        natural_key = (province_code, municipality_code)
        if natural_key in key_by_codes:
            raise ValueError(f"Duplicate municipality code: {natural_key!r}")

        key_by_codes[natural_key] = key
        province = text(row.get("Provincia"))
        municipality = text(row.get("Municipio"))
        key_by_name[(normalize(province), normalize(municipality))] = key
        dimension.append({
            "municipio_key": key,
            "cod_municipio": municipality_code,
            "cod_provincia": province_code,
            "nombre": municipality,
            "provincia": province,
            "poblacion": integer(row.get("Población")),
            "longitud": decimal(row.get("Longitud")),
            "latitud": decimal(row.get("Latitud")),
        })

    fields = [
        "municipio_key", "cod_municipio", "cod_provincia", "nombre",
        "provincia", "poblacion", "longitud", "latitud",
    ]
    write_csv("dim_municipio.csv", fields, dimension)
    return dimension, key_by_name


def resolve_municipality_key(province, municipality, key_by_name):
    normalized_province = normalize(province)
    for candidate in location_candidates(municipality):
        key = key_by_name.get((normalized_province, candidate))
        if key is not None:
            return key
    return None


def build_hotels(key_by_name):
    source = read_csv(
        DATASETS / "hoteles" / "registro-de-turismo-de-castilla-y-leon.csv",
        encoding="utf-8-sig",
    )
    records = []
    for row in source:
        if row.get("Establecimiento") != "Alojamientos Hoteleros":
            continue

        registration = text(row.get("N.Registro"))
        name = text(row.get("Nombre"))
        if not registration or not name:
            continue

        category = text(row.get("Categoría"))
        star_match = re.search(r"\d+", category or "")
        records.append({
            "nregistro": registration,
            "nombre": name,
            "direccion": text(row.get("Dirección")),
            "telefono": text(row.get("Teléfono 1")),
            "estrellas": int(star_match.group()) if star_match else None,
            "capacidad": integer(row.get("Plazas")),
            "_municipio_key": resolve_municipality_key(
                row.get("Provincia"), row.get("Municipio"), key_by_name
            ),
        })

    records.sort(key=lambda row: row["nregistro"])
    registrations = [row["nregistro"] for row in records]
    if len(registrations) != len(set(registrations)):
        raise ValueError("Hotel registration numbers must be unique.")

    dimension = []
    for key, row in enumerate(records, start=1):
        dimension.append({
            "hotel_key": key,
            "nregistro": row["nregistro"],
            "nombre": row["nombre"],
            "direccion": row["direccion"],
            "telefono": row["telefono"],
            "estrellas": row["estrellas"],
            "capacidad": row["capacidad"],
            "fecha_inicio": DATE_START.isoformat(),
            "fecha_fin": None,
            "es_actual": "true",
        })
        row["hotel_key"] = key

    fields = [
        "hotel_key", "nregistro", "nombre", "direccion", "telefono",
        "estrellas", "capacidad", "fecha_inicio", "fecha_fin", "es_actual",
    ]
    write_csv("dim_hotel.csv", fields, dimension)
    return records


def build_offices(key_by_name):
    source = read_csv(
        DATASETS / "oficinas_turismo" / "oficinas_turismo_castilla_y_leon.csv",
        encoding="utf-8-sig",
    )
    dimension = []
    for key, row in enumerate(source, start=1):
        name = text(row.get("Nombre del recurso turístico"))
        province = text(row.get("Provincia"))
        locality = text(row.get("Localidad"))
        if not name or not province:
            continue
        dimension.append({
            "oficina_key": len(dimension) + 1,
            "id_oficina": key,
            "nombre": name,
            "provincia": province,
            "localidad": locality,
            "tipo": text(row.get("Tipo")),
            "_municipio_key": resolve_municipality_key(
                province, locality, key_by_name
            ),
        })

    fields = [
        "oficina_key", "id_oficina", "nombre", "provincia", "localidad", "tipo",
    ]
    write_csv(
        "dim_oficina_turismo.csv",
        fields,
        [{key: value for key, value in row.items() if not key.startswith("_")}
         for row in dimension],
    )
    return dimension


def build_monuments(key_by_name):
    source = read_csv(
        DATASETS / "monumentos" / "relacion-monumentos.csv",
        encoding="utf-8-sig",
    )
    seen_ids = set()
    records = []
    for row in source:
        source_id = integer(row.get("identificador"))
        if source_id is None or source_id in seen_ids:
            continue
        seen_ids.add(source_id)

        province = text(row.get("poblacion_provincia"))
        municipality = text(row.get("poblacion_municipio"))
        records.append({
            "id_monumento": source_id,
            "nombre": text(row.get("nombre")) or "Sin nombre",
            "tipo": text(row.get("tipoMonumento")),
            "descripcion": text(row.get("Descripcion")),
            "longitud": decimal(row.get("coordenadas_longitud")),
            "latitud": decimal(row.get("coordenadas_latitud")),
            "_municipio_key": resolve_municipality_key(
                province, municipality, key_by_name
            ),
        })

    records.sort(key=lambda row: row["id_monumento"])
    dimension = []
    for key, row in enumerate(records, start=1):
        dimension.append({
            "monumento_key": key,
            "id_monumento": row["id_monumento"],
            "nombre": row["nombre"],
            "tipo": row["tipo"],
            "descripcion": row["descripcion"],
            "longitud": row["longitud"],
            "latitud": row["latitud"],
        })
        row["monumento_key"] = key

    fields = [
        "monumento_key", "id_monumento", "nombre", "tipo", "descripcion",
        "longitud", "latitud",
    ]
    write_csv("dim_monumento.csv", fields, dimension)
    return records


def build_dates():
    dates = []
    current = DATE_START
    while current <= DATE_END:
        dates.append({
            "fecha_key": int(current.strftime("%Y%m%d")),
            "fecha": current.isoformat(),
            "dia": current.day,
            "mes": current.month,
            "nombre_mes": MONTH_NAMES[current.month - 1],
            "trimestre": (current.month - 1) // 3 + 1,
            "anio": current.year,
            "dia_semana": current.weekday() + 1,
            "nombre_dia": WEEKDAY_NAMES[current.weekday()],
            "es_fin_semana": str(current.weekday() >= 5).lower(),
            "temporada_turistica": (
                "alta" if current.month in {6, 7, 8, 9}
                else "media" if current.month in {3, 4, 5, 10}
                else "baja"
            ),
        })
        current += timedelta(days=1)

    fields = [
        "fecha_key", "fecha", "dia", "mes", "nombre_mes", "trimestre",
        "anio", "dia_semana", "nombre_dia", "es_fin_semana",
        "temporada_turistica",
    ]
    write_csv("dim_fecha.csv", fields, dates)
    return dates


def build_facts(hotels, offices, monuments, dates):
    rng = random.Random(RANDOM_SEED)
    fact_dates = [
        date.fromisoformat(row["fecha"])
        for row in dates
        if DATE_START <= date.fromisoformat(row["fecha"]) <= FACT_DATE_END
    ]
    date_keys = {
        date.fromisoformat(row["fecha"]): row["fecha_key"] for row in dates
    }

    reservable_hotels = [
        row for row in hotels if row["_municipio_key"] is not None
    ]
    if not reservable_hotels:
        raise ValueError("No hotels could be mapped to municipalities.")

    reservations = []
    for reservation_id in range(1, 2501):
        hotel = rng.choice(reservable_hotels)
        reservation_date = rng.choice(fact_dates)
        arrival_date = reservation_date + timedelta(days=rng.randint(1, 180))
        nights = rng.randint(1, 14)
        departure_date = arrival_date + timedelta(days=nights)
        capacity = hotel["capacidad"] or 4
        tourists = rng.randint(1, max(1, min(capacity, 8)))
        nightly_rate = rng.randint(45, 180)
        reservations.append({
            "reserva_id": reservation_id,
            "fecha_reserva_key": date_keys[reservation_date],
            "fecha_entrada_key": date_keys[arrival_date],
            "fecha_salida_key": date_keys[departure_date],
            "hotel_key": hotel["hotel_key"],
            "municipio_key": hotel["_municipio_key"],
            "turistas": tourists,
            "noches": nights,
            "importe": f"{Decimal(nights * nightly_rate):.2f}",
            "num_reservas": 1,
        })

    reservation_fields = [
        "reserva_id", "fecha_reserva_key", "fecha_entrada_key",
        "fecha_salida_key", "hotel_key", "municipio_key", "turistas",
        "noches", "importe", "num_reservas",
    ]
    write_csv("fact_reservas_hotel.csv", reservation_fields, reservations)

    mapped_offices = [
        row for row in offices if row["_municipio_key"] is not None
    ]
    office_pairs = [
        (day, office)
        for day in fact_dates
        for office in mapped_offices
    ]
    if len(office_pairs) < 1500:
        raise ValueError("Not enough mapped office/date combinations.")

    office_facts = []
    for day, office in rng.sample(office_pairs, 1500):
        visits = rng.randint(20, 250)
        groups = rng.randint(0, min(20, visits // 3))
        group_size = rng.randint(3, 12)
        office_facts.append({
            "fecha_key": date_keys[day],
            "oficina_key": office["oficina_key"],
            "municipio_key": office["_municipio_key"],
            "num_visitas": visits,
            "num_grupos": groups,
            "num_consultas": rng.randint(0, visits),
            "num_visitas_individuales": max(0, visits - groups * group_size),
        })

    office_fields = [
        "fecha_key", "oficina_key", "municipio_key", "num_visitas",
        "num_grupos", "num_consultas", "num_visitas_individuales",
    ]
    write_csv("fact_visitas_oficinas.csv", office_fields, office_facts)

    mapped_monuments = [
        row for row in monuments if row["_municipio_key"] is not None
    ]
    monument_pairs = [
        (day, monument)
        for day in fact_dates
        for monument in mapped_monuments
    ]
    if len(monument_pairs) < 1500:
        raise ValueError("Not enough mapped monument/date combinations.")

    monument_facts = []
    for day, monument in rng.sample(monument_pairs, 1500):
        visits = rng.randint(20, 800)
        tickets = rng.randint(0, visits)
        ticket_price_cents = rng.randint(250, 1500)
        revenue = Decimal(tickets * ticket_price_cents) / Decimal(100)
        monument_facts.append({
            "fecha_key": date_keys[day],
            "monumento_key": monument["monumento_key"],
            "municipio_key": monument["_municipio_key"],
            "num_visitas": visits,
            "num_entradas": tickets,
            "importe_entradas": f"{revenue:.2f}",
            "num_visitas_gratuitas": visits - tickets,
        })

    monument_fields = [
        "fecha_key", "monumento_key", "municipio_key", "num_visitas",
        "num_entradas", "importe_entradas", "num_visitas_gratuitas",
    ]
    write_csv("fact_visitas_monumentos.csv", monument_fields, monument_facts)
    return len(reservations), len(office_facts), len(monument_facts)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    municipalities, municipality_keys = build_municipalities()
    hotels = build_hotels(municipality_keys)
    offices = build_offices(municipality_keys)
    monuments = build_monuments(municipality_keys)
    dates = build_dates()
    fact_counts = build_facts(hotels, offices, monuments, dates)

    mapped_counts = {
        "hotels": sum(row["_municipio_key"] is not None for row in hotels),
        "offices": sum(row["_municipio_key"] is not None for row in offices),
        "monuments": sum(row["_municipio_key"] is not None for row in monuments),
    }
    print(f"Output directory: {OUTPUT}")
    print(
        f"Dimensions: {len(dates)} dates, {len(municipalities)} municipalities, "
        f"{len(hotels)} hotels, {len(offices)} offices, {len(monuments)} monuments."
    )
    print(f"Entities mapped to municipalities: {mapped_counts}")
    print(
        "Fact rows (synthetic): "
        f"{fact_counts[0]} reservations, {fact_counts[1]} office visits, "
        f"{fact_counts[2]} monument visits."
    )


if __name__ == "__main__":
    main()
