"""Catálogo de las 52 provincias y un corte municipal ligero por provincia.

Los cortes se construyen con los datos ya presentes en el repositorio: el padrón y
las estadísticas municipales de datos/municipios, el perfil MITECO 2023, el
agregado provincial de gis-provincia y, para Madrid, el corte detallado 13-corte.
No consulta la red ni modifica los datos de origen.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "datos"

# Campos del perfil municipal MITECO 2023 (todos los municipios).
PERFIL = [
    "poblacion_2023", "variacion_pob_14_23", "densidad_hab_km2", "edad_media",
    "renta_neta_media", "cobertura_100mbps", "farmacias", "colegios_primaria",
    "porc_mayores_65", "porc_extranjeros", "afiliados_por_mil", "paro_por_mil",
    "porc_estudios_superiores", "explotaciones_agricolas", "explotaciones_ganaderas",
    "aeropuerto_cercano", "km_aeropuerto", "hospital_cercano", "km_hospital",
]

# Campos municipales del padrón 2025, empleo y vivienda turística.
MUNICIPIO = [
    "poblacion", "area_km2", "viv_turisticas", "plazas_turisticas",
    "pct_viv_turisticas", "plazas_por_vivienda", "paro_total", "paro_por_1000_hab",
    "paro_h_joven", "paro_m_joven", "paro_agricultura", "paro_industria",
    "paro_construccion", "paro_servicios", "ocupados", "pct_agrario",
    "pct_industria", "pct_construccion", "pct_servicios",
]

# Campos añadidos de Madrid: DGT 2024, afiliación, vivienda, educación, DEA y NAP.
MADRID = [
    "accesos_metro", "afiliados", "bicicletas_heridos_graves", "centros",
    "cercanias", "compraventas", "desfibriladores", "fallecidos", "hospitalizados",
    "metro", "motocicletas_heridos_graves", "nueva", "peatones_heridos_graves",
    "siniestros_con_victimas", "usada",
]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def bounds(features):
    """Caja de la provincia ignorando islotes diminutos y lejanos (LAU incluye exclaves)."""
    rings = []
    for feature in features:
        geometry = feature["geometry"]
        polys = [geometry["coordinates"][0]] if geometry["type"] == "Polygon" else [
            p[0] for p in geometry["coordinates"]]
        for ring in polys:
            xs = [c[0] for c in ring]
            ys = [c[1] for c in ring]
            box = (min(xs), min(ys), max(xs), max(ys))
            rings.append(((box[2] - box[0]) * (box[3] - box[1]), box))
    max_area = max(area for area, _ in rings)
    core = {i for i, (area, _) in enumerate(rings) if area >= 0.03 * max_area}
    box = [min(rings[i][1][0] for i in core), min(rings[i][1][1] for i in core),
           max(rings[i][1][2] for i in core), max(rings[i][1][3] for i in core)]
    changed = True
    while changed:
        changed = False
        for i, (_, b) in enumerate(rings):
            if i in core:
                continue
            if b[0] <= box[2] + 0.02 and b[2] >= box[0] - 0.02 and b[1] <= box[3] + 0.02 and b[3] >= box[1] - 0.02:
                core.add(i)
                box = [min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3])]
                changed = True
    return [round(v, 4) for v in box]


def build():
    indice = read(DATA / "municipios" / "index.json")["partes"]
    gis = {str(f["properties"]["codigo"]).zfill(2): f["properties"]
           for f in read(DATA / "gis-provincia.geojson")["features"]}
    perfil = {str(f["properties"]["cod_ine"]).zfill(5): f["properties"]
              for f in read(DATA / "perfil_municipal.geojson")["features"]}
    madrid = read(HERE / "13-corte.json")
    madrid_rows = {code: dict(zip(madrid["campos"], row))
                   for code, row in madrid["filas"].items()}

    catalogo = []
    cortes = {}
    total = 0
    for parte in sorted(indice, key=lambda p: p["valor"]):
        code = parte["valor"]
        geo = read(DATA / "municipios" / parte["fichero"])["features"]
        if len(geo) != parte["n"]:
            raise ValueError((code, len(geo), parte["n"]))
        filas = {}
        for feature in geo:
            p = feature["properties"]
            cod = str(p["cod_ine"]).zfill(5)
            if cod in filas or cod[:2] != code:
                raise ValueError((code, cod))
            per = perfil.get(cod)
            if per is None:
                raise ValueError(("Sin perfil", cod))
            row = {"nombre": p["nombre"]}
            for field in PERFIL:
                row[field] = per[field]
            for field in MUNICIPIO:
                row[field] = p.get(field)
            if code == "28":
                detalle = madrid_rows.get(cod)
                if detalle is None:
                    raise ValueError(("Sin corte de Madrid", cod))
                for field in MADRID:
                    row[field] = detalle[field]
            filas[cod] = row
        fields = sorted(next(iter(filas.values())))
        cortes[code] = {
            "campos": fields,
            "filas": {cod: [row[f] for f in fields] for cod, row in sorted(filas.items())},
        }
        prop = gis[code]
        poblacion = int(round(sum(row["poblacion"] or 0 for row in filas.values())))
        poblacion_2023 = sum(row["poblacion_2023"] or 0 for row in filas.values())
        if poblacion_2023 != prop["poblacion_2023"]:
            raise ValueError(("Población 2023 no cuadra", code, poblacion_2023, prop["poblacion_2023"]))
        catalogo.append({
            "codigo": code,
            "nombre": parte["etiqueta"],
            "ccaa": prop["ccaa"],
            "municipios": len(filas),
            "poblacion": poblacion,
            "superficie_km2": round(sum(row["area_km2"] or 0 for row in filas.values()), 1),
            "bbox": bounds(geo),
            "geometria": "../datos/municipios/" + parte["fichero"],
            "fichero": "provincias/" + code + ".json",
        })
        total += len(filas)
    if total != 8128 or len(catalogo) != 52:
        raise ValueError(("Cobertura", total, len(catalogo)))
    return catalogo, cortes


def volcar(catalogo, cortes):
    manifiesto = {
        "titulo": "Provincias de España",
        "fuente": ("Generado por territorio/provincias.py desde datos/municipios, "
                   "datos/perfil_municipal.geojson, datos/gis-provincia.geojson y territorio/13-corte.json"),
        "total_municipios": sum(x["municipios"] for x in catalogo),
        "provincias": catalogo,
    }
    (HERE / "provincias.json").write_text(
        json.dumps(manifiesto, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    carpeta = HERE / "provincias"
    carpeta.mkdir(exist_ok=True)
    for code, corte in cortes.items():
        (carpeta / (code + ".json")).write_text(
            json.dumps(corte, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    catalogo, cortes = build()
    if "--check" in sys.argv:
        manifiesto = json.loads((HERE / "provincias.json").read_text(encoding="utf-8"))
        if manifiesto["provincias"] != catalogo:
            raise SystemExit("provincias.json desactualizado")
        for code, corte in cortes.items():
            if json.loads((HERE / "provincias" / (code + ".json")).read_text(encoding="utf-8")) != corte:
                raise SystemExit("provincias/" + code + ".json desactualizado")
        print("52 provincias,", sum(x["municipios"] for x in catalogo), "municipios")
    else:
        volcar(catalogo, cortes)
        print("Generadas", len(catalogo), "provincias y", sum(x["municipios"] for x in catalogo), "filas")
