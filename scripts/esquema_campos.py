# -*- coding: utf-8 -*-
"""esquema_campos.py — el diccionario de campos que leen los agentes.

`catalogo.py` responde «¿de quién es este dato y puedo publicarlo?».
`catalogo_ia.py` responde «¿qué capas hay y con cuál hablo?».
Este responde «¿qué significa CADA CAMPO?»: etiqueta en castellano, unidad, tipo real
medido sobre los datos, en qué porcentaje de objetos viene con dato, qué valores toma
(cuando son pocos) y si sirve para cruzar con otra capa.

Sin esto, un agente que ve `hectareas`, `verif` o `qentrada_he` solo puede adivinar, y
adivinar es lo que hace que un chat conteste una cifra con la unidad equivocada.

    python3 scripts/esquema_campos.py                # escribe datos/esquema.json
    python3 scripts/esquema_campos.py --probar       # cuenta y avisa, sin escribir
    python3 scripts/esquema_campos.py --tope 800     # muestra por capa (3000 por defecto)

Salida:
    datos/esquema.json          diccionario por capa y campo
    datos/esquema_recibo.json   qué se midió, cuándo y con qué muestra
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import Counter

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "index.html")
CATALOGO = os.path.join(RAIZ, "datos", "catalogo.json")
FUENTES = os.path.join(RAIZ, "datos", "fuentes.json")
SALIDA = os.path.join(RAIZ, "datos", "esquema.json")
RECIBO = os.path.join(RAIZ, "datos", "esquema_recibo.json")

TOPE = 3000          # objetos muestreados por capa
MAX_VALORES = 20     # cardinalidad máxima para publicar la lista de valores
MAX_EJEMPLOS = 3

# Campos con los que se puede cruzar una capa con otra: (tema, nivel de la clave).
# `codigo` cruza sin fallos; `nombre` exige normalizar el texto y puede fallar por acentos.
TERRITORIAL = {
    "cod_ine_municipio": ("municipio", "codigo"),
    "municipio_ine": ("municipio", "codigo"),
    "cod_ine": ("municipio", "codigo"),
    "cod_municipio": ("municipio", "codigo"),
    "provincia_codigo": ("provincia", "codigo"),
    "cod_demar": ("demarcacion", "codigo"),
    "nuts": ("nuts", "codigo"),
    "carretera": ("carretera", "codigo"),
    "provincia": ("provincia", "nombre"),
    "province": ("provincia", "nombre"),
    "municipio": ("municipio", "nombre"),
    "demarcacion": ("demarcacion", "nombre"),
    "demarcacion_oficial": ("demarcacion", "nombre"),
}
NIVEL = {"codigo": 3, "nombre": 2}

def _bloque_capas(html: str) -> list[str]:
    ini = html.index("const CAPAS = [")
    fin = html.index("\n];", ini)
    arr = html[ini + len("const CAPAS = ["):fin]
    objs, prof, comienzo = [], 0, None
    for i, c in enumerate(arr):
        if c == "{":
            if prof == 0:
                comienzo = i
            prof += 1
        elif c == "}":
            prof -= 1
            if prof == 0 and comienzo is not None:
                objs.append(arr[comienzo:i + 1])
    return objs


def _campo(bloque: str, nombre: str):
    m = re.search(r"\b" + nombre + r"\s*:\s*(\"(?:[^\"\\]|\\.)*\"|[\w.\-]+)", bloque)
    if not m:
        return None
    v = m.group(1)
    return v[1:-1] if v.startswith('"') else v


def _pares(bloque: str) -> dict[str, str]:
    """Extrae un objeto plano de cadenas: `etiquetas:{a:"b"}`."""
    m = re.search(r"etiquetas\s*:\s*\{([^}]*)\}", bloque)
    if not m:
        return {}
    return dict(re.findall(r"(\w+|\"[^\"]+\")\s*:\s*\"([^\"]*)\"", m.group(1)))


def parsea_visor() -> dict[str, dict]:
    html = open(INDEX, encoding="utf-8").read()
    out = {}
    for b in _bloque_capas(html):
        cid = _campo(b, "id")
        if not cid:
            continue
        out[cid] = {
            "grupo": _campo(b, "grupo"),
            "tecnologia": _campo(b, "tecnologia"),
            "etiqueta": _campo(b, "label"),
            "tipo": _campo(b, "tipo"),
            "fichero": _campo(b, "fichero"),
            "titulo": _campo(b, "popupTitulo"),
            "etiquetas": {k.strip('"'): v for k, v in _pares(b).items()},
        }
    return out


def parsea_etiquetas() -> dict[str, str]:
    """El diccionario global `ETIQUETA` del visor: nombre legible y, a veces, la unidad."""
    html = open(INDEX, encoding="utf-8").read()
    i = html.find("const ETIQUETA = {")
    if i < 0:
        return {}
    j = html.find("\n};", i)
    bloque = html[i:j]
    return dict(re.findall(r'(?:"([^"]+)"|(\w+))\s*:\s*"([^"]*)"', bloque) and
                [(a or b, c) for (a, b, c) in re.findall(r'(?:"([^"]+)"|(\w+))\s*:\s*"([^"]*)"', bloque)])


# ------------------------------------------------------------------- lectura de datos

def _objetos_stream(ruta: str, tope: int):
    """Itera `features` sin cargar el fichero entero: la VM no tiene swap.

    `json.load` de incendios (24 MB) son ~100 MB de heap; así la RAM es plana y da igual
    el tamaño del GeoJSON.
    """
    dec = json.JSONDecoder()
    with open(ruta, encoding="utf-8") as f:
        buf = ""
        while True:
            i = buf.find('"features"')
            if i >= 0:
                j = buf.find("[", i)
                if j >= 0:
                    buf = buf[j + 1:]
                    break
            trozo = f.read(1 << 16)
            if not trozo:
                return
            buf += trozo
        n = 0
        while n < tope:
            buf = buf.lstrip()
            while buf.startswith(","):
                buf = buf[1:].lstrip()
            if not buf or buf.startswith("]"):
                if not buf:
                    trozo = f.read(1 << 16)
                    if not trozo:
                        return
                    buf += trozo
                    continue
                return
            try:
                obj, k = dec.raw_decode(buf)
            except ValueError:
                trozo = f.read(1 << 16)
                if not trozo:
                    return
                buf += trozo
                continue
            buf = buf[k:]
            yield obj
            n += 1


def _ficheros(capa: dict) -> list[str]:
    """Un GeoJSON o las partes de una capa troceada por provincia."""
    fichero = capa.get("fichero")
    if not fichero:
        # algunas capas no declaran `fichero` en CAPAS; se resuelve por id
        for cand in (f"datos/{capa['id']}.geojson", f"datos/{capa['id']}/index.json"):
            if os.path.exists(os.path.join(RAIZ, cand)):
                fichero = cand
                break
    if not fichero:
        return []
    ruta = os.path.join(RAIZ, fichero)
    if os.path.isfile(ruta):
        return [ruta]
    indice = os.path.join(ruta, "index.json")
    if not os.path.isfile(indice):
        return []
    try:
        partes = json.load(open(indice, encoding="utf-8")).get("partes") or []
    except Exception:
        return []
    salida = []
    for p in partes:
        nombre = p.get("valor") if isinstance(p, dict) else p
        if not nombre:
            continue
        cand = os.path.join(ruta, f"{nombre}.geojson")
        if os.path.isfile(cand):
            salida.append(cand)
    return salida


# ---------------------------------------------------------------------- clasificación

RE_UNIDAD = re.compile(r"\(([^)]{1,18})\)\s*$")

# ---------------------------------------------------------------------------- alias
# Cómo llama la gente a cada capa. El visor se llama por su id (`carburantes`); David y
# cualquier agente dicen «gasolineras». Sin esto, `es.puedo_responder` contesta «no tengo»
# a preguntas que el dato sí responde. Se escribe a mano: un sinónimo inventado es peor
# que ninguno.
ALIAS_CAPA: dict[str, list[str]] = {
    "perfil-municipal": ["farmacia", "farmacias", "colegios", "colegio", "renta media", "renta neta",
                         "paro", "desempleo", "estudios superiores", "cobertura 100", "fibra",
                         "poblacion extranjera", "edad media", "hospital", "perfil municipal"],
    "carburantes": ["gasolinera", "gasolineras", "surtidor", "surtidores", "precio combustible",
                    "gasolina", "gasoleo", "diesel", "combustible"],
    "vias-verdes": ["via verde", "vias verdes", "senda", "sendas", "itinerario verde"],
    "l400": ["400 kv", "alta tension", "tendido electrico", "linea electrica", "red electrica"],
    "l220": ["220 kv", "alta tension", "tendido electrico", "linea electrica"],
    "eolicos": ["parque eolico", "parques eolicos", "eolica", "eolico", "aerogenerador", "molino",
                "potencia instalada", "potencia"],
    "solares": ["planta solar", "plantas solares", "fotovoltaica", "fotovoltaicas", "termosolar",
                "huerto solar", "solar", "potencia instalada", "potencia"],
    "hidro": ["hidraulica", "hidraulicas", "central hidroelectrica", "presa hidroelectrica",
              "potencia instalada", "potencia"],
    "nuclear": ["central nuclear", "centrales nucleares", "nucleares", "potencia instalada",
                "potencia"],
    "gasoductos": ["gasoducto", "gasoductos", "gas natural", "conduccion de gas"],
    "regas": ["regasificadora", "regasificadoras", "regasificacion", "gnl"],
    "gasalm": ["almacenamiento de gas", "almacen subterraneo de gas"],
    "petrolifero": ["refino", "refineria", "refinerias", "productos petroliferos", "petroleo"],
    "embalses": ["embalse", "presas", "agua embalsada", "reserva hidraulica"],
    "edar": ["depuradora", "depuradoras", "estacion depuradora", "aguas residuales", "saneamiento"],
    "desaladoras": ["desaladora", "desaladoras", "desalinizadora", "osmosis inversa"],
    "etap": ["potabilizadora", "potabilizadoras", "agua potable", "tratamiento de agua"],
    "aforos": ["estacion de aforo", "aforos", "caudal", "caudales"],
    "canales-miteco": ["canal", "canales", "acequia", "acequias"],
    "rios": ["rio", "cauce", "red fluvial", "rios"],
    "trasvases": ["trasvase", "trasvases", "trasvase tajo segura"],
    "puertos": ["puerto", "puertos", "autoridad portuaria"],
    "terminales-puerto": ["terminal portuaria", "terminales portuarias", "muelle", "muelles"],
    "puertos-zonas": ["zona de servicio", "zonas portuarias", "zona portuaria"],
    "aeropuertos": ["aeropuerto", "aeropuertos", "aviacion", "pista de aterrizaje"],
    "terminales-aero": ["terminal de pasajeros", "terminal aerea", "terminales aereas"],
    "intermodales": ["terminal intermodal", "intermodal", "mercancias ferroviarias"],
    "adif-tramos": ["red ferroviaria", "via ferrea", "tren", "ferrocarril", "adif", "vias"],
    "piservi-instalaciones": ["instalaciones de servicio", "piser vi", "piser vi adif",
                              "talleres", "cargaderos", "terminales de mercancias",
                              "estaciones adif", "cambiador de ancho"],
    "estaciones-cercanias": ["cercanias", "estacion de tren", "estaciones de tren"],
    "nap-metro": ["metro", "metro de madrid", "parada de metro"],
    "nap-ave": ["ave", "alta velocidad", "parada de ave"],
    "carreteras": ["carretera", "carreteras", "red viaria", "calzada"],
    "trafico-imd": ["intensidad media diaria", "imd", "trafico", "intensidad de trafico"],
    "trafico-estaciones": ["estacion de aforo de trafico", "aforo de trafico"],
    "trafico-madrid-anual": ["imd de madrid", "aforos de madrid", "trafico de madrid", "serie imd",
                             "evolucion del trafico en madrid"],
    "trafico-madrid-estaciones-anual": ["estaciones de aforo de madrid", "aforos de madrid"],
    "dgt-camaras": ["camara", "camaras", "dgt", "camara de trafico", "camaras de trafico"],
    "sct-camaras": ["camara catalana", "camaras catalanas", "sct", "cataluna camaras",
                    "camaras de cataluna", "transit", "servei catala de transit"],
    "euskadi-camaras": ["camara vasca", "camaras vascas", "euskadi", "trafikoa",
                        "camaras de euskadi", "camaras del pais vasco"],
    "dgt-paneles": ["panel", "paneles", "panel informativo"],
    "dgt-incidencias": ["incidencia", "incidencias", "corte de trafico", "trafico en tiempo real"],
    "dgt-electrolineras": ["electrolinera", "electrolineras", "punto de recarga", "recarga",
                           "cargador", "cargadores"],
    "nitratos": ["nitrato", "nitratos", "nitratos en el agua", "contaminacion por nitratos",
                 "contaminación por nitratos", "aguas subterraneas", "aguas subterráneas",
                 "zona vulnerable", "zonas vulnerables"],
    "vertidos": ["vertido", "vertidos", "aguas residuales", "depuradora que vierte",
                 "punto de vertido", "puntos de vertido", "saneamiento"],
    "humedales": ["humedal", "humedales", "zona humeda", "zonas humedas", "zona húmeda",
                  "zonas húmedas", "marisma", "marismas", "laguna", "lagunas", "albufera",
                  "charca", "charcas", "saladar", "humedal ramsar"],
    "incendios-activos": ["foco de calor", "focos de calor", "ardiendo", "incendio activo",
                          "incendios activos", "fuego activo", "que arde", "donde arde",
                          "firms", "satelite incendio"],
    "incendios-effis": ["incendio", "incendios", "fuego", "incendio forestal"],
    "espacios-protegidos": ["espacio protegido", "parque natural", "parques naturales",
                            "superficie protegida", "proteccion ambiental"],
    "red-natura": ["red natura", "natura 2000", "zepa", "lic", "espacio natural"],
    "patrimonio-ign": ["patrimonio", "monumento", "monumentos", "castillo", "iglesia", "bic"],
    "sanidad-ign": ["hospital", "hospitales", "sanidad", "centro de salud", "ambulatorio"],
    "ciudad-cementerios": ["cementerio", "cementerios"],
    "ciudad-docencia": ["colegio", "colegios", "instituto", "educacion", "escuela"],
    "ciudad-aparcamientos": ["aparcamiento", "aparcamientos", "parking", "parkings"],
    "ciudad-zonas-verdes": ["zona verde", "zonas verdes", "parque urbano", "jardin"],
    "ciudad-mineria": ["mina", "minas", "mineria", "explotacion minera"],
    "ciudad-antenas": ["antena", "antenas", "telefonia", "antena de telefonia"],
    "ciudad-recreo": ["ocio", "recreo", "instalacion deportiva"],
    "ciudad-singulares": ["edificio singular", "rascacielos", "torre"],
    "ciudad-ferias": ["feria", "ferias", "recinto ferial"],
    "ciudad-logistica": ["logistica", "plataforma logistica"],
    "ciudad-ciencia": ["ciencia", "universidad", "investigacion", "parque cientifico"],
    "ciudad-comercio": ["comercio", "centro comercial", "tienda"],
    "ciudad-acuicultura": ["acuicultura", "piscifactoria"],
    "ciudad-deportivas": ["deporte", "polideportivo", "campo de futbol", "piscina"],
    "alojamiento-ign": ["hotel", "hoteles", "albergue", "camping", "alojamiento", "autocaravana"],
    "ocio-ign": ["restaurante", "turismo", "ocio turistico"],
    "cimas-ign": ["cima", "cimas", "montana", "pico", "picos"],
    "sierras-ign": ["sierra", "sierras", "cordillera"],
    "clima-temperatura": ["temperatura", "clima", "el tiempo", "calor"],
    "clima-viento": ["viento", "racha", "rachas"],
    "calidad-aire-estaciones": ["calidad del aire", "contaminacion", "aire", "ozono", "pm10", "no2"],
    "sismos": ["terremoto", "terremotos", "sismo", "sismos", "seismo", "seismicidad"],
    "fallas-qafi": ["falla", "fallas", "falla geologica"],
    "residuos": ["residuo", "residuos", "vertedero", "vertedero de residuos"],
    "h2red": ["hidrogeno", "hidroducto", "red de hidrogeno"],
    "h2": ["hidrogeno verde", "produccion de hidrogeno", "electrolisis"],
    "subestaciones": ["subestacion", "subestaciones", "transformador"],
    "interelec": ["interconexion", "interconexiones", "francia", "portugal"],
    "gasgen": ["ciclo combinado", "central de gas"],
    "plantas": ["planta de generacion", "central electrica", "centrales electricas",
                "potencia instalada", "potencia"],
    "resto": ["biomasa", "cogeneracion"],
    "nucleos": ["nucleo", "nucleos de poblacion", "pueblo", "pueblos"],
    "municipios": ["municipio", "ayuntamiento", "termino municipal", "poblacion", "habitantes",
                   "gente", "padron"],
    "ine-paro": ["paro", "desempleo", "desempleados"],
    "ine-densidad": ["densidad de poblacion", "densidad"],
    "ine-ccaa": ["comunidad autonoma", "comunidades autonomas", "ccaa", "poblacion", "habitantes",
                 "gente"],
    "ine-provincias": ["provincia", "provincias"],
    "cable-ign": ["teleferico", "funicular", "cable aereo"],
    "ferris-ign": ["ferri", "ferris", "barco", "transbordador"],
    "aviacion-ligera": ["aerodromo", "aerodromos", "campo de vuelo", "avioneta"],
    "presas": ["presa", "presas", "azud"],
    "tuneles-rce": ["tunel", "tuneles"],
    "puentes-rce": ["puente", "puentes", "viaducto"],
    "caminos-santiago": ["camino de santiago", "caminos de santiago", "peregrino"],
    "estaciones-gas": ["estacion de servicio", "estaciones de servicio", "gasolinera"],
    "gtfsrt": ["trenes en vivo", "posicion de trenes", "tren en tiempo real"],
    "aemet-zonas": ["aviso meteorologico", "avisos", "meteoalarm", "aemet"],
    "masas-subterraneas": ["masa subterranea", "acuifero", "aguas subterraneas"],
    "navarra-eolicos": ["eolicos de navarra", "eolica navarra"],
    "madrid-semaforos": ["semaforo", "semaforos", "semaforos de madrid"],
    "demarcaciones": ["demarcacion", "demarcaciones", "cuenca", "cuencas"],
    "aeropuertos": ["aeropuerto", "aeropuertos", "aviacion"],
    # --- geología y suelos 1:1.000.000 (IGME / IGN, dic-2026)
    "geologia-1m": ["geologia", "geologico", "mapa geologico", "litologia", "litologias", "roca",
                    "rocas", "granito", "caliza", "pizarra", "subsuelo", "material del terreno"],
    "permeabilidad-1m": ["permeabilidad", "permeable", "impermeable", "hidrogeologia",
                         "permeabilidad del terreno"],
    "karst-1m": ["karst", "karstico", "karstificacion", "cueva", "cuevas", "simas"],
    "arcillas-expansivas-1m": ["arcillas expansivas", "arcilla expansiva", "expansividad",
                               "arcillas", "riesgo por arcillas"],
    "lugares-interes-geologico": ["lugar de interes geologico", "lugares de interes geologico",
                                  "patrimonio geologico", "ielig", "geosite", "afloramiento"],
    "movimientos-terreno": ["movimiento del terreno", "movimientos del terreno", "deslizamiento",
                            "deslizamientos", "corrimiento de tierras", "subsidencia", "colapso",
                            "avalancha", "desprendimiento"],
    "suelos-espana": ["suelo", "suelos", "tipo de suelo", "tipos de suelo", "edafologia",
                      "soil taxonomy", "alfisol", "calcisol", "inceptisol"],
    # --- materias primas críticas con tonelaje (GSEU 2024, dic-2026)
    "mineria-crm": ["materias primas criticas", "materia prima critica", "yacimiento", "yacimientos",
                    "mina", "minas", "litio", "wolframio", "cobre", "fluorita", "estroncio",
                    "barita", "bismuto", "cobalto", "niquel", "antimonio", "tantalo",
                    "reservas", "recursos minerales", "tonelaje", "subsuelo"],
}



# ------------------------------------------------------------------------- diccionario
# Lo que el visor no sabe decir. Prioridad: SEMANTICA > `etiquetas` de la capa > ETIQUETA
# global > el nombre crudo del campo. `unidad` solo se escribe cuando el nombre o la
# etiqueta la declaran: suponerla es peor que dejarla vacía.
SEMANTICA: dict[str, tuple] = {
    # --- perfil municipal: tejido productivo y vivienda turística (INE) ---
    "ocupados": ("Ocupados de 16 y más años", "personas", "Censo de Población, por municipio"),
    "pct_agrario": ("Ocupados en agricultura y pesca", "%", "sobre el total de ocupados del municipio"),
    "pct_industria": ("Ocupados en industria", "%", "sobre el total de ocupados del municipio"),
    "pct_construccion": ("Ocupados en construcción", "%", "sobre el total de ocupados del municipio"),
    "pct_servicios": ("Ocupados en servicios", "%", "sobre el total de ocupados del municipio"),
    "viv_turisticas": ("Viviendas con fines turísticos", "viviendas", "registro del INE por municipio"),
    "plazas_turisticas": ("Plazas en viviendas turísticas", "plazas", None),
    "plazas_por_vivienda": ("Plazas por vivienda turística", "plazas/vivienda", None),
    "pct_viv_turisticas": ("Viviendas turísticas sobre viviendas censadas", "%",
                           "mide presión turística del parque residencial"),
    "anyo_ocupacion": ("Año del dato de ocupación", "año", None),
    "anyo_turismo": ("Año del dato de vivienda turística", "año", None),
    # --- paro registrado del SEPE (mensual, fuente distinta del INE) ---
    "paro_total": ("Parados registrados", "personas", "SEPE, último día del mes"),
    "paro_por_1000_hab": ("Parados registrados por 1.000 habitantes", "‰",
                          "sobre población del padrón; permite comparar pueblos de distinto tamaño"),
    "paro_h_joven": ("Hombres parados menores de 25", "personas", None),
    "paro_m_joven": ("Mujeres paradas menores de 25", "personas", None),
    "paro_agricultura": ("Parados con último empleo en agricultura", "personas", None),
    "paro_industria": ("Parados con último empleo en industria", "personas", None),
    "paro_construccion": ("Parados con último empleo en construcción", "personas", None),
    "paro_servicios": ("Parados con último empleo en servicios", "personas", None),
    "mes_paro": ("Mes del dato de paro", "mes (1-12)", "publicación mensual del SEPE"),
    "anyo_paro": ("Año del dato de paro", "año", None),
    # --- parque de vehículos y conductores por municipio (DGT, foto anual) ---
    "conductores": ("Conductores con permiso en vigor", "personas", "censo de conductores de la DGT a 31 dic"),
    "conductores_1000_hab": ("Conductores por 1.000 habitantes", "‰",
                             "sobre población del padrón; mide dependencia del coche"),
    "parque_total": ("Vehículos en el parque municipal", "vehículos",
                     "DGT: automóviles registrados, sin bajas definitivas ni temporales"),
    "turismos": ("Turismos", "vehículos", "coches del parque municipal (DGT)"),
    "motocicletas": ("Motocicletas", "vehículos", None),
    "furgonetas": ("Furgonetas", "vehículos", None),
    "camiones": ("Camiones", "vehículos", None),
    "ciclomotores": ("Ciclomotores", "vehículos", None),
    "vehiculos_1000_hab": ("Vehículos por 1.000 habitantes", "‰",
                           "sobre población del padrón; tasa de motorización"),
    "turismos_1000_hab": ("Turismos por 1.000 habitantes", "‰", "sobre población del padrón"),
    "antiguedad_turismos": ("Antigüedad media de los turismos", "años",
                            "parque de menos de 25 años (DGT)"),
    "antiguedad_parque": ("Antigüedad media del parque", "años", "parque de menos de 25 años (DGT)"),
    "pct_diesel": ("Parque diésel", "%", "sobre el parque total del municipio"),
    "pct_gasolina": ("Parque de gasolina", "%", "sobre el parque total del municipio"),
    "pct_electrificado": ("Parque electrificado", "%",
                          "categoría «electrificado» de la DGT, sobre el parque total"),
    "pct_eco_cero": ("Parque con distintivo ECO o CERO", "%",
                     "distintivos ambientales de la DGT, sobre el parque total"),
    "anyo_parque": ("Año del dato de parque de vehículos", "año", None),
    # --- deuda viva de los ayuntamientos (Ministerio de Hacienda, foto a 31/12) ---
    "deuda_viva": ("Deuda viva del ayuntamiento a 31/12", "€",
                   "ministerio de Hacienda · no incluye la deuda de la diputación ni de mancomunidades"),
    "deuda_hab": ("Deuda viva por habitante", "€/hab", "sobre población del padrón"),
    "pct_var_deuda": ("Variación anual de la deuda viva", "%", None),
    "anyo_deuda": ("Año del dato de deuda viva", "año", None),
    # --- contratos registrados por municipio (SEPE, anual) ---
    "contratos": ("Contratos registrados en el año", "contratos",
                  "suma de los 12 meses del SEPE; mínimo conocido si faltan meses («<5» = secreto estadístico)"),
    "contratos_meses": ("Meses con dato de contratos", "meses (0-12)", None),
    "contratos_1000_hab": ("Contratos por 1.000 habitantes", "‰",
                           "sobre población del padrón; se dispara en municipios pequeños con empresa sede"),
    "anyo_contratos": ("Año de los contratos", "año", None),
    # --- materias primas críticas con tonelaje (GSEU 2024, dic-2026)
    "sustancia": ("Sustancia", None, "materia prima crítica del yacimiento; un yacimiento con dos materias puede salir en dos puntos"),
    "forma": ("Forma de la sustancia", None, "forma química en la que se reporta el tonelaje: WO3, Cu metal, CaF2, Li2O, SrSO4…"),
    "tamano": ("Clase de tamaño", None, "A supergrande, B grande, C mediano (umbrales de tamaño del proyecto ProMine)"),
    "clase_tamano": ("Código de clase de tamaño", None, "A, B o C"),
    "situacion": ("Situación de la explotación", None, "en explotación, en desarrollo, parada, cerrada, estudio de viabilidad o abandonada"),
    "dotacion_t": ("Dotación total", "t", "producción acumulada + recursos (reservas dentro de los recursos cuando la fuente lo declara); toneladas de la sustancia de «forma», no de mineral bruto"),
    "recurso_t": ("Recursos", "t", "toneladas de la sustancia de «forma» según la estimación de la fuente"),
    "reserva_t": ("Reservas", "t", "toneladas de la sustancia de «forma» declaradas como reservas de mineral"),
    "produccion_t": ("Producción acumulada", "t", "toneladas de la sustancia de «forma» ya extraídas"),
    "categoria_recurso": ("Categoría del recurso", None, "medidos, indicados, inferidos, estimación histórica…"),
    "metodo_recurso": ("Método de estimación del recurso", None, "código de reporte (JORC, NI 43-101, CIM) o estimación histórica"),
    "categoria_reserva": ("Categoría de la reserva", None, "probadas y probables"),
    "reserva_en_recurso": ("¿Reservas incluidas en los recursos?", None, "Sí o No, tal como lo declara la fuente"),
    "revisar": ("Aviso de revisión", None, "nota de OpenInfraES cuando la coordenada de la fuente no cuadra con el yacimiento"),
    # --- identificadores y marcas internas (no se ofrecen a un agente como dato) ---
    "id": ("Identificador interno", None, "interno"),
    "slug": ("Identificador de URL", None, "interno"),
    "osm_id": ("Id en OpenStreetMap", None, None),
    "objectid": ("Id de la fuente (ArcGIS)", None, "interno"),
    "codine": ("Código INE del núcleo", None, None),
    "cod_ine": ("Código INE del municipio", None, "interno"),
    "cod_rio": ("Código de río (MITERD)", None, None),
    "inactivo": ("Punto de control inactivo", None, "sí/no: ya no se muestrea"),
    "depuradora": ("Depuradora que vierte", None, "código UWWTD"),
    "codigo_cnmc": ("Código CNMC", None, None),
    "codigo_oaci": ("Código OACI", None, None),
    "codigo_actuacion": ("Código de actuación", None, None),
    "codigo_pci": ("Código PCI de la actuación", None, None),
    "pci_codigo": ("Código PCI de la actuación", None, None),
    "id_evento": ("Id del evento sísmico", None, None),
    "id_cod_terminal_pax": ("Id de terminal de pasajeros", None, "interno"),
    "codigo_postal": ("Código postal", None, None),
    "codtramo": ("Código de tramo (Adif)", None, None),
    "cod_eje": ("Código de eje ferroviario", None, None),
    "cod_linea": ("Código de línea ferroviaria", None, None),
    "cod_nucleo": ("Código de núcleo (Adif)", None, None),
    "cod_tipo_r": ("Código de tipo de red", None, None),
    "cod_titula": ("Código de titularidad", None, None),
    "bbox": ("Caja envolvente de la geometría", None, "interno"),
    "geom": ("Geometría en la fuente", None, "interno"),
    "geometria_original": ("Tipo de geometría en el origen", None, "interno"),
    "claves": ("Claves de fusión del registro", None, "interno"),
    "source": ("Fuente del registro", None, None),
    "minetur": ("Expediente del Ministerio", None, None),
    "electra_score": ("Parecido del nombre con ELECTRA (0-1)", None, None),
    "electra_name": ("Nombre en el registro ELECTRA", None, None),
    "category": ("Categoría en la fuente", None, None),
    # --- procedencia por campo del fusionado: <campo>__v y <campo>__f ---
    "verif": ("Verificación del dato", None, "valores: confirmado / parcial / estimado"),
    "geo_precision": ("Precisión de la coordenada", None, None),
    "geo_fuente": ("Fuente de la geometría", None, None),
    "descripcion": ("Descripción", None, None),
    "nota": ("Nota de la fuente", None, None),
    "tambien": ("También declarado como", None, None),
    "variantes": ("Nombres alternativos encontrados", None, None),
    "fecha_alta": ("Fecha de alta", None, None),
    "fecha_verificacion": ("Fecha de verificación", None, None),
    "fecha_dato": ("Fecha del dato", None, None),
    "actualizado": ("Actualizado en la fuente", None, None),
    "ultima": ("Última posición conocida", None, None),
    "url": ("Enlace", None, None),
    "url_dataset": ("Enlace al conjunto de datos", None, None),
    "imagen": ("URL de la imagen", None, None),
    "wikipedia": ("Artículo de Wikipedia", None, None),
    "wikidata": ("Identificador Wikidata", None, None),
    # --- energía ---
    "voltage": ("Tensión", "V"),
    "tension_kv": ("Tensión", "kV"),
    "potencia_mw": ("Potencia", "MW"),
    "potencia_mw_electra": ("Potencia en ELECTRA", "MW"),
    "capacidad_mw": ("Potencia instalada", "MW"),
    "line_type": ("Tipo de línea", None, "overhead = aéreo, underground = soterrado"),
    "circuits": ("Nº de circuitos", None, None),
    "n_tramos": ("Nº de tramos", None, None),
    "longitud_medida_km": ("Longitud medida", "km"),
    "operator": ("Operador", None, None),
    "operador": ("Operador", None, None),
    "owner": ("Propietario", None, None),
    "titular": ("Titular", None, None),
    "titulares": ("Titulares", None, None),
    "promotor": ("Promotor", None, None),
    "grupo": ("Grupo", None, None),
    "tecnologia": ("Tecnología", None, None),
    "nombre_oficial": ("Nombre oficial", None, None),
    "fase": ("Fase del proyecto", None, None),
    "anio_operacion": ("Año de puesta en operación", None, None),
    "anio_inicio": ("Año de inicio", None, None),
    "autorizacion_hasta": ("Autorización vigente hasta", None, None),
    "cierre_acordado": ("Cierre acordado", None, None),
    "puesta_en_servicio_prevista": ("Puesta en servicio prevista", None, None),
    "estado_pci": ("Estado de la actuación PCI", None, None),
    "pais_vecino": ("País vecino", None, None),
    "extremo_exterior": ("Extremo en el exterior", None, None),
    "instrumento": ("Instrumento de planificación", None, None),
    "diametro_mm": ("Diámetro", "mm"),
    "presion": ("Presión", "bar"),
    "gas": ("Gas transportado", None, None),
    "substance": ("Sustancia", None, None),
    "location": ("Disposición", None, "underground = bajo tierra"),
    "diameter": ("Diámetro", "mm"),
    "capacidad_km3": ("Capacidad", "km³"),
    "capacidad_mt_anio": ("Capacidad", "Mt/año"),
    "capacidad_crudo_kt": ("Capacidad de refino", "kt/año"),
    "capacidad_disponible_gwh": ("Capacidad disponible", "GWh"),
    "volumen_util_gwh": ("Volumen útil", "GWh"),
    "importacion_mes_gwh": ("Importación del mes", "GWh"),
    "exportacion_mes_gwh": ("Exportación del mes", "GWh"),
    "produccion_t_anio": ("Producción", "t/año"),
    "productos": ("Productos", None, None),
    "disponibilidad": ("Disponibilidad", None, None),
    "disponibilidad_texto": ("Texto de disponibilidad", None, None),
    "nombre_estadistico": ("Nombre estadístico", None, None),
    "capacidad_fecha": ("Fecha de la capacidad", None, None),
    "capacidad_disponible_gwh_fecha": ("Fecha de la capacidad", None, None),
    "importacion_mes_gwh_fecha": ("Fecha del dato", None, None),
    "exportacion_mes_gwh_fecha": ("Fecha del dato", None, None),
    # --- agua ---
    "capacidad_hm3": ("Capacidad", "hm³"),
    "capacidad_hm3_anio": ("Capacidad anual", "hm³/año"),
    "capacidad_m3_dia": ("Capacidad", "m³/día"),
    "agua_actual_hm3": ("Agua embalsada", "hm³"),
    "hidroelectrico": ("Aprovechamiento hidroeléctrico", None, None),
    "encomendada_a": ("Encomendada a", None, None),
    "en_servicio_desde": ("En servicio desde", None, None),
    "cuenca_id": ("Id de cuenca", None, "interno"),
    "n_fuentes": ("Nº de fuentes fusionadas", None, None),
    "caudal_entrada": ("Caudal de entrada", None, "unidad sin declarar en el origen"),
    "impacto": ("Impacto ambiental", None, None),
    "capacidad": ("Caudal de diseño", "m³/día"),
    "qentrada_he": ("Habitantes equivalentes", None, None),
    "longitud_km": ("Longitud", "km"),
    "tramos": ("Nº de tramos", None, None),
    "tramos_origen": ("Nº de tramos en el origen", None, None),
    "trazos": ("Nº de trazos", None, None),
    "fragmentos_descartados": ("Fragmentos descartados", None, None),
    "cobertura": ("Cobertura del dato", None, None),
    "vertices": ("Nº de vértices", None, None),
    "punto_aforo": ("Punto de aforo asociado", None, None),
    "caudal_api": ("Origen del caudal", None, None),
    "rio": ("Río", None, None),
    "n_tubos": ("Nº de tubos", None, None),
    "tubos": ("Tubos (detalle)", None, None),
    "tubos_txt": ("Tubos (texto)", None, None),
    "n_calzadas": ("Nº de calzadas", None, None),
    "largo_m": ("Longitud", "m"),
    "longitud_m": ("Longitud", "m"),
    "long_muelle": ("Longitud del muelle", "m"),
    "longitud": ("Longitud", None, "unidad sin declarar en el origen"),
    "Longitud": ("Longitud", None, "unidad sin declarar en el origen"),
    "profundidad_km": ("Profundidad", "km"),
    "hectareas": ("Superficie", "ha"),
    "superficie_ha": ("Superficie", "ha"),
    "superficie_km2": ("Superficie", "km²"),
    "area_km2": ("Superficie", "km²"),
    "Superficie": ("Superficie", None, "unidad sin declarar en el origen"),
    "pk_ini": ("Punto kilométrico inicial", "PK"),
    "pk_fin": ("Punto kilométrico final", "PK"),
    "kilometro": ("Punto kilométrico", "PK"),
    "km": ("Punto kilométrico", "PK"),
    "km_fin": ("Punto kilométrico final", "PK"),
    "distancia": ("Punto kilométrico", "PK"),
    # --- población ---
    "hombres": ("Hombres", None, None),
    "mujeres": ("Mujeres", None, None),
    "nombre_norm": ("Nombre normalizado (búsqueda)", None, "interno"),
    "tramo_poblacion": ("Tramo de población", None, None),
    "tramo_densidad": ("Tramo de densidad", None, None),
    "tramo_paro": ("Tramo de paro", None, None),
    "pib_eur": ("PIB a precios de mercado", "€", "Contabilidad Regional del INE; nivel total de la comunidad"),
    "pib_pc": ("PIB por habitante", "€/hab", "PIB de la comunidad dividido por la población del padrón"),
    "ipv_var": ("Precio de la vivienda · variación anual", "%", "Índice de Precios de Vivienda del INE"),
    "tramo_pib_eur": ("Tramo de PIB", None, None),
    "tramo_pib_pc": ("Tramo de PIB por habitante", None, None),
    "tramo_ipv_var": ("Tramo de variación del precio de la vivienda", None, None),
    # --- transporte ---
    "linea": ("Línea", None, None),
    "ramal": ("Ramal", None, None),
    "puntos": ("Nº de puntos de la línea", None, None),
    "nucleo": ("Núcleo de cercanías", None, None),
    "vehiculo": ("Vehículo", None, None),
    "etiqueta": ("Etiqueta del vehículo", None, None),
    "velocidad": ("Velocidad", "km/h"),
    "retraso_s": ("Retraso", "s"),
    "destino": ("Destino", None, None),
    "horario": ("Horario", None, None),
    "recorrido": ("Recorrido", None, None),
    "firme": ("Firme", None, None),
    "agrupacion": ("Agrupación", None, None),
    "origen": ("Origen", None, None),
    "gestion": ("Gestión", None, None),
    "tipo_ign": ("Tipo (IGN)", None, None),
    "clase": ("Clase", None, None),
    "jerarquia_txt": ("Jerarquía", None, None),
    "tramo_viento": ("Tramo de viento", None, None),
    "panel": ("Panel", None, None),
    "rotulo": ("Rótulo del establecimiento", None, None),
    "Rotulo": ("Rótulo del establecimiento", None, None),
    "tipo_venta": ("Tipo de venta", None, None),
    "tipo_magnitud": ("Tipo de magnitud sísmica", None, "ml, mb, mw…"),
    "zona": ("Zona", None, None),
    "nivel_txt": ("Nivel de aviso", None, None),
    "fenomenos": ("Fenómenos", None, None),
    "avisos": ("Avisos", None, None),
    "actividad": ("Actividad", None, None),
    "seccion": ("Sección", None, None),
    "TENT": ("Red transeuropea de transporte", None, "NO = fuera de la red TEN-T"),
    "TENT_red_basica": ("Red básica TEN-T", None, None),
    "TENT_corredor": ("Corredor TEN-T", None, None),
    "Elemento_portuario": ("Elemento portuario", None, None),
    "Tipo_terminal": ("Tipo de terminal", None, None),
    "Actividad_portuaria": ("Actividad portuaria", None, None),
    "Actividad": ("Actividad", None, None),
    "Codigo": ("Código", None, None),
    "Codigo_puerto": ("Código de puerto", None, None),
    "Nombre_puerto": ("Nombre del puerto", None, None),
    "Nombre_sinonimos_puerto": ("Sinónimos del puerto", None, None),
    "Nombre_sinonimos": ("Sinónimos del nombre", None, None),
    "Codigo_terminal": ("Código de terminal", None, None),
    "Nombre_terminal": ("Nombre de la terminal", None, None),
    "Codigo_secundario_puerto": ("Código secundario de puerto", None, None),
    "AAPP": ("Autoridad portuaria", None, None),
    "Codigo_AAPP": ("Código de autoridad portuaria", None, None),
    "Padre": ("Código del puerto padre", None, None),
    "Conexion_ffcc": ("Conexión ferroviaria", None, None),
    "De_servicio": ("En servicio", None, None),
    "Calado": ("Calado", "m"),
    "Capacidad_TEU_anual": ("Capacidad", "TEU/año"),
    "Uso": ("Uso", None, None),
    "Año": ("Año", None, None),
    "Aeropuerto": ("Aeropuerto", None, None),
    "Codigo_ICAO": ("Código OACI", None, None),
    "Codigo_IATA": ("Código IATA", None, None),
    "Geom_desde": ("Geometría válida desde", None, None),
    "Cap_salidas": ("Capacidad de salidas", "movimientos/h"),
    "Cap_llegadas": ("Capacidad de llegadas", "movimientos/h"),
    "Cap_total": ("Capacidad total", "movimientos/h"),
    "Nombre_plataforma": ("Nombre de la plataforma", None, None),
    "Tipo_vinculacion": ("Tipo de vinculación", None, None),
    "Clase_terminal_fp": ("Clase de terminal (ferroportuaria)", None, None),
    "Clase_terminal_fc": ("Clase de terminal (ferrocarril)", None, None),
    "Carga_num_vias": ("Vías de carga", None, None),
    "Carga_vias_mayor_740": ("Vías de carga >740 m", None, None),
    "Carga_long_max": ("Longitud máxima de carga", "m"),
    "Intermodal_num_vias": ("Vías intermodales", None, None),
    "Intermodal_vias_mayor_740": ("Vías intermodales >740 m", None, None),
    "Intermodal_long_max": ("Longitud máxima intermodal", "m"),
    "Recepcion_vias_mayor_740": ("Vías de recepción >740 m", None, None),
    "Recepcion_num_vias": ("Vías de recepción", None, None),
    "Recepcion_long_max": ("Longitud máxima de recepción", "m"),
    "Apartadero_num_vias": ("Vías de apartadero", None, None),
    "Apartadero_long_max": ("Longitud máxima de apartadero", "m"),
    "Apartadero_vias_mayor_740": ("Vías de apartadero >740 m", None, None),
    "Ancho_UIC": ("Ancho UIC", None, "0/1 = no/sí"),
    "Ancho_iberico": ("Ancho ibérico", None, "0/1 = no/sí"),
    "Ancho_metrico": ("Ancho métrico", None, "0/1 = no/sí"),
    "Prev_ancho_UIC": ("Ancho UIC previsto", None, "0/1 = no/sí"),
    "Prev_ancho_iberico": ("Ancho ibérico previsto", None, "0/1 = no/sí"),
    "Prev_ancho_metrico": ("Ancho métrico previsto", None, "0/1 = no/sí"),
    "Conexion_carretera": ("Conexión por carretera", None, "0/1 = no/sí"),
    "Conexion_ferrocarril": ("Conexión ferroviaria", None, "0/1 = no/sí"),
    "Conexion_puerto": ("Conexión con puerto", None, "0/1 = no/sí"),
    "Conexion_aeropuerto": ("Conexión con aeropuerto", None, "0/1 = no/sí"),
    "Conexion_ffcc_AV": ("Conexión alta velocidad", None, "0/1 = no/sí"),
    "Conexion_ffcc_conv": ("Conexión ferrocarril convencional", None, "0/1 = no/sí"),
    "Conexion_autobus": ("Conexión con autobús", None, "0/1 = no/sí"),
    "Acceso_electrificado": ("Acceso electrificado", None, "0/1 = no/sí"),
    "UTIs": ("Unidades de transporte intermodal", None, "0/1 = no/sí"),
    "Contenedores": ("Contenedores", None, "0/1 = no/sí"),
    "Cajas_moviles": ("Cajas móviles", None, "0/1 = no/sí"),
    "Semiremolque": ("Semirremolques", None, "0/1 = no/sí"),
    "Maniobras": ("Maniobras", None, "0/1 = no/sí"),
    "Combustible": ("Combustible", None, "0/1 = no/sí"),
    "Codigo_tramo": ("Código de tramo", None, None),
    "Complejo": ("Complejo", None, None),
    "Titular": ("Titular", None, None),
    "Tipo_de_via": ("Tipo de vía", None, None),
    "Carretera": ("Carretera", None, None),
    "carretera": ("Carretera", None, None),
    # --- gasolineras ---
    "Direccion": ("Dirección", None, None),
    "Venta_al_publico": ("Venta al público", None, None),
    "Municipio": ("Municipio", None, None),
    "Coord1": ("Longitud declarada", "°"),
    "Coord2": ("Latitud declarada", "°"),
    "Hidrogeno": ("Hidrógeno", None, None),
    "Biodiesel": ("Biodiésel", None, None),
    "Bioetanol": ("Bioetanol", None, None),
    "Gas_natural_licuado": ("Gas natural licuado", None, None),
    "Gas_natural_comprimido": ("Gas natural comprimido", None, None),
    "Gases_licuados_del_petroleo": ("Gases licuados del petróleo", None, None),
    "gasoleo_a": ("Gasóleo A", "€/L"),
    "gasolina95": ("Gasolina 95", "€/L"),
    "gasoleo_premium": ("Gasóleo Premium", "€/L"),
    "gasolina98": ("Gasolina 98", "€/L"),
    "gasolina95_premium": ("Gasolina 95 Premium", "€/L"),
    "adblue": ("AdBlue", "€/L"),
    "gnl": ("GNL", "€/kg"),
    "gnc": ("GNC", "€/kg"),
    "estaciones_servicio": ("Nº de estaciones de servicio", None, None),
    # --- cola detectada al medir: nombres que el visor deja en crudo ---
    "Estado": ("Estado", None, None),
    "Nombre": ("Nombre", None, None),
    "Long_muelle": ("Longitud del muelle", "m"),
    "Valido_desde": ("Vigente desde", None, "epoch en milisegundos"),
    "Valido_hasta": ("Vigente hasta", None, "epoch en milisegundos; vacío = sin fecha de fin"),
    "addr:city": ("Ciudad (dirección OSM)", None, None),
    "operator:type": ("Tipo de operador (OSM)", None, None),
    "osm_tipo": ("Elemento de OpenStreetMap", None, "node / way / relation"),
    "fuentes": ("Fuentes que confirman el registro", None, None),
    "capacidad_crudo_kt_fecha": ("Fecha de la capacidad de refino", None, None),
    "capacidad_hm3_anio_fecha": ("Fecha del dato de capacidad", None, None),
    "capacidad_m3_dia_fecha": ("Fecha del dato de capacidad", None, None),
    "jerarquia": ("Jerarquía", None, None),
    "puerto": ("Puerto", None, None),
    "tent": ("Red transeuropea de transporte", None, "true/false"),
    "tipo_red": ("Tipo de red (Adif)", None, None),
    "anio_servicio": ("Año de servicio", None, None),
    "start_date": ("Fecha de inicio", None, "ISO 8601 de OpenStreetMap"),
    "ref": ("Referencia en la fuente", None, None),
    "biodiesel": ("Biodiésel", "€/L"),
    "frp_mw": ("Potencia radiativa del fuego · píxel más intenso", "MW"),
    "tipo_codigo": ("Tipo (código del inventario de la fuente)", None),
    "id_inspire": ("Identificador INSPIRE", None),
    "marea": ("Mareal", None),
    "mareal": ("Mareal", None),
    "codigo": ("Código de la fuente", None),
    "area_ha": ("Área medida", "ha"),
    "indice": ("Índice de calidad del aire (1 buena … 6 extremadamente desfavorable)",
               "categoría", "El peor de los contaminantes medidos en esa hora; si la estación "
               "midió menos de los que puede, el índice viene marcado como parcial."),
    "categoria": ("Categoría de calidad del aire", None),
    "contaminante": ("Contaminante que provoca el índice", None),
    "parcial": ("Índice calculado con menos contaminantes de los que mide", None),
    "tipo_zona": ("Tipo de estación (tráfico, industrial o fondo)", None),
    "estacion": ("Estación", None),
    "autopista": ("Autopista", None),
    "operador": ("Operador o concesionaria", None),
    "tipo_via": ("Tipo de vía", None),
    "longitud_km": ("Longitud (km)", "km"),
    "puntos_simplificado": ("Vértices tras simplificar la traza", None),
    "sin_nombre": ("Cabina sin nombre en el origen", None),
    "frp_total_mw": ("Potencia radiativa del fuego · suma del foco", "MW"),
    "dia_noche": ("Detectado de día o de noche", None),
    "pixeles": ("Píxeles del satélite que forman el foco", None),
    "sensores": ("Satélites que lo han visto", None),
    # --- oleada agraria: capas del IDEM (Comunidad de Madrid), WFS UsoDelSuelo ---
    "CDID": ("Id del registro (IDEM)", None, "interno"),
    "DS_MUNICIPIO": ("Municipio", None),
    "CD_MUNICIPIO": ("Código de municipio (IDEM)", None, "código de 3 dígitos dentro de la provincia"),
    "NM_BOVINO": ("Ganado bovino declarado en la PAC", "cabezas"),
    "NM_OVINO": ("Ganado ovino declarado en la PAC", "cabezas"),
    "NM_CAPRINO": ("Ganado caprino declarado en la PAC", "cabezas"),
    "NM_TOTAL_CABEZAS": ("Total de cabezas declaradas en la PAC", "cabezas"),
    "CD_CLASE": ("Código de la clase agrológica", None),
    "DS_CLASE1": ("Clase agrológica", None, "capacidad agrológica del suelo (sistema USDA adaptado)"),
    "DS_SUBCLASE1": ("Subclase agrológica · primera limitación", None),
    "DS_SUBCLASE2": ("Subclase agrológica · segunda limitación", None),
    "NM_AREA": ("Superficie", "m²"),
    "NM_LONGITUD": ("Perímetro", "m"),
    "CD_NIVEL1": ("Código de nivel 1 (vegetación)", None),
    "CD_NIVEL2": ("Código de nivel 2 (vegetación)", None),
    "DS_DESCRIP": ("Comunidad vegetal", None),
    "DS_DESCRIP_1": ("Grupo de vegetación", None),
    "NM__AREA": ("Superficie", "m²"),
    "CD_UNIDAD": ("Código de unidad de paisaje", None),
    "DS_UNIDAD": ("Unidad de paisaje", None),
    "DS_CUENCA": ("Cuenca", None),
    "DS_SUBUNIDAD": ("Subunidad de paisaje", None),
    "IT_CAL_TOTAL": ("Calidad del paisaje · total", None, "valoración cualitativa (Alta / Media / Baja)"),
    "IT_CAL_ALTITUD": ("Calidad · altitud", None),
    "IT_CAL_AGUA": ("Calidad · agua", None),
    "IT_CAL_FISIO": ("Calidad · fisiografía", None),
    "IT_CAL_VEGE": ("Calidad · vegetación", None),
    "IT_CAL_VEGE_SU": ("Calidad · vegetación (subunidad)", None, "campo IT_CAL_VEGE_SU del IDEM"),
    "IT_CULTURAL": ("Valor cultural", None),
    "IT_CAL_SIN_RA": ("Calidad · sin red antrópica", None, "campo IT_CAL_SIN_RA del IDEM"),
    "IT_BIOFISICOS": ("Fragilidad · componente biofísico", None),
    "IT_FRAGILID": ("Fragilidad del paisaje · total", None, "valoración cualitativa (Alta / Media / Baja)"),
    "IT_SOCIOCULT": ("Fragilidad · componente sociocultural", None),
    "IT_VISIBILIDA": ("Visibilidad", None),
    "CD_CODIGO": ("Código del parque", None),
    "DS_NOMBRE": ("Nombre", None),
    "NM_AREA_HA": ("Superficie", "ha"),
    # --- oleada datos.gob.es (17-dic-2026): fosas, bombardeos, cofradías y viñedo ---
    "estado": ("Estado de la fosa", None, "situación de la fosa según el Mapa de Fosas (exhumada, no exhumada, desaparecida…)"),
    "tipo_yacimiento": ("Tipo de yacimiento", None, "clasificación del lugar según el Mapa de Fosas"),
    "contexto_defuncion": ("Contexto de la defunción", None, "cómo murieron y dónde, cuando consta en la ficha"),
    "fecha_suceso": ("Fecha del suceso", None, "fecha de la muerte o del enterramiento, cuando consta"),
    "comunidad_autonoma": ("Comunidad autónoma", None),
    "provincia": ("Provincia", None),
    "municipio": ("Municipio", None),
    "localidad": ("Localidad", None),
    "senalizada": ("Señalizada", None, "si la fosa está señalizada sobre el terreno"),
    "dignificada": ("Dignificada", None, "si la fosa está dignificada (intervención de memoria)"),
    "num_intervenciones": ("Intervenciones", "nº", "intervenciones arqueológicas o de exhumación registradas"),
    "num_victimas": ("Víctimas", "personas", "según la ficha del Mapa de Fosas; no es un recuento cerrado"),
    "contexto_historico": ("Contexto histórico", None, "texto de la ficha (recortado a 600 caracteres en el fichero)"),
    "n_bombardeos": ("Nº de bombardeos", None, "número de bombardeos que consta en el registro de Euskadi"),
    "fechas": ("Fechas", None, "fechas de los bombardeos (dd/mm/aaaa; puede haber varias)"),
    "bando": ("Bando", None, "bando responsable según el registro: Franquista o Republicano"),
    "cofradia_pescadores_nombre": ("Cofradía", None),
    "cif": ("CIF", None),
    "patron_mayor": ("Patrón mayor", None, "cargo de la cofradía según la fuente"),
    "direccion_isla_nombre": ("Isla", None),
    "direccion_municipio_nombre": ("Municipio", None),
    "direccion_nombre_via": ("Dirección", None),
    "direccion_numero": ("Número", None),
    "direccion_codigo_postal": ("Código postal", None),
    "telefono_1": ("Teléfono", None),
    "email": ("Email", None),
    "pagina_web": ("Web", None, "«_U» = sin dato en la fuente"),
    "ambito_territorial_nombre": ("Ámbito territorial", None, "franja litoral de la cofradía"),
    "puntos_desembarque": ("Puntos de desembarque", None),
    "travelift": ("Travelift", None, "grúa de izado de embarcaciones: sí/no"),
    "diesel": ("Diésel", None, "punto de suministro: sí/no"),
    "grua": ("Grúa", None, "grúa de apoyo: sí/no"),
    "pescaderia": ("Pescadería", None, "lonja o pescadería: sí/no"),
    "comarca_zona_id": ("Id de la zona", None),
    "comarca_nombre": ("Comarca", None),
    "zona_cultivo": ("Zona de cultivo", None, "zona alta, media o baja de la comarca"),
    # --- geología y suelos 1:1.000.000 (IGME / IGN, dic-2026)
    "sigla": ("Sigla de la unidad cartográfica", None),
    "dominio": ("Dominio geológico", None, "grupo litológico del Mapa Geológico 1:1.000.000"),
    "litologia_generica": ("Litología genérica", None),
    "litologia": ("Litología específica", None, "roca o sedimento de la unidad cartográfica"),
    "eon_era": ("Eón o era geológica", None, "PALEOZOICO, MESOZOICO, CENOZOICO…"),
    "sistema": ("Sistema geológico", None, "periodo del tiempo geológico (Cretácico, Devónico…)"),
    "serie": ("Serie geológica", None),
    "piso": ("Piso geológico", None),
    "clase_permeabilidad": ("Clase de permeabilidad", None, "A-1, B-2, D-1… según el IGME"),
    "permeabilidad": ("Permeabilidad del terreno", None, "descripción de la formación"),
    "naturaleza_karst": ("Naturaleza de la formación karstificable", None),
    "karstificacion": ("Grado de karstificación", None),
    "riesgo_expansividad": ("Riesgo de expansividad de arcillas", None,
                            "de «sin arcillas» a «alto a muy alto»"),
    "codigo_ielig": ("Código IELIG", None),
    "interes_principal": ("Interés principal", None, "tipo de interés del lugar (IELIG)"),
    "interes_secundario": ("Interés secundario", None),
    "unidad_geologica": ("Unidad geológica", None),
    "unidad_geotectonica": ("Unidad geotectónica", None),
    "tipo_movimiento": ("Tipo de movimiento del terreno", None,
                       "deslizamiento, flujo, desprendimiento, subsidencia, colapso…"),
    "certeza_coordenadas": ("Certeza de la localización", None),
    "velocidad_movimiento": ("Velocidad del movimiento", None,
                             "clase cualitativa del IGME; no es km/h"),
    "estado_movimiento": ("Estado del movimiento", None),
    "fecha_inicio": ("Fecha de inicio del movimiento", None),
    "cota_coronacion": ("Cota de coronación", "m"),
    "longitud_max_m": ("Longitud máxima", "m"),
    "area_m2": ("Área afectada", "m²"),
    "num_muertos": ("Víctimas mortales", "personas", "según BDMOVES; vacío = sin dato"),
    "num_heridos": ("Heridos", "personas"),
    "orden_suelo": ("Orden de suelo", None, "Soil Taxonomy (USDA): ALFISOL, CALCISOL…"),
    "suborden_suelo": ("Suborden de suelo", None, "Soil Taxonomy (USDA)"),
    "grupo_suelo": ("Gran grupo de suelo", None, "Soil Taxonomy (USDA)"),
    "nombre": ("Nombre", None),
}

# Indicadores binarios del dataset de Puertos del Estado: el dataset los da 0/1 sin
# decir qué significan. Se etiqueta con su sigla y NO se traduce a ciegas.
for _sig in ("Mg", "Co", "Gs", "Gl", "Gnl", "Rr", "Rp", "Ve", "Cr"):
    SEMANTICA[_sig] = (f"Tráfico declarado «{_sig}»", None, "0/1, sigla del dataset original")

# Los campos de color son pintura del visor, no información del mundo.
COLORES = ("color", "color_tec", "color_densidad", "color_paro", "color_uso",
           "color_pib_eur", "color_pib_pc", "color_ipv_var")



def unidad_de(etiqueta: str) -> str | None:
    if not etiqueta:
        return None
    m = RE_UNIDAD.search(etiqueta)
    return m.group(1).strip() if m else None


def _tipo_valor(v) -> str:
    if isinstance(v, bool):
        return "booleano"
    if isinstance(v, int):
        return "entero"
    if isinstance(v, float):
        return "decimal"
    if isinstance(v, (list, tuple)):
        return "lista"
    if isinstance(v, dict):
        return "objeto"
    return "texto"


def _tipo_final(tipos: Counter) -> str:
    t = {k for k, n in tipos.items() if n}
    if not t:
        return "sin dato"
    if len(t) == 1:
        return t.pop()
    if t <= {"entero", "decimal"}:
        return "decimal"
    if "texto" in t and len(t - {"texto"}) == 1:
        return "texto"        # códigos numéricos que llegan como texto: manda el texto
    return "mixto(" + "+".join(sorted(t)) + ")"


def resuelve(k: str, etiquetas_capa: dict, etiquetas_global: dict):
    """Etiqueta, unidad, nota e «interno» de un campo. Cuatro fuentes en orden de confianza."""
    if k in SEMANTICA:
        v = SEMANTICA[k]
        et, u = v[0], (v[1] if len(v) > 1 else None)
        n = v[2] if len(v) > 2 else None
        return et, u, n, n == "interno"
    if k.startswith("color") or k in COLORES:
        return "Color en el mapa", None, "interno", True
    if k.endswith("__v"):
        base = resuelve(k[:-3], etiquetas_capa, etiquetas_global)[0]
        return f"{base}: verificación", None, "confirmado / parcial / estimado", True
    if k.endswith("__f"):
        base = resuelve(k[:-3], etiquetas_capa, etiquetas_global)[0]
        return f"{base}: procedencia del dato", None, "código f1…f10 del fusionado", True
    et = etiquetas_capa.get(k) or etiquetas_global.get(k)
    return (et or None), unidad_de(et or ""), None, False


def _vocabulario() -> dict:
    """Lee `datos/vocabulario.json`: la traducción a castellano de los códigos de cada fuente.
    Si el fichero no está, el diccionario sale igual, sin etiquetas de valor."""
    ruta = os.path.join(RAIZ, "datos", "vocabulario.json")
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _etiqueta_valor(voc: dict, capa: str, campo: str, codigo: str) -> str | None:
    for c in (capa, capa.replace("_", "-"), capa.replace("-", "_")):
        d = (voc.get("campos") or {}).get(c, {}).get(campo)
        if d and codigo in d:
            return d[codigo]
    comunes = voc.get("comunes") or {}
    if codigo in comunes:
        return comunes[codigo]
    return (voc.get("siglas") or {}).get(codigo)


def mide(capa: dict, etiquetas_global: dict[str, str], tope: int) -> dict:
    ficheros = _ficheros(capa)
    voc = _vocabulario()
    stats: dict[str, dict] = {}
    n_obj = 0
    with_geom = 0
    t0 = time.time()
    for ruta in ficheros:
        cuota = max(1, tope // max(1, len(ficheros)))
        tec = capa.get("tecnologia")
        for obj in _objetos_stream(ruta, 10**9 if tec else cuota):
            if tec and (obj.get("properties") or {}).get("technology_normalized") != tec:
                continue
            if tec and n_obj >= tope:
                break
            n_obj += 1
            if obj.get("geometry"):
                with_geom += 1
            props = obj.get("properties") or {}
            for k, v in props.items():
                s = stats.setdefault(k, {"n": 0, "tipos": Counter(), "vals": Counter(),
                                         "min": None, "max": None, "suma": 0.0, "num": 0,
                                         "ejemplos": []})
                if v is None or v == "":
                    continue
                s["n"] += 1
                s["tipos"][_tipo_valor(v)] += 1
                if len(s["ejemplos"]) < MAX_EJEMPLOS and v not in s["ejemplos"]:
                    if isinstance(v, (str, int, float, bool)):
                        s["ejemplos"].append(v)
                if isinstance(v, bool):
                    s["vals"][str(v).lower()] += 1
                elif isinstance(v, (int, float)):
                    s["num"] += 1
                    s["suma"] += float(v)
                    s["min"] = v if s["min"] is None else min(s["min"], v)
                    s["max"] = v if s["max"] is None else max(s["max"], v)
                    if s["vals"].__len__() < 40:
                        s["vals"][v] += 1
                else:
                    texto = str(v)[:60]
                    if len(s["vals"]) < 400 or texto in s["vals"]:
                        s["vals"][texto] += 1
        if n_obj >= tope:
            break

    etiquetas_capa = capa.get("etiquetas") or {}
    campos = {}
    for k, s in stats.items():
        etiqueta, unidad, nota, interno = resuelve(k, etiquetas_capa, etiquetas_global)
        tipo = _tipo_final(s["tipos"])
        d = {
            "etiqueta": etiqueta,
            "tipo": tipo,
            "cobertura": round(100.0 * s["n"] / n_obj, 1) if n_obj else 0.0,
            "n": s["n"],
            "ejemplo": s["ejemplos"][0] if s["ejemplos"] else None,
        }
        if not etiqueta:
            d["etiqueta"] = k.replace("_", " ").strip().capitalize()
        if unidad:
            d["unidad"] = unidad
        if nota:
            d["nota"] = nota
        if interno:
            d["interno"] = True
        if tipo in ("entero", "decimal"):
            if s["min"] is not None:
                d["min"] = s["min"]
                d["max"] = s["max"]
                if tipo == "decimal" and s["num"]:
                    d["media"] = round(s["suma"] / s["num"], 3)
            # valores solo si son un enumerado corto (códigos, años, 0/1)
            if 0 < len(s["vals"]) <= 12:
                d["valores"] = {str(k): v for k, v in s["vals"].most_common(12)}
        elif tipo == "booleano":
            d["valores"] = dict(s["vals"])
        elif tipo in ("texto", "mixto(entero+texto)"):
            if 0 < len(s["vals"]) <= MAX_VALORES:
                d["valores"] = {str(k): v for k, v in s["vals"].most_common(MAX_VALORES)}
            else:
                d["cardinalidad"] = len(s["vals"])
        if d.get("valores"):
            # La etiqueta en castellano del código, si el vocabulario la conoce. Es lo que
            # convierte «10.568 yes» en «10.568 puentes sin tipo declarado».
            traducidos = {}
            for v in d["valores"]:
                e = _etiqueta_valor(voc, capa.get("id") or "", k, str(v))
                if e:
                    traducidos[str(v)] = e
            if traducidos:
                d["valores_es"] = traducidos
        campos[k] = d

    # orden: la clave territorial primero, luego los de más cobertura
    territorial, mejor = None, 0
    claves = []
    for k in campos:
        if k in TERRITORIAL:
            tema, niv = TERRITORIAL[k]
            campos[k]["territorial"] = tema
            campos[k]["nivel"] = niv
            claves.append({"campo": k, "tema": tema, "nivel": niv,
                           "cobertura": campos[k]["cobertura"]})
            if NIVEL[niv] > mejor:
                mejor, territorial = NIVEL[niv], tema
    claves.sort(key=lambda x: (-NIVEL[x["nivel"]], -x["cobertura"]))
    campos = dict(sorted(campos.items(),
                         key=lambda kv: (0 if kv[1].get("territorial") else 1, -kv[1]["cobertura"])))
    return {
        "campos": campos,
        "clave_territorial": territorial,
        "cruce": "campo" if territorial else "geometria",
        "claves": claves,
        "muestra": n_obj,
        "con_geometria": with_geom,
        "ms": int((time.time() - t0) * 1000),
    }


# ------------------------------------------------------------------------ preguntas

def preguntas(capa: dict, campos: dict) -> list[dict]:
    """Dos o tres consultas que se pueden contestar YA con esta capa, ejecutables.

    Es lo que evita que un agente improvise: la pregunta lleva pegada la herramienta y
    los argumentos, no una sugerencia en prosa.
    """
    out = []
    cid = capa["id"]
    etiqueta = (capa.get("etiqueta") or cid).lower()
    if any(c.get("territorial") == "provincia" for c in campos.values()):
        out.append({
            "pregunta": f"«{etiqueta}»: ¿cuántos hay en cada provincia?",
            "herramienta": "es.capa.agregado",
            "argumentos": {"id": cid, "operacion": "cuenta", "zona": "provincia"},
        })
    numeric = [(k, c) for k, c in campos.items()
               if c["tipo"] in ("entero", "decimal") and c.get("unidad")
               and not c.get("interno") and c["cobertura"] >= 50]
    if numeric:
        k, c = max(numeric, key=lambda kv: kv[1]["cobertura"])
        out.append({
            "pregunta": f"¿cuánto suma «{c['etiqueta']}» por comunidad?",
            "herramienta": "es.capa.agregado",
            "argumentos": {"id": cid, "operacion": "suma", "campo": k, "zona": "comunidad"},
        })
    if capa.get("tipo") == "punto":
        out.append({
            "pregunta": f"¿qué hay de «{etiqueta}» a menos de 10 km de un punto?",
            "herramienta": "es.capa.cerca",
            "argumentos": {"id": cid, "lat": 40.4168, "lon": -3.7038, "radio_km": 10},
        })
    if not out:
        cat = [(k, c) for k, c in campos.items()
               if c.get("valores") and not c.get("interno") and c["cobertura"] >= 20]
        if cat:
            k, c = max(cat, key=lambda kv: kv[1]["cobertura"])
            out.append({
                "pregunta": f"«{etiqueta}»: ¿cómo se reparte por «{c['etiqueta']}»?",
                "herramienta": "es.capa.agregado",
                "argumentos": {"id": cid, "operacion": "cuenta", "campo": k, "limite": 20},
            })
    return out


# ---------------------------------------------------------------------------- main

def construye(tope: int) -> dict:
    cat = json.load(open(CATALOGO, encoding="utf-8"))["capas"]
    fuentes = {}
    if os.path.exists(FUENTES):
        fuentes = json.load(open(FUENTES, encoding="utf-8")).get("capas") or {}
    visor = parsea_visor()
    etiquetas_global = parsea_etiquetas()

    capas = []
    total_campos = deuda = 0
    sin_clave = []
    for cid, v in visor.items():
        if v.get("tipo") == "wms":
            continue                      # imagen servida por otro: no hay campos que medir
        base = cat.get("plantas" if v.get("tecnologia") else cid) or {}
        fte = fuentes.get(cid) or {}
        capa = dict(v)
        capa["id"] = cid
        m = mide(capa, etiquetas_global, tope)
        campos = m["campos"]
        total_campos += len(campos)
        deuda += sum(1 for c in campos.values() if c.get("sin_etiqueta"))
        if not m["clave_territorial"]:
            sin_clave.append(cid)
        capas.append({
            "id": cid,
            "etiqueta": v.get("etiqueta") or base.get("titulo") or cid,
            "grupo": v.get("grupo") or "otros",
            "tipo": v.get("tipo") or "punto",
            "fichero": v.get("fichero"),
            "descripcion": (base.get("producto") or "")[:400] or None,
            "organismo": base.get("organismo") or fte.get("fuente"),
            "licencia": (base.get("licencia") or {}).get("estado"),
            "origen": base.get("origen_txt"),
            "actualizado": fte.get("actualizado"),
            "descargado": fte.get("descargado"),
            "frecuencia": base.get("frecuencia_fuente"),
            "features": fte.get("features") if v.get("tecnologia") else base.get("features"),
            "muestra": m["muestra"],
            "clave_territorial": m["clave_territorial"],
            "cruce": m["cruce"],
            "claves": m["claves"],
            "alias": ALIAS_CAPA.get(cid) or [],
            "campos": campos,
            "preguntas": preguntas({**capa, "etiqueta": v.get("etiqueta")}, campos),
        })

    # Índice de cruce: por cada campo territorial, en cuántas capas está y con qué nivel.
    # Es lo que convierte «cruza capas» en «cruza estas 35 por `provincia`».
    indice: dict[str, dict] = {}
    for c in capas:
        for cl in c["claves"]:
            d = indice.setdefault(cl["campo"], {"tema": cl["tema"], "nivel": cl["nivel"],
                                                "capas": []})
            d["capas"].append(c["id"])
    cruces = {k: {"tema": v["tema"], "nivel": v["nivel"], "capas": len(v["capas"]),
                  "ejemplos": v["capas"][:5]}
              for k, v in sorted(indice.items(), key=lambda kv: -len(kv[1]["capas"]))}

    return {
        "_meta": {
            "generado_por": "scripts/esquema_campos.py",
            "base": "datos/catalogo.json + datos/fuentes.json + los GeoJSON",
            "fecha": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "capas": len(capas),
            "campos_distintos": len({k for c in capas for k in c["campos"]}),
            "campos_totales": total_campos,
            "campos_sin_etiqueta": deuda,
            "capas_sin_clave_territorial": sorted(sin_clave),
            "muestra_por_capa": tope,
            "cruces": cruces,
            "nota": ("La cobertura y los valores salen de una muestra declarada en `muestra`, no de la capa "
                     "entera: sirven para decidir si un filtro es viable, no como cifra publicable. "
                     "La cifra se pide a es.capa.agregado."),
            "unidad": "La unidad se toma de la etiqueta del visor («Potencia (MW)»); si el campo no la "
                      "declara, se deja fuera en vez de suponerla.",
            "cruce": "Toda capa se puede cruzar: por campo (`claves`) o, si no tiene campo territorial, "
                     "por geometría (bbox en es.capa.consulta y radio en es.capa.cerca). "
                     "`cruce` dice cuál de las dos.",
        },
        "capas": capas,
    }


def main() -> int:
    tope = TOPE
    if "--tope" in sys.argv:
        tope = int(sys.argv[sys.argv.index("--tope") + 1])
    if not os.path.exists(CATALOGO):
        print("falta datos/catalogo.json: ejecuta antes scripts/catalogo.py")
        return 1
    t0 = time.time()
    d = construye(tope)
    m = d["_meta"]
    if "--probar" not in sys.argv:
        with open(SALIDA, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        with open(RECIBO, "w", encoding="utf-8") as f:
            json.dump({
                "capa": "esquema",
                "generado_por": "scripts/esquema_campos.py",
                "fecha": m["fecha"],
                "metodo": "muestreo de los GeoJSON del visor (streaming, sin cargar el fichero entero)",
                "objetos": m["capas"],
                "campos": m["campos_totales"],
                "estado": "ok",
                "nota": m["nota"],
            }, f, ensure_ascii=False, indent=1)
        print(f"escrito {SALIDA} ({os.path.getsize(SALIDA)//1024} KB) en {time.time()-t0:.0f} s")
    print(f"capas: {m['capas']} · campos distintos: {m['campos_distintos']} · "
          f"campos sin etiqueta legible: {m['campos_sin_etiqueta']}")
    print(f"capas sin clave territorial: {len(m['capas_sin_clave_territorial'])}")
    for c in d["capas"]:
        falta = sum(1 for x in c["campos"].values() if x.get("sin_etiqueta"))
        if falta:
            print(f"  {c['id']:28s} {len(c['campos']):3d} campos · {falta:2d} sin etiqueta")
    return 0


if __name__ == "__main__":
    sys.exit(main())
