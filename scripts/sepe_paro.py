#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Paro registrado por municipio (SEPE), por CÓDIGO INE. Fuente NO del INE.

Los datos del INE ya cuentan la foto del Censo; el paro registrado es otra cosa: es el dato
mensual del SEPE, mide a quien busca trabajo y cambia todos los meses. Para un proyecto es la
pregunta «¿hay gente disponible para trabajar aquí?», y no se puede responder con el Censo de
2024 ni con una estimación.

Fuente (pública, sin clave, 8 MB):
  https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/Paro_por_municipios_<año>_csv.csv

  · separador «;», codificación latin-1, dos líneas de cabecera y una fila por mes y municipio;
  · el municipio viene con su CÓDIGO de 5 dígitos (04001 = Abla), así que **no hay cruce por nombre**;
  · el fichero trae el año en curso completo hasta el último mes publicado, con historia;
  · los valores «<5» son secreto estadístico: se dejan SIN dato, nunca como 0 (un 0 se lee como
    «medido y vale cero» y envenena cualquier media).

Escribe:
  datos/paro_registrado.geojson      punto en el centro del bbox municipal · paro del último mes
  datos/paro_registrado_recibo.json  recibo para la ficha de Fuentes del visor
  datos/sepe/paro_municipal.json     {municipios: {cod_ine: {...}}} · para el chat y el mart

    python3 scripts/sepe_paro.py                # descarga, escribe capa y aplica a municipios
    python3 scripts/sepe_paro.py --solo-capas   # sin tocar municipios.geojson
