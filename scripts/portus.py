#!/usr/bin/env python3
"""Portus (Puertos del Estado): red de estaciones en tiempo real y SST satelital.

Dos salidas:
  datos/portus_estaciones.geojson  una chincheta por sitio físico de medida (boyas, mareógrafos,
                                   estaciones meteorológicas, ADCP, radares HF, antenas) con la
                                   última observación de cada una como atributo
  datos/portus_sst.json            el estado de la imagen satelital de temperatura superficial del
                                   mar (STERNA/INTA): fecha vigente y plantilla de teselas

API (sin clave, descubierta del bundle de portus.puertos.es el 21-12-2026):
  GET  estaciones/rt/{VARIABLE}?locale=es   catálogo por variable (sin `locale` da HTTP 400)
  GET  antenas?locale=es                    antenas de radar HF (REDRAD)
  POST lastData/station/{id}?locale=es      cuerpo = lista de variables; último valor por parámetro
  GET  mapTileResources/portus?idOperativa=satellite&idVariable=SST   fechas y límites de la imagen

Qué NO se publica y por qué:
  - `ubicaciones/` (916 playas, localidades y puertos) son puntos de PREDICCIÓN del modelo Nivmar,
    no sensores: no son infraestructura de medida.
  - Las estaciones de las redes 71/72 («propagación con sapos / matrices») son nudos de modelo: se
    excluyen por el mismo motivo.
  - Las series históricas (Banco de Datos) se piden por formulario (`solicitudDatos/`): no hay API.
  - La SST por punto (`productosHist/sterna/...`) solo devuelve el catálogo de productos, no datos.

Licencia: Puertos del Estado autoriza el uso de los datos «para el propósito específico de la
descarga» y prohíbe «la transferencia de los datos a terceros» (FAQ de Portus e informes
INT_1/INT_2/INT_3 del Banco de Datos). Se publica con la marca «restringida» por decisión de
David (21-12-2026), igual que las capas de REE. La fuente queda acreditada en ficha, leyenda y
catálogo. La imagen SST no se copia: el visor pide las teselas a los servidores de Portus al
encender la capa (igual que los WMS de MITECO).
"""
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
SALIDA = os.path.join(DATOS, "portus_estaciones.geojson")
RECIBO = os.path.join(DATOS, "portus_estaciones_recibo.json")
SALIDA_SST = os.path.join(DATOS, "portus_sst.json")
RECIBO_SST = os.path.join(DATOS, "portus_sst_recibo.json")

API = "https://portus.puertos.es/portussvr/api"
PORTAL = "https://portus.puertos.es/"
FAQ = "https://www.puertos.es/servicios/oceanografia/faqs"
CABECERAS = {
    "User-Agent": "OpenInfraES/1.0 (visor de infraestructura; contacto via github.com/Ntizar)",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Origin": "https://portus.puertos.es",
    "Referer": "https://portus.puertos.es/",
}
VARIABLES = ["WAVE", "SEA_LEVEL", "AGITATION", "WIND", "SALINITY", "AIR_PRESURE",
             "WATER_TEMP", "AIR_TEMP", "CURRENTS", "SEICHE"]
REDES_EXCLUIDAS = {71, 72}          # nudos de propagación del modelo, no sensores
PAUSA = 0.15                        # segundos entre estaciones: no saturar el servicio
TOPE = 40

# nombreColumna de la API -> (campo publicado, etiqueta, unidad, decimales)
CAMPOS = {
    "hm0":   ("oleaje_hm0",   "Altura significativa del oleaje (Hm0)", "m", 2),
    "hmax":  ("oleaje_hmax",  "Altura máxima del oleaje", "m", 2),
    "tp":    ("oleaje_tp",    "Periodo de pico (Tp)", "s", 1),
    "tm02":  ("oleaje_tm",    "Periodo medio (Tm02)", "s", 1),
    "dmd":   ("oleaje_dir",   "Dirección de procedencia del oleaje", "º", 0),
    "vv_md": ("viento_vel",   "Velocidad del viento", "m/s", 1),
    "dv_md": ("viento_dir",   "Dirección de procedencia del viento", "º", 0),
    "ps":    ("presion",      "Presión atmosférica", "mb", 1),
    "ts":    ("temp_agua",    "Temperatura del agua", "ºC", 1),
    "ta":    ("temp_aire",    "Temperatura del aire", "ºC", 1),
    "vc_md": ("corriente_vel", "Velocidad de la corriente", "cm/s", 1),
    "dc_md": ("corriente_dir", "Dirección de procedencia de la corriente", "º", 0),
    "sa1":   ("salinidad",    "Salinidad", "psu", 2),
    "nivel": ("nivel_mar",    "Nivel del mar", "m", 3),
}
# Las columnas de oleaje llegan etiquetadas como AGITATION cuando el sensor está dentro del
# puerto (mareógrafo con sensor de agitación): mismo parámetro, otro emplazamiento.
ORIGEN_OLEAJE = {"WAVE": "oleaje (boya)", "AGITATION": "agitación (sensor en puerto)"}

