"""Reproduce ESM24 con las dos memorias originales y los límites del CRTM.
python scripts/esm24.py campo.pdf resultados.pdf zt.geojson
Descargar los tres recursos de las URL que figuran en el recibo. Requiere pdftotext.
"""
import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

CAMPO = "https://crtm.es/media/3ezcs5gw/memoria-del-trabajo-de-campo-esm24.pdf"
RESULTADOS = "https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf"
ZT = ("https://services5.arcgis.com/UxADft6QPcvFyDU1/arcgis/rest/services/ZonificacionZT84/"
      "FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&geometryPrecision=5&maxAllowableOffset=0.00015&f=geojson")
DESTINO = Path(__file__).resolve().parents[1] / "datos"


def texto(pdf):
    return subprocess.check_output(["pdftotext", "-layout", pdf, "-"], encoding="utf-8")


def extraer(campo, resultados, zonas):
    filas = {}
    for z, objetivo, hechas, pct in re.findall(
            r"^\s*(\d{4,5})\s+.*?\s+(\d+)\s+(\d+)\s+-?\d+\s+([\d,]+)%\s*$",
            campo.split("Tabla 5. Estado de la muestra según zona.")[-2].split("7.1.1")[-1], re.M):
        filas[int(z)] = dict(objetivo=int(objetivo), campo=int(hechas), realizacion_pct=float(pct.replace(",", ".")))
    tabla3 = resultados.split("Tabla 3. Encuestas realizadas por zona y error muestral asociado")[-1].split("El error muestral es")[0]
    # En la segunda columna hay topónimos partidos en dos líneas.
    for z, n, error in re.findall(r"\b(79\d\d|28\d{3}|999\d\d)\b.{0,220}?\s(\d{2,3})\s+±([\d.,]+)", tabla3, re.S):
        filas[int(z)].update(validas=int(n), error_pct=float(error.replace(",", ".")))
    # Incluir la última fila izquierda, que comparte línea con el total.
    tabla29 = resultados.split("Tabla 29. Viajes generados y atraídos por Zona de transportes")[-1].split("Memoria de los resultados")[0]
    for z, g, a, r in re.findall(r"\b(\d{4,5})\s+([\d.]+)\s+([\d.]+)\s+(\d,\d{2})", tabla29):
        g, a = int(g.replace(".", "")), int(a.replace(".", ""))
        ratio = float(r.replace(",", "."))
        if abs(g / a - ratio) > .0051:
            raise ValueError(f"Ratio inconsistente en {z}")
        filas[int(z)].update(generados=g, atraidos=a, saldo=a-g, ratio_ga=ratio)

    tabla1 = resultados.split("La denominación de las 84 macrozonas es la siguiente:")[-1]
    # El servicio SIG tiene texto dañado ("Tetu+rn"). Tabla 1, por código, no por posición.
    nombres = {}
    for linea in tabla1.splitlines():
        if not re.match(r"^\s*79(?:0[1-9]|1\d|2[01])\s|^\s*280(?:02|05|06|07|09|13|14)\s", linea):
            continue
        columnas = re.split(r"\s{2,}(?=\d{5}\s)", linea.strip())
        if len(columnas) == 3:
            for columna in columnas:
                cod, nombre = columna.split(None, 1)
                nombres[int(cod)] = nombre.strip().replace("_", " ")
        if len(nombres) == 84:
            break
    if len(nombres) != 84:
        raise ValueError(f"Tabla de nombres incompleta ({len(nombres)})")
    salida = []
    for f in zonas["features"]:
        k = f["properties"]["CD_ZT84"]
        nombre = nombres[k]
        p = dict(zt84=str(k), nombre=nombre, **filas.pop(k))
        if len(p) != 11 or f["geometry"]["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Datos incompletos {p}")
        salida.append(dict(type="Feature", properties=p, geometry=f["geometry"]))
    if filas or len(salida) != 84:
        raise ValueError("No hay correspondencia 1:1 con ZT84")
    for campo, total in (("validas", 7143), ("generados", 14462929), ("atraidos", 14462929 - 3140)):
        s = sum(f["properties"][campo] for f in salida)
        print(campo, s, "diferencia con el total de la memoria", s-total)
        if abs(s-total) > (0 if campo == "validas" else 10):
            raise ValueError(campo)
    return sorted(salida, key=lambda f: f["properties"]["zt84"])


def main(pdf1, pdf2, geo):
    features = extraer(texto(pdf1), texto(pdf2), json.loads(Path(geo).read_text()))
    capa = "crtm-esm24"
    datos = json.dumps(dict(type="FeatureCollection", features=features), ensure_ascii=False,
                       separators=(",", ":")).encode()
    recibo = dict(capa=capa, titulo="Movilidad en Madrid · ESM 2024", fuente="CRTM", editor="CRTM",
        producto="Encuesta Sintética de Movilidad 2024 · ZT84", url=RESULTADOS, trabajo_campo=CAMPO, limites=ZT,
        licencia="LDA CRTM para ZT84 · atribución. Estadísticas publicadas ESM24 · revisar condiciones de reutilización.",
        url_terminos="https://www.crtm.es/licencia-de-uso/", atribucion="Powered by CRTM · datos explotados",
        crs="EPSG:4326", features=len(features), fecha_dato="2024", descargado=datetime.date.today().isoformat(),
        metodo="Tabla 5 de campo y tablas 3 y 29 de resultados. Unión por CD_ZT84. Saldo = atraídos − generados.",
        ambito="Comunidad de Madrid", sha256=hashlib.sha256(datos).hexdigest(), bytes=len(datos), huella_de=capa+".geojson")
    (DESTINO / (capa+".geojson")).write_bytes(datos)
    (DESTINO / (capa+"_recibo.json")).write_text(json.dumps(recibo, ensure_ascii=False, indent=1)+"\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
