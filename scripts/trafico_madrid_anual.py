# -*- coding: utf-8 -*-
"""trafico_madrid_anual.py — la serie anual del IMD de la red autonómica de Madrid (2018-2024).

El visor de carreteras de la Comunidad de Madrid (IDEM, Dirección General de Carreteras) publica
una capa por año en su GeoServer público, con el año en el nombre: `IDEM_V_DGC_TRAMOS_18` …
`_24` y `IDEM_V_DGC_ESTACIONES_18` … `_24`. Es el mismo dato que el estudio anual «Tráfico-IMD»,
que solo sale en PDF de imagen y en un ZIP de 1,4 GB de perfiles horarios.

Aquí se baja cada año y se dejan DOS capas de serie, cada una partida por año en el visor
(`partir.py` las trocea en `datos/trafico-madrid-anual/` y `datos/trafico-madrid-estaciones-anual/`):

    datos/trafico_madrid_anual.geojson            líneas · 471 tramos por año
    datos/trafico_madrid_estaciones_anual.geojson puntos  · ~470 estaciones por año

Los campos son los mismos que los de `trafico_ccaa` / `trafico_estaciones`, con `anio` delante:
la geometría y la IMD de cada año son las que publica la DGC.

    python3 scripts/trafico_madrid_anual.py

Sin clave. Lo que repite filas idénticas (tramos de la M-862, todas las estaciones de 2021) se
colapsa; los tramos sin geometría se descartan; el IMD nulo se queda en null, no en cero.
"""
import datetime
import json
import os

import trafico_ccaa as tc
import trafico_estaciones as te

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos")

# Las capas que hay en el GeoServer: una por año, de 2018 a 2024 (`…_18` … `…_24`).
ANIOS = list(range(2018, 2025))

FUENTE = ("Comunidad de Madrid · Dirección General de Carreteras (IDEM), serie anual "
          "del estudio IMD")
URL = ("https://idem.comunidad.madrid/geoserver3/wfs (IDEM_V_DGC_TRAMOS_18 … _24 e "
       "IDEM_V_DGC_ESTACIONES_18 … _24)")
LICENCIA = "Reutilización con atribución (Ley 37/2007) · Comunidad de Madrid"
METODO = ("WFS 1.1.0 del GeoServer IDEM de la DGC, una capa por año en GeoJSON EPSG:4326 "
          "(…_18 = 2018 … …_24 = 2024). Tramos: se quitan las filas repetidas y los tramos "
          "sin geometría, redondeo a 4 decimales y un vértice cada ~50 m. Estaciones: un "
          "Point por estación y año (se quitan las filas idénticas repetidas: todas en "
          "2021, dos en 2024); el código de estación se guarda como texto porque la fuente "
          "lo da entero hasta 2023.")


def _kg(imd, km):
    """Media de IMD ponderada por km: el mismo criterio con el que el estudio publica su media."""
    s = w = 0.0
    for i, k in zip(imd, km):
        if i is not None and k:
            s += i * k
            w += k
    return round(s / w) if w else None


def main():
    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lineas, puntos = [], []
    for a in ANIOS:
        lineas += tc.madrid(a)
        puntos += te.madrid(a)
    if len(lineas) < 2000 or len(puntos) < 1500:
        raise SystemExit("serie corta (%d tramos, %d estaciones): no se publica"
                         % (len(lineas), len(puntos)))

    cab = {"generado": ahora, "fuente": FUENTE}
    with open(os.path.join(DEST, "trafico_madrid_anual.geojson"), "w", encoding="utf-8") as fh:
        json.dump(dict(cab, type="FeatureCollection", features=lineas), fh,
                  ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(DEST, "trafico_madrid_estaciones_anual.geojson"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(cab, type="FeatureCollection", features=puntos), fh,
                  ensure_ascii=False, separators=(",", ":"))

    det_l, det_p = {}, {}
    for a in ANIOS:
        fl = [f["properties"] for f in lineas if f["properties"]["anio"] == a]
        fp = [f["properties"] for f in puntos if f["properties"]["anio"] == a]
        det_l[str(a)] = {"features": len(fl), "km": round(sum(x.get("km") or 0 for x in fl), 1),
                         "imd_media_km": _kg([x.get("imd") for x in fl],
                                             [x.get("km") for x in fl]),
                         "sin_imd": sum(1 for x in fl if x.get("imd") is None)}
        det_p[str(a)] = {"features": len(fp),
                         "imd_media": _kg([x.get("imd") for x in fp], [1] * len(fp)),
                         "sin_imd": sum(1 for x in fp if x.get("imd") is None)}

    base = {"fuente": FUENTE, "editor": "Comunidad de Madrid · DGC", "url": URL,
            "licencia": LICENCIA, "descargado": ahora, "actualizado": "%d-12-31" % max(ANIOS),
            "fecha_dato": "%d-%d (una capa por año)" % (min(ANIOS), max(ANIOS)),
            "cobertura": "red autonómica de la Comunidad de Madrid · %d años" % len(ANIOS),
            "metodo": METODO}
    nota = ("Serie anual de la red autonómica: cada año es la capa del año, con su geometría y su "
            "IMD. El código de estación (ID_ESTACION) es el mismo entre años (434 de 473 "
            "estaciones aparecen los 7 años), así que la serie de un punto se lee cambiando de "
            "año en el visor o cruzando los GeoJSON por `estacion`. No hay serie anterior a "
            "2018 en el GeoServer: la DGC publica una capa por año y empieza en …_18.")
    rec_l = dict(base, fichero="datos/trafico_madrid_anual.geojson", features=len(lineas),
                 campos="ccaa, provincia, anio, red, fuente, carretera, tipo, titular, "
                        "pk_inicio, pk_fin, km, imd, pesados_pct",
                 detalle=det_l, nota=nota)
    rec_p = dict(base, fichero="datos/trafico_madrid_estaciones_anual.geojson",
                 features=len(puntos),
                 campos="ccaa, provincia, anio, red, fuente, carretera, tipo, estacion, "
                        "tipo_estacion, km, imd, pesados_pct",
                 detalle=det_p,
                 nota=("Los puntos de aforo de la DGC, uno por estación y año. `ID_ESTACION` es "
                       "el código de la DGC; el punto es el mismo entre años, así que la serie "
                       "de un punto se lee cambiando de año. " + nota))
    for nombre, rec in (("trafico_madrid_anual_recibo.json", rec_l),
                        ("trafico_madrid_estaciones_anual_recibo.json", rec_p)):
        with open(os.path.join(DEST, nombre), "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
    print("trafico_madrid_anual: %d tramos y %d estaciones en %d años (%d-%d)"
          % (len(lineas), len(puntos), len(ANIOS), min(ANIOS), max(ANIOS)))


if __name__ == "__main__":
    main()