PROPIETARIOS = {
    "puertos.es": "Puertos del Estado",
    "metoffice.gov.uk": "Met Office (Reino Unido)",
    "socib.eu": "SOCIB",
    "meteogalicia.es": "MeteoGalicia",
    "marine.ie": "Marine Institute (Irlanda)",
    "apba.es": "Autoridad Portuaria de la Bahía de Algeciras",
    "valenciaport.com": "Fundación Valenciaport",
    "hidrografico.pt": "Instituto Hidrográfico (Portugal)",
}
COLORES = {
    "Boya de oleaje": "#38bdf8", "Boya de oleaje (red exterior)": "#0ea5e9",
    "Mareógrafo": "#f59e0b", "Estación meteorológica": "#a3e635",
    "Correntómetro (ADCP)": "#22d3ee", "Mareógrafo (IGN)": "#d97706", "Estación IGN": "#c084fc",
    "Estación externa": "#94a3b8", "Radar HF (sistema)": "#fb7185",
    "Antena de radar HF": "#f43f5e",
}


def pide(ruta, cuerpo=None, metodo=None, intentos=2):
    """Una llamada JSON a la API de Portus; reintenta una vez tras 5 s."""
    metodo = metodo or ("POST" if cuerpo is not None else "GET")
    data = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(API + "/" + ruta.lstrip("/"), data=data, headers=CABECERAS,
                                 method=metodo)
    ultimo = None
    for i in range(intentos):
        try:
            with urllib.request.urlopen(req, timeout=TOPE) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, ValueError, TimeoutError) as e:
            ultimo = e
            if i + 1 < intentos:
                time.sleep(5)
    raise RuntimeError(f"Portus {ruta}: {ultimo}")


def propietario(url):
    for clave, nombre in PROPIETARIOS.items():
        if clave in (url or ""):
            return nombre
    return (url or "").replace("http://", "").replace("https://", "").strip("/") or "Sin declarar"


def tipo_de(s, antena=False):
    """Una familia por sitio físico; el orden resuelve las estaciones con varios sensores."""
    if antena:
        return "Antena de radar HF"
    red = s.get("redId")
    if red == 14:                               # mareógrafos y estaciones del IGN
        return "Mareógrafo (IGN)" if s.get("mareografo") else "Estación IGN"
    if s.get("mareografo"):
        return "Mareógrafo"
    if s.get("boya"):
        return "Boya de oleaje (red exterior)" if red == 2 else "Boya de oleaje"
    if s.get("adcp"):
        return "Correntómetro (ADCP)"
    if red == 6 or s.get("radar"):
        return "Radar HF (sistema)"
    if s.get("meteorologica"):
        return "Estación meteorológica"
    return "Estación externa"


