# -*- coding: utf-8 -*-
"""Precios de carburantes en tiempo real (MITECO) -> GeoJSON ligero.

Fuente: https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/
        PreciosCarburantes/EstacionesTerrestres/
Sin clave. Devuelve ~12 MB de JSON con 11.500 estaciones; aquí se recorta a lo que
el visor necesita (precios y situación) para dejarlo en un par de megas.

Ojo con el formato: los números vienen con COMA decimal («39,211417») y las claves
llevan espacios y tildes («Precio Gasoleo A», «Longitud (WGS84)»).
"""
import json
import math
from pathlib import Path
import os
import subprocess
import sys
import time
import datetime
import tempfile

UA = {"User-Agent": "OpenInfraES/1.0", "Accept": "application/json"}
URL = ("https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/"
       "PreciosCarburantes/EstacionesTerrestres/")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos", "carburantes.geojson")

# campo del origen -> nombre corto en el GeoJSON
PRECIOS = {
    "Precio Gasoleo A": "gasoleo_a",
    "Precio Gasoleo Premium": "gasoleo_premium",
    "Precio Gasolina 95 E5": "gasolina95",
    "Precio Gasolina 98 E5": "gasolina98",
    "Precio GLP": "glp",
    "Precio Gas Natural Comprimido": "gnc",
    "Precio Gas Natural Licuado": "gnl",
    "Precio Adblue": "adblue",
    "Precio Biodiesel": "biodiesel",
    "Precio Bioetanol": "bioetanol",
    "Precio Hidrogeno": "hidrogeno",
}


EXCEL = "https://geoportalgasolineras.es/resources/files/preciosEESS_es.xls"


def excel(tmp):
    import xlrd
    subprocess.run(["curl", "-fsSL", "--max-time", "75", "-o", tmp, EXCEL], check=True)
    try:
        sheet = xlrd.open_workbook(tmp).sheet_by_index(0)
    except xlrd.biffh.XLRDError as exc:
        raise ValueError("Excel ilegible") from exc
    fecha = sheet.cell_value(0, 1)
    campos = {"longitud": "Longitud (WGS84)", "precio gases licuados del petróleo": "Precio GLP",
              "precio gasóleo a": "Precio Gasoleo A", "precio gasóleo premium": "Precio Gasoleo Premium",
              "precio biodiésel": "Precio Biodiesel", "precio hidrógeno": "Precio Hidrogeno"}
    campos.update({k.lower(): k for k in [*PRECIOS, "Latitud", "Provincia", "Municipio", "Rótulo",
                                         "Horario", "Tipo Venta", "Dirección"]})
    keys = [campos.get(k.strip().lower()) for k in sheet.row_values(3)]
    rows = [{k: v for k,v in zip(keys, sheet.row_values(i)) if k} for i in range(4, sheet.nrows)]
    return {"Fecha": fecha_miteco(fecha).strftime("%d/%m/%Y %H:%M:%S"), "ListaEESSPrecio": rows}


def fecha_miteco(s):
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
        try:
            return datetime.datetime.strptime(str(s), fmt)
        except ValueError:
            pass
    raise ValueError("Fecha de MITECO inválida")


def num(v):
    if v is None:
        return None
    s = str(v).strip()
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return round(float(s), 3) if math.isfinite(float(s)) else None
    except ValueError:
        return None