"""
import csv
import io
import json
import os
import sys
import time
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "sepe")
UA = "OpenInfraES/1.0 (datos abiertos; contacto davidantizar.com)"
BASE = ("https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/"
        "Paro_por_municipios_{anyo}_csv.csv")

# columna del CSV → nombre limpio. Los nombres del fichero llevan espacios y acentos.
COLS = {
    "total Paro Registrado": "paro_total",
    "Paro hombre edad < 25": "paro_h_joven",
    "Paro hombre edad 25 -45": "paro_h_25_45",
    "Paro hombre edad >=45": "paro_h_mayor45",
    "Paro mujer edad < 25": "paro_m_joven",
    "Paro mujer edad 25 -45": "paro_m_25_45",
    "Paro mujer edad >=45": "paro_m_mayor45",
    "Paro Agricultura": "paro_agricultura",
    "Paro Industria": "paro_industria",
    "Paro Construcción": "paro_construccion",
    "Paro Servicios": "paro_servicios",
    "Paro Sin empleo Anterior": "paro_sin_empleo",
}


def descarga(anyo):
    """Devuelve el texto del CSV del año, o None si ese año no está publicado."""
    url = BASE.format(anyo=anyo)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            crudo = r.read()
    except Exception as e:
        print(f"  {anyo}: {e}", flush=True)
        return None, url
    return crudo.decode("latin-1"), url


def numero(v):
    """«<5» es secreto estadístico del SEPE, no un cinco. Sin dato, no cero."""
    v = (v or "").strip()
    if not v or v.startswith("<"):
        return None
    try:
        return int(v)
    except ValueError:
        return None


def lee(texto):
    """{aaamm: {cod_ine: {...}}} con todas las filas del fichero.

    La cabecera del SEPE viene con espacios dentro y alrededor de los nombres («Código mes »,
    « Municipio»), así que se lee por posición con la cabecera estripada: buscar por nombre exacto
    devolvía None y el fichero entero se descartaba en silencio.
    """
    meses = {}
    cab = None
    for fila in csv.reader(io.StringIO(texto), delimiter=";"):
        if cab is None:
            if fila and any("Código mes" in c for c in fila):
                cab = [c.strip() for c in fila]
            continue
        if not fila or len(fila) < len(cab):
            continue
        f = dict(zip(cab, [c.strip() for c in fila]))
        cod = f.get("Codigo Municipio") or ""
        # Los agregados provinciales/autonómicos vienen con código de municipio vacío o de 2
        # dígitos; solo interesan los de 5 (municipio real).
        if len(cod) != 5 or not cod.isdigit():
            continue
        mes = f.get("Código mes") or ""
        if len(mes) != 6:
            continue
        campos = {}
        for col, clave in COLS.items():
            v = numero(f.get(col))
            if v is not None:
                campos[clave] = v
        if "paro_total" not in campos:
            continue
        campos["municipio"] = f.get("Municipio") or ""
        campos["provincia"] = f.get("Provincia") or ""
        meses.setdefault(mes, {})[cod] = campos
    return meses


def main():
    aplicar = "--solo-capas" not in sys.argv
    t0 = time.time()
    os.makedirs(SALIDA, exist_ok=True)
    anyo_actual = int(time.strftime("%Y", time.gmtime()))

    meses, url_usada = {}, None
    for anyo in (anyo_actual, anyo_actual - 1):
        texto, url = descarga(anyo)
        if not texto:
            continue
        m = lee(texto)
        if m:
            meses.update(m)
            url_usada = url
            print(f"  {anyo}: {len(m)} meses · {sum(len(v) for v in m.values())} filas municipio-mes",
                  flush=True)
            if anyo == anyo_actual:
                # Con el año en curso ya hay lo que hace falta (y el mes más reciente); no se
                # baja el anterior: 8 MB y 80.000 filas por nada.
                break
    if not meses:
        print("No he podido descargar el paro del SEPE: la capa no se toca (mejor sin dato que viejo)")
        return 1

    ultimo = max(meses)
    muni = meses[ultimo]
    anyo, mes = int(ultimo[:4]), int(ultimo[4:])
    print(f"último mes: {ultimo} · {len(muni)} municipios con dato", flush=True)

    # Posición de dibujo y población, de la capa municipal ya generada.
    gj = json.load(open(os.path.join(DATOS, "municipios.geojson"), encoding="utf-8"))
    base, xy = {}, {}
    for f in gj["features"]:
        p = f.get("properties") or {}
        cod = str(p.get("cod_ine") or "")
        geom = f.get("geometry") or {}
        coords = geom.get("coordinates")
        if not cod or not coords:
            continue
        xs, ys = [], []

        def recorre(c):
            if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
                xs.append(c[0]); ys.append(c[1])
            elif isinstance(c, (list, tuple)):
                for z in c:
                    recorre(z)

        recorre(coords)
        if xs:
            xy[cod] = [round((min(xs) + max(xs)) / 2, 5), round((min(ys) + max(ys)) / 2, 5)]
            base[cod] = {"nombre": p.get("nombre"), "provincia_nombre": p.get("provincia_nombre"),
                         "poblacion": p.get("poblacion")}
    del gj

    # Tasa por 1.000 habitantes: el paro en bruto favorece a los municipios grandes y no permite
    # comparar nada. Se calcula con la población del padrón que ya está en la capa municipal.
    for cod, campos in muni.items():
        pob = (base.get(cod) or {}).get("poblacion")
        if isinstance(pob, (int, float)) and pob > 0 and campos.get("paro_total"):
            campos["paro_por_1000_hab"] = round(campos["paro_total"] * 1000.0 / pob, 1)
        campos["anyo_paro"] = anyo
        campos["mes_paro"] = mes

    orden = ["paro_total", "paro_por_1000_hab", "paro_h_joven", "paro_m_joven",
             "paro_agricultura", "paro_industria", "paro_construccion", "paro_servicios",
             "anyo_paro", "mes_paro"]
    puntos = []
    for cod, campos in muni.items():
        if cod not in xy:
            continue
        p = {"cod_ine": cod, "municipio": base[cod]["nombre"], "provincia": base[cod]["provincia_nombre"]}
        p.update({k: campos[k] for k in orden if k in campos})
        puntos.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": xy[cod]},
                       "properties": p})
    ruta = os.path.join(DATOS, "paro_registrado.geojson")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": puntos}, f,
                  ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta + ".tmp", ruta)
    print(f"  paro_registrado.geojson: {len(puntos)} puntos · {os.path.getsize(ruta)/1e6:.2f} MB",
          flush=True)

    total = sum(c["paro_total"] for c in muni.values() if c.get("paro_total"))
    jovenes = sum((c.get("paro_h_joven") or 0) + (c.get("paro_m_joven") or 0) for c in muni.values())
    print(f"  cuadre: {total:,} parados en los municipios con dato · jóvenes <25: {jovenes:,}",
          flush=True)

    # Recibo de capa: lo lee `fuentes_visor.py` para la ficha de Fuentes. Sin esto la capa sale
    # como «sin declarar» aunque el dato sea bueno.
    recibo = {
        "capa": "paro-registrado",
        "titulo": f"Paro registrado por municipio ({mes:02d}/{anyo})",
        "fuente": "SEPE", "editor": "Servicio Público de Empleo Estatal",
        "licencia": "datos abiertos SEPE · reutilización con atribución",
        "url": url_usada, "origen": "fichero",
        "metodo": ("CSV mensual del SEPE (Paro_por_municipios) leído por código de municipio de 5 "
                   "dígitos; los valores «<5» son secreto estadístico y se dejan sin dato; punto en "
                   "el centro del bbox municipal, que solo sirve para dibujar"),
        "actualizado": f"{anyo}-{mes:02d}", "descargado": time.strftime("%Y-%m-%d", time.gmtime()),
        "features": len(puntos), "bytes": os.path.getsize(ruta),
    }
    with open(os.path.join(DATOS, "paro_registrado_recibo.json"), "w", encoding="utf-8") as f:
        json.dump(recibo, f, ensure_ascii=False, indent=1)

    salida = {
        "generado": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "fuente": "SEPE · paro registrado por municipio",
        "url": url_usada, "mes": ultimo,
        "definiciones": {
            "paro_total": "Personas demandantes de empleo inscritas y en paro (último día del mes)",
            "paro_por_1000_hab": "Parados registrados por cada 1.000 habitantes del padrón",
            "paro_h_joven": "Hombres parados menores de 25 años",
            "paro_m_joven": "Mujeres paradas menores de 25 años",
            "paro_agricultura": "Parados cuyo último empleo fue en agricultura",
            "paro_industria": "Parados cuyo último empleo fue en industria",
            "paro_construccion": "Parados cuyo último empleo fue en construcción",
            "paro_servicios": "Parados cuyo último empleo fue en servicios",
        },
        "nota": ("Los municipios con menos de 5 parados en una categoría llegan como «<5»: se deja "
                 "sin dato en vez de poner 0, porque un 0 se lee como medido."),
        "municipios": muni,
    }
    ruta_j = os.path.join(SALIDA, "paro_municipal.json")
    with open(ruta_j + ".tmp", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(ruta_j + ".tmp", ruta_j)

    if aplicar:
        campos_ap = [k for k in orden if any(k in c for c in muni.values())]
        ruta_m = os.path.join(DATOS, "municipios.geojson")
        gj = json.load(open(ruta_m, encoding="utf-8"))
        puestos = 0
        for f in gj["features"]:
            p = f["properties"]
            datos = muni.get(str(p.get("cod_ine") or ""))
            if not datos:
                continue
            for c in campos_ap:
                if c in datos:
                    p[c] = datos[c]
                    puestos += 1
        with open(ruta_m + ".tmp", "w", encoding="utf-8") as f:
            json.dump(gj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(ruta_m + ".tmp", ruta_m)
        print(f"  municipios.geojson: {puestos} campos puestos", flush=True)
        sys.path.insert(0, os.path.join(RAIZ, "scripts"))
        from partir import partir
        partir("municipios", "municipios.geojson", "provincia", "provincia_nombre")
        rec = os.path.join(DATOS, "municipios_recibo.json")
        if os.path.exists(rec):
            with open(rec, encoding="utf-8") as f:
                rr = json.load(f)
            enr = rr.get("enriquecido") or {}
            campos = list(dict.fromkeys((enr.get("campos") or []) + campos_ap))
            fuentes = list(enr.get("fuentes") or [])
            f_sepe = f"SEPE · paro registrado ({mes:02d}/{anyo})"
            if f_sepe not in fuentes:
                fuentes.append(f_sepe)
            rr["enriquecido"] = {
                "por": "scripts/ine_perfil_municipal.py + scripts/sepe_paro.py",
                "fecha": salida["generado"], "campos": campos, "fuentes": fuentes,
                "aviso": "municipios.py regenera la capa SIN estos campos: volver a lanzar "
                         "ine_perfil_municipal.py y sepe_paro.py después",
            }
            with open(rec, "w", encoding="utf-8") as f:
                json.dump(rr, f, ensure_ascii=False, indent=1)

    print(f"hecho en {time.time()-t0:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
