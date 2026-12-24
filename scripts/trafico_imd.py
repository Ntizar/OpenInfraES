#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Intensidad media diaria (IMD) por tramo de la Red del Estado -> datos/trafico_imd.geojson.

Fuente: HERMES (SIG de carreteras del Ministerio de Transportes,
`mapas.fomento.gob.es/arcgis/rest/services/Hermes/HERMES_CARRETERAS`), capa 198 «IMD total
(por tramo)», con el año vigente: 2024 (Dato_desde 2024-01-01, publicado el 2026-04-06).

El FeatureServer del «Mapa de tráfico de la DGC» que se usaba antes (servicios1.arcgis.com,
Mapa_de_tráfico_de_la_DGC_2021) se quedó en 2021: de ahí venían los dos millones de objetos
más antiguos. HERMES publica la IMD del año vencido cada primavera y además trae el tipo de
vía (capa 94) y la provincia (capa 91) por tramo, que se cruzan por carretera + PK medio.

`imd_pesado` se estima con el porcentaje de pesados que publica la capa (`Pesados`), y
`imd_ligero` es el resto. Los tramos con `Titular` distinto de Estado (un puñado) se quedan:
son tramos de la RCE cedidos.
"""
import datetime
import json
import os
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos")
SERVICIO = ("https://mapas.fomento.gob.es/arcgis/rest/services/Hermes/HERMES_CARRETERAS/"
            "MapServer")
CAPA_IMD = 198      # IMD total (por tramo)
CAPA_TIPO = 94      # Tipo de vía
CAPA_PROV = 91      # Provincia (código INE + 1)
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
ANIO = 2024
FUENTE = "MITMA · HERMES · IMD total por tramo (%d)" % ANIO
LICENCIA = "Reutilización Ley 37/2007 con atribución (© Ministerio de Transportes)"
CAMPOS = "id,Carretera,PK_inicio,PK_fin,Longitud,IMD_total,Pesados,Dato_desde,Dato_hasta,Titular"
PAGINA = 1000

# `Provincia` de HERMES es el código INE + 1 (2 = Álava … 51 = Zaragoza, 52 = Ceuta, 53 = Melilla)
PROVINCIA = {
    2: "Álava", 3: "Albacete", 4: "Alicante", 5: "Almería", 6: "Ávila", 7: "Badajoz",
    8: "Illes Balears", 9: "Barcelona", 10: "Burgos", 11: "Cáceres", 12: "Cádiz",
    13: "Castellón", 14: "Ciudad Real", 15: "Córdoba", 16: "A Coruña", 17: "Cuenca",
    18: "Girona", 19: "Granada", 20: "Guadalajara", 21: "Gipuzkoa", 22: "Huelva",
    23: "Huesca", 24: "Jaén", 25: "León", 26: "Lleida", 27: "La Rioja", 28: "Lugo",
    29: "Madrid", 30: "Málaga", 31: "Murcia", 32: "Navarra", 33: "Ourense",
    34: "Asturias", 35: "Palencia", 36: "Las Palmas", 37: "Pontevedra", 38: "Salamanca",
    39: "Santa Cruz de Tenerife", 40: "Cantabria", 41: "Segovia", 42: "Sevilla",
    43: "Soria", 44: "Tarragona", 45: "Teruel", 46: "Toledo", 47: "Valencia",
    48: "Valladolid", 49: "Bizkaia", 50: "Zamora", 51: "Zaragoza", 52: "Ceuta", 53: "Melilla",
}

# tramos de IMD (vehículos/día): el color es el dato, no decoración
ESCALONES = ((2000, "#22c55e"), (5000, "#84cc16"), (10000, "#eab308"),
             (25000, "#f97316"), (50000, "#ef4444"))


def entero(v):
    try:
        return int(float(v)) if v is not None else None
    except (TypeError, ValueError):
        return None


def color(imd):
    for tope, col in ESCALONES:
        if imd < tope:
            return col
    return "#7f1d1d"


def pide(url, intentos=3):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if i == intentos - 1:
                raise RuntimeError("falla %s: %s" % (url[:120], e))
            time.sleep(2 + 3 * i)


def pagina(capa, campos, donde, geometria=False, geojson=False, extra=None):
    """Paginado de 1000 en 1000 de una capa de HERMES."""
    salida, offset = [], 0
    while True:
        p = {"where": donde, "outFields": campos, "f": "geojson" if geojson else "json",
             "resultOffset": offset, "resultRecordCount": PAGINA, "orderByFields": "id"}
        if geometria:
            p.update({"returnGeometry": "true", "outSR": 4326,
                      "maxAllowableOffset": "0.0015"})
        else:
            p["returnGeometry"] = "false"
        if extra:
            p.update(extra)
        d = pide("%s/%d/query?%s" % (SERVICIO, capa, urllib.parse.urlencode(p)))
        lote = d.get("features") or []
        salida += lote
        if len(lote) < PAGINA:
            break
        offset += PAGINA
    return salida


def indice_por_carretera(filas, campo):
    """{carretera: [(pk_ini, pk_fin, valor)]} para cruzar por PK sin depender del id."""
    idx = {}
    for a in filas:
        idx.setdefault(a.get("Carretera"), []).append(
            (a.get("PK_inicio"), a.get("PK_fin"), a.get(campo)))
    return idx


def busca(idx, carretera, pk):
    if pk is None:
        return None
    for a, b, v in idx.get(carretera) or []:
        if a is not None and b is not None and a - 1e-6 <= pk <= b + 1e-6:
            if v is not None:
                return v
    return None


def limpia_linea(coords, dec=4):
    """Redondea y quita vértices repetidos: la línea sigue siendo la misma, pesa la mitad."""
    out = []
    for c in coords:
        p = [round(c[0], dec), round(c[1], dec)]
        if not out or out[-1] != p:
            out.append(p)
    return out


def main():
    donde = "Dato_desde>=DATE '%d-01-01 00:00:00'" % ANIO
    print("  IMD %d desde HERMES capa %d ..." % (ANIO, CAPA_IMD))
    crudos = pagina(CAPA_IMD, CAMPOS, donde, geometria=True, geojson=True)
    print("    %d tramos del servicio" % len(crudos))

    # tipo de vía y provincia: atributos de sus capas, cruzados por carretera + PK medio
    idx_tipo = indice_por_carretera(
        [f["attributes"] for f in pagina(CAPA_TIPO, "Carretera,PK_inicio,PK_fin,Tipo_de_via",
                                         "1=1")], "Tipo_de_via")
    idx_prov = indice_por_carretera(
        [f["attributes"] for f in pagina(CAPA_PROV, "Carretera,PK_inicio,PK_fin,Provincia",
                                         "1=1")], "Provincia")

    features, vistos, sin_tipo, sin_prov, sin_imd = [], set(), 0, 0, 0
    dato_desde, dato_hasta = None, None
    for f in crudos:
        a, g = f.get("properties") or {}, f.get("geometry")
        if not g or a.get("Carretera") is None:
            continue
        clave = (a["Carretera"], round(a.get("PK_inicio") or 0, 3),
                 round(a.get("PK_fin") or 0, 3))
        if clave in vistos:          # HERMES repite 8 tramos con dos id (AC-11)
            continue
        vistos.add(clave)
        if g["type"] == "LineString":
            coords = limpia_linea(g["coordinates"])
            if len(coords) < 2:
                continue
            geom = {"type": "LineString", "coordinates": coords}
        elif g["type"] == "MultiLineString":
            partes = [limpia_linea(p) for p in g["coordinates"]]
            partes = [p for p in partes if len(p) >= 2]
            if not partes:
                continue
            geom = {"type": "MultiLineString", "coordinates": partes}
        else:
            continue
        pki, pkf = a.get("PK_inicio"), a.get("PK_fin")
        medio = (pki + pkf) / 2.0 if (pki is not None and pkf is not None) else None
        tipo = busca(idx_tipo, a["Carretera"], medio)
        if tipo is None:
            sin_tipo += 1
        cod = busca(idx_prov, a["Carretera"], medio)
        provincia = PROVINCIA.get(int(cod)) if cod is not None else None
        if provincia is None:
            sin_prov += 1
        imd = entero(a.get("IMD_total"))
        if imd is None:
            sin_imd += 1
        pct = a.get("Pesados")
        pesados = round(imd * pct / 100.0) if (imd is not None and pct is not None) else None
        for campo in ("Dato_desde", "Dato_hasta"):
            if a.get(campo) and (dato_desde is None or a[campo] < dato_desde):
                dato_desde = a[campo]
            if a.get(campo) and (dato_hasta is None or a[campo] > dato_hasta):
                dato_hasta = a[campo]
        features.append({"type": "Feature", "geometry": geom, "properties": {
            "carretera": a["Carretera"].strip(),
            "tipo": (tipo or "").replace("\\\\", " / ").replace("\\", " / ").strip() or None,
            "pk_inicio": pki,
            "pk_fin": pkf,
            "km": round(float(a.get("Longitud") or 0) / 1000.0, 2),
            "imd": imd,
            "imd_ligero": imd - pesados if (imd is not None and pesados is not None) else None,
            "imd_pesado": pesados,
            "pesados_pct": round(pct, 1) if pct is not None else None,
            "provincia": provincia,
            "titular": a.get("Titular"),
            "anio": ANIO,
            "color": color(imd or 0),
        }})
    if len(features) < 8000:
        raise SystemExit("solo %d tramos: el servicio no devolvió lo esperado, no se publica"
                         % len(features))

    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(os.path.join(DEST, "trafico_imd.geojson"), "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "generado": ahora, "fuente": FUENTE,
                   "licencia": LICENCIA, "features": features}, fh, ensure_ascii=False,
                  separators=(",", ":"))
    imds = sorted(f["properties"]["imd"] for f in features if f["properties"]["imd"] is not None)
    km = sum(f["properties"]["km"] for f in features)
    f_ini = datetime.datetime.fromtimestamp(dato_desde / 1000, datetime.timezone.utc).date()
    f_fin = datetime.datetime.fromtimestamp(dato_hasta / 1000, datetime.timezone.utc).date()
    rec = {
        "fichero": "datos/trafico_imd.geojson", "features": len(features), "fuente": FUENTE,
        "editor": "Ministerio de Transportes y Movilidad Sostenible · Dirección General "
                  "de Carreteras (HERMES)",
        "url": "%s/%d" % (SERVICIO, CAPA_IMD), "licencia": LICENCIA, "descargado": ahora,
        "fecha_dato": "%d" % ANIO, "actualizado": f_fin.isoformat(),
        "metodo": "query f=geojson sobre HERMES capa %d (IMD total por tramo) con "
                  "Dato_desde>=%s; tipo de vía y provincia cruzados por carretera y PK medio "
                  "con las capas %d y %d; duplicados exactos descartados (AC-11, 8 filas); "
                  "simplificado a 0,0015° y redondeado a 4 decimales" % (CAPA_IMD, f_ini, CAPA_TIPO, CAPA_PROV),
        "km_aforados": round(km, 1),
        "imd_mediana": imds[len(imds) // 2] if imds else None,
        "imd_maxima": imds[-1] if imds else None,
        "sin_tipo": sin_tipo, "sin_provincia": sin_prov, "sin_imd": sin_imd,
        "nota": "La IMD es la media anual. HERMES publica la del año vencido cada primavera: "
                "esta es la de %d (Dato_desde %s, Dato_hasta %s, alta en el servicio el "
                "2026-04-06). El FeatureServer del Mapa de Tráfico de la DGC que se usaba "
                "antes se quedó en 2021. HERMES es también la fuente de las capas WMS "
                "hermes-imd-tramo-* del visor. imd_pesado = IMD_total × Pesados/100 "
                "(porcentaje publicado por la capa); imd_ligero = IMD_total − imd_pesado."
                % (ANIO, f_ini, f_fin),
    }
    with open(os.path.join(DEST, "trafico_imd_recibo.json"), "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print("trafico_imd: %d tramos · %.0f km · IMD mediana %s · máx %s · sin tipo %d · sin "
          "provincia %d · sin IMD %d" % (len(features), km, rec["imd_mediana"],
                                         rec["imd_maxima"], sin_tipo, sin_prov, sin_imd))


if __name__ == "__main__":
    main()