def descargar(tmp, intentos=2, tope=150):
    """Baja el JSON del MITECO. Devuelve (datos, motivo_de_fallo).

    El servidor corta el handshake TLS con urllib (SSLEOFError), asi que se baja
    con curl y se parsea aqui. Y desde el 7-dic-2026 responde HTTP 503 con una
    pagina de error en HTML: sin esta comprobacion, `json.loads` reventaba en la
    primera linea y el refresco diario salia rojo siete dias seguidos (el dato
    servido seguia siendo bueno, pero el rojo escondia cualquier fallo real).
    """
    motivo = "sin respuesta"
    for intento in range(intentos):
        try:
            r = subprocess.run(
                ["curl", "-s", "-L", "--max-time", str(tope), "-A", UA["User-Agent"],
                 "-w", "%{http_code}", "-o", tmp, URL],
                capture_output=True, text=True, timeout=tope + 30)
            codigo = (r.stdout or "").strip()[-3:]
            motivo = "HTTP %s" % (codigo or r.returncode)
            if codigo == "200" and os.path.exists(tmp) and os.path.getsize(tmp) > 1000:
                with open(tmp, "rb") as fh:
                    d = json.loads(fh.read().decode("utf-8-sig"))
                if isinstance(d, dict) and isinstance(d.get("ListaEESSPrecio"), list) and d["ListaEESSPrecio"]:
                    return d, None
                motivo = "JSON sin estaciones"
        except (subprocess.TimeoutExpired, json.JSONDecodeError, UnicodeDecodeError) as ex:
            motivo = type(ex).__name__
        if intento + 1 < intentos:
            time.sleep(15)
    return None, motivo


def heredar(motivo):
    """Fuente caida = dato heredado, no rojo. Conserva el ultimo GeoJSON bueno y
    marca el recibo (`estado: heredado`), que es lo que leen `cerrar` y el visor."""
    rec = DEST.replace(".geojson", "_recibo.json")
    try:
        with open(rec, encoding="utf-8") as fh:
            r = json.load(fh)
    except (OSError, json.JSONDecodeError):
        print("  x carburantes: %s y sin recibo previo que heredar" % motivo)
        return 1
    r["estado"] = "heredado"
    r["heredado_motivo"] = motivo
    r["heredado_en"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with open(rec, "w", encoding="utf-8") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)
    print("  aviso: MITECO %s · se conserva el dato anterior (%s estaciones, fecha %s)"
          % (motivo, r.get("features"), r.get("fecha_dato")))
    return 0


def main():
    with tempfile.TemporaryDirectory() as carpeta:
        tmp = os.path.join(carpeta, "miteco")
        d, motivo = descargar(tmp, intentos=1)
        if d:
            error = publicar(d, URL)
            if not error:
                return 0
            motivo = error
        try:
            error = publicar(excel(tmp), EXCEL)
        except (ImportError, subprocess.CalledProcessError, ValueError, IndexError) as ex:
            error = str(ex)
        if error:
            print("::warning::Sin actualización de carburantes")
            return heredar(f"{motivo} · Geoportal: {error}")
        return 0


