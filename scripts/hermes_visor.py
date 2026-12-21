# -*- coding: utf-8 -*-
"""Visor Hermes del MITMA, entero: las capas que faltaban en OpenInfraES, vector donde cabe y
teselas donde no.

Hermes (mapas.fomento.gob.es/arcgis[/arcgis3]/rest/services/Hermes/<servicio>/MapServer/<capa>)
publica ~440 capas hoja, pero son unas 130 temáticas repetidas en cuatro copias (arcgis, arcgis3,
`_3B`, `_2`). Este script trabaja sobre las temáticas, una vez, y aplica una regla medida:

* **vector** (GeoJSON en `datos/hermes/`, ficha por objeto): hasta 8 MB y 20.000 objetos. Los
  servicios sin paginación se parten por caja hasta que cada caja entra en `maxRecordCount`.
* **teselas** (imagen `export` + `identify` en el clic, sin fichero propio): lo que pesa 70-90 MB
  como vector (IMD por tramo, titularidad, tipo de vía...), lo que no admite `query`, y los
  accidentes viarios (20.788 puntos). El visor las pinta con `servicioArcgis`.

Lo que NO se baja: las copias duplicadas (`_3B`, `_2`, arcgis3 cuando arcgis ya sirve la misma
capa), lo que ya estaba en el visor por `hermes.py` (RCE, puertos de interés general, terminales
portuarias/aeroportuarias, GNL, pistas) y lo que tiene fuente propia en el visor (puntos de recarga,
núcleos de población de la DANA).

Uso:
    python scripts/hermes_visor.py            # baja vectores, comprueba teselas, escribe el recibo
    python scripts/hermes_visor.py --capas    # imprime el bloque JS para CAPAS en index.html
    python scripts/hermes_visor.py --solo a,b  # sólo esas capas
"""
import datetime
import json
import os
import sys
import time
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(RAIZ, "datos", "hermes")
RECIBO = os.path.join(DEST, "_recibo_hermes_visor.json")
BASE = "https://mapas.fomento.gob.es/%s/rest/services/Hermes/%s/MapServer/%d"
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)"}
FUENTE = "Visor Hermes — MITMA (mapas.fomento.gob.es)"
LICENCIA = "CC-BY-4.0 (scne.es)"
ESPAÑA = (-9.5, 35.8, 4.5, 43.9)
MAX_VECTOR_MB, MAX_VECTOR_N = 8.0, 20000
BASURA = ("objectid", "fid", "shape", "objectid_1", "globalid", "shape_length", "shape_area")