def principal():
    estaciones = {}
    catalogos = 0
    for var in VARIABLES:
        try:
            lista = pide(f"estaciones/rt/{var}?locale=es")
        except RuntimeError as e:
            print(f"  ! catálogo {var}: {e}", file=sys.stderr)
            continue
        catalogos += 1
        for s in lista:
            if s.get("redId") in REDES_EXCLUIDAS:
                continue
            e = estaciones.setdefault(s["id"], {"s": s, "variables": []})
            if var not in e["variables"]:
                e["variables"].append(var)
    try:
        antenas = pide("antenas?locale=es")
    except RuntimeError as e:
        print(f"  ! antenas: {e}", file=sys.stderr)
        antenas = []

    ahora = datetime.datetime.now(datetime.timezone.utc)
    salida, con_dato, sin_dato, recientes = [], 0, 0, 0
    for sid, e in sorted(estaciones.items(), key=lambda kv: (kv[1]["s"]["nombre"], kv[0])):
        s, p = e["s"], e["variables"]
        props = {
            "id_portus": sid, "nombre": s["nombre"], "tipo": tipo_de(s),
            "red": s["red"].get("descripcion") or s["red"].get("nombre"),
            "red_nombre": s["red"].get("nombre"),
            "sensor": s.get("tipoSensor"), "modelo": s.get("modeloEstacion"),
            "propietario": propietario(s.get("urlPropietario")),
            "profundidad_m": s.get("altitudProfundidad"),
            "cadencia_min": s.get("cadencia"), "fecha_alta": (s.get("fechaAlta") or "")[:10],
            "estado_codigo": s.get("estado"), "incidencia": s.get("incidencia"),
            "variables": p, "ubicacion": s.get("ubicacion"),
            "ult_fecha": None, "dato_reciente": False,
        }
        try:
            d = pide(f"lastData/station/{sid}?locale=es", cuerpo=p)
            props["ult_fecha"] = (d.get("fecha") or "")[:16].replace(" ", "T") + "Z" if d.get("fecha") else None
            for x in d.get("datos", []):
                cmap = CAMPOS.get(x.get("nombreColumna"))
                if not cmap or x.get("valor") is None:
                    continue
                campo, _, _, dec = cmap
                if campo.startswith("oleaje_"):
                    # la boya (WAVE) manda sobre la agitación del puerto si la estación tiene ambas
                    if campo in props and props.get("oleaje_origen") == ORIGEN_OLEAJE["WAVE"]:
                        continue
                    props["oleaje_origen"] = ORIGEN_OLEAJE.get(x.get("variable"), "oleaje")
                try:
                    props[campo] = round(float(x["valor"]) / float(x.get("factor") or 1), dec)
                except (TypeError, ValueError, ZeroDivisionError):
                    continue
            time.sleep(PAUSA)
        except RuntimeError as ex:
            print(f"  ! último dato {sid} {s['nombre']}: {ex}", file=sys.stderr)
        if props["ult_fecha"]:
            con_dato += 1
            # «reciente» = menos de 24 h hasta el refresco. El código de estado de la API no basta:
            # hay estaciones con estado 0 y una incidencia abierta, y al revés.
            try:
                t = datetime.datetime.strptime(props["ult_fecha"], "%Y-%m-%dT%H:%MZ").replace(
                    tzinfo=datetime.timezone.utc)
                props["dato_reciente"] = (ahora - t).total_seconds() < 86400
                recientes += props["dato_reciente"]
            except ValueError:
                pass
        else:
            sin_dato += 1
        props["color"] = COLORES.get(props["tipo"], "#94a3b8")
        salida.append({"type": "Feature",
                       "geometry": {"type": "Point",
                                    "coordinates": [round(s["longitud"], 5), round(s["latitud"], 5)]},
                       "properties": props})

    for a in antenas:
        r = a.get("radar") or {}
        salida.append({"type": "Feature",
                       "geometry": {"type": "Point",
                                    "coordinates": [round(a["longitud"], 5), round(a["latitud"], 5)]},
                       "properties": {
                           "id_portus": a["id"], "nombre": a["nombre"], "tipo": "Antena de radar HF",
                           "red": "REDRAD", "red_nombre": "Radares HF",
                           "sensor": a.get("modeloAntena"), "modelo": a.get("modeloAntena"),
                           "propietario": "Puertos del Estado · TRADEHF · Instituto Hidrográfico (Portugal)",
                           "sistema_radar": r.get("nombre"), "dominio": r.get("dominio"),
                           "cadencia_min": None, "fecha_alta": (a.get("fechaAlta") or "")[:10],
                           "estado_codigo": a.get("estado_antena"),
                           "incidencia": a.get("descripcion_estado_antena"),
                           "variables": [], "ubicacion": a.get("ubicacion"), "comentarios": a.get("comentarios"),
                           "ult_fecha": None, "dato_reciente": False,
                           "color": COLORES["Antena de radar HF"],
                       }})
    salida.sort(key=lambda f: (f["properties"]["tipo"], f["properties"]["nombre"]))

    os.makedirs(DATOS, exist_ok=True)
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": salida}, fh,
                  ensure_ascii=False, separators=(",", ":"))

    por_tipo, por_red = {}, {}
    for f in salida:
        for dic, k in ((por_tipo, "tipo"), (por_red, "red")):
            v = f["properties"].get(k)
            dic[v] = dic.get(v, 0) + 1
    descargado = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    recibo = {
        "capa": "portus-estaciones",
        "titulo": "Estaciones oceanográficas en tiempo real (Portus · Puertos del Estado)",
        "fuente": "Puertos del Estado",
        "editor": "Puertos del Estado · Portus (redes REDCOS, REDEXT, REDMAR, REMPOR, REDRAD y externas)",
        "producto": "Catálogo de estaciones por variable + última observación por estación (API interna de Portus)",
        "url": API + "/estaciones/rt/WAVE?locale=es",
        "url_portal": PORTAL,
        "licencia": "Restringida · Puertos del Estado: uso para el propósito de la descarga, sin transferencia a terceros (FAQ de Portus)",
        "url_terminos": FAQ,
        "crs": "EPSG:4326 (WGS84 en origen)",
        "features": len(salida),
        "con_ultimo_dato": con_dato, "sin_ultimo_dato": sin_dato, "con_dato_de_hoy": recientes,
        "por_tipo": por_tipo, "por_red": por_red,
        "catalogos_leidos": catalogos,
        "descargado": descargado,
        "metodo": f"GET estaciones/rt/{{WAVE,SEA_LEVEL,AGITATION,WIND,SALINITY,AIR_PRESURE,WATER_TEMP,"
                  f"AIR_TEMP,CURRENTS,SEICHE}}?locale=es + GET antenas?locale=es + POST "
                  f"lastData/station/{{id}}?locale=es por estación ({len(estaciones)} llamadas, "
                  f"{PAUSA} s de pausa); valores = valor/factor de la API",
        "nota": "Los valores publicados son la ÚLTIMA observación disponible en el momento del "
                "refresco, no una serie. Las estaciones con incidencia se publican igual, marcadas "
                "con `incidencia`; `dato_reciente` dice si el último valor es de menos de 24 h. Se excluyen los 58 nudos de propagación del "
                "modelo (redes 71/72) y los 916 puntos de predicción Nivmar: no son sensores.",
        "fichero": os.path.basename(SALIDA),
    }
    with open(RECIBO, "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)

    # --- imagen satelital SST (STERNA/INTA): solo el estado; las teselas las sirve Portus
    try:
        t = pide("mapTileResources/portus?idOperativa=satellite&idVariable=SST")[0]
        f_ult, f_prim = t["strLastDate"], t["strFirstDate"]
        sst = {
            "capa": "portus-sst",
            "fecha_api": f_ult,
            "fecha": f"{f_ult[:4]}-{f_ult[4:6]}-{f_ult[6:8]}T{f_ult[8:10]}:00:00Z",
            "primera_fecha": f"{f_prim[:4]}-{f_prim[4:6]}-{f_prim[6:8]}",
            "horas_paso": t.get("numStep"), "dias_serie": t.get("numGap"),
            "plantilla": "https://portus.puertos.es/Portus/" + t["url"] + "{fecha}/"
                         + t["urlIso"] + "//{z}/{x}/{y}.png",
            "tms": True, "zoom_min": t["zoomMin"], "zoom_max": t["zoomMax"],
            "limites": [t["limS"], t["limW"], t["limN"], t["limE"]],
            "leyenda": t["urlPaleta"], "dominio": t["idDominio"],
            "descargado": descargado,
        }
    except (RuntimeError, KeyError, IndexError) as e:
        print(f"  ! SST: {e}", file=sys.stderr)
        sst = None
    if sst:
        with open(SALIDA_SST, "w", encoding="utf-8") as fh:
            json.dump(sst, fh, ensure_ascii=False, indent=1)
        recibo_sst = {
            "capa": "portus-sst", "titulo": "Temperatura superficial del mar · satélite (STERNA · Puertos del Estado)",
            "fuente": "Puertos del Estado", "editor": "Puertos del Estado · INTA (producto STERNA de SST satelital)",
            "producto": "Imagen SST del dominio IBI servida por teselas TMS (zoom 3-9)",
            "url": "https://portus.puertos.es/portussvr/api/mapTileResources/portus?idOperativa=satellite&idVariable=SST",
            "url_portal": PORTAL, "url_leyenda": sst["leyenda"],
            "licencia": "Restringida · Puertos del Estado: uso para el propósito de la descarga, sin transferencia a terceros (FAQ de Portus)",
            "url_terminos": FAQ,
            "features": 0, "fecha_dato": sst["fecha"], "descargado": descargado,
            "metodo": "Las teselas NO se copian al repo: el visor las pide a portus.puertos.es al encender la capa",
            "nota": "Imagen con retardo de 1 día (serie diaria). Sin ficha por punto: la serie SST por "
                    "estación del Banco de Datos se pide por formulario.",
            "fichero": os.path.basename(SALIDA_SST), "es_imagen": True,
        }
        with open(RECIBO_SST, "w", encoding="utf-8") as fh:
            json.dump(recibo_sst, fh, ensure_ascii=False, indent=1)

    print(f"  → {len(salida)} estaciones · {con_dato} con último dato ({recientes} de hoy) · {sin_dato} sin dato · "
          f"{os.path.getsize(SALIDA) / 1024:,.0f} kB")
    print(f"  tipos: {por_tipo}")
    print(f"  redes: {por_red}")
    if sst:
        print(f"  → SST imagen {sst['fecha']} · teselas {sst['zoom_min']}-{sst['zoom_max']}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