def publicar(d, url):

    fecha = d.get("Fecha")
    rec = Path(DEST.replace(".geojson", "_recibo.json"))
    anterior = json.loads(rec.read_bytes()) if rec.exists() else {}
    try:
        instante = fecha_miteco(fecha)
        if anterior.get("fecha_dato") and instante < fecha_miteco(anterior["fecha_dato"]):
            return "fecha anterior al último dato"
    except ValueError as ex:
        return str(ex)
    ests = d.get("ListaEESSPrecio", [])
    print("  estaciones en origen: %d · fecha %s" % (len(ests), fecha))

    feats, sin_precio = [], 0
    for e in ests:
        if not isinstance(e, dict):
            return "estación inválida"
        lat, lon = num(e.get("Latitud")), num(e.get("Longitud (WGS84)"))
        if not lat or not lon or not (-90 < lat < 90 and -20 < lon < 10):
            continue
        precios = {k: num(e.get(origen)) for origen, k in PRECIOS.items()}
        precios = {k: v for k, v in precios.items() if v is not None and v > 0}
        if not precios:
            sin_precio += 1
            continue
        props = {
            "rotulo": (e.get("Rótulo") or "").strip() or None,
            "direccion": (e.get("Dirección") or "").strip() or None,
            "municipio": (e.get("Municipio") or "").strip() or None,
            "provincia": (e.get("Provincia") or "").strip() or None,
            "horario": (e.get("Horario") or "").strip() or None,
            "tipo_venta": (e.get("Tipo Venta") or "").strip() or None,
            "fuente": "MITECO — precios de carburantes",
            "fecha_dato": fecha,
        }
        props.update(precios)
        feats.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "Point", "coordinates": [lon, lat]}})

    gj = {"type": "FeatureCollection", "features": feats}


    # estadísticas para el recibo
    diesel = [f["properties"]["gasoleo_a"] for f in feats if "gasoleo_a" in f["properties"]]
    gas95 = [f["properties"]["gasolina95"] for f in feats if "gasolina95" in f["properties"]]

    def mediana(xs):
        """El precio que ve el conductor es la mediana: la media la mueven cuatro gasolineras de
        autopista. Se publican las dos para que el KPI y el mapa no digan cosas distintas."""
        if not xs:
            return None
        v = sorted(xs)
        n = len(v)
        m = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
        return round(m, 3)

    if any(len(xs) < 0.8 * anterior.get(k, 10000) for xs,k in (
            (feats, "features"), (diesel, "n_gasoleo_a"), (gas95, "n_gasolina95"))):
        return "cobertura insuficiente"
    if not feats or not diesel or not gas95:
        return "faltan precios nacionales"
    indice = Path(DEST).with_suffix("") / "index.json"
    if indice.exists():
        previas = {p["valor"] for p in json.loads(indice.read_bytes())["partes"]}
        if {f["properties"]["provincia"] for f in feats} != previas:
            return "provincias incompletas o distintas"
    with tempfile.NamedTemporaryFile("w", dir=rec.parent, delete=False, encoding="utf8") as fh:
        json.dump(gj, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(fh.name, DEST)
    kb = os.path.getsize(DEST) / 1024
    recibo = {
        "url": url, "actualizado": instante.isoformat(),
        "licencia": "Reutilización con atribución (Ley 37/2007)",
        "features": len(feats), "sin_precio": sin_precio, "fecha_dato": fecha,
        "kb": round(kb), "fuente": "MITECO", "fichero": "carburantes.geojson",
        "gasoleo_a_medio": round(sum(diesel) / len(diesel), 3) if diesel else None,
        "gasoleo_a_mediana": mediana(diesel),
        "gasoleo_a_min": min(diesel) if diesel else None,
        "gasoleo_a_max": max(diesel) if diesel else None,
        "gasolina95_medio": round(sum(gas95) / len(gas95), 3) if gas95 else None,
        "gasolina95_mediana": mediana(gas95),
        "gasolina95_min": min(gas95) if gas95 else None,
        "gasolina95_max": max(gas95) if gas95 else None,
        "n_gasoleo_a": len(diesel),
        "n_gasolina95": len(gas95),
        "con_glp": sum(1 for f in feats if "glp" in f["properties"]),
        "con_gnc": sum(1 for f in feats if "gnc" in f["properties"]),
        "con_gnl": sum(1 for f in feats if "gnl" in f["properties"]),
        "con_hidrogeno": sum(1 for f in feats if "hidrogeno" in f["properties"]),
    }
    if indice.exists():
        from collections import Counter
        cantidades = Counter(f["properties"]["provincia"] for f in feats)
        recibo["por_fichero"] = {p["fichero"]: cantidades[p["valor"]]
                                 for p in json.loads(indice.read_bytes())["partes"]}
    json.dump(recibo, open(DEST.replace(".geojson", "_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("  con precio válido: %d (%d sin precio, descartadas)" % (len(feats), sin_precio))
    print("  gasóleo A: medio %.3f · min %.3f · max %.3f €/l" % (
        recibo["gasoleo_a_medio"] or 0, recibo["gasoleo_a_min"] or 0, recibo["gasoleo_a_max"] or 0))
    print("  gasolina 95: medio %.3f €/l" % (recibo["gasolina95_medio"] or 0))
    print("  GLP %d · GNC %d · GNL %d · H2 %d" % (
        recibo["con_glp"], recibo["con_gnc"], recibo["con_gnl"], recibo["con_hidrogeno"]))
    print("  -> datos/carburantes.geojson (%.0f KB)" % kb)
    return 0


if __name__ == "__main__":
    sys.exit(main())