# (id, subgrupo, etiqueta, host, servicio, capa, modo)  modo: vector | teselas | auto
A, A3 = "arcgis", "arcgis3"
AERO, PUERTOS, INTER = "0__AEROPUERTOS", "0__PUERTOS", "0__TERMINALES_INTERMODALES"
CAR, USO, COMB = "HERMES_CARRETERAS", "3__USO_DE_LA_RED", "7__COMBUSTIBLES_ALTERNATIVOS"
AFIR, DANA, F5 = "AFIR_LIGEROS", "ESPECIAL_DANA", "F5_INTEROP_FFCC_Y_DESPLIEGUE_ERTMS"
TEN = "NEW_RED_TRANSEUROPEA_DE_TRANSPORTE__TEN_T_2024"
RNFA, CEF, GAUS, PERN = "PROPUESTA_NUEVO_REGLAMENTO_simb_CE", "PROYECTOS_CEF", "zonificacion_gaus", "Pernocactiones_Nommon"
FFCC, SEG, USO3 = "0_FERROCARRILES", "5_SEGURIDAD", "3_USO_DE_LA_RED"
COMB3, PLAN, INST, VN = "7_COMBUSTIBLES_ALTERNATIVOS", "8_ACTUACIONES_PLANIFICADAS", "2_INSTALACIONES_Y_SERVICIOS", "0_VÍAS_NAVEGABLES"
VIARIA, TRAFICO, PEAJES, SEGURIDAD = "Infraestructura viaria", "Tráfico y movilidad viaria", "Peajes y restricciones", "Seguridad vial"
INVERSION, AEREO, MARITIMO, NAV = "Inversión y conservación viaria", "Transporte aéreo", "Transporte marítimo", "Vías navegables"
FERR, TENSG, ENERGIA, LOGISTICA = "Transporte ferroviario", "Red TEN-T y corredores", "Energía para la movilidad", "Mercancías y logística"
CAPAS = [
    # --- red viaria: quién es el titular y cómo es la vía (las 7 vistas de la misma línea pesan 60-90 MB) ---
    ("hermes-titularidad", VIARIA, "Titularidad de la red de carreteras del Estado", A, CAR, 90, "teselas"),
    ("hermes-concesionada", VIARIA, "Red concesionada o con cesión de gestión", A, CAR, 92, "teselas"),
    ("hermes-gestion-directa", VIARIA, "Red de gestión directa y conservación contratada", A, CAR, 118, "teselas"),
    ("hermes-catalogo", VIARIA, "Catálogo de carreteras en servicio", A, CAR, 88, "teselas"),
    ("hermes-tipo-via", VIARIA, "Tipo de vía", A, CAR, 94, "teselas"),
    ("hermes-carriles", VIARIA, "Número de carriles prevalente", A, CAR, 119, "teselas"),
    ("hermes-tubos-tuneles", VIARIA, "Túneles: tubos", A, CAR, 96, "teselas"),
    ("hermes-provincia", VIARIA, "Provincia", A, CAR, 91, "teselas"),
    ("hermes-entorno", VIARIA, "Entorno (urbano / interurbano)", A, CAR, 93, "teselas"),
    # --- uso de la red: aforos, IMD y velocidad ---
    ("hermes-aforos", TRAFICO, "Estaciones de aforo", A, CAR, 151, "teselas"),
    ("hermes-imd-estacion-total", TRAFICO, "IMD total por estación de aforo", A, CAR, 195, "teselas"),
    ("hermes-imd-estacion-ligeros", TRAFICO, "IMD ligeros por estación de aforo", A, CAR, 196, "teselas"),
    ("hermes-imd-estacion-pesados", TRAFICO, "IMD pesados por estación de aforo", A, CAR, 197, "teselas"),
    ("hermes-imd-tramo-total", TRAFICO, "IMD total por tramo (año vigente)", A, CAR, 198, "teselas"),
    ("hermes-imd-tramo-asc", TRAFICO, "IMD ascendente por tramo (% del total)", A, CAR, 199, "teselas"),
    ("hermes-imd-tramo-desc", TRAFICO, "IMD descendente por tramo (% del total)", A, CAR, 200, "teselas"),
    ("hermes-imd-tramo-tipo", TRAFICO, "IMD por tipo de vehículo por tramo", A, CAR, 201, "teselas"),
    ("hermes-imd-tramo-coches", TRAFICO, "IMD coches por tramo", A, CAR, 202, "teselas"),
    ("hermes-pct-pesados", TRAFICO, "Porcentaje de IMD pesados por tramo", A, CAR, 203, "teselas"),
    ("hermes-velocidad-global", TRAFICO, "Velocidad media global", A, CAR, 192, "teselas"),
    ("hermes-velocidad-ligeros", TRAFICO, "Velocidad media ligeros", A, CAR, 193, "teselas"),
    ("hermes-velocidad-pesados", TRAFICO, "Velocidad media pesados", A, CAR, 194, "teselas"),
    ("hermes-estaciones-servicio", TRAFICO, "Estaciones de servicio de la red estatal", A, CAR, 152, "teselas"),
    ("hermes-aesp", TRAFICO, "Estacionamientos seguros y protegidos (AESP) para camiones", A, CAR, 153, "teselas"),
    # --- peajes y restricciones ---
    ("hermes-peaje-ligeros", PEAJES, "Tarifa de peaje ligeros (pago por uso)", A, CAR, 262, "teselas"),
    ("hermes-peaje-pesados", PEAJES, "Tarifa de peaje pesados (pago por uso)", A, CAR, 263, "teselas"),
    ("hermes-canon-disponibilidad", PEAJES, "Canon mensual de la concesión (pago por disponibilidad)", A, CAR, 264, "teselas"),
    ("hermes-restriccion-galibo", PEAJES, "Restricciones por gálibo", A, CAR, 216, "teselas"),
    ("hermes-restriccion-ancho", PEAJES, "Restricciones por ancho", A, CAR, 217, "teselas"),
    ("hermes-restriccion-masa", PEAJES, "Restricciones por masa", A, CAR, 218, "teselas"),
    ("hermes-restriccion-longitud", PEAJES, "Restricciones por longitud", A, CAR, 219, "teselas"),
    ("hermes-restriccion-otros", PEAJES, "Restricciones por otros motivos", A, CAR, 220, "teselas"),
    # --- seguridad vial ---
    ("hermes-accidentes-viarios", SEGURIDAD, "Accidentes viarios en la red estatal (con víctimas)", A, CAR, 223, "teselas"),
    ("hermes-tca", SEGURIDAD, "Tramos de concentración de accidentes (TCA)", A, CAR, 224, "vector"),
    ("hermes-tapm", SEGURIDAD, "Tramos de alto potencial de mejora (TAPM)", A, CAR, 225, "vector"),
    ("hermes-actuaciones-sv", SEGURIDAD, "Actuaciones de mejora de la seguridad vial previstas", A, CAR, 303, "vector"),
    # --- inversión, conservación y obras ---
    ("hermes-inversion-cef", INVERSION, "Inversión financiada con CEF", A, CAR, 238, "teselas"),
    ("hermes-inversion-mensual", INVERSION, "Inversión mensual por modos", A, CAR, 241, "vector"),
    ("hermes-inversion-conservacion", INVERSION, "Inversión en conservación estatal", A, CAR, 253, "teselas"),
    ("hermes-inversion-conservacion-ccaa", INVERSION, "Inversión en conservación por comunidad", A, CAR, 254, "teselas"),
    ("hermes-inversion-conservacion-provincia", INVERSION, "Inversión en conservación por provincia", A, CAR, 255, "teselas"),
    ("hermes-coste-conservacion-tramo", INVERSION, "Coste anual de conservación por tramo (m€/km)", A, CAR, 257, "teselas"),
    ("hermes-coste-conservacion-sector", INVERSION, "Coste anual de conservación por sector (m€/km)", A, CAR, 258, "teselas"),
    ("hermes-inversion-concesionario", INVERSION, "Inversión por concesionario", A, CAR, 260, "teselas"),
    ("hermes-inversion-concesion", INVERSION, "Inversión por concesión", A, CAR, 261, "teselas"),
    ("hermes-actuaciones-cef-atlantico", INVERSION, "Actuaciones CEF en el corredor Atlántico", A, CAR, 282, "teselas"),
    ("hermes-actuaciones-cef-mediterraneo", INVERSION, "Actuaciones CEF en el corredor Mediterráneo", A, CAR, 283, "teselas"),
    ("hermes-obras-curso", INVERSION, "Obras en curso", A, CAR, 286, "vector"),
    ("hermes-obras-proyectos", INVERSION, "Obras, proyectos y planificación", A, CAR, 305, "teselas"),
    # --- aéreo ---
    ("hermes-superficies-aeroportuarias", AEREO, "Superficies aeroportuarias", A, AERO, 3, "auto"),
    ("hermes-trafico-aeronaves", AEREO, "Tráfico de aeronaves por aeropuerto (anual)", A, USO, 463, "vector"),
    ("hermes-trafico-pasajeros", AEREO, "Tráfico de pasajeros por aeropuerto (anual)", A, USO, 465, "vector"),
    ("hermes-trafico-mercancias-aereas", AEREO, "Tráfico de mercancías por aeropuerto (kg/año)", A, USO, 464, "vector"),
    ("hermes-prevista-mercancias", AEREO, "Evolución prevista del tráfico de mercancías 2022-2026 (%)", A, USO, 174, "vector"),
    ("hermes-prevista-operaciones", AEREO, "Evolución prevista de operaciones 2022-2026 (%)", A, USO, 175, "vector"),
    ("hermes-prevista-pasajeros", AEREO, "Evolución prevista del tráfico de pasajeros 2022-2026 (%)", A, USO, 176, "vector"),
    ("hermes-aerodromo-atc", AEREO, "Aeródromos con ATC en horario", A3, INST, 132, "vector"),
    ("hermes-aerodromo-afis", AEREO, "Aeródromos con servicio AFIS", A3, INST, 133, "vector"),
    ("hermes-aerodromo-twr", AEREO, "Aeródromos con control de aeródromo (TWR)", A3, INST, 134, "vector"),
    ("hermes-aerodromo-app", AEREO, "Aeródromos con control de aproximación (APP)", A3, INST, 135, "vector"),
    ("hermes-aeropuerto-pca", AEREO, "Aeropuertos con suministro de aire acondicionado (PCA)", A3, INST, 685, "vector"),
    ("hermes-aeropuertos-saf", AEREO, "Aeropuertos con combustible sostenible (SAF)", A3, COMB3, 269, "vector"),
    # --- marítimo ---
    ("hermes-autoridades-portuarias", MARITIMO, "Autoridades portuarias", A, PUERTOS, 0, "teselas"),
    ("hermes-darsenas", MARITIMO, "Instalaciones y dársenas", A, PUERTOS, 2, "vector"),
    ("hermes-superficies-portuarias", MARITIMO, "Superficies portuarias (zona de servicio)", A, PUERTOS, 4, "teselas"),
    ("hermes-zona-aguas-i", MARITIMO, "Zona de aguas I", A, PUERTOS, 5, "teselas"),
    ("hermes-zona-aguas-ii", MARITIMO, "Zona de aguas II", A, PUERTOS, 6, "teselas"),
    ("hermes-vts", MARITIMO, "Servicio de tráfico de buques (VTS)", A3, INST, 139, "teselas"),
    ("hermes-licencias-puertos", MARITIMO, "Licencias abiertas al uso general en puertos", A3, INST, 137, "vector"),
    ("hermes-mercancias-manipuladas", MARITIMO, "Mercancías manipuladas por puerto de interés general (t/año)", A, USO, 181, "teselas"),
    ("hermes-contenedores-teu", MARITIMO, "Contenedores manipulados por puerto de interés general (TEU/año)", A, USO, 186, "teselas"),
    ("hermes-buques-escala", MARITIMO, "Buques que hacen escala por puerto de interés general (año)", A, USO, 190, "teselas"),
    ("hermes-puertos-gnl", MARITIMO, "Puertos con licencia de suministro de GNL", A3, COMB3, 271, "vector"),
    # --- vías navegables ---
    ("hermes-vias-navegables", NAV, "Vías navegables interiores", A3, VN, 0, "vector"),
    ("hermes-ris", NAV, "Sistema de navegación fluvial (RIS)", A3, USO3, 2, "vector"),
    ("hermes-navegabilidad", NAV, "Navegabilidad (porcentaje)", A3, USO3, 1, "vector"),
    ("hermes-calado", NAV, "Días bajo calado objetivo", A3, USO3, 1216, "vector"),
    # --- ferroviario ---
    ("hermes-ferrocarriles", FERR, "Red ferroviaria (visor Hermes)", A3, FFCC, 20, "auto"),
    ("hermes-ertms-version", FERR, "ERTMS: versión base", A, F5, 1, "teselas"),
    ("hermes-ertms-nivel", FERR, "ERTMS: nivel", A, F5, 2, "teselas"),
    ("hermes-electrificado", FERR, "Ferrocarril electrificado", A, F5, 3, "teselas"),
    ("hermes-carga-eje", FERR, "Carga máxima por eje y longitud", A, F5, 4, "teselas"),
    ("hermes-velocidad-mercancias-ff", FERR, "Velocidad máxima de mercancías", A, F5, 5, "teselas"),
    ("hermes-longitud-basica", FERR, "Longitud máxima básica de mercancías", A, F5, 6, "teselas"),
    ("hermes-longitud-especial", FERR, "Longitud máxima especial de mercancías", A, F5, 7, "teselas"),
    ("hermes-ertms-reglamento", FERR, "Despliegue del ERTMS según Reglamento 2017/6", A, F5, 10, "teselas"),
    ("hermes-ertms-prevision-n2", FERR, "Previsión de despliegue de ERTMS N2", A, F5, 11, "teselas"),
    ("hermes-ertms-prevision-n1", FERR, "Previsión de despliegue de ERTMS N1", A, F5, 12, "teselas"),
    ("hermes-nucleos-cercanias", FERR, "Núcleos de cercanías", A3, INST, 155, "auto"),
    ("hermes-conexion-ffcc", FERR, "Tipo de conexión de las terminales al ferrocarril", A3, INST, 1149, "vector"),
    ("hermes-terminales-ferroviarias", FERR, "Terminales ferroviarias de mercancías", A, INTER, 2, "vector"),
    ("hermes-terminales-viajeros", "Intermodal", "Terminales intermodales de viajeros", A, INTER, 0, "vector"),
    ("hermes-ff-actuaciones", FERR, "Ferrocarriles con actuaciones planificadas", A3, PLAN, 537, "auto"),
    # --- TEN-T y corredores ---
    ("hermes-tent-aeropuertos", TENSG, "Red TEN-T 2024: aeropuertos", A, TEN, 1, "auto"),
    ("hermes-tent-puertos", TENSG, "Red TEN-T 2024: puertos", A, TEN, 2, "auto"),
    ("hermes-tent-terminales", TENSG, "Red TEN-T 2024: terminales ferroviarias", A, TEN, 3, "auto"),
    ("hermes-tent-nodos", TENSG, "Red TEN-T 2024: nodos urbanos", A, TEN, 4, "auto"),
    ("hermes-tent-carreteras", TENSG, "Red TEN-T 2024: carreteras", A, TEN, 5, "auto"),
    ("hermes-tent-ff-pasajeros", TENSG, "Red TEN-T 2024: ferrocarril de pasajeros", A, TEN, 6, "auto"),
    ("hermes-tent-ff-mercancias", TENSG, "Red TEN-T 2024: ferrocarril de mercancías", A, TEN, 7, "auto"),
    ("hermes-tent-navegables", TENSG, "Red TEN-T 2024: vías navegables", A, TEN, 8, "auto"),
    ("hermes-rnfa-viajeros-basica", TENSG, "RNFA (propuesta de reglamento): viajeros, red básica", A, RNFA, 93, "auto"),
    ("hermes-rnfa-viajeros-ampliada", TENSG, "RNFA (propuesta): viajeros, red básica ampliada", A, RNFA, 94, "auto"),
    ("hermes-rnfa-viajeros-global", TENSG, "RNFA (propuesta): viajeros, red global", A, RNFA, 95, "auto"),
    ("hermes-chinchilla-murcia", TENSG, "Chinchilla-Murcia", A, RNFA, 96, "auto"),
    ("hermes-rnfa-mercancias-basica", TENSG, "RNFA (propuesta): mercancías, red básica", A, RNFA, 89, "auto"),
    ("hermes-rnfa-mercancias-ampliada", TENSG, "RNFA (propuesta): mercancías, red básica ampliada", A, RNFA, 90, "auto"),
    ("hermes-rnfa-mercancias-global", TENSG, "RNFA (propuesta): mercancías, red global", A, RNFA, 91, "auto"),
    ("hermes-proyectos-cef", TENSG, "Proyectos cofinanciados con CEF", A, CEF, 532, "vector"),
    ("hermes-proyectos-cef-atlantico", TENSG, "Proyectos CEF en el corredor Atlántico", A, CEF, 533, "vector"),
    ("hermes-proyectos-cef-mediterraneo", TENSG, "Proyectos CEF en el corredor Mediterráneo", A, CEF, 534, "vector"),
    ("hermes-proyectos-cef-fuera", TENSG, "Proyectos CEF fuera de corredores", A, CEF, 531, "vector"),
    ("hermes-carreteras-actuaciones", TENSG, "Carreteras con actuaciones planificadas", A3, PLAN, 536, "vector"),
    ("hermes-proyectos-atlantico", TENSG, "Proyectos del corredor Atlántico", A3, PLAN, 291, "vector"),
    ("hermes-proyectos-mediterraneo", TENSG, "Proyectos del corredor Mediterráneo", A3, PLAN, 292, "vector"),
    # --- energía para la movilidad ---
    ("hermes-estaciones-alternativos", ENERGIA, "Estaciones de servicio con combustibles alternativos (bioetanol, biodiésel, GNC, GLP)", A, COMB, 449, "auto"),
    ("hermes-afir-h26-tramos", ENERGIA, "Corredor AFIR H26: tramos de carga para ligeros", A, AFIR, 3, "vector"),
    ("hermes-afir-h28-basica-tramos", ENERGIA, "Corredor AFIR H28: tramos, red básica", A, AFIR, 7, "vector"),
    ("hermes-afir-h28-global-tramos", ENERGIA, "Corredor AFIR H28: tramos, red global", A, AFIR, 9, "vector"),
    ("hermes-afir-h31-global-tramos", ENERGIA, "Corredor AFIR H31: tramos, red global", A, AFIR, 14, "vector"),
    ("hermes-afir-h36-global-tramos", ENERGIA, "Corredor AFIR H36: tramos, red global", A, AFIR, 17, "vector"),
    ("hermes-afir-puntos", ENERGIA, "Corredores AFIR: puntos de recarga para ligeros (H26, H28, H31, H36)", A, AFIR, 10, "auto"),
    # --- mercancías y logística ---
    ("hermes-gaus", LOGISTICA, "Zonificación GAUS (grandes áreas urbanas)", A, GAUS, 138, "vector"),
    ("hermes-pernoctaciones", LOGISTICA, "Pernoctaciones de camiones (16 de octubre)", A, PERN, 159, "auto"),
    ("hermes-pernoctaciones-verano", LOGISTICA, "Pernoctaciones de camiones (27 de agosto)", A, PERN, 155, "auto"),
    ("hermes-pernoctaciones-nadie", LOGISTICA, "Pernoctaciones de camiones: zonas sin pernoctación (27 de agosto)", A, PERN, 161, "vector"),
    ("hermes-pernoctaciones-menos10", LOGISTICA, "Pernoctaciones de camiones: menos de 10 (27 de agosto)", A, PERN, 160, "vector"),
    # --- DANA de octubre de 2024 (foto del estado de la red) ---
    ("dana-ferrocarriles", "DANA octubre 2024", "DANA 2024: ferrocarriles afectados", A, DANA, 3, "teselas"),
    ("dana-tramos-cortados", "DANA octubre 2024", "DANA 2024: tramos de carretera cortados", A, DANA, 8, "vector"),
    ("dana-redes", "DANA octubre 2024", "DANA 2024: redes de transporte", A, DANA, 9, "teselas"),
    ("dana-paradas-cercanias", "DANA octubre 2024", "DANA 2024: paradas de Cercanías", A, DANA, 6, "vector"),
    ("dana-servicios-sustitutivos", "DANA octubre 2024", "DANA 2024: servicios sustitutivos", A, DANA, 4, "vector"),
    ("dana-viajes", "DANA octubre 2024", "DANA 2024: viajes principales entre municipios afectados", A, DANA, 2, "vector"),
    ("dana-variacion", "DANA octubre 2024", "DANA 2024: variación 29-30 de octubre", A, DANA, 15, "vector"),
    ("dana-diferencia", "DANA octubre 2024", "DANA 2024: diferencia 29-30 de octubre", A, DANA, 16, "vector"),
]


