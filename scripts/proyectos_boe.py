"""Añade candidatos del BOE. Uso: python scripts/proyectos_boe.py 2025-06-18"""
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
RADAR = ROOT / "proyectos-radar.json"
SECTORES = {
    "Ferrocarril": r"ferroviari\w*|adif|tren|cercanias|alta velocidad",
    "Carreteras": r"autovia|autopista|carreteras?|red viaria",
    "Agua": r"edar|etap|saneamiento|depuradora|desaladora|presa|regadio|abastecimiento de agua",
    "Electricidad": r"subestacion|linea electrica|fotovoltaic\w*|parque eolico",
    "Puertos": r"portuari\w*|muelle|dique",
    "Aeropuertos": r"aeropuerto\w*|aeroportuari\w*",
    "Equipamientos": r"hospital\w*|centro de salud|colegio",
    "Urbanismo": r"urbanizacion|reurbanizacion",
    "Residuos": r"planta de tratamiento de residuos|vertedero",
    "Telecomunicaciones": r"fibra optica|banda ancha",
}
OBRA = r"obras?|proyectos?|construccion|ampliacion|reforma|rehabilitacion|renovacion|conservacion|expropiacion|instalacion"

def leer(dia):
    fecha = date.fromisoformat(dia).strftime("%Y%m%d")
    req = Request("https://www.boe.es/datosabiertos/api/boe/sumario/" + fecha,
                  headers={"Accept": "application/xml"})
    with urlopen(req, timeout=30) as f:
        xml = ET.parse(f)
    if xml.findtext(".//metadatos/fecha_publicacion") != fecha or not xml.findall(".//item"):
        raise ValueError("Sumario vacío o fecha incorrecta: " + dia)
    for item in xml.iter("item"):
        id_boe = item.findtext("identificador", "")
        titulo = item.findtext("titulo", "")
        t = unicodedata.normalize("NFKD", titulo.lower()).encode("ascii","ignore").decode()
        if not re.fullmatch(r"BOE-[AB]-\d{4}-\d+", id_boe) or not re.search(r"\b("+OBRA+r")\b", t):
            continue
        for sector, patron in SECTORES.items():
            if re.search(r"\b("+patron+r")\b", t):
                yield dict(id=id_boe, fecha=dia, titulo=titulo, sector=sector, hito="Por revisar")
                break

def actualizar(dias):
    verificados = {a["id"] for a in json.loads((ROOT / "proyectos.json").read_text(encoding="utf8"))}
    datos = {a["id"]: a for a in json.loads(RADAR.read_text(encoding="utf8"))}
    for dia in dias:
        datos.update((a["id"], a) for a in leer(date.fromisoformat(dia).isoformat()))
    filas = [datos[k] for k in sorted(datos) if k not in verificados]
    temporal = RADAR.with_suffix(".tmp")
    temporal.write_text(json.dumps(filas, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    temporal.replace(RADAR)
    print(len(filas), "anuncios por revisar")

if __name__ == "__main__":
    actualizar(sys.argv[1:])