def get(url, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def servicio(host, srv):
    return "https://mapas.fomento.gob.es/%s/rest/services/Hermes/%s/MapServer" % (host, urllib.parse.quote(srv))


def url(host, srv, lid, **params):
    p = {"f": "json"}
    p.update(params)
    return servicio(host, srv) + "/%d/query?%s" % (lid, urllib.parse.urlencode(p))


def cuenta(host, srv, lid, bbox=None):
    k = {"where": "1=1", "returnCountOnly": "true"}
    if bbox:
        k.update({"geometry": ",".join(str(v) for v in bbox), "geometryType": "esriGeometryEnvelope", "inSR": "4326"})
    try:
        d = get(url(host, srv, lid, **k), 60)
        return d.get("count") if "error" not in d else None
    except Exception:
        return None


def pagina(host, srv, lid, offset=None, bbox=None, mao=None, n=None):
    k = {"where": "1=1", "outFields": "*", "returnGeometry": "true", "outSR": "4326", "f": "geojson"}
    # Los servicios sin paginación rechazan resultRecordCount: se pide sin límite y respetan maxRecordCount.
    if n:
        k["resultRecordCount"] = n
    if offset:
        k["resultOffset"] = offset
    if bbox:
        k.update({"geometry": ",".join(str(v) for v in bbox), "geometryType": "esriGeometryEnvelope", "inSR": "4326"})
    if mao:
        k["maxAllowableOffset"] = mao
    return get(url(host, srv, lid, **k))


def limpiar(props):
    return {k: v for k, v in props.items() if v is not None and not k.lower().startswith(BASURA)}


def bajar_caja(host, srv, lid, bbox, mao, trozos=1):
    """Sin paginación: se parte la caja hasta que cada trozo entra en maxRecordCount."""
    d = pagina(host, srv, lid, bbox=bbox, mao=mao)
    if "error" in d:
        raise RuntimeError(d["error"].get("message", "error ArcGIS"))
    fs = d.get("features", [])
    if len(fs) < 2000 or trozos >= 256:
        return fs
    w, s, e, n_ = bbox
    mx, my = (w + e) / 2, (s + n_) / 2
    salida = []
    for caja in ((w, s, mx, my), (mx, s, e, my), (w, my, mx, n_), (mx, my, e, n_)):
        if (cuenta(host, srv, lid, caja) or 0) == 0:
            continue
        salida.extend(bajar_caja(host, srv, lid, caja, mao, trozos * 4))
        time.sleep(0.2)
    return salida


def bajar(host, srv, lid, geom, total, mao=None):
    """Devuelve (features, cómo). Simplifica líneas y polígonos si la capa es pesada."""
    if mao is None:
        mao = 0.0002 if geom in ("Polyline", "Polygon") else None  # ≈ 20 m: suficiente a escala de visor
    try:
        d = pagina(host, srv, lid, mao=mao, n=1000)
    except Exception as e:
        raise RuntimeError(str(e)[:80])
    if "error" in d and "Pagination" not in d["error"].get("message", ""):
        raise RuntimeError(d["error"].get("message", "error ArcGIS"))
    if "error" in d:  # sin paginación: por caja
        return bajar_caja(host, srv, lid, ESPAÑA, mao), "partida por caja, simplificada a 20 m" if mao else "partida por caja"
    feats = list(d.get("features", []))
    while len(d.get("features", [])) == 1000 and len(feats) < 60000:
        d = pagina(host, srv, lid, offset=len(feats), mao=mao, n=1000)
        if "error" in d:
            break
        feats.extend(d.get("features", []))
        time.sleep(0.2)
    return feats, ("paginada, simplificada a 20 m" if mao else "paginada")


def tesela_ok(host, srv, lid):
    u = servicio(host, srv) + "/export?" + urllib.parse.urlencode({
        "bbox": ",".join(str(v) for v in ESPAÑA), "bboxSR": "4326", "imageSR": "3857", "size": "400,300",
        "format": "png24", "transparent": "true", "layers": "show:%d" % lid, "f": "image"})
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
            return r.headers.get("Content-Type", "").startswith("image/")
    except Exception:
        return False


def main(solo=None):
    os.makedirs(DEST, exist_ok=True)
    recibo = {"fuente": FUENTE, "licencia": LICENCIA, "descargado": datetime.date.today().isoformat(),
              "servicio": "https://mapas.fomento.gob.es/arcgis/rest/services/Hermes", "capas": [], "teselas": []}
    for cid, subgrupo, label, host, srv, lid, modo in CAPAS:
        if solo and cid not in solo:
            continue
        base = servicio(host, srv)
        try:
            meta = get(base + "/%d?f=json" % lid, 60)
        except Exception as e:
            print("  %-34s ERROR servicio (%s)" % (cid, str(e)[:50]))
            continue
        geom = (meta.get("geometryType") or "").replace("esriGeometry", "")
        total = cuenta(host, srv, lid)
        if modo == "auto":
            modo = "vector" if geom and total and total <= MAX_VECTOR_N else "teselas"
        if modo == "vector":
            try:
                feats, como = bajar(host, srv, lid, geom, total)
            except Exception as e:
                print("  %-34s vector falla (%s) → teselas" % (cid, str(e)[:50]))
                modo = "teselas"
            else:
                feats = [{"type": "Feature", "geometry": f["geometry"], "properties": limpiar(f["properties"])}
                         for f in feats if f.get("geometry")]
                txt = json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":"))
                mb = len(txt.encode("utf-8")) / 1e6
                if mb > MAX_VECTOR_MB and geom == "Polygon":
                    # Polígonos muy detallados (GAUS, pernoctaciones): a 100 m sigue siendo legible en el visor.
                    feats, como = bajar(host, srv, lid, geom, total, mao=0.001)
                    feats = [{"type": "Feature", "geometry": f["geometry"], "properties": limpiar(f["properties"])}
                             for f in feats if f.get("geometry")]
                    txt = json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":"))
                    mb = len(txt.encode("utf-8")) / 1e6
                if mb > MAX_VECTOR_MB:
                    print("  %-34s vector pesa %.1f MB (%d objetos) → teselas" % (cid, mb, len(feats)))
                    modo = "teselas"
                else:
                    with open(os.path.join(DEST, cid + ".geojson"), "w", encoding="utf-8") as fh:
                        fh.write(txt)
                    recibo["capas"].append({"id": cid, "descripcion": label, "subgrupo": subgrupo, "servicio": base,
                                            "layer": lid, "geometryType": geom or meta.get("geometryType"),
                                            "features": len(feats), "bytes": int(mb * 1e6), "como": como,
                                            "url": base + "/%d" % lid})
                    print("  %-34s VECTOR %6d objs %5.1f MB  %s" % (cid, len(feats), mb, como))
        if modo == "teselas":
            ok = tesela_ok(host, srv, lid)
            recibo["teselas"].append({"id": cid, "descripcion": label, "subgrupo": subgrupo, "servicio": base, "layer": lid,
                                      "features": total, "export": ok, "url": base + "/%d" % lid})
            print("  %-34s TESELAS %6s objs  export=%s" % (cid, total, "ok" if ok else "FALLO"))
    if solo:
        prev = json.load(open(RECIBO, encoding="utf-8")) if os.path.exists(RECIBO) else {"capas": [], "teselas": []}
        ids = set(solo)
        recibo["capas"] = [c for c in prev["capas"] if c["id"] not in ids] + recibo["capas"]
        recibo["teselas"] = [c for c in prev["teselas"] if c["id"] not in ids] + recibo["teselas"]
    with open(RECIBO, "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    print("\nrecibo: datos/hermes/_recibo_hermes_visor.json  (%d vector, %d teselas)"
          % (len(recibo["capas"]), len(recibo["teselas"])))
    return 0


def capas_js():
    """Bloque para CAPAS en index.html, a partir del recibo (modo medido) y la tabla (etiquetas)."""
    recibo = json.load(open(RECIBO, encoding="utf-8"))
    tipo = {"Point": "punto", "Polyline": "linea", "Polygon": "poligono"}
    modo = {c["id"]: ("vector", c) for c in recibo["capas"]}
    modo.update({c["id"]: ("teselas", c) for c in recibo["teselas"]})
    color = {VIARIA: "#9333ea", TRAFICO: "#2563eb", PEAJES: "#b45309", SEGURIDAD: "#dc2626", INVERSION: "#0d9488",
             AEREO: "#0284c7", MARITIMO: "#1e40af", NAV: "#0e7490", FERR: "#4b5563", TENSG: "#7c3aed",
             ENERGIA: "#16a34a", LOGISTICA: "#a16207", "Intermodal": "#0891b2", "DANA octubre 2024": "#e11d48"}
    out = ["  /* --- Visor Hermes del MITMA, entero (scripts/hermes_visor.py): las capas que faltaban. Las de líneas", 
           "     y puntos van como GeoJSON con ficha (datos/hermes/); lo que pesa 70-90 MB como vector o no admite", 
           "     query va como imagen por teselas `export` + `identify` (servicioArcgis). Las copias _3B/_2/arcgis3", 
           "     de un mismo servicio no se duplican. --- */"]
    for cid, subgrupo, label, host, srv, lid, _ in CAPAS:
        if cid not in modo:
            continue
        m, r = modo[cid]
        if m == "vector":
            out.append('  { id:"%s", grupo:"Transporte",subgrupo:"%s", label:"%s", tipo:"%s", on:false, color:"%s", fichero:"datos/hermes/%s.geojson", radio:4.5,'
                       % (cid, subgrupo, label, tipo.get(r.get("geometryType"), "punto"), color.get(subgrupo, "#334155"), cid))
            out.append('    nota:"%s. Fuente: visor Hermes del MITMA (%s)." },'
                       % ("%d objetos con ficha" % r["features"], r["servicio"].split("/Hermes/")[1].split("/MapServer")[0].replace("%C3%8D", "Í")))
        else:
            # Éstas tardan 60-70 s en pintar toda España (8.000 polígonos): sólo se piden desde zoom 9.
            zmin = {"hermes-pernoctaciones": 9, "hermes-pernoctaciones-verano": 9}.get(cid)
            out.append('  { id:"%s", grupo:"Transporte",subgrupo:"%s", label:"%s", tipo:"wms", on:false, servicioArcgis:"%s", arcgisCapa:%d, url:"%s", opacidad:.85,%s'
                       % (cid, subgrupo, label, r["servicio"], r["layer"], r["url"],
                          (" zoomMin:%d, ocultaHasta:%d," % (zmin, zmin)) if zmin else ""))
            out.append('    atribucion:"© MITMA · Visor Hermes (CC BY 4.0)", nota:"Imagen por teselas del servicio ArcGIS de Hermes (%s objetos); el clic consulta los atributos del tramo o punto. Sin ficha por objeto." },'
                       % ("%s" % r["features"] if r.get("features") else "sin"))
    return "\n".join(out)


if __name__ == "__main__":
    if "--capas" in sys.argv:
        print(capas_js())
    elif "--solo" in sys.argv:
        sys.exit(main(set(sys.argv[sys.argv.index("--solo") + 1].split(","))))
    else:
        sys.exit(main())
