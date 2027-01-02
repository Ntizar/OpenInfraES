# -*- coding: utf-8 -*-
"""chat_openinfra.py — el asistente del visor completo de OpenInfraES.

Convierte una frase en castellano en **acciones que el mapa sabe ejecutar** y en una respuesta
con cifras sacadas de los ficheros, no del modelo.

Reparto de responsabilidades (la regla que evita las alucinaciones):

  1. **Reglas deterministas** (`intencion_local`). Las frases con forma fija —«km 10 de la A-2»,
     «llévame a Bilbao», «mezcla renta con hidráulica»— se resuelven aquí, sin modelo y sin red.
     Es el 80 % del uso real y cuesta 0 tokens.
  2. **Modelo** (`interpreta_llm`) solo cuando las reglas no reconocen la frase. Devuelve un verbo
     y una entidad; **nunca coordenadas ni cifras**.
  3. **Resolución** (`resolver`) busca la entidad en el índice real (8.128 municipios, 3.222
     estaciones del NAP, 5.797 plantas, 1.977 cámaras) y calcula con los datos. Si no la
     encuentra, lo dice: no se inventa un punto.

Acciones que entiende el visor:
  volar {centro:[lon,lat], zoom}
  capa {id, visible}
  filtrar {id, campo, op, valor}
  mezclar {coropleta:{id, campo, valor_de, dominio, paleta}, puntos:{id, tamano_por}}
  ficha {titulo, html}

    python3 chat_openinfra.py --probar              # 16 frases sin modelo
    python3 chat_openinfra.py "km 10 de la a2 foto" # una frase
"""
from __future__ import annotations

import json
import math
import gzip
import os
import shutil
import tarfile
import time
import re
import sys
import canal_datos
import unicodedata
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(RAIZ, "datos")

API = os.environ.get("NAN_API_URL", "https://api.nan.builders/v1/chat/completions")
MODELO = os.environ.get("OPENINFRA_MODEL") or os.environ.get("NAN_MODELO") or "qwen4-35b-a3b"

SISTEMA = """Eres el asistente de OpenInfraES, un visor de infraestructura de España.

Responde SIEMPRE con un único objeto JSON, sin texto alrededor:
{"verbo":"volar|encender|filtrar|mezclar|foto|contar|responder","entidad":"","campo":"","valor":"","texto":""}

- "volar": ir a un lugar. "entidad" = municipio, estación o instalación, tal cual suena.
- "encender": activar una capa. "entidad" = nombre de la capa como la diría un humano.
- "filtrar": subconjunto de una capa. "campo" y "valor".
- "mezclar": cruzar dos capas por municipio. "campo" = campo numérico de la coropleta.
- "foto": cámara de tráfico. "entidad" = «A-2 km 10».
- "contar": cuántos hay de algo en un sitio. "entidad" = «paradas de autobús en Santander».
- "responder": todo lo demás. "texto" breve, en castellano, sin markdown.
No inventes coordenadas ni cifras: si no lo sabes, usa "responder" y dilo."""

# Palabras que no son entidad. Sin esto, «llévame a Bilbao» busca el municipio «llévame a bilbao».
STOP = set("""llevame ir vamos ve ver ensename muestrame muestra abre dame pon activa enciende quiero
necesito dime dame saber dime donde esta estan hay las los la el de del en al a con que cual cuales
cuanto cuanta cuantos cuantas mas menos foto tiempo real por favor un una unos
unas y o el la los mapa visor capa capas""".split())

TECNOLOGIAS = {
    "nuclear": ("nuclear",), "nucleares": ("nuclear",),
    "eolica": ("wind",), "eolicas": ("wind",), "eolicos": ("wind",), "viento": ("wind",),
    "solar": ("solar_pv", "solar_thermal"), "solares": ("solar_pv", "solar_thermal"),
    "fotovoltaica": ("solar_pv",), "termosolar": ("solar_thermal",),
    "hidraulica": ("hydro", "pumped_hydro"), "hidraulicas": ("hydro", "pumped_hydro"),
    "hidroelectrica": ("hydro", "pumped_hydro"), "hidroelectricas": ("hydro", "pumped_hydro"),
    "hidro": ("hydro", "pumped_hydro"), "bombeo": ("pumped_hydro",),
    "gas": ("ccgt", "fuel_gas"), "ciclo": ("ccgt",), "carbon": ("coal",),
    "cogeneracion": ("cogeneration",), "biomasa": ("cogeneration",),
}

# Topónimos bilingües: el municipio se llama en una lengua y el usuario lo escribe en la otra.
# Sin esta tabla, «castellón» lleva a «Castellonet de la Conquesta» (1.000 habitantes).
ALIAS = {
    "castellon": "castello de la plana", "castello": "castello de la plana",
    "la coruna": "coruna a", "a coruna": "coruna a", "coruna": "coruna a",
    "orense": "ourense", "gerona": "girona", "lerida": "lleida",
    "san sebastian": "donostia", "donosti": "donostia",
    "palma de mallorca": "palma", "elche": "elx", "santander": "santander",
}

_CACHE: dict[str, object] = {}


# ------------------------------------------------------------------ carga
def _rel(fich) -> str:
    """«datos/simplificado/agua-embalsada.geojson» → «simplificado/agua-embalsada.geojson».

    `_carga` resuelve contra `datos/`, así que el basename solo vale para los ficheros de la raíz:
    las capas simplificadas viven en subcarpeta y con el basename no se encontraban.
    """
    f = str(fich or "")
    return f[6:] if f.startswith("datos/") else f


def _carga(nombre):
    publicada = canal_datos.ruta(nombre)
    if publicada:
        return json.loads(publicada.read_bytes())
    if nombre in _CACHE:
        return _CACHE[nombre]
    d = None
    try:
        with open(os.path.join(DATOS, nombre), encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        d = None
    _CACHE[nombre] = d
    return d


def capas() -> dict[str, dict]:
    """Las capas del visor, con los alias del diccionario pegados.

    `capas.json` trae el nombre oficial; `esquema.json` trae cómo llama la gente a cada
    capa («gasolineras» → `carburantes`). El chat busca por los dos: sin esto, la frase
    que un visitante escribe de verdad no encuentra la capa aunque el dato esté.
    """
    if "capas" in _CACHE:
        return _CACHE["capas"]
    d = _carga("capas.json") or {"capas": []}
    esq = {c["id"]: c for c in (_carga("esquema.json") or {}).get("capas", [])}
    out = {}
    for c in d["capas"]:
        extra = (esq.get(c["id"]) or {}).get("alias") or []
        if extra:
            c = {**c, "alias": list(dict.fromkeys(list(c.get("alias") or []) + extra))}
        out[c["id"]] = c
    from scripts.contexto_visor import dinamicas
    for vista in dinamicas():
        out.setdefault(vista["id"], dict(vista, fichero=None, verbos=["capa"],
                                         campos=[], alias=[], zoom_min=vista.get("zoomMin")))
    _CACHE["capas"] = out
    return out


def municipios() -> list[dict]:
    if "mun" in _CACHE:
        return _CACHE["mun"]
    d = _carga("municipios.geojson") or {"features": []}
    out = []
    for f in d["features"]:
        p = f["properties"]
        c = _centroide(f.get("geometry"))
        if not c:
            continue
        out.append({"nombre": p.get("nombre"), "norm": _norm(p.get("nombre")),
                    "cod_ine": str(p.get("cod_ine") or ""), "lat": c[1], "lon": c[0],
                    "poblacion": p.get("poblacion") or 0,
                    "provincia": p.get("provincia_nombre") or p.get("provincia")})
    _CACHE["mun"] = out
    return out


def estaciones() -> list[dict]:
    """Paradas del NAP con nombre (metro, cercanías, AVE): 3.222 puntos."""
    if "est" in _CACHE:
        return _CACHE["est"]
    out = []
    for nombre in ("nap_paradas_cercanias-renfe.geojson", "nap_paradas_metro-madrid.geojson",
                   "nap_paradas_renfe-ave.geojson", "estaciones-cercanias.geojson"):
        d = _carga(nombre) or {"features": []}
        for f in d["features"]:
            p = f.get("properties") or {}
            g = f.get("geometry") or {}
            if g.get("type") != "Point":
                continue
            n = p.get("nombre") or p.get("name") or p.get("n")
            if not n:
                continue
            out.append({"nombre": n, "norm": _norm(n), "tipo": "estación",
                        "lat": g["coordinates"][1], "lon": g["coordinates"][0]})
    _CACHE["est"] = out
    return out


def plantas() -> list[dict]:
    if "pl" in _CACHE:
        return _CACHE["pl"]
    d = _carga("plantas.geojson") or {"features": []}
    out = []
    for f in d["features"]:
        p = f["properties"]
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        out.append({"nombre": p.get("name"), "norm": _norm(p.get("name")),
                    "tech": p.get("technology_normalized"), "mw": p.get("installed_capacity_mw") or 0,
                    "municipio": p.get("municipality"), "cod_ine": str(p.get("cod_ine_municipio") or ""),
                    "ccaa": p.get("autonomous_region"), "provincia": p.get("province"),
                    "lat": g["coordinates"][1], "lon": g["coordinates"][0]})
    _CACHE["pl"] = out
    return out


def camaras() -> list[dict]:
    if "cam" in _CACHE:
        return _CACHE["cam"]
    d = _carga("dgt_camaras.geojson") or {"features": []}
    out = []
    for f in d["features"]:
        p = f["properties"]
        g = f.get("geometry") or {}
        if g.get("type") != "Point":
            continue
        try:
            km = float(str(p.get("km")).replace(",", "."))
        except (TypeError, ValueError):
            km = None
        out.append({"via": _via(p.get("carretera")), "km": km, "provincia": p.get("provincia"),
                    "destino": p.get("destino"), "imagen": p.get("imagen"),
                    "lat": g["coordinates"][1], "lon": g["coordinates"][0]})
    _CACHE["cam"] = out
    return out


def renta() -> dict[str, dict]:
    return (_carga("ine/municipios.json") or {}).get("municipios") or {}


# ------------------------------------------------------------------ utilidades
def _norm(s) -> str:
    """Sin acentos de ningún alfabeto: «València» y «Valencia» son el mismo municipio.
    Con la tabla manual se colaba la à catalana y el asistente no encontraba Valencia ni Málaga."""
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("ñ", "n").replace("ç", "c")
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def _consulta(texto) -> str:
    """Texto sin verbos ni artículos: lo que queda es la entidad que hay que buscar."""
    t = _norm(texto)
    return " ".join(p for p in t.split() if p not in STOP)


def _via(s) -> str:
    return re.sub(r"R$", "", (s or "").upper().replace("-", "").replace(" ", ""))


def _centroide(geom):
    if not geom:
        return None
    g = geom
    if g.get("type") == "Point":
        return g["coordinates"][:2]
    if g.get("type") == "Polygon":
        anillo = max(g["coordinates"], key=len)
    elif g.get("type") == "MultiPolygon":
        anillo = max((max(p, key=len) for p in g["coordinates"]), key=len)
    elif g.get("type") == "LineString":
        # sin esto, contar peajes o ríos por municipio o comunidad daba siempre cero: `_punto_de`
        # devolvía None para toda geometría lineal
        linea = g["coordinates"]
        return list(linea[len(linea) // 2][:2]) if linea else None
    elif g.get("type") == "MultiLineString":
        todas = [pt for lin in g["coordinates"] for pt in lin]
        if not todas:
            return None
        return [sum(pt[0] for pt in todas) / len(todas), sum(pt[1] for pt in todas) / len(todas)]
    else:
        return None
    if not anillo:
        return None
    pts = anillo[:-1] if len(anillo) > 1 and anillo[0] == anillo[-1] else anillo
    return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]


def _dist_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def buscar_municipio(texto, limite=3):
    obj = _consulta(texto)
    obj = ALIAS.get(obj, obj)
    if not obj:
        return []
    palabras = [p for p in obj.split() if len(p) > 2]
    if not [p for p in palabras if p not in GENERICAS]:
        # «mas grande», «el pantano»: ninguna palabra identifica un municipio. Sin esta guarda,
        # «cual es el embalse mas grande» devolvía Alhaurín el Grande. Ojo: las genéricas NO se
        # quitan cuando hay una que sí identifica, o «Alhaurín el Grande» pierde contra
        # «Alhaurín de la Torre» por población.
        return []
    res = []
    for m in municipios():
        n = m["norm"]
        if not n:
            continue
        if n == obj:
            puntos = 1000
        elif obj in n.split():
            # «Valencia» es palabra completa en «Valencia/València»; «Valencia de Alcántara» solo
            # empieza por ella. Sin esto, el asistente rutaba a un pueblo de 5.000 habitantes.
            puntos = 700
        elif n.startswith(obj):
            puntos = 400
        elif all(p in n for p in palabras):
            puntos = 100 + 20 * len(palabras)
        else:
            continue
        res.append((puntos + min(m["poblacion"] / 50000.0, 20), m))
    res.sort(key=lambda x: -x[0])
    return [m for _, m in res[:limite]]


def buscar_estacion(texto, limite=3):
    obj = _consulta(texto)
    palabras = [p for p in obj.split() if len(p) > 2] or obj.split()
    if not palabras:
        return []
    res = []
    for e in estaciones():
        n = e["norm"]
        if all(p in n for p in palabras):
            res.append((100 + (300 if n.startswith(palabras[0]) else 0), e))
    res.sort(key=lambda x: -x[0])
    return [e for _, e in res[:limite]]


# Palabras que preguntan, ordenan o piden: no identifican una capa. Sin esta lista, «¿cuántas
# gasolineras hay en Cataluña?» exigía que «cuantas», «hay» y «cataluna» estuvieran en el alias.
_NO_CAPA = {
    "cuantas", "cuantos", "cuanta", "cuanto", "hay", "existen", "existe", "tiene", "tienen",
    "total", "numero", "cantidad", "ensename", "muestrame", "dame", "ver", "lista", "listado",
    "sabes", "tienes", "quiero", "necesito", "busca", "buscar", "donde", "cual", "cuales",
    "mas", "menos", "mejor", "mejores", "peor", "peores", "barata", "baratas", "barato",
    "baratos", "cara", "caras", "caro", "caros", "precio", "precios", "cuesta", "cuestan",
    "espana", "toda", "todo", "pais", "nacional", "capital", "ciudad", "municipio", "zona",
    # tiempo: no identifica ninguna capa, y «dia» dentro de «radiactivos» o «diaria» provocaba
    # que «¿hay atascos en Barcelona el día hábil?» encendiera Residuos radiactivos
    "dia", "dias", "habil", "habiles", "laborable", "laborables", "finde", "semana", "hoy",
    "ahora", "manana", "ayer", "noche", "tarde", "verano", "invierno", "anual", "mensual",
}
_ZONAS = {"nombres": None}

# Palabras que aparecen DENTRO de nombres de municipio pero no identifican ninguno:
# «el embalse más grande» no es Alhaurín el Grande, «el pantano más grande» tampoco, y
# «la cuenca del Ebro» no es la provincia de Cuenca. Solo se descartan en la búsqueda por
# palabra suelta y en las ventanas de zona; el nombre completo («Cuenca», «Alto Campoo»)
# sigue valiendo porque se compara contra el nombre entero antes de llegar aquí.
GENERICAS = {
    "grande", "mayor", "menor", "alto", "bajo", "nuevo", "viejo", "real", "campo", "villa",
    "pueblo", "sierra", "valle", "fuente", "puente", "monte", "prado", "casa", "torre", "molino",
    "cortijo", "lugar", "norte", "sur", "este", "oeste", "centro", "nueva", "vieja", "agua",
    "aguas", "rio", "rios", "embalse", "embalses", "pantano", "presa", "capacidad", "grandes",
    "mas", "menos", "mejor", "peor", "largo", "larga", "ancho", "profundo", "hondo",
}

# «cuánta agua», «cuánta potencia»: piden una MAGNITUD, no el número de objetos. Contar
# embalses (402) cuando se pregunta por hm³ es la respuesta que hace parecer tonto al chat.
RE_MAGNITUD = re.compile(r"\bcuant[ao]s? (?:agua|potencia|energia|electricidad|capacidad|"
                         r"superficie|longitud|produccion|generacion|gwh|mwh|dinero|inversion)\b")
# «la cuenca del Ebro» es una demarcación hidrográfica, no la provincia de Cuenca.
RE_CUENCA = re.compile(r"\bcuenca (?:del|de|hidrografica)|\bhidrografic")
# Dominios que SÍ están en el visor: si el LLM contesta «no tengo acceso» sobre uno de ellos,
# no es una limitación, es que le falta la herramienta. Ese es el fallo que más veces han visto.
DOMINIOS = re.compile(
    r"luz|precio|mercado|agua|embals|pantano|caudal|rio |rios|tiempo|clima|temperatura|lluvia|"
    r"viento|trafico|atasco|congestion|camara|recarga|cargador|terremoto|sismo|incendio|fuego|"
    r"renta|poblacion|habitantes|potencia|megavat|\bmw\b|energia|generacion|gasolina|carburante|"
    r"gasoleo|aeropuerto|vuelo|ferry|contaminacion|ruido|residuo|nuclear|eolica|solar|hidraulica")
# El inventario del catálogo no es una respuesta: es un menú. Se relega al cerebro con herramientas.
RE_CATALOGO = re.compile(r"^\d+ capas (?:en|con datos)")
# «la más cara», «con más capacidad»: el ranking es una operación que las reglas no hacen
# (cuentan y encienden capas). Lo resuelve `es.capa.agregado` con orden.
RE_SUPERLATIVO = re.compile(r"\b(?:mas|mayor|menor|mejor|peor) (?:grande|grandes|capacidad|alto|alta|"
                            r"lleno|llena|caudaloso|profundo|potente|extenso|largo|renta|poblacion|"
                            r"habitantes|potencia|agua|produccion|paro|energia|superficie)\b")
RE_SIN_RESPUESTA = re.compile(r"^No tengo «|^De «.*» tengo \d+ capas?")


def _es_zona(palabra):
    """«cataluna», «madrid» o «santander» dicen DÓNDE, no qué: no identifican la capa.

    Se construye una vez con las comunidades, las provincias y los municipios que ya están en el
    repo. Sin esto, la frase más natural de un visitante («gasolineras cataluña más baratas») no
    encontraba ninguna capa y acababa en «no te he entendido».
    """
    if _ZONAS["nombres"] is None:
        nombres = set()
        for fich in ("nuts2_es.geojson", "nuts3_es.geojson"):
            for f in (_carga(fich) or {}).get("features") or []:
                n = _norm((f.get("properties") or {}).get("nombre") or "")
                if n:
                    nombres.add(n)
        for m in municipios():
            n = _norm(m.get("nombre") or "")
            if n:
                nombres.add(n)
        _ZONAS["nombres"] = nombres
    return palabra in _ZONAS["nombres"]


def buscar_capa(texto, solo_datos=False):
    """Capa que mejor responde a lo que se pide.

    `solo_datos=True` descarta las que se sirven como teselas (NAP, GTFS, vuelos): se pueden
    encender en el mapa, pero no hay fichero detrás que contar ni sumar. Sin este filtro,
    «cuántas paradas de autobús en Santander» acababa encendiendo 207.943 teselas en vez de contar.

    La frase trae tres cosas mezcladas: qué se pide, dónde y cómo ordenarlo. Solo la primera
    identifica la capa; pedir que todas las palabras estén en el alias era demasiado estricto.
    """
    obj = _consulta(texto)
    if not obj:
        return None
    palabras = [p for p in obj.split()
                if len(p) > 2 and p not in _NO_CAPA and not _es_zona(p)]
    if not palabras:
        return None
    mejor, puntos_mejor = None, 0
    for cid, c in capas().items():
        if solo_datos and not c.get("fichero"):
            continue
        alias = (_norm(c.get("etiqueta") or "") + " " + _norm(cid.replace("-", " "))
                 + " " + _norm(c.get("grupo") or "") + " " + _norm(" ".join(c.get("alias") or [])))
        if _norm(c.get("etiqueta") or "") == obj:
            puntos = 200
        elif obj in alias:
            puntos = 100
        else:
            dentro = sum(1 for p in palabras if re.search(r"\b" + re.escape(p) + r"\b", alias))
            if not dentro:
                continue
            # una palabra que casa vale 10; que casen todas las que importan, 10 más
            puntos = 10 * dentro + (10 if dentro == len(palabras) else 0)
        if puntos > puntos_mejor:
            mejor, puntos_mejor = cid, puntos
    return mejor


def tecnologia(texto):
    for palabra, tech in TECNOLOGIAS.items():
        if re.search(r"\b" + palabra + r"\b", _norm(texto)):
            return tech
    return None


# ------------------------------------------------------------------ verbos
def _dir(texto):
    """Quita el verbo y el artículo: «llévame a Calle Mayor 1» → «Calle Mayor 1»."""
    limpio = re.sub(r"^.*?\b(llevame|ll[eé]vame|vamos|ir|ve|ver|ens[eé]name|mu[eé]strame|"
                    r"busca|buscar)\s+(a\s+|al\s+|hacia\s+|para\s+)?", "", texto, flags=re.I)
    return re.sub(r"^(el|la|los|las)\s+", "", limpio.strip(), flags=re.I).strip()


def geocodifica(texto, limite=3):
    """Direcciones y portales con CartoCiudad (IGN). Sin clave y con CORS abierto.

    Faltaba justo esto: el asistente sabía ir a un municipio pero no a una calle. «Llévame a
    Calle Mayor 1, Madrid» acababa en «no te he entendido», teniendo el IGN un geocodificador
    oficial con portales, código postal y coordenadas.
    """
    limpio = _dir(texto)
    q = urllib.parse.urlencode({"q": limpio or texto})
    url = f"https://www.cartociudad.es/geocoder/api/geocoder/candidates?{q}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "OpenInfraES/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            datos = json.loads(r.read().decode("utf-8"))
    except Exception:
        return []
    # el portal manda sobre la vía, la vía sobre el municipio y el municipio sobre el topónimo:
    # «plaza del Ayuntamiento» devolvía primero una psicofórma con ese nombre y no la plaza
    orden = {"portal": 0, "via": 1, "municipio": 2, "poblacion": 3, "toponimo": 9}
    candidatos = sorted((datos or []), key=lambda x: orden.get(str(x.get("type")), 5))
    salida = []
    for x in candidatos[:limite]:
        if not (x.get("lat") and x.get("lng")):
            continue
        salida.append({"nombre": x.get("address") or x.get("poblacion") or texto,
                       "municipio": x.get("muni"), "provincia": x.get("province"),
                       "tipo": x.get("type"), "cp": x.get("postalCode"),
                       "lat": x["lat"], "lon": x["lng"]})
    return salida


VIAS = re.compile(r"\b(calle|cl|avenida|avda|av|plaza|pl|paseo|po|camino|ronda|gran v[ií]a|"
                  r"v[ií]a|r[uú]a|carrer|kalea|"
                  r"traves[ií]a|carretera|ctra|glorieta|cuesta|callej[oó]n|"
                  r"pol[ií]gono|urbanizaci[oó]n)\b", re.I)


def _municipio_en_texto(texto):
    """El municipio que se nombra dentro de una dirección, buscando palabra a palabra.

    `buscar_municipio("Avenida de Europa 8, Santander")` no lo encuentra porque compara el texto
    entero; con las palabras sueltas sí.
    """
    directo = buscar_municipio(texto, limite=1)
    if directo:
        return directo
    for w in sorted(set(_norm(texto).split()), key=len, reverse=True):
        if len(w) < 5:
            continue
        cand = buscar_municipio(w, limite=1)
        if cand and w in _norm(cand[0]["nombre"]).split():
            return cand
    return []


def _parece_direccion(texto) -> bool:
    """«Calle Mayor 1, Madrid» es una dirección aunque lleve dentro un municipio."""
    return bool(VIAS.search(texto)) and bool(re.search(r"\d", texto))


def accion_volar(texto):
    # la dirección manda sobre el municipio: si no, «Calle Mayor 1, Madrid» volaba a Madrid
    # entero y daba la sensación de que el buscador no entendía la calle
    if _parece_direccion(texto):
        g = geocodifica(texto, limite=8)
        # si el texto nombra un municipio, manda esa: «Avenida de Europa 8, Santander» devolvía
        # una Avinguda d'Europa de Sant Feliu de Guíxols porque CartoCiudad ordena por su cuenta
        mun_dicho = _municipio_en_texto(texto)
        if g and mun_dicho:
            objetivo = _norm(mun_dicho[0]["nombre"])
            g.sort(key=lambda d: 0 if _norm(d.get("municipio") or "") == objetivo else 1)
            if _norm(g[0].get("municipio") or "") != objetivo:
                # la dirección no existe donde dice el usuario («Avenida de Europa 8, Santander»
                # solo aparece en Girona): mejor llevarle al municipio que a 700 km de su casa
                m = mun_dicho[0]
                return {"verbo": "volar",
                        "texto": (f"No encuentro «{_dir(texto)}» en {m['nombre']}. "
                                  f"Te llevo a {m['nombre']} ({m.get('provincia') or '—'})."),
                        "acciones": [{"tipo": "volar", "centro": [m["lon"], m["lat"]], "zoom": 13,
                                      "etiqueta": m["nombre"]}]}
        g = g[:3]
        if g:
            d = g[0]
            donde = ", ".join(x for x in (d["municipio"], d["provincia"]) if x)
            cp = f" · {d['cp']}" if d.get("cp") else ""
            return {"verbo": "volar", "texto": f"{d['nombre']} ({donde}){cp}",
                    "acciones": [{"tipo": "volar", "centro": [d["lon"], d["lat"]], "zoom": 17,
                                  "etiqueta": d["nombre"]}],
                    "alternativas": [x["nombre"] for x in g[1:]]}
    mun = buscar_municipio(texto)
    if mun:
        m = mun[0]
        return {"verbo": "volar",
                "texto": f"{m['nombre']} ({m.get('provincia') or '—'}), {int(m['poblacion'])} hab.",
                "acciones": [{"tipo": "volar", "centro": [m["lon"], m["lat"]], "zoom": 12,
                              "etiqueta": m["nombre"]}],
                "alternativas": [x["nombre"] for x in mun[1:]]}
    est = buscar_estacion(texto)
    if est:
        e = est[0]
        return {"verbo": "volar", "texto": f"{e['nombre']} (estación del NAP)",
                "acciones": [{"tipo": "capa", "id": "nap-cercanias", "visible": True},
                             {"tipo": "volar", "centro": [e["lon"], e["lat"]], "zoom": 15,
                              "etiqueta": e["nombre"]}]}
    # «llévame a la central de Aldeadávila»: el nombre propio va al final y por delante hay
    # palabras genéricas. Se busca por la palabra más larga que sea nombre de municipio.
    for w in sorted(set(_norm(texto).split()), key=len, reverse=True):
        if len(w) < 6:
            continue
        cand = buscar_municipio(w, limite=1)
        if cand and w in _norm(cand[0]["nombre"]).split():
            m = cand[0]
            return {"verbo": "volar",
                    "texto": f"{m['nombre']} ({m.get('provincia') or '—'}), {int(m['poblacion'])} hab.",
                    "acciones": [{"tipo": "volar", "centro": [m["lon"], m["lat"]], "zoom": 12,
                                  "etiqueta": m["nombre"]}],
                    "alternativas": []}

    obj = _consulta(texto)
    for p in plantas():
        if obj and (obj in p["norm"] or p["norm"] == obj):
            return {"verbo": "volar",
                    "texto": f"{p['nombre']} · {p['mw']:.1f} MW · {p['municipio'] or '—'}",
                    "acciones": [{"tipo": "capa", "id": "plantas", "visible": True},
                                 {"tipo": "volar", "centro": [p["lon"], p["lat"]], "zoom": 14,
                                  "etiqueta": p["nombre"]}]}
    # último recurso: una dirección de verdad («Calle Mayor 1, Madrid», «Avenida de Europa 8»)
    g = geocodifica(texto)
    if g:
        d = g[0]
        donde = ", ".join(x for x in (d["municipio"], d["provincia"]) if x)
        cp = f" · {d['cp']}" if d.get("cp") else ""
        return {"verbo": "volar", "texto": f"{d['nombre']} ({donde}){cp}",
                "acciones": [{"tipo": "volar", "centro": [d["lon"], d["lat"]], "zoom": 17,
                              "etiqueta": d["nombre"]}],
                "alternativas": [x["nombre"] for x in g[1:]]}
    return None


def accion_foto(texto):
    # quita «km 10» antes de buscar la vía: si no, «KM10» se lee como carretera KM-10
    limpio = re.sub(r"\bkm\.?\s*\d+(?:[.,]\d+)?", " ", texto, flags=re.I)
    m_via = re.search(r"\b([A-Z]{1,2})[- ]?(\d{1,4})\b", limpio.upper())
    m_km = re.search(r"\bkm\.?\s*(\d+(?:[.,]\d+)?)\b", texto, re.I)
    if not m_via:
        return None
    via = _via(m_via.group(1) + m_via.group(2))
    km = float(m_km.group(1).replace(",", ".")) if m_km else 0.0
    cands = [c for c in camaras() if c["via"] == via and c["km"] is not None]
    if not cands:
        # la DGT solo cubre la red del Estado: M-30, B-20 o C-58 son municipales o autonómicas y
        # no aparecerán nunca aquí. Decirlo evita que parezca que el mapa está roto.
        tipo = "una vía municipal o autonómica" if via[:1] in ("M", "B", "C", "V", "BI", "GI") \
            else "una vía que no es de la red estatal"
        return {"verbo": "foto",
                "texto": (f"No tengo cámaras de la DGT en la {via[:1]}-{via[1:]}: las cámaras de la "
                          f"DGT son de la red del Estado y esa es {tipo}. Lo que sí tengo son las "
                          f"{sum(1 for _ in (_carga('dgt_camaras.geojson') or {}).get('features') or [])} "
                          f"de toda la red estatal."),
                "acciones": [{"tipo": "capa", "id": "dgt-camaras", "visible": True}]}
    cands.sort(key=lambda c: abs(c["km"] - km))
    c = cands[0]
    d = abs(c["km"] - km)
    if d > 20:
        return {"verbo": "foto",
                "texto": f"La cámara más cercana al km {km:g} de la {via[:1]}-{via[1:]} está en el "
                         f"km {c['km']:g} ({d:.0f} km de distancia).", "acciones": []}
    nombre_via = f"{via[:1]}-{via[1:]}"
    sentido = f" · sentido {c['destino']}" if c["destino"] else ""
    if m_km:
        texto = (f"{nombre_via} km {c['km']:g} · {c['provincia']}{sentido} "
                 f"({d:.1f} km del punto pedido)")
    else:
        # Sin km en la pregunta no se finge una distancia: «(0.0 km del punto pedido)» con la
        # cámara del km 0 es ruido, no información.
        texto = (f"{nombre_via}: {len(cands)} cámaras de la DGT. La de referencia, km {c['km']:g} "
                 f"· {c['provincia']}{sentido}. Concreto el punto con «km 12 de la {nombre_via}, foto».")
    return {"verbo": "foto",
            "texto": texto,
            "acciones": [
                {"tipo": "capa", "id": "dgt-camaras", "visible": True},
                {"tipo": "volar", "centro": [c["lon"], c["lat"]], "zoom": 13.5},
                {"tipo": "ficha", "titulo": f"{nombre_via} km {c['km']:g} · {c['provincia']}",
                 "html": f"<b>{nombre_via} km {c['km']:g}</b><br>{c['destino'] or '—'} · {c['provincia']}<br>"
                         f'<img src="{c["imagen"]}" style="width:100%;border-radius:8px;margin-top:6px">'},
            ],
            "dato": {"carretera": nombre_via, "km": c["km"], "imagen": c["imagen"]}}


def accion_mezclar(texto):
    tech = tecnologia(texto)
    if not tech:
        return None
    campo = "renta_uc_mediana" if "mediana" in _norm(texto) else "renta_uc_media"
    r = renta()
    if not r:
        return {"verbo": "mezclar", "texto": "Falta datos/ine/municipios.json para cruzar la renta.", "acciones": []}
    agg: dict[str, dict] = {}
    for p in plantas():
        if p["tech"] not in tech or not p["cod_ine"] or p["cod_ine"] not in r:
            continue
        a = agg.setdefault(p["cod_ine"], {"mw": 0.0, "n": 0, "nombre": p["municipio"]})
        a["mw"] += p["mw"]
        a["n"] += 1
    filas = []
    por_cod = {m["cod_ine"]: m for m in municipios()}
    for cod, a in agg.items():
        v = r[cod].get(campo)
        if v:
            m = por_cod.get(cod) or {}
            filas.append({"cod_ine": cod, "municipio": a["nombre"], "mw": round(a["mw"], 1),
                          "n": a["n"], "renta": v, "lat": m.get("lat"), "lon": m.get("lon")})
    if not filas:
        return {"verbo": "mezclar", "texto": "No hay municipios con las dos cosas.", "acciones": []}
    filas.sort(key=lambda x: -x["mw"])
    valores = [f["renta"] for f in filas]
    etiqueta = {"hydro": "hidráulica", "pumped_hydro": "hidráulica de bombeo", "wind": "eólica",
                "solar_pv": "solar", "solar_thermal": "termosolar", "nuclear": "nuclear",
                "ccgt": "ciclo combinado", "coal": "carbón", "cogeneration": "cogeneración",
                "fuel_gas": "gas"}[tech[0]]
    return {"verbo": "mezclar",
            "texto": (f"{len(filas)} municipios tienen {etiqueta} y renta publicada. El que más concentra: "
                      f"{filas[0]['municipio']} ({filas[0]['mw']:.0f} MW, {filas[0]['renta']} €/año)."),
            "acciones": [
                {"tipo": "capa", "id": "plantas", "visible": True},
                {"tipo": "filtrar", "id": "plantas", "campo": "technology_normalized",
                 "op": "in", "valor": list(tech)},
                {"tipo": "capa", "id": "municipios", "visible": True},
                {"tipo": "mezclar",
                 "coropleta": {"id": "municipios", "campo": "cod_ine", "valor_de": campo,
                               "dominio": [min(valores), max(valores)], "paleta": "viridis"},
                 "puntos": {"id": "plantas", "tamano_por": "installed_capacity_mw"}},
            ],
            "top": filas[:10],
            "dato": {"campo_renta": campo, "tecnologia": list(tech), "municipios": len(filas)}}


def accion_filtrar(texto):
    """«enséñame las nucleares», «muéstrame la eólica»."""
    tech = tecnologia(texto)
    if not tech:
        return None
    planta_tech = [p for p in plantas() if p["tech"] in tech]
    return {"verbo": "filtrar",
            "texto": f"{len(planta_tech)} instalaciones ({sum(p['mw'] for p in planta_tech):,.0f} MW).".replace(",", "."),
            "acciones": [{"tipo": "capa", "id": "plantas", "visible": True},
                         {"tipo": "filtrar", "id": "plantas", "campo": "technology_normalized",
                          "op": "in", "valor": list(tech)}],
            "dato": {"instalaciones": len(planta_tech),
                     "mw": round(sum(p["mw"] for p in planta_tech), 1)}}


# Capas del GTFS que no están en `const CAPAS` porque se pintan con teselas (transporte-mapa.js).
GTFS = {
    "gtfs-paradas": ("parada", "paradas", "marquesina", "andén", "anden"),
    "gtfs-bus": ("autobus", "autobuses", "bus", "guagua", "buses"),
    "gtfs-rail": ("tren", "trenes", "cercanias", "ferrocarril", "metro", "ave", "tranvia"),
    "gtfs-ferry": ("ferry", "ferris", "barco", "barcos", "maritimo", "isla"),
    "gtfs-aereo": ("vuelo", "vuelos", "avion", "aviones", "aereo", "aeropuerto"),
}
ETIQUETA_GTFS = {
    "gtfs-paradas": "las 207.943 paradas del NAP",
    "gtfs-bus": "las líneas de autobús",
    "gtfs-rail": "los trenes, metro y tranvías",
    "gtfs-ferry": "los ferris",
    "gtfs-aereo": "los vuelos (arcos AECFA entre aeropuertos)",
}


def capa_gtfs(texto):
    t = _norm(texto)
    mejor, puntos = None, 0
    for cid, palabras in GTFS.items():
        p = sum(2 if w in t.split() else (1 if w in t else 0) for w in palabras)
        if p > puntos:
            mejor, puntos = cid, p
    return mejor if puntos >= 1 else None


def lugar_exacto(texto):
    """Coincidencia de palabra completa. «camaras» no es Camarasa; «madrid» sí es Madrid."""
    obj = _consulta(texto)
    if not obj:
        return None
    for m in municipios():
        if obj == m["norm"] or obj in m["norm"].split():
            return m
    for e in estaciones():
        if obj == e["norm"] or obj in e["norm"].split():
            return e
    return None


def accion_encender(texto):
    # «llévame a Madrid» no enciende la capa «Madrid»: si el texto es un lugar de verdad y la
    # frase no pide explícitamente encender, esto no es una orden de capa.
    if not re.search(r"\b(enciende|activa|apaga|quita)\b", _norm(texto)) and lugar_exacto(texto):
        return None
    # «llévame a Calle Mayor 1, Madrid» es una dirección, no una petición de capa: sin esto,
    # «mayor» encontraba «Residencias de mayores» y el buscador dejaba de volar a la calle.
    if _parece_direccion(texto) or (VIAS.search(texto) and re.search(RE_IR, _norm(texto))):
        return None
    # «enséñame las cámaras de Barcelona» no debe encender la red de la DGT (que no tiene cámaras
    # allí) ni quedarse sin volar: lo resuelve el verbo de tráfico, que mira las tres redes.
    if re.search(r"\bcamaras?\b", _norm(texto)) and _zona_de(texto)[3]:
        r = accion_trafico("trafico " + texto)
        if r:
            return r
    if re.search(r"\b(parada|paradas|bus|autobus|autobuses|linea|lineas|tren|trenes|metro|"
                 r"ferry|ferris|barco|barcos|avion|aviones|vuelo|vuelos|aereo|aeropuerto)\b",
                 _norm(texto)):
        g = capa_gtfs(texto)
        if g:
            return {"verbo": "capa",
                    "texto": f"Enciendo {ETIQUETA_GTFS[g]} (teselas, se dibuja solo lo que ves).",
                    "acciones": [{"tipo": "capa", "id": g, "visible": True}]}
    cid = buscar_capa(texto)
    if not cid:
        return None
    c = capas()[cid]
    if c.get("licencia") == "no":
        return {"verbo": "capa",
                "texto": f"«{c['etiqueta']}» tiene licencia restringida ({c.get('organismo')}): "
                         f"la puedo enseñar aquí, pero no redistribuir.",
                "acciones": [{"tipo": "capa", "id": cid, "visible": True}]}
    return {"verbo": "capa", "texto": f"Enciendo «{c['etiqueta']}» ({c.get('organismo') or 'sin organismo'}).",
            "acciones": [{"tipo": "capa", "id": cid, "visible": True}]}


# ---------------- transporte público ----------------
# El RAPTOR vive en ~/Projects/gtfs-espana/planifica.py: índices por red + horarios por parada.
# Cargarlo cuesta ~4 s y 390 MB; se hace una vez y se reutiliza. Un lock evita dos cargas a la vez.
# El motor viaja en el repo (tp/planifica.py + tp/indices.tar.gz, 9 MB): producción no tiene
# el checkout de gtfs-espana. GTFS_DIR permite apuntar a otro sitio si hace falta.
_AQUI = os.path.dirname(os.path.abspath(__file__))
_GTFS_DIR = os.environ.get("GTFS_DIR", os.path.join(_AQUI, "tp"))
if not os.path.isdir(_GTFS_DIR):
    _GTFS_DIR = os.path.expanduser("~/Projects/gtfs-espana")
_TP = {"motor": None, "lock": None, "error": ""}
COLOR_LINEA = ["#3b82f6", "#f59e0b", "#8b5cf6", "#22c55e", "#06b6d4", "#ec4899"]


def planificador_tp():
    """Motor RAPTOR perezoso. Devuelve None si no está disponible."""
    if _TP["motor"] is not None:
        return _TP["motor"]
    if _TP["error"]:
        # un fallo puntual (timeout, OOM) no puede dejar el transporte público muerto hasta
        # reiniciar: se reintenta pasados 60 s.
        import time as _t
        if _t.time() - _TP.get("ts", 0) < 60:
            return None
    import threading
    if _TP["lock"] is None:
        _TP["lock"] = threading.Lock()
    with _TP["lock"]:
        if _TP["motor"] is None and not _TP["error"]:
            try:
                if _GTFS_DIR not in sys.path:
                    sys.path.insert(0, _GTFS_DIR)
                import planifica
                _TP["motor"] = planifica.Planificador()
            except Exception as e:
                import time as _t
                _TP["error"] = f"{type(e).__name__}: {e}"
                _TP["ts"] = _t.time()
            else:
                _TP["error"] = ""
    return _TP["motor"]


_MADRID = (39.80, 41.20, -4.65, -3.00)   # Comunidad de Madrid con holgura


def redes_de_madrid(p=None):
    """Las redes cuyas paradas están, al menos al 70 %, dentro de la Comunidad de Madrid.

    Se calcula de los índices, no de una lista a mano: si mañana entra una red nueva de la CRTM,
    entra sola. Son 14 redes y 21.000 paradas; cargarlas enteras son 0,5 s y 172 MB.
    """
    from collections import Counter
    p = p or planificador_tp()
    if not p:
        return []
    total, dentro = Counter(), Counter()
    for nodo, _nom, la, lo in p.idx:
        total[nodo[0]] += 1
        if _MADRID[0] <= la <= _MADRID[1] and _MADRID[2] <= lo <= _MADRID[3]:
            dentro[nodo[0]] += 1
    return [cid for cid, n in total.items() if n >= 20 and dentro[cid] / n >= 0.7]


def precalienta_redes(n=12, region="madrid"):
    """Deja cargadas en memoria las redes de una región (por defecto, Madrid).

    La primera consulta de una red que no está en memoria paga tres `json.load` (horarios, líneas
    y paradas). Y precargar DOCE redes cualesquiera al arrancar competía con la primera pregunta:
    medido en producción, la primera ruta tardaba 21 s porque le tocó el precalentado en marcha.
    Madrid son 0,5 s y es lo que se usa de verdad.
    """
    import time as _t
    p = planificador_tp()
    if not p:
        return []
    cids = redes_de_madrid(p) if region == "madrid" else [n for n, _ in
                                                          __import__("collections").Counter(
                                                              nodo[0] for nodo, *_ in p.idx).most_common(n)]
    hechas = []
    for cid in cids:
        t0 = _t.time()
        if p.red(cid):
            hechas.append((cid, round(_t.time() - t0, 2)))
    return hechas


def _pascua(anio):
    """Domingo de Pascua (algoritmo de Gauss). Para el Viernes Santo, que es festivo nacional."""
    a, b, c = anio % 19, anio % 4, anio % 7
    d = (19 * a + 24) % 30
    e = (2 * b + 4 * c + 6 * d + 5) % 7
    dia = 22 + d + e
    if dia > 31:
        return __import__("datetime").date(anio, 4, dia - 31)
    return __import__("datetime").date(anio, 3, dia)


def _es_festivo(fecha=None):
    """Festivos nacionales. En festivo, casi todas las redes usan el horario de domingo."""
    import datetime
    f = fecha or datetime.date.today()
    fijos = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)}
    if (f.month, f.day) in fijos:
        return True
    return f == _pascua(f.year) - datetime.timedelta(days=2)   # Viernes Santo


def _hora_ahora():
    """Hora de Madrid. El proceso puede ir en UTC y el GTFS va en hora local: sin esto los
    horarios salían una hora antes y no cuadraban con el reloj de nadie."""
    import datetime
    try:
        from zoneinfo import ZoneInfo
        ahora = datetime.datetime.now(ZoneInfo("Europe/Madrid"))
    except Exception:
        ahora = datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    # en festivo se usa el perfil de domingo: es lo que hacen casi todas las redes y sin esto
    # un 25 de diciembre salía con frecuencias de martes
    if _es_festivo(ahora.date()):
        return ahora.strftime("%H:%M"), 6
    return ahora.strftime("%H:%M"), ahora.weekday()


def rutas_tp(o, d, hora=None, dia=None, tope=3, comparar=False):
    """Opciones de transporte público entre dos sitios, con horarios del GTFS.

    Devuelve [] si el motor no está o no hay combinación. Nunca inventa: si no hay,
    se dice que no hay.
    """
    # Caché de planes: en la máquina de producción un plan tarda 18 s y «dibújame las opciones»,
    # «y si salgo a las 20:00» o repetir la misma pregunta lo volvían a calcular entero. Cinco
    # minutos de vigencia y la clave lleva la hora redondeada: dentro de ese tramo el plan es el mismo.
    global _PLANES
    _h, _ = _hora_ahora()
    _slot = _hhmm_min(str(_h)) or 0
    clave_p = (round(o["lat"], 4), round(o["lon"], 4), round(d["lat"], 4), round(d["lon"], 4),
               hora or (_slot // 5 * 5), dia, tope, comparar)
    guardado = _PLANES.get(clave_p)
    if guardado and time.time() - guardado[0] < 300:
        return [dict(x) for x in guardado[1]]
    p = planificador_tp()
    if not p:
        return []
    _t_plan0 = time.time()
    h, dd = _hora_ahora()
    # el día importa: el índice trae tres perfiles (laborable, sábado, domingo) y antes esto
    # pasaba siempre 0, así que sábados y domingos se servían con horario de laborable
    hora, dia = hora or h, (dd if dia is None else dia)
    try:
        res = p.plan((o["lat"], o["lon"]), (d["lat"], d["lon"]), hora, dia, **({"ampliar": True} if comparar else {}))
    except Exception as e:
        _TP["error"] = f"plan: {type(e).__name__}: {e}"
        _TP["ts"] = __import__("time").time()
        return []
    # Menos transbordos manda: una opción con 4 líneas y 10 minutos menos no es mejor para
    # nadie. Se queda con las que estén dentro del 25 % del mejor tiempo.
    if comparar:
        completas = []
        for r in res:
            # No recomendar como enlace un paseo largo medido en línea recta.
            if r["caminata"] > 20 or r.get("acceso", 0) > 20:
                continue
            if r.get("aeropuerto"):
                lat, lon = r["aeropuerto"]
                coche = _pide_ruta("coche", {"lat": lat, "lon": lon}, d, timeout=5)
                if not coche:
                    continue
                extra = 45 + coche["min"]
                r = dict(r, alquiler=coche, total=r["total"] + extra, llega=r["llega"] + extra)
            completas.append(r)
        # Reservar sitio a combinaciones distintas antes de repetir variantes.
        primeras, resto = {}, []
        for r in sorted(completas, key=lambda x: x["total"]):
            firma = (bool(r.get("alquiler")), tuple(sorted({t[5] for t in r["cadena"]})))
            if firma in primeras:
                resto.append(r)
            else:
                primeras[firma] = r
        res = sorted((list(primeras.values()) + resto)[:tope], key=lambda x: x["total"])
    elif res:
        tope_min = res[0]["total"] * 1.25
        res = sorted([r for r in res if r["total"] <= tope_min],
                     key=lambda r: (len(r["cadena"]), r["total"]))[:max(tope, 3)]
    out = []
    for r in res[:tope]:
        tramos = []
        for k, t in enumerate(r["cadena"]):
            sh, prev, cur, salida, llegada, modo, espera, geom = t
            red = p.red(prev[0])
            nombre_linea = red.nombre(sh)
            # Un vuelo se nombra con su número: «Vuelo IB1060 SDR→MAD». Con el genérico «IB SDRMAD»
            # ni el modelo ni el usuario sabían que ahí había un avión.
            if modo == -1 and hasattr(red, "vuelo_de"):
                num = red.vuelo_de(sh, salida)
                if num:
                    nombre_linea = "Vuelo %s %s→%s" % (num, red.por_sh[sh][0], red.por_sh[sh][1])
            tramos.append({
                "linea": nombre_linea,
                "de": (p.red(prev[0]).pm.get(prev[1]) or ["?"])[0],
                "a": (p.red(cur[0]).pm.get(cur[1]) or ["?"])[0],
                "salida": _hhmm(salida), "llega": _hhmm(llegada), "espera": round(espera),
                "color": COLOR_LINEA[k % len(COLOR_LINEA)], "geom": geom or [],
                "avion": modo == -1,
            })
        if r.get("alquiler"):
            coche = r["alquiler"]
            tramos.append(dict(linea="Coche de alquiler (estimación, 45 min de recogida)",
                               de=r["destino"], a=d["nombre"], espera=45, avion=False,
                               salida=_hhmm(r["llega"] - coche["min"]), llega=_hhmm(r["llega"]),
                               color="#3b82f6", geom=coche["geom"]))
        linea_completa = []
        for t in tramos:
            for c in t["geom"]:
                if not linea_completa or linea_completa[-1] != c:
                    linea_completa.append(c)
        out.append({
            "lineas": [t["linea"] for t in tramos],
            "tramos": tramos, "geom": linea_completa,
            "salida": tramos[0]["salida"] if tramos else _hhmm(r["llega"] - r["total"]),
            "llega": _hhmm(r["llega"]), "min": round(r["total"]),
            "caminata": round(r["caminata"]), "acceso": round(r.get("acceso", 0)),
            "inicio": hora, "dia_llegada": int(r["llega"] // 1440),
        })
    _TP["t_plan"] = round(time.time() - _t_plan0, 2)
    _PLANES[clave_p] = (time.time(), [dict(x) for x in out])
    if len(_PLANES) > 300:
        for k in list(_PLANES)[:100]:
            _PLANES.pop(k, None)
    return out


_COMPLETO = os.environ.get("GTFS_COMPLETO",
                           os.path.expanduser("~/Projects/gtfs-espana/data/completo"))
# En producción no hay checkout del pipeline: los horarios viajan como assets de un release y
# se baja solo la red que se consulta (red_<cid>.tar.gz), una vez.
_COMPLETO_CACHE = os.environ.get("OPENINFRAES_GTFS_COMPLETO",
                                 os.path.expanduser("~/.cache/openinfraes-gtfs-completo"))
_RELEASE = os.environ.get("OPENINFRAES_GTFS_RELEASE",
                          "https://github.com/Ntizar/gtfs-espana/releases/download/gtfs-completo/red_{}.tar.gz")
_PLANES = {}
_SALIDAS = {}
_SALIDAS_MOTIVO = {}   # (cid, sid, fecha) -> por qué no hay salidas (vacío = sí las hay)
_META_RED = {}
_BAJANDO = {}
_BAJANDO_LOCK = None
# Motivo por el que no se pudo bajar una red: se enseña en /api/salud. Un «no hay salidas» sin
# causa es un diagnóstico imposible desde fuera del contenedor.
_BAJA_ERROR = {}


def _baja_red(cid, limite_mb=None):
    """Trae del release el tar de una red. Devuelve la carpeta o None.

    Descarga atómica (a .par y renombrado) para que un corte no deje media red en cache, y con
    lock por red para no bajarla dos veces si llegan dos peticiones a la vez.
    """
    global _BAJANDO_LOCK
    import threading
    if _BAJANDO_LOCK is None:
        _BAJANDO_LOCK = threading.Lock()
    cid = str(cid)
    dst = os.path.join(_COMPLETO_CACHE, cid)
    if os.path.exists(os.path.join(dst, "st.txt.gz")):
        return dst
    with _BAJANDO_LOCK:
        ya = _BAJANDO.get(cid)
        if ya is None:
            ya = _BAJANDO[cid] = threading.Lock()
    with ya:
        if os.path.exists(os.path.join(dst, "st.txt.gz")):
            return dst
        try:
            os.makedirs(_COMPLETO_CACHE, exist_ok=True)
            tmp_tar = os.path.join(_COMPLETO_CACHE, cid + ".par")
            req = urllib.request.Request(_RELEASE.format(cid),
                                         headers={"User-Agent": "OpenInfraES"})
            with urllib.request.urlopen(req, timeout=180) as r:
                # Una red de 56 MB (Cataluña) tarda 90 s en bajar y parsear: dentro de una pregunta
                # eso no es un dato, es una espera. Si supera el límite se contesta con lo que ya
                # se sabe (líneas + franja) y la red se bajará en otra consulta o en el refresco.
                tam = int(r.headers.get("Content-Length") or 0)
                if limite_mb and tam > limite_mb * 1_000_000:
                    _TP["baja_error"] = f"{cid}: {tam // 1_000_000} MB, por encima del límite de {limite_mb} MB"
                    return None
                with open(tmp_tar, "wb") as f:
                    while True:
                        trozo = r.read(1 << 20)
                        if not trozo:
                            break
                        f.write(trozo)
            if os.path.getsize(tmp_tar) < 200:
                os.remove(tmp_tar)
                return None
            with tarfile.open(tmp_tar, "r:gz") as t:
                t.extractall(_COMPLETO_CACHE)
            os.remove(tmp_tar)
            _poda_cache()
            return dst if os.path.exists(os.path.join(dst, "st.txt.gz")) else None
        except Exception as e:
            _TP["baja_error"] = f"{type(e).__name__}: {e}"[:160]
            return None


def _dir_indices():
    """Dónde están paradas/, lineas/ y horarios/: al lado del motor o descomprimidos en cache.

    Misma regla que planifica._indices(): en producción el repo trae indices.tar.gz y se
    descomprime en ~/.cache/openinfraes-gtfs la primera vez.
    """
    # Manda el planificador: él descomprime indices.tar.gz en DATOS/gtfs y sabe dónde quedó.
    # Antes había dos respuestas distintas para «dónde están los índices» y en el contenedor
    # una apuntaba a /app/tp, donde no había paradas/1066.json.
    try:
        if _GTFS_DIR not in sys.path:
            sys.path.insert(0, _GTFS_DIR)
        import planifica
        if os.path.isdir(os.path.join(planifica.AQUI, "paradas")):
            return planifica.AQUI
    except Exception:
        pass
    for c in (os.path.join(os.environ.get("DATOS") or "/nonexistent", "gtfs"),
              _GTFS_DIR,
              os.environ.get("OPENINFRAES_GTFS")
              or os.path.join(os.path.expanduser("~"), ".cache", "openinfraes-gtfs")):
        if c and os.path.isdir(os.path.join(c, "paradas")):
            return c
    return _GTFS_DIR


def _poda_cache(tope_mb=700):
    """La cache de horarios no puede llenar el disco de producción: se tiran las redes que llevan
    más tiempo sin consultarse hasta bajar del tope."""
    try:
        redes = []
        for n in os.listdir(_COMPLETO_CACHE):
            d = os.path.join(_COMPLETO_CACHE, n)
            if not os.path.isdir(d):
                continue
            tam = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)
                      if os.path.isfile(os.path.join(d, f)))
            redes.append((os.path.getmtime(d), tam, d))
        total = sum(t for _, t, _ in redes) / 1048576
        if total <= tope_mb:
            return
        for _, tam, d in sorted(redes):
            shutil.rmtree(d, ignore_errors=True)
            total -= tam / 1048576
            if total <= tope_mb * 0.8:
                break
    except Exception:
        pass


def _red_completa(cid, descargar=True, limite_mb=None):
    """Metadatos de una red del extractor completo: servicios, calendario y nombres de parada.

    `descargar=False` se usa para las paradas secundarias de una misma ficha: solo se trae del
    release la red de la parada principal, no tres seguidas (44 s en la primera consulta).
    """
    cid = str(cid)
    if cid in _META_RED:
        return _META_RED[cid]
    d = os.path.join(_COMPLETO, cid)
    if not os.path.isdir(d):
        d = os.path.join(_COMPLETO_CACHE, cid)
    if not os.path.isdir(d):
        d = _baja_red(cid, limite_mb) if descargar else None
        if not d:
            return None
    try:
        serv = json.load(open(os.path.join(d, "servicio.json"), encoding="utf-8"))
        base = _dir_indices()
        pm = json.load(open(os.path.join(base, "paradas", cid + ".json"), encoding="utf-8"))
        lin = json.load(open(os.path.join(base, "lineas", cid + ".json"), encoding="utf-8"))
    except Exception as e:
        # No se cachea el fallo: si la red no se pudo bajar o descomprimir, la siguiente consulta
        # debe reintentarlo. Cachear None la dejaba muerta hasta reiniciar el contenedor.
        _TP["meta_error"] = f"{cid}: {type(e).__name__}: {e}"[:160]
        return None
    _META_RED[cid] = {"dir": d, "serv": serv, "pm": pm, "lin": lin}
    return _META_RED[cid]


def _fecha_madrid():
    import datetime
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Madrid")).date()
    except Exception:
        return datetime.date.today()


_ACTIVOS = {}   # (cid, fecha) -> set de servicios activos: calcularlo cuesta una pasada por 736k
                # excepciones en las redes grandes y no cambia en todo el día


def _activos_hoy(serv, fecha=None, cid=None):
    """Qué servicios corren HOY según calendar/calendar_dates del propio feed.

    La versión anterior añadía **todas** las excepciones de tipo 1 sin mirar la fecha: un servicio
    especial de un festivo de agosto se daba por activo todos los días del año, así que sábados y
    domingos mostraban viajes que no existen. Y las de tipo 2 (servicio suprimido) no se restaban.
    """
    fecha = fecha or _fecha_madrid()
    chave = (cid, fecha.isoformat())
    if cid and chave in _ACTIVOS:
        return _ACTIVOS[chave]
    _, dia = _hora_ahora()          # 0 lunes … 6 domingo
    cal = serv.get("calendario") or {}
    if not cal:
        # sin calendario base no hay con qué contrastar las excepciones: filtrar por ellas dejaría
        # la parada sin ninguna salida (el feed 1391 tiene 3.890 viajes y 0 servicios en calendar).
        # En ese caso vale todo, que es lo que el feed permite saber.
        return None
    act = {sid for sid, v in cal.items() if len(v) > 6 and str(v[dia]) in ("1", "true", "True")}
    f = fecha.strftime("%Y%m%d")
    for ex in (serv.get("excepciones") or []):
        try:
            sid, fx, tipo = ex[0], str(ex[1]), str(ex[2])
        except (IndexError, TypeError):
            continue
        if fx != f:
            continue
        if tipo == "1":
            act.add(sid)          # servicio añadido ese día concreto
        elif tipo == "2":
            act.discard(sid)      # servicio suprimido ese día concreto
    if cid:
        _ACTIVOS[chave] = act
    return act


def _filas_emt(f, sid):
    """EMT 896. Una fila por parada, trip_id al inicio. Lee por bloques de viajes.
    Conserva el final de cada bloque para obtener el destino aunque el viaje
    aparezca en varios bloques. La lectura normal decide por stop_sequence.
    """
    objetivo = b"," + sid.encode() + b","
    decimal = b"," + sid.encode() + b".0,"
    patron = re.compile(rb"(?m)^([^,\r\n]+),[^\n]*\n(?:\1,[^\n]*\n)*")
    while True:
        parte = f.read(1024 * 1024)
        if not parte:
            break
        if not parte.endswith(b"\n"):
            parte += f.readline()
        if not parte.endswith(b"\n"):
            parte += b"\n"
        for viaje in patron.finditer(parte):
            inicio, fin = viaje.span()
            # En la EMT las filas están ordenadas por secuencia dentro del viaje.
            # Cuando contiene la parada, leer todas sus filas con el lector habitual.
            if parte.find(objetivo, inicio, fin) >= 0 or parte.find(decimal, inicio, fin) >= 0:
                yield from parte[inicio:fin].decode("utf-8", "replace").splitlines()
            else:
                ultimo = parte.rfind(b"\n", inicio, fin - 1) + 1
                yield parte[max(inicio, ultimo):fin].decode("utf-8", "replace")


def salidas_parada(cid, sid, n=6, descargar=True):
    """Próximas salidas reales de una parada: hora, línea y destino.

    Sale del stop_times entero del NAP, no de las frecuencias agregadas: es la hora de paso que
    el operador publica. Dos pasadas por red (una por consulta, cacheada): la primera recoge los
    viajes que paran aquí, la segunda busca el terminal de cada uno para decir el destino.
    """
    cid, sid = str(cid), _sid(sid)
    # la clave lleva la FECHA: antes era (cid, sid) y la primera consulta de un día se servía
    # también al día siguiente, así que el sábado podía estar viendo el horario del viernes
    clave = (cid, sid, _fecha_madrid().isoformat())
    if clave in _SALIDAS:
        # La caché guarda el día entero; el «a partir de ahora» se aplica al servir. Devolver la
        # lista tal cual hacía que la segunda consulta enseñara las salidas de las 04:24.
        return [o for o in _SALIDAS[clave] if o["min"] >= _ahora_min() - 2][:n]
    red = _red_completa(cid, descargar)
    if not red:
        # no se cachea el vacío si faltaba bajarla: la siguiente consulta sí la trae
        _SALIDAS_MOTIVO[clave] = "esta red no está descargada (falló al bajar el release)"
        return []
    st = os.path.join(red["dir"], "st.txt.gz")
    if not os.path.exists(st):
        _SALIDAS[clave] = []
        _SALIDAS_MOTIVO[clave] = "la red no trae stop_times (solo frecuencias)"
        return []
    activos = _activos_hoy(red["serv"], cid=cid)
    trips = red["serv"].get("trips") or {}
    ahora = _ahora_min()

    _SALIDAS_MOTIVO.pop(clave, None)
    # Una sola pasada: se recoge el terminal de cada viaje (última parada) y las apariciones de
    # esta parada. Dos pasadas sobre un stop_times de 100 MB eran 8 s por la primera consulta.
    pasan, terminal = {}, {}
    _T0_PASADA = time.time()
    with gzip.open(st, "rb") as f:
        cab = f.readline().decode("utf-8-sig").strip().split(",")
        try:
            i_trip, i_dep, i_arr = cab.index("trip_id"), cab.index("departure_time"), cab.index("arrival_time")
            i_stop, i_seq = cab.index("stop_id"), cab.index("stop_sequence")
        except ValueError:
            _SALIDAS[clave] = []
            return []
        # Presupuesto de tiempo: el stop_times de la EMT de Madrid son millones de filas y una
        # pasada en Python se iba a 83 s. Fuera de un presupuesto así no hay dato: hay espera.
        # A los 4 s se corta, se devuelve lo encontrado y se dice en el motivo.
        tope_s, n_linea, cortado = 4.0, 0, False
        emt = cid == "896" and (i_trip, i_stop, i_seq) == (0, 3, 4)
        filas = _filas_emt(f, sid) if emt else (l.decode("utf-8", "replace") for l in f)
        for linea in filas:
            n_linea += 1
            if n_linea % 200000 == 0 and time.time() - _T0_PASADA > tope_s:
                cortado = True
                break
            c = linea.rstrip("\n").split(",")
            if len(c) <= i_seq:
                continue
            try:
                sq = int(c[i_seq] or 0)
            except ValueError:
                continue
            tid = c[i_trip]
            ult = terminal.get(tid)
            if ult is None or sq > ult[0]:
                terminal[tid] = (sq, c[i_stop])
            if _sid(c[i_stop]) != sid:
                continue
            hora = c[i_dep] or c[i_arr]
            m = _hhmm_min(hora)
            if m is None:
                continue
            t = trips.get(tid)
            if not t or (activos is not None and t[1] not in activos):
                continue
            pasan[tid] = (m, t[0], sq)
    if cortado:
        # No se cachea como si fuera la lista completa: se ha leído solo la cabeza del fichero.
        _SALIDAS_MOTIVO[clave] = ("stop_times demasiado grande: pasada cortada a los 4 s "
                                  f"({n_linea // 1000} mil filas)")
        return []
    if not pasan:
        _SALIDAS[clave] = []
        return []

    out, vistos = [], set()
    for tid, (m, rid, _sq) in sorted(pasan.items(), key=lambda x: x[1][0]):
        nom_ruta, modo = str(rid), None
        info = red["lin"].get(rid) or red["lin"].get(str(rid))
        if isinstance(info, list) and info:
            nom_ruta, modo = str(info[0]), (info[1] if len(info) > 1 else None)
        dest = ""
        if tid in terminal:
            pp = red["pm"].get(terminal[tid][1]) or []
            dest = pp[0] if pp else ""
        # el mismo tren aparece en varios trip_id del feed: se anuncia una vez
        f = ("%02d:%02d" % (m // 60 % 24, m % 60), nom_ruta, dest)
        if f in vistos:
            continue
        vistos.add(f)
        out.append({"hora": f[0], "min": m, "linea": nom_ruta, "modo": modo, "destino": dest})
    # se cachea el día entero y el «a partir de ahora» se aplica al servir. Antes se cortaba
    # antes de cachear y la lista se quedaba congelada en la hora de la primera consulta: a las
    # 18:00 el sábado seguía enseñando las salidas de las 08:00 y nada más.
    _SALIDAS[clave] = out
    ahora = _ahora_min()
    proximas = [o for o in out if o["min"] >= ahora - 2]
    if not proximas:
        _SALIDAS_MOTIVO[clave] = ("hoy no quedan salidas a partir de esta hora" if out
                                  else "sin viajes para hoy en el stop_times")
    return proximas[:n]


def _hhmm_min(t):
    """'HH:MM:SS' o 'HH:MM' a minutos desde medianoche. El GTFS usa 25:10 para el búho."""
    if not t:
        return None
    p = str(t).strip().split(":")
    try:
        return int(p[0]) * 60 + int(p[1])
    except (ValueError, IndexError):
        return None


def _ahora_min():
    # _hora_ahora() devuelve ("HH:MM", día) en hora de Madrid
    h, _ = _hora_ahora()
    return _hhmm_min(h) or 0


def _sid(x) -> str:
    """Identificador de parada en texto. En el índice del NAP algunos ids son números y llegan
    como 8.0 mientras el stop_times dice «8»; comparar str(8.0) con «8» no encuentra nada."""
    s = str(x)
    return s[:-2] if s.endswith(".0") else s


_FREC_METRO: dict = {"datos": None, "mtime": 0.0}


def _sin_tildes(s) -> str:
    s = unicodedata.normalize("NFD", (s or "").strip().upper())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _frecuencias_metro() -> dict | None:
    """Franjas de frecuencia del CRTM (las escribe scripts/horarios_frecuencia.py).

    Se cachea por mtime: son ~480 KB y un job horario las reescribe."""
    if canal_datos.ruta("horarios/metro-madrid.json"):
        return _carga("horarios/metro-madrid.json")
    ruta = os.path.join(DATOS, "horarios", "metro-madrid.json")
    try:
        marca = os.path.getmtime(ruta)
    except OSError:
        return None
    if _FREC_METRO["datos"] is None or _FREC_METRO["mtime"] != marca:
        try:
            with open(ruta, encoding="utf-8") as f:
                _FREC_METRO["datos"] = json.load(f)
            _FREC_METRO["mtime"] = marca
        except Exception:  # noqa: BLE001
            return None
    return _FREC_METRO["datos"]


def _filas_frecuencia(cid, nombre, dia) -> list:
    """Horario de una estación de metro en la forma del índice del NAP:
    [[linea, modo, [perfil_LV, perfil_sabado, perfil_domingo]]].

    Hace falta porque el índice del NAP no trae domingo en NINGUNA estación de Madrid (el
    servicio dominical viaja en calendar_dates, no en calendar): sin esto, el domingo el chat
    decía «no hay ninguna parada de metro en 600 m» en la Puerta del Sol. La fuente buena es
    frequencies.txt del CRTM, que sí trae el patrón de domingo.
    """
    if str(cid) != "933" or not nombre:
        return []
    d = _frecuencias_metro()
    if not d:
        return []
    estacion = (d.get("paradas") or {}).get(_sin_tildes(nombre)) or {}
    perfil = 0 if dia <= 4 else (1 if dia == 5 else 2)
    fuera: dict[str, dict] = {}
    for v in estacion.values():
        if (v.get("dia") or "")[dia:dia + 1] != "1":
            continue
        fr = [f for f in (v.get("franjas") or []) if len(f) >= 3 and f[2]]
        if not fr:
            continue
        off = int(v.get("offset") or 0)
        g = fuera.setdefault(str(v.get("linea") or ""), {"ini": 10 ** 9, "fin": 0, "cada": [],
                                                         "n": 0})
        g["ini"] = min(g["ini"], min(f[0] for f in fr) + off)
        g["fin"] = max(g["fin"], max(f[1] for f in fr) + off)
        g["cada"] += [f[2] for f in fr]
        g["n"] += 1
    filas = []
    for linea, g in fuera.items():
        if not linea or not g["cada"]:
            continue
        cada = max(1, round(sum(g["cada"]) / len(g["cada"]) / 60))
        # las franjas vienen en SEGUNDOS; el índice del NAP habla en minutos ("25:00" = 01:00 +1d)
        ini, fin = int(round(g["ini"] / 60)), int(round(g["fin"] / 60))
        perfiles = [None, None, None]
        perfiles[perfil] = [g["n"], "%02d:%02d" % (ini // 60, ini % 60),
                            "%02d:%02d" % (fin // 60, fin % 60), cada]
        filas.append([linea, 1, perfiles])
    return filas


def parada_cerca(lat, lon, radio=400, tope=3, modo=None, num_salidas=5, semana=False):
    """Paradas junto a un punto, con sus líneas y frecuencias.

    horarios/<cid>.json es {sid: [[linea, modo, [3 perfiles]]]}, y cada perfil es
    [id, "HH:MM", "HH:MM", cada_cuantos_minutos] o null. El índice solo trae los días laborables
    para muchas redes: si hoy no hay dato se enseña el laborable y se dice.

    Las paradas se agrupan por nombre: «Sol» es una parada con metro y varios buses, no cuatro
    paradas sueltas de una línea cada una.
    """
    p = planificador_tp()
    if not p:
        return []
    try:
        cerca = p.cerca(lat, lon, max(radio, 900))
    except Exception:
        return []
    _, dia_hoy = _hora_ahora()
    grupos = {}
    for d, nodo, nom, la, lo in cerca:
        red = p.red(nodo[0])
        if not red:
            continue
        # El índice del NAP no publica el domingo de Madrid: si no hay fila para hoy se lee la
        # frecuencia oficial del CRTM (_filas_frecuencia) antes de dar la parada por vacía.
        filas = list(red.hor.get(nodo[1]) or [])
        if semana and str(nodo[0]) == "933":
            for dia_ref in (dia_hoy if dia_hoy < 5 else 0, 5, 6):
                filas.extend(_filas_frecuencia(nodo[0], nom, dia_ref))
        elif not filas:
            filas = _filas_frecuencia(nodo[0], nom, dia_hoy)
        if not filas:
            continue
        # El filtro de modo va AQUÍ, no después de recortar: en Moyúa (Bilbao) las cuatro paradas
        # más cercanas son de Bizkaibus y Bilbobus, así que pedir «metro» devolvía «no hay nada»
        # con la boca del metro a 500 m.
        if modo is not None and not any(
                isinstance(L, list) and len(L) > 1 and L[1] == modo
                for L in filas):
            continue
        clave = (_norm(nom) or nom).strip()
        g = grupos.get(clave)
        if not g:
            g = grupos[clave] = {"nombre": nom, "lat": la, "lon": lo, "metros": round(d),
                                 "red": nodo[0], "id": _sid(nodo[1]), "lineas": {}, "dias": set()}
        elif d < g["metros"]:
            g.update({"lat": la, "lon": lo, "metros": round(d), "red": nodo[0], "id": _sid(nodo[1])})
        for L in filas:
            if not isinstance(L, list) or len(L) < 3:
                continue
            if semana and str(L[0] or "").strip():
                for j, tramo in enumerate((L[2] or [])[:3]):
                    if not tramo or len(tramo) < 4:
                        continue
                    franjas = g.setdefault("semana", [{}, {}, {}])
                    franjas[j].setdefault((str(L[0]), L[1]), {
                        "linea": str(L[0]), "modo": L[1], "desde": tramo[1],
                        "hasta": tramo[2], "cada": tramo[3]})
            periodos = L[2] or []
            # `periodos` tiene TRES entradas (laborable, sábado, domingo), no siete: comparar el
            # día de la semana (0-6) contra su longitud mandaba sábado y domingo al `else` y
            # acababan mostrando el primero no nulo, que es el de laborable.
            perfil = 0 if dia_hoy <= 4 else (1 if dia_hoy == 5 else 2)
            dia = perfil if (perfil < len(periodos) and periodos[perfil]) else None
            if dia is None:
                if semana:
                    continue
                # ese día no hay servicio: se dice, no se enseña el horario de un martes
                g["dias"].add("sin servicio hoy")
                continue
            per = periodos[dia]
            if not per or len(per) < 4:
                continue
            if not str(L[0] or "").strip():   # líneas sin código no dicen nada al usuario
                continue
            k = (str(L[0]), L[1])
            if k in g["lineas"]:
                continue
            g["lineas"][k] = {"linea": str(L[0]), "modo": L[1], "desde": per[1],
                              "hasta": per[2], "dia": dia,
                              # intervalo medio publicado (per[3]): sirve cuando no se pueden
                              # leer las horas de paso reales del stop_times
                              "cada": per[3] if len(per) > 3 else None}
    out = []
    for g in sorted(grupos.values(), key=lambda x: x["metros"])[:tope]:
        if semana and g["metros"] > radio:
            continue
        lineas = sorted(g["lineas"].values(),
                        key=lambda x: (x["modo"] if isinstance(x["modo"], int) else 99, x["linea"]))
        salidas = []
        clave_sal = (str(g["red"]), str(g["id"]), _fecha_madrid().isoformat())
        try:
            salidas = salidas_parada(g["red"], g["id"], num_salidas, descargar=(len(out) < 2))
        except Exception as e:
            salidas = []
            _SALIDAS_MOTIVO[clave_sal] = f"error leyendo stop_times: {type(e).__name__}"
        # el motivo viaja al visor: una parada sin salidas no puede quedarse en blanco sin decir
        # si es que no hay, si la red no trae stop_times o si no se pudo bajar
        out.append({"nombre": g["nombre"], "lat": g["lat"], "lon": g["lon"],
                    "metros": g["metros"], "red": g["red"], "id": g["id"],
                    "lineas": lineas[:14], "salidas": salidas, "dias": sorted(g["dias"]),
                    "salidas_motivo": _SALIDAS_MOTIVO.get(clave_sal) if not salidas else None})
        if semana:
            out[-1]["semana"] = [list(v.values()) for v in g.get("semana", [{}, {}, {}])]
            out[-1]["perfil"] = min(2, max(0, dia_hoy - 4))
    return out


def _hhmm(minutos):
    m = int(round(minutos)) % 1440
    return "%02d:%02d" % (m // 60, m % 60)


SERV_RUTA = {
    "coche": "https://router.project-osrm.org/route/v1/driving/",
    "bici": "https://routing.openstreetmap.de/routed-bike/route/v1/driving/",
    "pie": "https://routing.openstreetmap.de/routed-foot/route/v1/driving/",
}
MODO_RUTA = {
    "coche": "coche", "cochera": "coche", "conducir": "coche", "carretera": "coche", "vial": "coche",
    "bici": "bici", "bicicleta": "bici", "pie": "pie", "andando": "pie", "caminando": "pie",
}


def _lugar(texto):
    """Municipio o estación: lo que el asistente sabe situar en el mapa."""
    mun = buscar_municipio(texto, 1)
    if mun:
        m = mun[0]
        return {"nombre": m["nombre"], "lat": m["lat"], "lon": m["lon"], "tipo": "municipio"}
    est = buscar_estacion(texto, 1)
    if est:
        e = est[0]
        return {"nombre": e["nombre"], "lat": e["lat"], "lon": e["lon"], "tipo": "estación"}
    return None


_NOMBRES_TP = None


def _nombres_tp():
    """Lista normalizada de paradas de todas las redes, una vez por proceso.

    Sin esto, «cómo llego a Atocha» no tenía dónde caerse: `_lugar()` solo conoce municipios y
    estaciones del catálogo, así que el destino se quedaba en «no encuentro Atocha» y la respuesta
    era un «no he podido trazar la ruta». Las paradas del GTFS son 165.000 nombres: se normalizan
    una vez (≈1,5 s) y luego la búsqueda es una pasada de lista.
    """
    global _NOMBRES_TP
    if _NOMBRES_TP is not None:
        return _NOMBRES_TP
    p = planificador_tp()
    _NOMBRES_TP = []
    if not p:
        return _NOMBRES_TP
    for nodo, nom, la, lo in p.idx:
        n = _norm(str(nom))
        if n:
            _NOMBRES_TP.append((n, nodo, str(nom), la, lo))
    return _NOMBRES_TP


def lugar_tp(texto, lat=None, lon=None):
    """«Atocha», «Sol», «Aeropuerto» -> una parada real del GTFS, la más cercana al usuario.

    Prefiere coincidencia exacta, luego «empieza por», luego «contiene»; a igualdad, la más cerca
    de quien pregunta. Devuelve None si no hay nada parecido (y entonces se dice, no se inventa).
    """
    t = _norm(re.sub(r"^(a|hacia|hasta|para|en|al|hasta el|hasta la)\s+", "", (texto or "").strip()))
    if not t:
        return None
    # Ojo con los homónimos: primero el municipio o el aeropuerto, después las paradas.
    lejano = _sitio_lejano(t)
    if lejano:
        return lejano
    # «Aeropuerto de Barajas» entero solo casa con la terminal de carga, porque es la única parada
    # con esas tres palabras. Se prueba la frase completa y, si no hay nada, la palabra cabecera.
    intentos = [(t, 0.0)]
    piezas = [w for w in t.split() if len(w) > 2 and w not in _VACIAS]
    if piezas and piezas[0] != t:
        intentos.append((piezas[0], 0.6))   # la palabra cabecera puntúa un pelín peor
    mejor = None
    for intento, extra in intentos:
        for cand in _lugar_tp_una(intento, lat, lon, extra):
            if mejor is None or cand[0] < mejor[0]:
                mejor = cand
    if mejor is None:
        return None
    nota, d, nodo, nom, la, lo = mejor
    return {"nombre": nom, "lat": la, "lon": lo, "tipo": "parada", "red": nodo[0], "id": nodo[1],
            "dist_km": round(d, 2)}


_VACIAS = {"de", "del", "la", "el", "los", "las", "en", "al", "a", "y", "con", "por", "para"}


def _nucleo_viaje(m):
    """El centroide del término puede quedar fuera de la red de transporte."""
    clave = (m["cod_ine"], m["norm"])
    if "nucleos_viaje" not in _CACHE:
        indice = {}
        for f in (_carga("nucleos.geojson") or {}).get("features", []):
            props = f["properties"]
            g = f.get("geometry") or {}
            coords = g.get("coordinates")
            if g.get("type") == "MultiPoint" and coords:
                k = (str(props.get("codine") or "")[:5], _norm(props.get("nombre")))
                indice.setdefault(k, coords[0])
        _CACHE["nucleos_viaje"] = indice
    return _CACHE["nucleos_viaje"].get(clave, (m["lon"], m["lat"]))


def _sitio_lejano(t):
    """Municipio o aeropuerto que se llama así, aunque esté lejos.

    «Palma de Mallorca» caía en «La Palma - San Andrés», una parada de autobús de Madrid que
    también se llama así y pilla más cerca de quien pregunta. Lo mismo «Tenerife» o «Ibiza».
    Cuando el nombre es de un municipio o de un aeropuerto, ese manda: nadie pregunta por una
    parada de su barrio usando el nombre de una isla.
    """
    if not t or len(t) < 4:
        return None

    def pega(n):
        return (n == t or n.startswith(t) or (len(t) >= 5 and t.startswith(n + " "))
                or (len(t) >= 5 and (" " + t) .strip() in (" " + n)) or (len(t) >= 6 and t in n))

    for m in buscar_municipio(t, 3):
        if pega(m["norm"]):
            lon, lat = _nucleo_viaje(m)
            return {"nombre": m["nombre"], "lat": lat, "lon": lon, "tipo": "municipio",
                    "cod_ine": m["cod_ine"]}
    for n, nodo, nom, la, lo in _nombres_tp():
        if nodo[0] == "AENA" and pega(n):
            return {"nombre": nom, "lat": la, "lon": lo, "tipo": "aeropuerto", "red": "AENA",
                    "id": nodo[1]}
    return None


def _lugar_tp_una(t, lat, lon, extra=0.0):
    cands = []
    for n, nodo, nom, la, lo in _nombres_tp():
        if n == t:
            nota = 0
        elif n.startswith(t):
            nota = 1
        elif (" " + t + " ") in (" " + n + " "):
            nota = 2
        elif t in n:
            nota = 3
        else:
            continue
        d = _dist_km(lat, lon, la, lo) if (lat is not None and lon is not None) else 0.0
        # «Aeropuerto» devolvía la terminal de carga: penaliza lo que no lleva pasajeros.
        if any(pal in n for pal in ("carga", "mercanc", "logistic", "deposito")):
            nota += 5
        cands.append((nota, d, nodo, nom, la, lo))
    if not cands:
        return None
    # Peso doble: el nombre manda, pero un «Aeropuerto» exacto a 449 km no le gana a
    # «Aeropuerto de Barajas» a 12 km. Cada 20 km restan como un escalón de nombre.
    cands = [(nota + min(d, 80) / 20.0 + extra, d, nodo, nom, la, lo)
             for nota, d, nodo, nom, la, lo in cands]
    return cands


def _dur(minutos):
    minutos = float(minutos)
    if minutos >= 60:
        h, m = int(minutos // 60), int(round(minutos % 60))
        return f"{h}h{m:02d}"
    return f"{int(round(minutos))} min"


def _pide_ruta(modo, o, d, timeout=22):
    """La ruta MÁS RÁPIDA de OSRM con la geometría completa. None si no hay o falla.

    Se piden alternativas y se ordena por duración: el usuario quiere la más rápida, no la
    primera que devuelva el motor.
    """
    url = (SERV_RUTA.get(modo, SERV_RUTA["coche"]) + "%.5f,%.5f;%.5f,%.5f"
           % (o["lon"], o["lat"], d["lon"], d["lat"])
           + "?overview=full&geometries=geojson&alternatives=true")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                                   "Referer": "https://openinfraes-ntizar-ntizar.apps.nan.builders/"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            j = json.load(r)
        rutas = [r for r in (j.get("routes") or []) if r.get("geometry")]
    except Exception:
        return None
    if not rutas:
        return None
    rt = min(rutas, key=lambda r: r.get("duration") or 9e18)
    return {"modo": modo, "geom": rt["geometry"]["coordinates"],
            "km": round(rt["distance"] / 1000.0, 1), "min": round(rt["duration"] / 60.0)}


_MESES_VIAJE = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
                "noviembre": 11, "diciembre": 12}
_DIAS_VIAJE = {"lunes": 0, "martes": 1, "miercoles": 2, "jueves": 3, "viernes": 4,
               "sabado": 5, "domingo": 6}


def _fecha_viaje(t):
    """Fecha de un viaje en texto YA normalizado (_norm: sin acentos, / y - son espacios).

    Devuelve (date|None, texto_sin_la_fecha). Formas: «2026 12 21» (ISO), «21 12»
    (día/mes), «el 21 de diciembre [de 2026]», «mañana», «pasado mañana», «hoy»,
    «el viernes». Una fecha implícita que ya pasó se lee del año que viene.
    """
    import datetime
    hoy = _fecha_madrid()
    m = re.search(r"\b(20\d{2}) (\d{1,2}) (\d{1,2})\b", t)
    if m:
        try:
            d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            return d, t.replace(m.group(0), " ")
        except ValueError:
            pass
    m = re.search(r"\b(?:el\s+)?(\d{1,2}) de (" + "|".join(_MESES_VIAJE) + r")(?: de (20\d{2}))?\b", t)
    if m:
        yy = int(m.group(3)) if m.group(3) else hoy.year
        try:
            d = datetime.date(yy, _MESES_VIAJE[m.group(2)], int(m.group(1)))
            if not m.group(3) and d < hoy:
                d = datetime.date(hoy.year + 1, d.month, d.day)
            return d, t.replace(m.group(0), " ")
        except ValueError:
            pass
    m = re.search(r"\b(\d{1,2}) (\d{1,2})(?: (\d{2,4}))?\b", t)
    if m and 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(1)) <= 31:
        yy = int(m.group(3)) if m.group(3) else None
        if yy and yy < 100:
            yy += 2000
        try:
            d = datetime.date(yy or hoy.year, int(m.group(2)), int(m.group(1)))
            if not yy and d < hoy:
                d = datetime.date(hoy.year + 1, d.month, d.day)
            return d, t.replace(m.group(0), " ")
        except ValueError:
            pass
    for pat, delta in (("pasado manana", 2), ("manana", 1), ("hoy", 0)):
        if re.search(r"\b" + pat + r"\b", t):
            return hoy + datetime.timedelta(days=delta), re.sub(r"\b" + pat + r"\b", " ", t)
    m = re.search(r"\bel (" + "|".join(_DIAS_VIAJE) + r")\b", t)
    if m:
        delta = (_DIAS_VIAJE[m.group(1)] - hoy.weekday()) % 7
        return hoy + datetime.timedelta(days=delta), t.replace(m.group(0), " ")
    return None, t


def accion_viaje_barato(texto):
    """«cómo ir más barato de X a Y el 21 de diciembre» → tren+vuelo con precios reales.

    El motor (viaje_barato.py, port stdlib de tripes/renfe-cli MIT) busca Ryanair y
    Renfe en vivo, combina aeropuertos alternativos y poda por precio. Tarda 10-25 s
    en frío y <1 s con la caché de 6 h. Si un proveedor falla, lo dice: no inventa.
    """
    t = _norm(texto)
    fecha, t = _fecha_viaje(t)
    m = re.search(r"(?:de|desde)\s+(.+?)\s+(?:a|hasta|hacia)\s+(.+?)"
                  r"(?:\s+(?:en|con)\s+[a-z ]+)?$", t)
    if not m:
        return None
    o_txt, d_txt = m.group(1).strip(), m.group(2).strip()
    if not o_txt or not d_txt:
        return None
    try:
        import viaje_barato as VB
    except ImportError:
        return None
    o, d = _lugar(o_txt), _lugar(d_txt)
    coords_o = (o["lat"], o["lon"]) if o else None
    coords_d = (d["lat"], d["lon"]) if d else None
    try:
        r = VB.busca(o_txt, d_txt, fecha.isoformat() if fecha else None, tope=5,
                     coords_o=coords_o, coords_d=coords_d)
    except Exception as e:  # noqa: BLE001
        return {"verbo": "ruta", "texto": "El buscador de viajes falló (%s). Prueba más tarde."
                % type(e).__name__, "acciones": [], "dato": {"viaje_barato": True}}
    if r.get("error"):
        return {"verbo": "ruta", "texto": r["error"], "acciones": [],
                "dato": {"viaje_barato": True}}
    p = VB.presenta(r, o_txt, d_txt)
    if not fecha and r.get("opciones"):
        import datetime
        manana = (_fecha_madrid() + datetime.timedelta(days=1)).strftime("%d %b").lstrip("0")
        p["texto"] = "Sin fecha, busco para mañana (%s). " % manana + p["texto"]
    p.setdefault("dato", {})["viaje_barato"] = True
    return p


def accion_ruta(texto):
    """«ruta de Madrid a Santander en coche» -> geometría real por carretera."""
    t = _norm(texto)
    m = re.search(r"(?:de|desde)\s+(.+?)\s+(?:a|hasta|hacia)\s+(.+?)(?:\s+(?:en|con)\s+([a-z ]+))?$", t)
    if not m:
        return None
    o_txt, d_txt, modo_txt = m.group(1), m.group(2), (m.group(3) or "")
    modo = None
    for palabra, clave in MODO_RUTA.items():
        if re.search(r"\b" + palabra + r"\b", modo_txt):
            modo = clave
            break
    pide_tp = bool(re.search(r"\b(tren|trenes|ferrocarril|ave|cercanias|metro|autobus|autobuses|"
                            r"bus|transporte publico|trasporte publico|guagua)\b", t))
    o, d = _lugar(o_txt), _lugar(d_txt)
    if not o or not d:
        falta = "origen" if not o else "destino"
        return {"verbo": "ruta", "texto": f"No encuentro el {falta} «{(o_txt if not o else d_txt)}».",
                "acciones": []}
    # Sin modo en la frase se piden los tres: coche, bici y a pie. Es lo que se espera de
    # «cómo voy de Madrid a Toledo»: las opciones, no una elegida por mí.
    if pide_tp and not modo:
        modo = "tp"
    pedir = ["coche"] if modo == "tp" else ([modo] if modo else ["coche", "bici", "pie"])
    opciones = []
    for m in pedir:
        r = _pide_ruta(m, o, d)
        if r:
            opciones.append(r)
    if not opciones:
        # Sin OSRM (o caído) no se contesta «no he podido trazar la ruta»: se dan las distancias y
        # los tiempos estimados con la única información que es nuestra, y se dice que es estimación.
        km = _dist_km(o["lat"], o["lon"], d["lat"], d["lon"]) * 1.25
        for m in pedir:
            v = {"coche": 80, "bici": 15, "pie": 4.5}[m]
            opciones.append({"modo": m, "km": km, "min": round(km / v * 60),
                             "geom": [[o["lon"], o["lat"]], [d["lon"], d["lat"]]], "estimado": True})

    COLOR_RUTA = {"coche": "#3b82f6", "bici": "#22c55e", "pie": "#a855f7"}
    ETIQ_RUTA = {"coche": "en coche", "bici": "en bici", "pie": "andando"}
    opciones.sort(key=lambda x: (x["min"], x["km"]))
    partes = [f"{ETIQ_RUTA[x['modo']]}: {x['km']:,.0f} km · {_dur(x['min'])}".replace(",", ".")
              for x in opciones]
    acciones = [{
        "tipo": "ruta", "modo": x["modo"], "geom": x["geom"], "color": COLOR_RUTA[x["modo"]],
        "origen": {**o, "letra": "A"}, "destino": {**d, "letra": "B"},
        "titulo": f"{o['nombre']} → {d['nombre']} {ETIQ_RUTA[x['modo']]}",
        "km": x["km"], "min": x["min"],
    } for x in opciones]
    # Transporte público con horarios reales del GTFS (RAPTOR). Se calcula siempre salvo que
    # se haya pedido un modo concreto; en trayectos larguísimos solo si se pide.
    tp, tp_bruto = [], []
    if modo == "tp" or not modo:
        km_min = min(x["km"] for x in opciones) if opciones else 0
        if km_min <= 800:
            tp_bruto = rutas_tp(o, d, tope=3)
            tp = list(tp_bruto)
            # Si el transporte público tarda más de 2h30 sobre el coche, no es una opción:
            # se descarta en vez de enseñar un Madrid-Valencia de 7 horas.
            mejor_coche = min([x["min"] for x in opciones if x["modo"] == "coche"], default=None)
            if mejor_coche:
                tp = [x for x in tp if x["min"] <= mejor_coche + 150]
    for i, x in enumerate(tp):
        acciones.append({
            "tipo": "ruta_tp", "modo": "tp", "titulo": f"{o['nombre']} → {d['nombre']} en transporte público",
            "lineas": x["lineas"], "tramos": x["tramos"], "geom": x["geom"],
            "color": COLOR_LINEA[i % len(COLOR_LINEA)],
            "origen": {**o, "letra": "A"}, "destino": {**d, "letra": "B"},
            "salida": x["salida"], "llega": x["llega"], "min": x["min"], "km": 0,
            "principal": i == 0,
        })
        partes.append(f"transporte público: {x['salida']} → {x['llega']} · "
                      f"{x['min'] // 60}h{x['min'] % 60:02d} con {' + '.join(x['lineas'])}")
    if not tp:
        if tp_bruto:
            partes.append("transporte público: la mejor combinación tarda más de 2h30 sobre el coche")
        elif modo == "tp" or not modo:
            partes.append("transporte público: sin servicio a esta hora")
    dato = {"origen": o["nombre"], "destino": d["nombre"],
            "opciones": [{"modo": x["modo"], "km": x["km"], "min": x["min"]} for x in opciones],
            "tp": [{"lineas": x["lineas"], "salida": x["salida"], "llega": x["llega"],
                    "min": x["min"]} for x in tp],
            "tp_motor": _TP["error"][:140] if _TP["error"] else ("ok" if _TP["motor"] else "sin cargar"),
            "tp_dir": _GTFS_DIR}
    if not opciones:
        partes = []
    if not opciones and not tp:
        return {"verbo": "ruta", "texto": f"No encuentro cómo ir de {o['nombre']} a {d['nombre']}.",
                "acciones": []}
    return {"verbo": "ruta",
            "texto": f"{o['nombre']} → {d['nombre']}. " + " · ".join(partes) + ".",
            "acciones": acciones, "dato": dato}


def accion_cerca(lat, lon):
    if lat is None or lon is None:
        return {"verbo": "cerca", "texto": "Necesito tu posición para decirte qué tienes cerca.", "acciones": []}
    mun = min(municipios(), key=lambda m: _dist_km(lat, lon, m["lat"], m["lon"]))
    cams = sorted(camaras(), key=lambda c: _dist_km(lat, lon, c["lat"], c["lon"]))[:3]
    pls = sorted(plantas(), key=lambda p: _dist_km(lat, lon, p["lat"], p["lon"]))[:3]
    texto = f"Estás en {mun['nombre']} ({mun.get('provincia') or '—'})."
    if cams:
        texto += f" Cámara DGT más cercana: {cams[0]['via'][:1]}-{cams[0]['via'][1:]} km {cams[0]['km']:g}, a {_dist_km(lat, lon, cams[0]['lat'], cams[0]['lon']):.1f} km."
    if pls:
        texto += f" Planta más cercana: {pls[0]['nombre']} ({pls[0]['mw']:.0f} MW), a {_dist_km(lat, lon, pls[0]['lat'], pls[0]['lon']):.1f} km."
    return {"verbo": "cerca", "texto": texto,
            "acciones": [{"tipo": "volar", "centro": [lon, lat], "zoom": 12, "etiqueta": "aquí"}],
            "dato": {"municipio": mun["nombre"],
                     "dist_municipio_km": round(_dist_km(lat, lon, mun["lat"], mun["lon"]), 1)}}


def accion_resumen(texto):
    t = _norm(texto)
    tech = tecnologia(texto)
    if tech and ("potencia" in t or "cuanta" in t or "cuanto" in t or "mas" in t or "donde" in t
                 or "total" in t or "suma" in t):
        sel = [p for p in plantas() if p["tech"] in tech]
        total = sum(p["mw"] for p in sel)
        prov: dict[str, float] = {}
        for p in sel:
            prov[p["provincia"] or "—"] = prov.get(p["provincia"] or "—", 0) + p["mw"]
        top = sorted(prov.items(), key=lambda x: -x[1])[:5]
        return {"verbo": "responder",
                "texto": (f"{len(sel)} instalaciones, {total:,.0f} MW. Por provincia: ".replace(",", ".")
                          + ", ".join(f"{k} {v:,.0f}".replace(",", ".") for k, v in top) + "."),
                "acciones": [{"tipo": "capa", "id": "plantas", "visible": True},
                             {"tipo": "filtrar", "id": "plantas", "campo": "technology_normalized",
                              "op": "in", "valor": list(tech)}],
                "dato": {"instalaciones": len(sel), "mw": round(total, 1), "top_provincias": top}}
    if "capa" in t or "catalogo" in t or "que tienes" in t or "que hay" in t:
        c = capas()
        grupos: dict[str, int] = {}
        for v in c.values():
            grupos[v["grupo"]] = grupos.get(v["grupo"], 0) + 1
        return {"verbo": "responder",
                "texto": f"{len(c)} capas en {len(grupos)} grupos: "
                         + ", ".join(f"{g} ({n})" for g, n in sorted(grupos.items(), key=lambda x: -x[1])[:6]) + ".",
                "acciones": []}
    return None


# --- datos por municipio: renta, población, provincia -------------------------
# El visor TIENE la renta del INE por municipio. Decir «no tengo acceso» con el dato cargado
# era el peor fallo posible: se responde con la cifra y su fuente, o no se responde.
RE_RENTA = re.compile(r"renta|sueldo|salario|ingres|cuanto se cobra|cuanto gana|cuanto cobra|"
                      r"poder adquisitivo|nivel de vida", re.I)
RE_POBLACION = re.compile(r"poblacion|habitantes|cuanta gente|cuantos viven|cuantos hay viviendo|"
                          r"tamano del municipio", re.I)
RE_PROVINCIA = re.compile(r"provincia|en que provincia|donde queda|donde esta", re.I)


# ------------------------------------------------------------------ contar en un sitio
RE_CONTAR = re.compile(r"\bcuant[oa]s?\b")


def _punto_de(geom):
    if not geom:
        return None
    if geom.get("type") == "Point":
        c = geom.get("coordinates") or []
        return (c[0], c[1]) if len(c) >= 2 else None
    c = _centroide(geom)
    return (c[0], c[1]) if c else None


def _en_anillo(lon, lat, anillo) -> bool:
    """Ray casting. Sin shapely: es una capa de municipios y no se va a tragar una dependencia."""
    dentro = False
    j = len(anillo) - 1
    for i in range(len(anillo)):
        xi, yi = anillo[i][0], anillo[i][1]
        xj, yj = anillo[j][0], anillo[j][1]
        if (yi > lat) != (yj > lat):
            xc = (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi
            if lon < xc:
                dentro = not dentro
        j = i
    return dentro


def _en_geometria(lon, lat, geom) -> bool:
    """Dentro del polígono; los huecos (un enclave) no cuentan."""
    if not geom:
        return False
    t = geom.get("type")
    if t == "Polygon":
        poligonos = [geom.get("coordinates") or []]
    elif t == "MultiPolygon":
        poligonos = geom.get("coordinates") or []
    else:
        return False
    for anillos in poligonos:
        if not anillos:
            continue
        if _en_anillo(lon, lat, anillos[0]) and not any(_en_anillo(lon, lat, h) for h in anillos[1:]):
            return True
    return False


def _cuenta_region(cid, reg) -> int:
    """Cuántos objetos de la capa caen en la comunidad o provincia (bbox primero)."""
    c = capas().get(cid) or {}
    fich = _rel(c.get("fichero"))
    if not fich or c.get("tipo") == "wms":
        return 0
    feats = (_carga(fich) or {}).get("features") or []
    if not feats:
        return 0
    caja = _bbox(reg["geometry"])
    n = 0
    for f in feats:
        p = _punto_de(f.get("geometry"))
        if not p:
            continue
        if caja and not (caja[0] <= p[0] <= caja[2] and caja[1] <= p[1] <= caja[3]):
            continue
        if _en_geometria(p[0], p[1], reg["geometry"]):
            n += 1
    return n


def _region(lugar):
    """«Galicia» o «Cantabria» por nombre: la comunidad primero, la provincia después."""
    obj = _norm(lugar)
    for fich, tipo in (("nuts2_es.geojson", "comunidad autónoma"),
                       ("nuts3_es.geojson", "provincia")):
        for f in (_carga(fich) or {}).get("features") or []:
            pr = f.get("properties") or {}
            nombre = _norm(pr.get("nombre") or "")
            if not nombre:
                continue
            if obj == nombre or obj == nombre.replace("-", " ") or (" %s " % nombre) in (" %s " % obj):
                return {"nombre": pr.get("nombre"), "tipo": tipo, "geometry": f.get("geometry"),
                        "poblacion": pr.get("poblacion"), "capa": fich}
    return None


def _bbox(geom):
    xs, ys = [], []

    def rec(c):
        if isinstance(c[0], (int, float)):
            xs.append(c[0])
            ys.append(c[1])
        else:
            for x in c:
                rec(x)

    rec(geom.get("coordinates") or [])
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def _contar_en_region(cid, entidad, reg, lugar, pregunta=""):
    """Cuenta dentro de una comunidad o provincia. Antes solo existía el municipio, así que
    «¿cuántos embalses hay en Galicia?» acababa en «no te he entendido»."""
    cap = capas()
    if not cid:
        return None
    c = cap.get(cid) or {}
    fich = _rel(c.get("fichero"))
    if not fich:
        return None
    feats = (_carga(fich) or {}).get("features") or []
    if not feats:
        return None
    caja = _bbox(reg["geometry"])
    n, nombres, km = 0, [], 0.0
    for f in feats:
        p = _punto_de(f.get("geometry"))
        if not p:
            continue
        if caja and not (caja[0] <= p[0] <= caja[2] and caja[1] <= p[1] <= caja[3]):
            continue          # fuera de la caja: no hace falta el ray casting
        if _en_geometria(p[0], p[1], reg["geometry"]):
            n += 1
            prf = f.get("properties") or {}
            if prf.get("longitud_km") is not None:
                try:
                    km += float(prf["longitud_km"])
                except (TypeError, ValueError):
                    pass
            nm = prf.get("nombre")
            if nm and len(nombres) < 3:
                nombres.append(nm)
    etiqueta = (c.get("etiqueta") or cid).strip()
    total = len(feats)

    def miles(k):
        return f"{k:,}".replace(",", ".")

    if n == 0:
        texto = (f"Ninguno de «{etiqueta}» cae en {reg['nombre']} ({reg['tipo']}): tengo "
                 f"{miles(total)} en toda España.")
    else:
        texto = (f"{miles(n)} de «{etiqueta}» en {reg['nombre']} ({reg['tipo']}); "
                 f"{miles(total)} en toda España.")
    if km and re.search(r"\bkm\b|kilometro", _norm(pregunta)):
        # formato español: 2.262,1 km, no 2,262.1
        km_txt = f"{km:,.1f}".replace(",", "·").replace(".", ",").replace("·", ".")
        texto = f"{km_txt} km de «{etiqueta}» en {reg['nombre']} ({n} tramos)."
    if nombres and n <= 3:
        texto += " " + " · ".join(nombres[:3]) + "."
    return {"verbo": "responder", "texto": texto,
            "acciones": [{"tipo": "capa", "id": cid, "visible": True}],
            "dato": {"capa": cid, "region": reg["nombre"], "n": n, "total": total}}


# (lo que se dice, campo con el precio). Solo hay dos precios en la fuente: gasóleo A y gasolina 95.
PRECIOS = [
    ("gasolina 98", "gasolina95"),   # no hay 98: se contesta con la 95 y se dice
    ("gasolina 95", "gasolina95"),
    ("gasolina", "gasolina95"),
    ("gasoleo a", "gasoleo_a"),
    ("gasoleo", "gasoleo_a"),
    ("diesel", "gasoleo_a"),
]


def _campo_precio(texto):
    t = _norm(texto)
    for dicho, campo in PRECIOS:
        if re.search(r"\b" + dicho.replace(" ", r"\s+") + r"\b", t):
            return campo
    return "gasoleo_a"          # el litro que mira todo el mundo


def _municipio_casa(muni, cand):
    """¿El municipio que devuelve el buscador es el que se ha pedido?

    Exacto no basta: «vitoria» tiene que valer para «Vitoria-Gasteiz» y «san sebastian» para
    «Donostia» (eso ya lo resuelve el buscador). Se acepta que el nombre contenga el candidato como
    palabra completa, que es lo que hace que el guion de «Vitoria-Gasteiz» no estorbe.
    """
    nom = _norm(muni.get("nombre") or "")
    c = _norm(cand)
    return nom == c or bool(re.search(r"\b" + re.escape(c) + r"\b", nom))


def _zona_de(texto):
    """Dónde se refiere la frase: (nombre, geometría, centro). Compartida por los verbos que
    acotan a un sitio (precio, tráfico). Sin zona devuelve («España», None, None).

    Se busca por el final de la frase, de la ventana más larga a la más corta: «precio de la
    gasolina en Santander» acaba en «santander», pero «cornellà de llobregat» son tres palabras y
    hay que probarlas juntas antes de quedarse con «llobregat».
    """
    t = _norm(texto)
    tokens = t.split()
    # En «la cuenca del Ebro» la palabra «cuenca» no es la provincia: es un nombre común.
    gen = GENERICAS | ({"cuenca"} if RE_CUENCA.search(t) else set())
    mun = reg = None
    for k in (3, 2, 1):
        cand = " ".join(tokens[-k:]).strip()
        cand = re.sub(r"^(?:en|de|del|la|el|los|las)\s+", "", cand).strip()
        if not cand or cand in _NO_CAPA or all(p in gen for p in cand.split()):
            continue
        muni = buscar_municipio(cand, limite=1)
        if muni and _municipio_casa(muni[0], cand):
            mun = muni
            break
        # La región se guarda pero NO corta el bucle: con la frase entera, «atascos en barcelona»
        # encontraba la provincia por parecido y ya no se probaba «barcelona» a secas, que es la
        # ciudad. El municipio siempre gana; para las cámaras manda el radio, no el término.
        if not reg:
            reg = _region(cand)

    # «¿hay atascos en Barcelona el día hábil?»: la zona no está al final. Si la cola no resuelve,
    # se buscan las palabras de la frase que SÍ son nombre de sitio, de la última a la primera.
    if not mun and not reg:
        for p in reversed(tokens):
            if p in _NO_CAPA or p in gen or len(p) < 4 or not _es_zona(p):
                continue
            muni = buscar_municipio(p, limite=1)
            if muni and _municipio_casa(muni[0], p):
                mun = muni
                break
            r = _region(p)
            if r:
                reg = r
                break

    geom, nombre, centro = None, "", None
    if mun and mun[0].get("cod_ine"):
        centro = (mun[0]["lat"], mun[0]["lon"])
        nombre = mun[0]["nombre"]
        for f in (_carga("municipios.geojson") or {}).get("features") or []:
            if str((f.get("properties") or {}).get("cod_ine") or "") == str(mun[0].get("cod_ine")):
                geom = f.get("geometry")
                break
    elif reg:
        geom = reg["geometry"]
        nombre = reg["nombre"]
        caja = _bbox(geom)
        if caja:
            centro = ((caja[1] + caja[3]) / 2, (caja[0] + caja[2]) / 2)
    tipo = "municipio" if mun else ("region" if reg else None)
    if not nombre:
        nombre = "España"          # sin zona no se recorta: manda el país entero
        centro = None
    return nombre, geom, centro, tipo


def accion_precio(texto):
    """«Gasolineras de Cataluña más baratas»: ranking de precio dentro de una zona.

    La frase que escribe la gente no dice «cuántas» ni pide encender nada: pide el ranking. Antes
    caía en «no te he entendido» aunque el dato —11.453 surtidores con precio, del Ministerio—
    estuviera en el repo. La zona puede ser municipio, provincia o comunidad, y el combustible se
    resuelve por lo que se diga; si no se dice, gasóleo A.
    """
    t = _norm(texto)
    if not re.search(r"barat|\bcar[oa]s?\b|\bprecio|cuesta|cuanto esta|a como esta", t):
        return None
    cid = buscar_capa(texto, solo_datos=True)
    c = capas().get(cid) or {}
    campos = [str(k) for k in (c.get("campos") or [])]
    if not any(k.startswith("gasol") for k in campos):
        return None             # habla de precio, pero esa capa no tiene precios: que decida otro
    campo = _campo_precio(texto)
    if campo not in campos:
        return None
    feats = (_carga(_rel(c.get("fichero"))) or {}).get("features") or []
    if not feats:
        return None

    nombre_zona, geom, centro, tipo_zona = _zona_de(texto)

    def dentro(punto):
        lon, lat = punto[0], punto[1]
        if geom:
            return _en_geometria(lon, lat, geom)
        if centro:
            return _dist_km(centro[0], centro[1], lat, lon) <= 15
        return True

    caro = bool(re.search(r"\bcar[oa]s?\b|mas caro", t))
    filas = []
    for f in feats:
        pr = f.get("properties") or {}
        try:
            v = float(pr.get(campo))
        except (TypeError, ValueError):
            continue
        if not (0.3 < v < 3.0):        # €/l: fuera de ese rango hay ceros y erratas
            continue
        p = _punto_de(f.get("geometry"))
        if not p or not dentro(p):
            continue
        filas.append((v, pr.get("rotulo") or "—", pr.get("municipio") or "", pr.get("direccion") or ""))
    if not filas:
        return {"verbo": "responder",
                "texto": f"No tengo surtidores con precio de {campo.replace('_', ' ')} en {nombre_zona}.",
                "acciones": [{"tipo": "capa", "id": cid, "visible": True}],
                "dato": {"capa": c.get("etiqueta"), "zona": nombre_zona, "n": 0}}
    filas.sort(key=lambda x: x[0], reverse=caro)
    # Un mismo precio repetido en cinco surtidores del mismo municipio no informa: se deja uno por
    # (rótulo, municipio, precio) para que el top enseñe sitios distintos.
    vistos, top = set(), []
    for r in filas:
        clave = (_norm(r[1]), _norm(r[2]), round(r[0], 3))
        if clave in vistos:
            continue
        vistos.add(clave)
        top.append(r)
        if len(top) == 5:
            break
    cual = "caros" if caro else "baratos"
    nombre_campo = {"gasoleo_a": "gasóleo A", "gasolina95": "gasolina 95"}.get(campo, campo)
    miles = f"{len(filas):,}".replace(",", ".")
    lineas = ["· " + r[1] + " (" + (r[2] or "s/m") + ") — " + f"{r[0]:.3f}".replace(".", ",") + " €/l"
              for r in top]
    texto = (f"De {miles} surtidores con precio en {nombre_zona}, los 5 más {cual} "
             f"({nombre_campo}):\n") + "\n".join(lineas)
    if campo == "gasolina95" and re.search(r"gasolina 98", t):
        texto += "\n(La fuente no publica 98: doy la 95, que es el otro precio que trae.)"
    acciones = [{"tipo": "capa", "id": cid, "visible": True}]
    if centro:
        acciones.append({"tipo": "volar", "centro": [centro[1], centro[0]], "zoom": 9})
    return {"verbo": "responder", "texto": texto, "acciones": acciones,
            "dato": {"capa": c.get("etiqueta"), "zona": nombre_zona, "campo": campo,
                     "n": len(filas), "top": [[r[1], r[2], round(r[0], 3)] for r in top]}}


def sugerir_capas(frase, n=3):
    """Capas que se parecen a lo pedido. Existe para no contestar «no te he entendido».

    Puntúa las palabras de la frase contra la etiqueta, el id, el grupo, los alias y **las
    etiquetas de los campos** del esquema: así «paro» o «renta» encuentran el perfil municipal por
    lo que mide la capa, no por cómo se llama. Devuelve [(id, puntos)] de mayor a menor.
    """
    t = _norm(frase)
    palabras = [p for p in t.split() if len(p) > 3 and p not in _NO_CAPA]
    if not palabras:
        return []
    esq = {c["id"]: c for c in (_carga("esquema.json") or {}).get("capas", [])}
    puntos = {}
    for cid, c in capas().items():
        pajar = " ".join([_norm(c.get("etiqueta") or ""), _norm(cid.replace("-", " ")),
                          _norm(c.get("grupo") or "")]
                         + [_norm(a) for a in (c.get("alias") or [])])
        campos = (esq.get(cid) or {}).get("campos") or {}
        pajar += " " + _norm(" ".join(str(v.get("etiqueta") or "") for v in campos.values()))
        s = sum(1 for p in palabras if p in pajar)
        if s:
            puntos[cid] = s * 10 + (5 if c.get("fichero") else 0)
    return sorted(puntos.items(), key=lambda kv: -kv[1])[:n]


# «tanques» entra porque el dictado del móvil convierte «atascos» en «tanques» más de lo que parece,
# pero solo cuando la frase no habla de depósitos: «¿cuántos tanques de agua hay?» no es tráfico.
# «tanques» entra porque el dictado del móvil convierte «atascos» en «tanques» más de lo que parece,
# pero solo cuando la frase no habla de depósitos: «¿cuántos tanques de agua hay?» no es tráfico.
RE_TRAFICO = re.compile(r"\b(atascos?|tanques?|circulacion|congestion|retenciones?|trafico|dgt)\b")
NO_TRAFICO = re.compile(r"\b(agua|combustible|gasolina|gasoleo|aceite|deposito|reserva|gas|lpg)\b")

# Las tres redes de cámaras. La DGT no publica las de Cataluña ni el País Vasco (competencias
# transferidas): se piden a cada comunidad, con el mismo esquema, y se suman para la zona pedida.
REDES_CAMARAS = (("sct-camaras", "Cataluña · SCT"),
                 ("euskadi-camaras", "País Vasco"),
                 ("dgt-camaras", "DGT"))

# Comunidades sin cámaras en la fuente de la DGT, por si algún día fallan las suyas.
SIN_DGT = {
    "cataluna": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "catalunya": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "barcelona": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "girona": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "gerona": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "lleida": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "lerida": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "tarragona": "el tráfico de Cataluña está transferido al Servei Català de Trànsit",
    "euskadi": "el tráfico del País Vasco está transferido al Gobierno Vasco",
    "pais vasco": "el tráfico del País Vasco está transferido al Gobierno Vasco",
    "bizkaia": "el tráfico del País Vasco está transferido al Gobierno Vasco",
    "vizcaya": "el tráfico del País Vasco está transferido al Gobierno Vasco",
    "alava": "el tráfico del País Vasco está transferido al Gobierno Vasco",
    "araba": "el tráfico del País Vasco está transferido al Gobierno Vasco",
}

VIA_URL = "https://www.cartociudad.es/geocoder/api/geocoder/find"

# Palabras que no son una vía aunque estén en la frase.
_NO_VIA = {"la", "el", "los", "las", "un", "una", "de", "del", "en", "por", "que", "hay", "como",
           "esta", "estan", "cerca", "junto", "sobre", "aqui", "alli", "donde", "cuanto", "mucha",
           "mucho", "poco", "hoy", "ahora", "dia", "camara", "camaras", "foto", "fotos", "imagen",
           "vivo", "estado", "nivel", "punto", "puntos", "ver"}


def _posible_via(t, excluir=()):
    """Palabras de la frase que podrían ser el nombre de una calle.

    Se descarta lo que pregunta u ordena, el tiempo, las preposiciones y el nombre de la ciudad: en
    «atascos en la diagonal de barcelona» queda «diagonal», y en «hay atascos en Barcelona», nada.
    """
    fuera = {_norm(x) for x in excluir} | _NO_VIA | {p for p in _NO_CAPA}
    out = []
    for p in t.split():
        if p in fuera or len(p) < 3 or RE_TRAFICO.search(p):
            continue
        out.append(p)
    return " ".join(out[:3])


def _geocodifica_via(via, ciudad):
    """Vía + ciudad → (nombre, [(lon, lat)...]) con CartoCiudad, sin clave.

    La ciudad no es opcional: «la diagonal» a secas resuelve a un cortijo de Utrera. Si no hay ciudad
    o el resultado no es una calle, devuelve None y el chat pide la ciudad en vez de inventarla.
    """
    if not via or not ciudad:
        return None
    q = urllib.parse.quote(" ".join((via + " " + ciudad).split()))
    try:
        req = urllib.request.Request(VIA_URL + "?q=" + q + "&limit=1",
                                     headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
    except Exception:
        return None
    if (d.get("type") or "") != "callejero":
        return None
    pts = [(float(a), float(b)) for a, b in
           re.findall(r"(-?\d+\.\d+)\s+(-?\d+\.\d+)", d.get("geom") or "")]
    if len(pts) < 2:
        return None
    nombre = (d.get("address") or via).title()
    return nombre, pts


def accion_trafico(texto):
    """«¿Hay atascos en la Diagonal?»: no hay dato de congestión, pero sí cámaras de tres redes.

    Lo útil y lo honesto es lo mismo: no tengo el nivel de atasco en vivo, pero tengo el punto donde
    mirar y te llevo a él. La DGT cubre 43 provincias; Cataluña y el País Vasco tienen red propia, así
    que se consultan las tres y se suma lo que caiga dentro de la zona o junto a la vía pedida.
    """
    t = _norm(texto)
    if not RE_TRAFICO.search(t):
        return None
    if re.search(r"\b(imd|intensidad|aforo|cuantos km|cuanto trafico|pesados|km de)\b", t):
        return None                      # eso sí es IMD, y lo cuenta accion_contar
    if "tanque" in t and NO_TRAFICO.search(t):
        return None                      # habla de depósitos, no de atascos

    nombre_zona, geom, centro, tipo_zona = _zona_de(texto)
    # ¿Pide una calle? «en la diagonal de barcelona»: se geocodifica la vía y se cuenta a su vera.
    via, via_pts = "", None
    cand = _posible_via(t, _norm(nombre_zona).split())
    if cand:
        g = _geocodifica_via(cand, nombre_zona if tipo_zona else "")
        if g and _norm(g[0]) != _norm(nombre_zona) and _norm(nombre_zona) not in _norm(g[0]):
            via, via_pts = g
        elif not tipo_zona:
            return {"verbo": "responder",
                    "texto": f"«{cand.title()}» hay en varias ciudades y no quiero adivinar la "
                             f"ciudad. Dime cuál —«atascos en la Diagonal de Barcelona»— y te llevo "
                             f"a las cámaras que la vigilan.",
                    "acciones": [], "dato": {"via": cand, "falta": "ciudad"}}

    # Las cámaras están en las carreteras, no en el casco: para un municipio se mira un entorno de
    # 45 km, para una calle 2 km a cada lado, y para una comunidad su polígono.
    es_municipio = tipo_zona == "municipio" and bool(centro)
    dentro = []          # [(red, etiqueta, props, lon, lat)]
    for cid, etiqueta in REDES_CAMARAS:
        c = capas().get(cid) or {}
        if not c:
            continue
        for f in (_carga(_rel(c.get("fichero"))) or {}).get("features") or []:
            p = _punto_de(f.get("geometry"))
            if not p:
                continue
            if via_pts:
                cerca = min(_dist_km(lat, lon, p[1], p[0]) for lon, lat in via_pts[::max(1, len(via_pts) // 40)])
                if cerca > 2:
                    continue
            elif geom and not es_municipio:
                if not _en_geometria(p[0], p[1], geom):
                    continue
            elif centro:
                if _dist_km(centro[0], centro[1], p[1], p[0]) > 45:
                    continue
            dentro.append((cid, etiqueta, f.get("properties") or {}, p[0], p[1]))

    if via_pts:
        # Se vuela a las cámaras, no al centro de la calle: en la Diagonal las dos cámaras están en
        # la B-23 y la C-31, fuera del Eixample, y a zoom 15 no se veía ninguna.
        if dentro:
            centro = (sum(d[4] for d in dentro) / len(dentro), sum(d[3] for d in dentro) / len(dentro))
        else:
            caja = [min(x for x, _ in via_pts), min(y for _, y in via_pts),
                    max(x for x, _ in via_pts), max(y for _, y in via_pts)]
            centro = ((caja[1] + caja[3]) / 2, (caja[0] + caja[2]) / 2)

    if not dentro and via_pts and centro:
        # La calle no tiene cámaras a su vera: se contesta con la ciudad, que es lo que el usuario
        # quiere saber de todas formas, en vez de «no tengo» a secas.
        via, via_pts = "", None
        geom, centro, tipo_zona = None, centro, ("municipio" if centro else None)
        for cid, etiqueta in REDES_CAMARAS:
            c = capas().get(cid) or {}
            for f in (_carga(_rel(c.get("fichero"))) or {}).get("features") or []:
                p = _punto_de(f.get("geometry"))
                if p and _dist_km(centro[0], centro[1], p[1], p[0]) <= 45:
                    dentro.append((cid, etiqueta, f.get("properties") or {}, p[0], p[1]))

    if not dentro:
        lugar = f"junto a {via}" if via else f"en {nombre_zona}"
        motivo = SIN_DGT.get(_norm(nombre_zona)) if not via else None
        if motivo:
            return {"verbo": "responder",
                    "texto": f"No tengo cámaras {lugar}: {motivo}, y esa red no está en mi fuente. "
                             f"Lo que sí tengo de sus carreteras es la intensidad media diaria (IMD, "
                             f"2021). Te enciendo la IMD y te llevo.",
                    "acciones": [{"tipo": "capa", "id": "trafico-imd", "visible": True}]
                                + ([{"tipo": "volar", "centro": [centro[1], centro[0]], "zoom": 9}]
                                   if centro else []),
                    "dato": {"zona": nombre_zona, "camaras": 0, "motivo": "competencia transferida"}}
        return {"verbo": "responder",
                "texto": f"No tengo cámaras de tráfico {lugar}. Prueba con otra ciudad o enciende la "
                         f"IMD para ver la intensidad de sus carreteras.",
                "acciones": [{"tipo": "capa", "id": "trafico-imd", "visible": True}],
                "dato": {"zona": nombre_zona, "via": via, "camaras": 0}}

    # Mirar, no solo encender: David no quiere la capa, quiere saber qué pasa. Se piden las dos
    # cámaras más cercanas al sitio en paralelo (dos imágenes en serie son 8 s, en paralelo 5).
    vistas = []
    if centro and dentro and not os.environ.get("SIN_VISION"):
        try:
            import concurrent.futures as _cf
            import vision_camaras
            orden = sorted(dentro, key=lambda d: _dist_km(centro[0], centro[1], d[4], d[3]))[:2]
            with _cf.ThreadPoolExecutor(max_workers=2) as ex:
                futuros = {ex.submit(vision_camaras.mirar, pr.get("imagen")): (pr,) for _, _, pr, _, _ in orden}
                for fut in _cf.as_completed(futuros, timeout=30):
                    txt = fut.result()
                    if txt:
                        vistas.append((futuros[fut][0], txt))
        except Exception:
            vistas = []

    # Se encienden solo las redes que aportan cámaras a esta zona.
    redes = {}
    for cid, etiqueta, pr, lon, lat in dentro:
        redes.setdefault(cid, (etiqueta, []))[1].append(pr)
    acciones = [{"tipo": "capa", "id": cid, "visible": True} for cid in redes]
    if centro:
        acciones.append({"tipo": "volar", "centro": [centro[1], centro[0]],
                         "zoom": 13 if via_pts else 11})

    vias = []
    for _, _, pr, _, _ in dentro:
        v = (pr.get("carretera") or "").strip()
        if v and len(v) < 12 and v not in vias:
            vias.append(v)
    miles = f"{len(dentro):,}".replace(",", ".")
    una = len(dentro) == 1
    if via_pts:
        donde = f" a menos de 2 km de {via}"
    elif nombre_zona == "España":
        donde = ""
    elif es_municipio:
        donde = f" en el entorno de {nombre_zona} (45 km)"
    else:
        donde = f" de {nombre_zona}"
    partes = [f"{len(props):,}".replace(",", ".") + " de " + e for e, props in redes.values()]
    texto = (f"El nivel de atasco no lo tengo en vivo: las redes de tráfico publican las cámaras, no la "
             f"congestión. Te enciendo {'la' if una else 'las'} {miles} cámara{'s' if not una else ''}"
             f"{donde} ({', '.join(partes)}) y te llevo. Abre una ficha y ves la foto de ese punto ahora "
             f"mismo.")
    if vias:
        texto += "\nCarreteras: " + ", ".join(vias[:6]) + ("…" if len(vias) > 6 else "") + "."
    if vistas:
        lineas = ["\n\nMirando las cámaras ahora mismo:"]
        for pr, txt in vistas:
            sitio = (pr.get("carretera") or "").strip()
            mun = (pr.get("municipio") or "").strip().title()
            etiqueta = " · ".join(x for x in (sitio, mun) if x) or "cámara"
            lineas.append(f"· {etiqueta}: {txt}")
        texto += "\n".join(lineas)
    if via_pts and len(dentro) <= 3:
        texto += ("\nSon pocas porque mis redes son de carretera: el viario urbano lo cubren los "
                  "ayuntamientos y esas cámaras no están en mi fuente.")
    return {"verbo": "responder", "texto": texto, "acciones": acciones,
            "dato": {"zona": nombre_zona, "via": via, "camaras": len(dentro),
                     "redes": {e: len(props) for e, props in redes.values()}}}


def accion_contar(texto):
    """«¿Cuántas paradas de autobús hay en Santander?»: cuenta objetos de una capa DENTRO del
    término municipal, con el polígono del INE.

    Es la pregunta que el asistente contestaba con «no tengo acceso a una lista específica»: no
    faltaba el dato, faltaba contar. Se resuelve sin modelo y sin red, y si la capa o el municipio
    no existen devuelve None para que decida otro, en vez de inventar un cero.
    """
    t = _norm(texto)
    # «¿cuántas paradas hay en Santander?» o, sin el «cuántas», «paradas de autobús en Santander»:
    # las dos quieren el número. Lo que NO entra aquí es una orden de vuelo explícita.
    if not RE_CONTAR.search(t) and re.search(r"\b(llevame|vamos|ir|ve|ver|ensename|muestrame)\b", t):
        return None
    m = re.search(r"\b(?:en|dentro de)\s+([a-z0-9 \-/']+)$", t)
    if not m:
        return None
    lugar = m.group(1)
    entidad = t[:m.start()]
    entidad = re.sub(r"\b(cuant[oa]s?|numero de|que cantidad de|total de|hay|existen|tiene|"
                     r"tenemos|se cuentan|se contabilizan|puntos|punto)\b", " ", entidad)
    entidad = re.sub(r"\b(de|del)\b", " ", entidad)
    entidad = re.sub(r"\s+", " ", entidad).strip()
    if len(entidad) < 3:
        return None
    # «santander capital», «madrid ciudad», «término municipal de X»
    lugar = re.sub(r"\b(capital|ciudad|municipio|termino municipal|term municipal)\b", " ", lugar)
    lugar = re.sub(r"\s+", " ", lugar).strip()
    if not lugar:
        return None

    cid = buscar_capa(entidad, solo_datos=True)
    # «¿cuántos hay en España?» no pide contar dentro de nada: pide el total, y antes se rendía
    if _norm(lugar) in ("espana", "toda espana", "el pais", "pais", "espana entera"):
        if not cid:
            return None
        c = capas().get(cid) or {}
        gj = _carga(_rel(c.get("fichero"))) or {}
        feats = gj.get("features") or []
        n = len(feats)
        if not n:
            return None
        cab = ""
        if re.search(r"\bkm\b|kilometro", t) and "longitud_km" in (feats[0].get("properties") or {}):
            kms = 0.0
            for f in feats:
                try:
                    kms += float((f.get("properties") or {}).get("longitud_km") or 0)
                except (TypeError, ValueError):
                    pass
            cab = f"{kms:,.1f} km, ".replace(",", "·").replace(".", ",").replace("·", ".")
        miles = f"{n:,}".replace(",", ".")
        return {"verbo": "responder",
                "texto": f"{cab}{miles} de «{c.get('etiqueta')}» en toda España.",
                "acciones": [{"tipo": "capa", "id": cid, "visible": True}],
                "dato": {"capa": c.get("etiqueta"), "total": n}}
    mun = buscar_municipio(lugar, limite=1)
    # «Andalucía» es una comunidad, no «Fuentes de Andalucía»: si el nombre coincide exacto con una
    # comunidad o provincia, manda esa y no el municipio que contenga esas palabras
    reg = _region(lugar)
    if reg and _norm(reg["nombre"]) == _norm(lugar):
        return _contar_en_region(cid, entidad, reg, lugar, texto)
    if not (mun and mun[0].get("cod_ine")):
        if reg:
            return _contar_en_region(cid, entidad, reg, lugar, texto)
        return None
    mun = mun[0]
    if not cid:
        # «¿cuántas farmacias hay en Santander?»: la estructura está clarísima, lo que falta es la
        # capa. Decirlo y ofrecer lo que se le parece es infinitamente mejor que «no te he
        # entendido», que es lo que contestaba antes.
        palabras = [w for w in entidad.split() if len(w) > 3]
        parecidas = []
        for k, c in capas().items():
            if not c.get("fichero"):
                continue
            texto_capa = " ".join([(c.get("etiqueta") or "").lower()] +
                                  [str(a).lower() for a in (c.get("alias") or [])])
            if any(w in texto_capa for w in palabras):
                parecidas.append(c.get("etiqueta") or k)
        texto = f"No tengo ninguna capa de «{entidad}», así que no puedo contar en {mun['nombre']}."
        if parecidas:
            texto += " Lo más parecido que tengo: " + ", ".join(sorted(set(parecidas))[:3]) + "."
        return {"verbo": "responder", "texto": texto, "acciones": [],
                "dato": {"municipio": mun["nombre"], "capa": None}}
    c = capas().get(cid) or {}
    fichero = _rel(c.get("fichero"))
    if not fichero:
        return None
    gj = _carga(fichero) or {"features": []}
    feats = gj.get("features") or []
    if not feats:
        return None

    geom_mun = None
    for f in (_carga("municipios.geojson") or {}).get("features") or []:
        if str((f.get("properties") or {}).get("cod_ine") or "") == str(mun["cod_ine"]):
            geom_mun = f.get("geometry")
            break

    n, dentro_nombres, km = 0, [], 0.0
    for f in feats:
        p = _punto_de(f.get("geometry"))
        if not p:
            continue
        esta = (_en_geometria(p[0], p[1], geom_mun) if geom_mun
                else _dist_km(mun["lat"], mun["lon"], p[1], p[0]) <= 6)
        if esta:
            n += 1
            prf = f.get("properties") or {}
            if prf.get("longitud_km") is not None:
                try:
                    km += float(prf["longitud_km"])
                except (TypeError, ValueError):
                    pass
            nombre_f = prf.get("nombre")
            if nombre_f and len(dentro_nombres) < 3:
                dentro_nombres.append(nombre_f)

    # sin `.lower()`: se comía las siglas («osm» en vez de «OSM»)
    etiqueta = (c.get("etiqueta") or cid).strip()
    total = len(feats)

    def miles(k):
        return f"{k:,}".replace(",", ".")

    if n == 0:
        texto = (f"Ninguno de «{etiqueta}» cae en {mun['nombre']}: tengo {miles(total)} "
                 f"en toda España y ninguno está en su término municipal.")
    elif n == 1:
        texto = (f"1 de «{etiqueta}» en {mun['nombre']} (término municipal); "
                 f"{miles(total)} en toda España.")
    else:
        texto = (f"{miles(n)} de «{etiqueta}» en {mun['nombre']} (término municipal); "
                 f"{miles(total)} en toda España.")
    if km and re.search(r"\bkm\b|kilometro", t):
        # «¿cuántos km de peaje?» no se contesta con el número de tramos
        texto = (f"{km:,.1f} km de «{etiqueta}» en {mun['nombre']} ({n} tramos); "
                 f"{miles(total)} tramos en toda España.").replace(",", "X").replace(".", ",").replace("X", ".")
    if dentro_nombres and n <= 3:
        texto += " " + " · ".join(dentro_nombres[:3]) + "."
    return {"verbo": "responder", "texto": texto,
            "acciones": [{"tipo": "capa", "id": cid, "visible": True},
                         {"tipo": "volar", "centro": [mun["lon"], mun["lat"]], "zoom": 13,
                          "etiqueta": mun["nombre"]}],
            "dato": {"capa": cid, "municipio": mun["nombre"], "n": n, "total": total,
                     "poligono": bool(geom_mun)}}


_PERFIL = {}
_INDICADORES = [
    (r"\bfarmacia", "farmacias", "{v} farmacias"),
    (r"\bcolegio|educacion primaria|escuela", "colegios_primaria", "{v} colegios de primaria"),
    # Paro: el dato vivo es el del SEPE (mensual, abajo). Este de MITECO es la foto de 2023 y solo
    # se ofrece si se pide por su año; si no, dos cifras de «el paro de Madrid» conviven en el
    # mismo chat y ninguna se puede defender.
    (r"\bparo (?:de|del) 2023|paro por mil 2023", "paro_por_mil",
     "{v} demandantes por mil habitantes (MITECO, 2023)"),
    (r"\bafiliad", "afiliados_por_mil", "{v} afiliados a la Seguridad Social por mil habitantes"),
    (r"\bedad media", "edad_media", "{v} años de edad media"),
    (r"\bdensidad", "densidad_hab_km2", "{v} habitantes por km²"),
    (r"\bextranjer", "porc_extranjeros", "{v} % de población extranjera"),
    (r"\bestudios superiores|universitari", "porc_estudios_superiores",
     "{v} % de la población con estudios superiores"),
    (r"\bcobertura|fibra|banda ancha|100 ?mb", "cobertura_100mbps",
     "{v} % con cobertura de 100 Mbps"),
    (r"\bmayor(?:es)? de 65|\b65\b|tercera edad", "porc_mayores_65",
     "{v} % de mayores de 65 años"),
    (r"\bhospital", "hospital_cercano", "el hospital más cercano es {v}"),
    (r"\baeropuerto", "aeropuerto_cercano", "el aeropuerto más cercano es {v}"),
    (r"\bexplotacion(?:es)? agr", "explotaciones_agricolas", "{v} explotaciones agrícolas"),
    (r"\bexplotacion(?:es)? ganad", "explotaciones_ganaderas", "{v} explotaciones ganaderas"),
    (r"\brenta (?:media|neta)|cuanto se cobra|sueldo medio", "renta_neta_media",
     "{v} € de renta neta media por persona"),
    # --- paro registrado del SEPE (mensual) ---
    # «paro» va antes que «ocupados»: son cosas distintas y el Censo solo da la foto de 2024.
    (r"\bparo por mil|paro por 1000|tasa de paro", "paro_por_1000_hab",
     "{v} parados por cada 1.000 habitantes"),
    (r"\bparo juvenil|paro joven|jovenes? parados?|menores de 25 parados?", "paro_h_joven",
     "{v} parados menores de 25 años (hombres; el dato de mujeres va en la ficha)"),
    (r"\bparo(?: registrado)?|parados?|desemplead", "paro_total", "{v} parados registrados"),
    # --- parque de vehículos y conductores (DGT, foto anual por municipio) ---
    # Lo eléctrico va antes que «coches»: «coches eléctricos» es una cuota, no un recuento.
    (r"\belectric|electrificad", "pct_electrificado",
     "{v} % del parque municipal figura como «electrificado» en la DGT"),
    (r"\bdistintivo (?:eco|cero|ambiental)|etiqueta (?:eco|cero|eco\b|0\b)", "pct_eco_cero",
     "{v} % del parque tiene distintivo ECO o CERO"),
    (r"\bdiesel|gasoil", "pct_diesel", "{v} % del parque municipal es diésel"),
    (r"\bgasolina", "pct_gasolina", "{v} % del parque municipal es de gasolina"),
    (r"\bantiguedad (?:media )?(?:de |del )?(?:parque|vehiculos?)", "antiguedad_parque",
     "{v} años de antigüedad media del parque (vehículos de menos de 25 años)"),
    (r"\bantiguedad", "antiguedad_turismos",
     "{v} años de antigüedad media de los turismos (parque de menos de 25 años)"),
    (r"\bconductores?\b|\bcarnets?\b|\bpermisos? de conducir", "conductores",
     "{v} conductores con permiso en vigor"),
    (r"(?:turismos?|coches?|automoviles?)[^.]{0,25}?(?:por|cada|/)\s*(?:mil|1\s*000|1000)",
     "turismos_1000_hab", "{v} turismos por cada 1.000 habitantes"),
    (r"(?:vehiculos?|parque|motorizacion)[^.]{0,25}?(?:por|cada|/)\s*(?:mil|1\s*000|1000)|tasa de motorizacion",
     "vehiculos_1000_hab", "{v} vehículos por cada 1.000 habitantes"),
    (r"\bcoches?\b|\bturismos?\b|\bautomoviles?\b", "turismos", "{v} turismos"),
    (r"\bmotos?\b|\bmotocicletas?", "motocicletas", "{v} motocicletas"),
    (r"\bfurgonetas?", "furgonetas", "{v} furgonetas"),
    (r"\bcamiones?\b", "camiones", "{v} camiones"),
    (r"\bciclomotores?", "ciclomotores", "{v} ciclomotores"),
    # «vehículos» pelado, al final: si la pregunta nombra un tipo, manda el tipo.
    (r"\bparque (?:de )?vehiculos|parque automovilistico|\bvehiculos?\b(?! de| electric)", "parque_total",
     "{v} vehículos en el parque municipal"),
    # --- contratos registrados en el año (SEPE, anual) ---
    (r"\bcontratos?\b[^.]{0,25}(?:por|cada|/)\s*(?:mil|1\s*000|1000)",
     "contratos_1000_hab", "{v} contratos por cada 1.000 habitantes en el año"),
    (r"\bcontratos?\b|contratacion|cuantos empleos se firmaron", "contratos",
     "{v} contratos registrados en el año"),
    # --- deuda viva de los ayuntamientos (Hacienda, foto a 31/12) ---
    (r"\bdeuda(?: viva)?\b[^.]{0,25}(?:por habitante|per capita|habitantes?)", "deuda_hab",
     "{v} € de deuda viva por habitante"),
    (r"(?:variacion|evolucion|como ha (?:ido|cambiado))[^.]{0,20}deuda|deuda[^.]{0,25}"
     r"(?:sube|baja|crece|crecio|cae|cayo|variacion)", "pct_var_deuda",
     "{v} % de variación de la deuda viva frente al año anterior"),
    (r"\bdeuda|adeud|endeudamiento|\bcuanto debe|\bdebe (?:el ayuntamiento|el municipio)", "deuda_viva",
     "{v} de deuda viva municipal a 31/12"),
    # --- tejido productivo y vivienda turística (perfil municipal del INE) ---
    (r"\bvivienda(?:s)? (?:con fines )?turistic", "viv_turisticas",
     "{v} viviendas con fines turísticos"),
    (r"\bplazas? turistic", "plazas_turisticas", "{v} plazas en viviendas turísticas"),
    (r"\bpresion turistica|vivienda turistica sobre|censo de vivienda", "pct_viv_turisticas",
     "{v} % de las viviendas censadas son turísticas"),
    (r"\bindustria|\bmanufactur", "pct_industria", "{v} % de los ocupados trabaja en industria"),
    (r"\bservicios\b|sector servicios|terciario", "pct_servicios",
     "{v} % de los ocupados trabaja en servicios"),
    (r"\bagricultur|agrario|sector primario", "pct_agrario",
     "{v} % de los ocupados trabaja en agricultura y pesca"),
    (r"\bconstruccion\b", "pct_construccion", "{v} % de los ocupados trabaja en construcción"),
    # «ocupados» pelado, al final: si la pregunta nombra una rama, manda la rama.
    (r"\bocupad[oa]s?\b|puestos de trabajo|empleo registrado", "ocupados",
     "{v} ocupados de 16 años o más"),
]
# indicadores que vienen del libro municipal de la DGT (no del perfil del MITECO): la capa que
# se enciende al contestarlos es la del parque de vehículos
CAMPOS_DGT = {"conductores", "conductores_1000_hab", "parque_total", "turismos", "motocicletas",
              "furgonetas", "camiones", "ciclomotores", "vehiculos_1000_hab", "turismos_1000_hab",
              "antiguedad_turismos", "antiguedad_parque", "pct_diesel", "pct_gasolina",
              "pct_electrificado", "pct_eco_cero"}
# indicadores del libro de deuda viva de los ayuntamientos (Hacienda)
CAMPOS_HACIENDA = {"deuda_viva", "deuda_hab", "pct_var_deuda"}
# indicadores del CSV anual de contratos por municipio (SEPE)
CAMPOS_CONTRATOS = {"contratos", "contratos_1000_hab", "contratos_meses"}


def _miles(n):
    if isinstance(n, float) and n != int(n):
        return ("{:,.2f}".format(n)).replace(",", "·").replace(".", ",").replace("·", ".")
    try:
        return "{:,}".format(int(n)).replace(",", ".")
    except (TypeError, ValueError):
        return str(n)


def _perfil_municipal():
    """cod/índice + nombre normalizado -> propiedades del perfil socioeconómico."""
    global _PERFIL
    if _PERFIL:
        return _PERFIL
    try:
        d = json.load(open(os.path.join(DATOS, "perfil_municipal.geojson"), encoding="utf-8"))
    except Exception:
        d = {}
    for f in d.get("features") or []:
        p = f.get("properties") or {}
        nom = _norm(p.get("municipio") or "")
        if not nom:
            continue
        p["_lonlat"] = (f["geometry"]["coordinates"] if f.get("geometry") else None)
        _PERFIL[nom] = p
    # De qué vive el municipio (Censo) y cuánta vivienda turística tiene (registro del INE): dos
    # capas propias que aquí se funden en el mismo diccionario, o las preguntas de indicador no
    # las alcanzan y el chat contesta «no tengo» con el dato cargado (que es el peor resultado).
    for fichero in ("tejido_productivo.geojson", "vivienda_turistica.geojson",
                    "paro_registrado.geojson", "dgt_municipal.geojson",
                    "deuda_municipal.geojson", "contratos_municipal.geojson"):
        try:
            capa = json.load(open(os.path.join(DATOS, fichero), encoding="utf-8"))
        except Exception:
            continue
        for f in capa.get("features") or []:
            p = f.get("properties") or {}
            nom = _norm(p.get("municipio") or "")
            if not nom:
                continue
            xy = f["geometry"]["coordinates"] if f.get("geometry") else None
            destino = _PERFIL.get(nom)
            if destino is None:
                p["_lonlat"] = xy
                _PERFIL[nom] = p
            else:
                for k, v in p.items():
                    if k in ("cod_ine", "municipio", "provincia"):
                        destino.setdefault(k, v)
                    else:
                        destino[k] = v
                if not destino.get("_lonlat"):
                    destino["_lonlat"] = xy
    return _PERFIL


WMS_RUIDO = "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wms"


def _ruido_wms(lat, lon, capa="lden", radio_m=150):
    """Niveles de isófona de ruido que pasan a `radio_m` del punto (GetFeatureInfo del MITECO).

    El mapa estratégico publica curvas isófonas, no el nivel de cada fachada: lo que se puede
    decir con rigor es qué curvas hay alrededor, y eso es lo que se devuelve.
    """
    import math
    import urllib.request
    dlat = radio_m / 111320.0
    dlon = radio_m / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    bbox = f"{lon - dlon},{lat - dlat},{lon + dlon},{lat + dlat}"
    u = (f"{WMS_RUIDO}?service=WMS&version=1.1.1&request=GetFeatureInfo"
         f"&layers=evaluacionambiental:mer_aglomeracion_{capa}"
         f"&query_layers=evaluacionambiental:mer_aglomeracion_{capa}"
         f"&srs=EPSG:4326&bbox={bbox}&width=41&height=41&x=20&y=20"
         f"&info_format=application/json")
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "OpenInfraES"})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read())
    except Exception:
        return None
    niveles = set()
    for f in d.get("features") or []:
        for k, v in (f.get("properties") or {}).items():
            if "dB(A)" in k:
                try:
                    niveles.add(int(round(float(v))))
                except (TypeError, ValueError):
                    pass
    return sorted(niveles)


def accion_ruido(texto):
    """«¿cuánto ruido hay en la Puerta del Sol?»: isófonas oficiales + umbrales de la OMS."""
    t = _norm(texto)
    if not re.search(r"\bruido|acustic|decibel|\bdb\b|contaminacion sonora", t):
        return None
    # un punto explícito manda
    lat = lon = None
    m = re.search(r"(-?\d{1,2}[.,]\d{3,})\s*[,;]\s*(-?\d{1,3}[.,]\d{3,})", texto)
    if m:
        try:
            lat, lon = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
        except ValueError:
            lat = lon = None
    lugar = None
    if lat is None:
        perfil = _perfil_municipal()
        palabras = t.split()
        for n in (3, 2, 1):
            for i in range(max(0, len(palabras) - n + 1)):
                frase = " ".join(palabras[i:i + n])
                if len(frase) >= 4 and frase in perfil:
                    p = perfil[frase]
                    lugar = f"{p.get('municipio')} ({p.get('provincia')})"
                    if p.get("_lonlat"):
                        lon, lat = p["_lonlat"][0], p["_lonlat"][1]
                    break
            if lugar:
                break
    if lat is None:
        return None
    # el centroide de un municipio costero cae en el agua y a 150 m no hay ninguna curva:
    # se abre el radio antes de concluir que no hay datos
    radio = 150
    lden = _ruido_wms(lat, lon, "lden", radio)
    if not lden:
        radio = 700
        lden = _ruido_wms(lat, lon, "lden", radio)
    ln = _ruido_wms(lat, lon, "ln", radio)
    if lden is None and ln is None:
        return None
    donde = lugar or f"{lat:.4f}, {lon:.4f}"
    trozos = []
    if lden:
        trozos.append("isófonas de " + ", ".join(f"{n}" for n in lden) + " dB de día (Lden)")
    if ln:
        trozos.append("de " + ", ".join(f"{n}" for n in ln) + " dB de noche (Ln)")
    if not trozos:
        return {"verbo": "responder",
                "texto": (f"{donde}: no encuentro isófonas a 700 m del punto que uso como "
                          "referencia (el centro del municipio, que en ciudades de costa puede "
                          "caer en el agua). El mapa del MITECO solo publica curvas a partir de "
                          "55 dB en las aglomeraciones grandes: la ausencia de curva no significa "
                          "que no haya ruido. Acércate en el visor con la capa de ruido puesta."),
                "acciones": [{"tipo": "capa", "id": "ruido-lden", "visible": True}]}
    peor_dia, peor_noche = (max(lden) if lden else None), (max(ln) if ln else None)
    texto = (f"Ruido de tráfico en {donde}: " + " y ".join(trozos)
             + f" a menos de {radio} m.")
    avisos = []
    if peor_dia and peor_dia > 53:
        avisos.append("de día")
    if peor_noche and peor_noche > 45:
        avisos.append("de noche")
    if avisos:
        texto += (" Pasa el umbral de la OMS (53 dB de día, 45 de noche) " + " y ".join(avisos) + ".")
    texto += (" El MITECO publica curvas isófonas, no el nivel de cada fachada: el nivel real "
              "puede ser mayor que la curva más alta que pasa cerca.")
    return {"verbo": "responder", "texto": texto,
            "acciones": [{"tipo": "volar", "lat": lat, "lon": lon, "zoom": 14, "nombre": donde},
                         {"tipo": "capa", "id": "ruido-lden", "visible": True}]}


def _euros(n):
    """Cifra en euros legible: 1.560.729.607 no se lee, 1.560,7 M€ sí."""
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    if n >= 1_000_000_000:
        return "{:,.0f}".format(n / 1e6).replace(",", ".") + " M€"
    if n >= 1_000_000:
        return ("%.1f" % (n / 1e6)).replace(".", ",") + " M€"
    return _miles(round(n)) + " €"


def _pct(v):
    """Porcentaje con un decimal y coma: 54,4 %. Los `_miles` dejaban «38,90 %»."""
    try:
        return ("%.1f" % float(v)).replace(".", ",")
    except (TypeError, ValueError):
        return str(v)


def _municipio_del_perfil(t, perfil, original=None):
    """El municipio de la pregunta, buscando en el propio diccionario del perfil.

    Se prueba la frase más larga primero («colegios de primaria» dejaba «primaria» delante con una
    lista negra) y, si no hay, se cae al buscador de municipios del proyecto.

    ``original`` (sin normalizar) sirve para no confundir un nombre propio con una palabra común:
    «¿qué antigüedad media tiene el parque de coches de Toledo?» tomaba el municipio Antigüedad
    (Palencia) por el sustantivo. Si hay un municipio escrito con mayúscula en la pregunta —y no
    es la primera palabra, que va en mayúscula por ser el arranque—, gana ese.
    """
    palabras = t.split()
    mayus = set()
    if original:
        trozos = original.split()
        for w in trozos[1:]:                          # el arranque de la frase no cuenta
            if w[:1].isupper():
                mayus.add(_norm(w))
    primero = None
    # hasta 5 palabras: «Villanueva de la Torre» son cuatro y con (3, 2, 1) se quedaba en «La Torre»
    for n in (5, 4, 3, 2, 1):
        for i in range(max(0, len(palabras) - n + 1)):
            frase = " ".join(palabras[i:i + n])
            if len(frase) >= 4 and frase in perfil:
                if palabras[i] in mayus:
                    return perfil[frase]
                if primero is None:
                    primero = perfil[frase]
    if primero is not None:
        return primero
    d = None
    try:
        d = buscar_municipio(t, limite=1) or lugar_exacto(t)
    except Exception:
        d = None
    if d:
        nom_d = _norm((d[0] if isinstance(d, list) else d).get("nombre", ""))
        return perfil.get(nom_d)
    return None


RE_TEJIDO = re.compile(r"de que vive|de que viven|a que se dedica|de que se vive|"
                       r"actividad economica|tejido productivo|en que trabaja|en que trabajan")


def accion_tejido(texto):
    """«¿De qué vive Guissona?»: el reparto de ocupados por rama, del Censo de Población.

    Guissona tiene un 54 % de sus ocupados en industria y el modelo contestaba «olivos y cereales».
    Con el dato en casa se da el dato: cuatro ramas, año y fuente, y el punto en el mapa.
    """
    t = _norm(texto)
    if not RE_TEJIDO.search(t):
        return None
    perfil = _perfil_municipal()
    if not perfil:
        return None
    p = _municipio_del_perfil(t, perfil, texto)
    if not p or p.get("pct_servicios") is None:
        return None
    ramas = [("servicios", "servicios"), ("industria", "industria"),
             ("construccion", "construcción"), ("agrario", "agricultura y pesca")]
    partes = [f"{_pct(p['pct_' + k])} % {nombre}" for k, nombre in ramas
              if p.get("pct_" + k) is not None]
    total = f" Total: {_miles(p['ocupados'])} ocupados" if p.get("ocupados") else ""
    anyo = p.get("anyo_ocupacion")
    texto_out = (f"{p.get('municipio')} ({p.get('provincia')}): {', '.join(partes)}."
                 f"{total}" + (f" (Censo {anyo})" if anyo else "") + ".")
    acciones = []
    if p.get("_lonlat"):
        lon, lat = p["_lonlat"][0], p["_lonlat"][1]
        acciones.append({"tipo": "volar", "lat": lat, "lon": lon, "zoom": 11,
                         "nombre": p.get("municipio")})
    acciones.append({"tipo": "capa", "id": "tejido-productivo", "visible": True})
    return {"verbo": "responder", "texto": texto_out, "acciones": acciones,
            "dato": {"municipio": p.get("municipio"), "cod_ine": p.get("cod_ine"),
                     "ocupados": p.get("ocupados"), "anyo": anyo,
                     "fuente": "INE · Censo de Población"}}


def accion_indicador(texto):
    """«¿cuántas farmacias hay en Santander?»: el indicador del perfil municipal del MITECO.

    Hasta ahora el chat contestaba «no tengo» a las farmacias, el paro o la cobertura, y esos
    datos llevan publicados por municipio en el sistema de reto demográfico desde 2023.
    """
    t = _norm(texto)
    campo = plantilla = None
    for patron, c, pl in _INDICADORES:
        if re.search(patron, t):
            campo, plantilla = c, pl
            break
    if not campo:
        return None
    perfil = _perfil_municipal()
    if not perfil:
        return None
    p = _municipio_del_perfil(t, perfil, texto)
    if not p:
        return None
    v = p.get(campo)
    if v in (None, ""):
        # un cero no es un dato ausente: se dice que no viene, no se pone 0
        return {"verbo": "responder",
                "texto": f"{p.get('municipio')}: no hay dato publicado para ese municipio.",
                "acciones": []}
    if campo == "contratos" and (p.get("contratos_meses") or 12) < 12:
        # «<5» es secreto estadístico del SEPE: si faltan meses, la suma es el mínimo conocido
        valor = "al menos " + _miles(v)
    elif campo == "deuda_viva":
        valor = _euros(v)
    elif campo.startswith("pct_"):
        valor = _pct(v)
    else:
        valor = v if isinstance(v, str) else _miles(v)
    texto = f"{p.get('municipio')} ({p.get('provincia')}): " + plantilla.format(v=valor) + "."
    acciones = []
    if p.get("_lonlat"):
        lon, lat = p["_lonlat"][0], p["_lonlat"][1]
        acciones.append({"tipo": "volar", "lat": lat, "lon": lon, "zoom": 11,
                         "nombre": p.get("municipio")})
    # cada indicador enseña la capa de la que sale: el parque de vehículos es de la DGT, no del MITECO
    capa_ind = ("dgt-parque-vehicular" if campo in CAMPOS_DGT else
                "deuda-municipal" if campo in CAMPOS_HACIENDA else
                "contratos-registrados" if campo in CAMPOS_CONTRATOS else "perfil-municipal")
    acciones.append({"tipo": "capa", "id": capa_ind, "visible": True})
    return {"verbo": "responder", "texto": texto, "acciones": acciones}


def accion_consumo(texto):
    t = _norm(texto)
    if not re.search(r"consum|factur|per capita|por habitante", t):
        return None
    claves = []
    if re.search(r"\bagua\b", t):
        claves.append(("agua", "Agua del Canal", "m³", "m³"))
    if re.search(r"electric|energ|luz", t):
        claves.append(("luz", "Electricidad", "kWh", "MWh"))
    if not claves or re.search(r"\b(provincia|comunidad|domestico|residencial|hogares|20\d\d)\b", t):
        return None
    lugar = re.sub(r"\b(?:cuant[oa]|cual|es|el|la|de|del|en|se|y|consum\w*|factur\w*|agua|"
                   r"energ\w*|electric\w*|luz|por|habitante|per|capita|anual|total|poblacion)\b", " ", t)
    lugar = " ".join(lugar.split()).removeprefix("ciudad ").removesuffix(" ciudad")
    d = _carga("consumos_locales.json")
    if not d or not lugar:
        return None
    matches = [(cod, m) for cod, m in d["municipios"].items() if _norm(m[0]) == lugar]
    if len(matches) != 1:
        return None
    cod, m = matches[0]
    lineas = [f"{m[0]} · municipio INE {cod} · {m[2]} habitantes ({m[3]}, INE)."]
    if "luz" in [x[0] for x in claves] and "energ" in t:
        lineas.append("Solo consta la serie eléctrica, que excluye otros combustibles.")
    for k, label, unidad, total in claves:
        v = d["consumos"].get(cod, {}).get(k)
        if not v:
            lineas.append(("Agua" if k == "agua" else label) + " sin dato municipal integrado.")
            continue
        pc = str(v[1]).replace(".", ",")
        lineas.append(f"{label} ({v[0]}) · {pc} {unidad}/hab. · {v[2]:.12g} {total} facturados en el año "
                      f"(todos los usos). {d['fuentes'][k]}")
    return {"verbo":"responder", "texto":"\n".join(lineas), "acciones":[], "dato":{"cod_ine":cod,"consumo_local":True}}


def accion_dato(texto):
    """Renta, población o provincia de un municipio, con la cifra del INE que hay cargada."""
    t = _norm(texto)
    if re.search(r"potencia|megavat|\bmw\b|instalacion|central|planta|aerogenerador|"
                 r"camera|estacion|parada|linea", t):
        return None
    clase = None
    if RE_RENTA.search(t):
        clase = "renta"
    elif RE_POBLACION.search(t):
        clase = "poblacion"
    elif RE_PROVINCIA.search(t):
        clase = "provincia"
    if not clase:
        return None
    quien = _consulta(re.sub(r"renta media|renta|media|sueldo|salario|poblacion|habitantes|"
                             r"cuantos|cuanta|cuanto|tiene|hay|de|del|la|el|en|es|provincia|"
                             r"donde|queda|esta|que|un|una", " ", t))
    if not quien:
        return None
    d = buscar_municipio(quien, limite=1) or lugar_exacto(quien)
    if d:
        # la búsqueda difusa es generosa: «gana madrileño» devolvía Cortegana. La entidad tiene
        # que aparecer de verdad en el nombre del municipio.
        nombre_d = _norm((d[0] if isinstance(d, list) else d).get("nombre", ""))
        # palabra completa y de 5 letras o más: «gana» iba dentro de «corteGANA»
        if not any(w in nombre_d.split() for w in quien.split() if len(w) >= 5):
            d = None
    if not d:
        # «cuánto se cobra en Madrid»: tras quitar verbos queda basura. Se prueban las palabras
        # una a una, de la más larga a la más corta, y la que resuelva municipio manda.
        for w in sorted(set(t.split()), key=len, reverse=True):
            if len(w) < 5 or w in GENERICAS:
                continue
            cand = buscar_municipio(w, limite=1)
            # la búsqueda difusa devolvía «Cortegana» para «madrileño»: solo vale si la palabra
            # aparece literalmente en el nombre del municipio.
            if cand and w in _norm(cand[0]["nombre"]).split():
                d = cand
                break
    if not d:
        return None
    m = d[0] if isinstance(d, list) else d
    cod = str(m.get("cod_ine") or "")
    r = renta().get(cod) or {}
    pob = m.get("poblacion")
    # el ejecutor del visor espera centro: [lon, lat]
    volar = ({"tipo": "volar", "centro": [m["lon"], m["lat"]], "zoom": 10,
              "titulo": m["nombre"]} if m.get("lat") is not None else None)

    if clase == "renta":
        if not r.get("renta_persona"):
            return {"verbo": "responder",
                    "texto": f"No tengo la renta de {m['nombre']}: el INE no publica el dato para "
                             f"municipios tan pequeños.",
                    "acciones": [], "dato": {"municipio": m["nombre"], "sin_dato": True}}
        txt = (f"{m['nombre']}: renta media por persona {r['renta_persona']:,.0f} €/año y por hogar "
               f"{r.get('renta_hogar', 0):,.0f} €/año. Por unidad de consumo: {r.get('renta_uc_media', 0):,.0f} € "
               f"(mediana {r.get('renta_uc_mediana', 0):,.0f} €). Fuente: INE.").replace(",", ".")
        return {"verbo": "responder", "texto": txt,
                "acciones": [volar] if volar else [],
                "dato": {"municipio": m["nombre"], "cod_ine": cod, "renta": r, "fuente": "INE"}}

    if clase == "poblacion":
        if pob is None:
            return None
        return {"verbo": "responder",
                "texto": f"{m['nombre']}: {pob:,.0f} habitantes. Fuente: INE.".replace(",", "."),
                "acciones": [volar] if volar else [],
                "dato": {"municipio": m["nombre"], "poblacion": pob, "fuente": "INE"}}

    return {"verbo": "responder",
            "texto": f"{m['nombre']} está en la provincia de {m.get('provincia') or '—'}.",
            "acciones": [volar] if volar else [],
            "dato": {"municipio": m["nombre"], "provincia": m.get("provincia")}}


# ------------------------------------------------------------------ enrutado
RE_IR = re.compile(r"^(?:lle[vw]ame|ir|vamos|ve|ver|ensen|muestr|abre|d[oó]nde est)", re.I)


RE_INFORME = re.compile(r"\b(informe|dossier|estudio|analisis|analiza|ficha\w*|resumen|"
                        r"diagnostico|panorama)\b")


def _capa_de_via(texto):
    """La vía de la frase («A-2», «M-30», «N-634») si la hay."""
    m = re.search(r"\b((?:A|AP|N|NI|EX|M|CM|CL|BU|SO|AS|CA|CO|SE|H|E|O|P|S)-?\s?\d{1,3})\b",
                  texto, re.I)
    return re.sub(r"\s+", "", m.group(1)).upper() if m else None


def _slug_dir(texto: str) -> str:
    """«Santa Cruz de Tenerife» → «santa-cruz-de-tenerife» (como los trozos de partir.py)."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(texto or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def _feats_capa(c, provincia=None):
    """Features de una capa, sin cargar 46 MB cuando está partida por provincia.

    El nacional de paradas son 46 MB y abrirlo por cada informe no tiene sentido si el trozo de
    la provincia (444 kB) ya tiene lo que se va a contar.
    """
    fich = str(c.get("fichero") or "")
    if not fich:
        return []
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), fich)
    carpeta = c.get("carpeta")
    if provincia and carpeta and os.path.isdir(os.path.join(os.path.dirname(ruta), carpeta)):
        sl = _slug_dir(provincia)
        for cand in (sl, sl.replace("-", "_"), sl.replace("-", "")):
            trozo = os.path.join(os.path.dirname(ruta), carpeta, cand + ".geojson")
            if os.path.exists(trozo):
                try:
                    with open(trozo, encoding="utf-8") as fh:
                        return json.load(fh).get("features") or []
                except Exception:
                    break
    try:
        if os.path.getsize(ruta) > 12 * 1024 * 1024:
            return None   # demasiado grande y sin trozo: no se cuenta, se dice
    except OSError:
        return []
    gj = _carga(os.path.basename(fich)) or {}
    return gj.get("features") or []


def _km(a, b) -> float:
    """Distancia aproximada en km entre un punto (lon, lat) y otro."""
    import math
    lon1, lat1 = a
    lon2, lat2 = b
    k = math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot((lon2 - lon1) * k, lat2 - lat1) * 111.32


def accion_aire(texto):
    """«¿Cómo está el aire en Madrid?»: la capa del ICA existe desde hace meses y el asistente
    contestaba «no tengo ninguna capa de como está el aire». Cuenta por categoría y dice el peor."""
    t = _norm(texto)
    if not re.search(r"\baire\b|contaminacion|calidad del aire|\bica\b|ozono|no2|pm10|pm2", t):
        return None
    gj = _carga("calidad_aire_vivo.geojson") or {}
    feats = gj.get("features") or []
    if not feats:
        return None
    mun = _municipio_en_texto(texto)
    capa_id, donde = "calidad-aire-vivo", "España"
    if mun:
        m = mun[0]
        centro = (m["lon"], m["lat"])
        sel = [f for f in feats
               if _km((f["geometry"]["coordinates"][0], f["geometry"]["coordinates"][1]), centro) <= 25]
        donde = m["nombre"]
        capa_id = "calidad-aire-vivo"
        if not sel:
            return {"verbo": "responder",
                    "texto": (f"No tengo estaciones de calidad del aire a menos de 25 km de "
                              f"{m['nombre']}. Tengo {len(feats)} en toda España."),
                    "acciones": [{"tipo": "capa", "id": capa_id, "visible": True}]}
    else:
        sel = feats
    import collections
    cuenta = collections.Counter((f.get("properties") or {}).get("categoria") or "sin dato" for f in sel)
    peor = None
    for f in sel:
        pr = f.get("properties") or {}
        try:
            idx = int(pr.get("indice") or 0)
        except (TypeError, ValueError):
            idx = 0
        if peor is None or idx > peor[0]:
            peor = (idx, pr)
    orden = ["Muy buena", "Buena", "Razonablemente buena", "Regular", "Desfavorable",
             "Muy desfavorable"]
    trozos = [f"{cuenta[k]} {k.lower()}" for k in orden if cuenta.get(k)]
    for k, v in cuenta.items():
        if k not in orden:
            trozos.append(f"{v} {k.lower()}")
    texto_out = f"Calidad del aire · ahora · {donde}: {len(sel)} estaciones"
    texto_out += (": " + ", ".join(trozos) + ".") if trozos else "."
    if peor and peor[1]:
        pr = peor[1]
        texto_out += (f" La peor: {pr.get('estacion')} ({pr.get('categoria')}), "
                      f"por {pr.get('contaminante')}.")
    else:
        texto_out += " Ninguna estación marcada como desfavorable."
    return {"verbo": "responder", "texto": texto_out,
            "acciones": [{"tipo": "capa", "id": capa_id, "visible": True}],
            "dato": {"donde": donde, "estaciones": len(sel), "categorias": dict(cuenta)}}


def accion_informe(texto):
    """«Hazme un informe de Santander» / «de la A-2».

    No inventa: lee el índice por municipio (`datos/indice_municipios.json`, 32 capas) y cuenta lo
    que hay. Antes recorría los 113 ficheros (221 MB) y tardaba minutos: ese índice es la
    diferencia entre un informe y un cuelgue. Las capas que no llevan municipio se dicen aparte, en
    vez de contarlas como cero.
    """
    t = _norm(texto)
    if not RE_INFORME.search(t):
        return None

    mun = _municipio_en_texto(texto)
    if mun:
        m = mun[0]
        idx = _carga("indice_municipios.json") or {}
        filas = (idx.get("municipios") or {}).get(_norm(m["nombre"])) or {}
        if filas:
            cap = capas()
            orden = sorted(filas.items(), key=lambda x: -x[1])
            acciones = [{"tipo": "volar", "centro": [m["lon"], m["lat"]], "zoom": 11,
                         "etiqueta": m["nombre"]}]
            for cid, _ in orden[:8]:
                acciones.append({"tipo": "capa", "id": cid, "visible": True})
            trozos = []
            for cid, n in orden[:8]:
                et = (cap.get(cid) or {}).get("etiqueta") or cid
                # «Paradas de autobús (NAP)» → «paradas de autobús»: la sigla de la fuente
                # sobra dentro de una frase
                et = re.sub(r"\s*\([^)]*\)\s*$", "", et)
                trozos.append(f"{n:,} {et.lower()}".replace(",", "."))
            texto_out = (f"Informe de {m['nombre']} ({m.get('provincia') or '—'}). "
                         f"Lo que tengo con datos municipales: " + "; ".join(trozos) + ".")
            faltan = len(idx.get("capas") or []) - len([1 for c in (idx.get("capas") or [])
                                                        if c not in filas])
            if faltan:
                texto_out += (f" {faltan} capas más llevan municipio y aquí no suman nada; el resto "
                              f"(red viaria, cámaras, costas) no lleva municipio asignado.")
            return {"verbo": "informe", "texto": texto_out, "acciones": acciones,
                    "dato": {"municipio": m["nombre"], "capas": dict(orden[:12])}}

    reg = _region(texto)
    if reg:
        cap = capas()
        # las capas que la gente espera en un informe territorial; el resto se puede pedir aparte
        objetivos = ["paradas-autobus", "embalses", "humedales", "nitratos", "vertidos",
                     "rios", "nucleos", "carreteras", "peajes"]
        trozos, acciones = [], [{"tipo": "capa", "id": cid, "visible": True}
                                for cid in ("embalses", "paradas-autobus")]
        for cid in objetivos:
            c = cap.get(cid)
            if not c or c.get("tipo") == "wms":
                continue
            try:
                n = _cuenta_region(cid, reg)
            except Exception:
                continue
            if n:
                et = re.sub(r"\s*\([^)]*\)\s*$", "", c.get("etiqueta") or cid).lower()
                trozos.append(f"{n:,} {et}".replace(",", "."))
        if not trozos:
            return None
        cab = f"Informe de {reg['nombre']} ({reg['tipo']})"
        if reg.get("poblacion"):
            cab += f" · {int(reg['poblacion']):,} hab.".replace(",", ".")
        texto_out = cab + ": " + "; ".join(trozos[:8]) + "."
        texto_out += (" Son recuentos por polígono oficial, no estimaciones; las capas que no "
                      "llevan municipio o provincia no entran.")
        return {"verbo": "informe", "texto": texto_out, "acciones": acciones,
                "dato": {"region": reg["nombre"], "cuenta": trozos[:8]}}

    via = _capa_de_via(texto)
    if not via:
        return None
    foto = accion_foto(texto)
    camaras, acciones = 0, []
    gj = _carga("dgt_camaras.geojson") or _carga("dgt-camaras.geojson") or {}
    for f in gj.get("features") or []:
        pr = (_norm(str((f.get("properties") or {}).get("carretera") or ""))).replace(" ", "")
        if pr and pr in _norm(via).replace(" ", ""):
            camaras += 1
    if foto:
        acciones = list(foto.get("acciones") or [])
    if not camaras and not foto:
        return None
    texto_out = f"Informe de la {via}."
    if camaras:
        texto_out += f" {camaras} cámaras de la DGT en esa vía."
    if foto and foto.get("texto"):
        texto_out += " " + foto["texto"] + "."
    if not camaras:
        texto_out += (" Las cámaras de la DGT son de la red estatal: si es una vía urbana o "
                      "autonómica, no aparecerá aquí.")
    acciones.append({"tipo": "capa", "id": "dgt-camaras", "visible": True})
    return {"verbo": "informe", "texto": texto_out, "acciones": acciones,
            "dato": {"via": via, "camaras": camaras}}


# Capas que se pintan como imagen (WMS) y por eso NO están en capas.json: no tienen objetos que
# contar. Existen, se encienden y hay que poder encontrarlas preguntando: «¿qué tienes de ruido?»
# se contestaba con el inventario entero porque el ruido no estaba en el catálogo de datos.
IMAGEN = {
    "ruido": (["ruido-lden", "ruido-ln"],
              "curvas isófonas Lden (día) y Ln (noche) del MITECO, de 55 a 75 dB"),
    "ruido de trafico": (["ruido-lden", "ruido-ln"], "curvas isófonas del MITECO"),
    "isofonas": (["ruido-lden", "ruido-ln"], "curvas isófonas del MITECO"),
    "relieve": (["relieve"], "sombreado del terreno del IGN"),
    "curvas de nivel": (["curvas-nivel"], "curvas de nivel del IGN"),
    "inundacion": (["inundacion-t100", "inundacion-t500", "inundacion-costera"],
                   "zonas inundables T100, T500 y costera del SNCZI"),
}


def _imagen_de(tema):
    """Capa de imagen (WMS) que corresponde al tema, si la hay. Devuelve (ids, descripción)."""
    from scripts.mapas_espana import buscar
    hallazgo = buscar(tema)
    if hallazgo:
        return [hallazgo[0]], hallazgo[1]
    if tema in IMAGEN:
        return IMAGEN[tema]
    for clave, valor in IMAGEN.items():
        if clave in tema or tema in clave:
            return valor
    return None


def accion_inventario(texto):
    """«¿Qué tienes de agua?», «¿qué datos hay de transporte?»: el catálogo, no una capa.

    Es el otro fallo que reportó el usuario: el asistente contestaba de lo que le preguntabas pero
    no sabía qué había. Si la frase pide el inventario de un tema, se listan las capas de ese tema
    —nombre, organismo y objetos— y se dice cuántas más hay; sin encender nada y sin cargar nada.
    """
    t = re.sub(r"[¿?¡!.,;:()\"']", " ", _norm(texto))
    t = re.sub(r"\s+", " ", t).strip()
    if not re.search(r"\b(?:que|qué)\s+(?:tienes|hay|datos|capas|sabes|ofreces)\b|\b(?:tienes|hay)\s+"
                     r"(?:algo\s+)?(?:de|sobre)\b|\bque\s+puedo\s+(?:ver|consultar)\b", t):
        return None
    m = re.search(r"\b(?:de|sobre|acerca de)\s+([a-z0-9 \-/']+)$", t)
    tema = (m.group(1) if m else "").strip(" ?.!,")
    tema = re.sub(r"\b(?:el|la|los|las|un|una|algo|datos|capas|informacion)\b", " ", tema)
    tema = re.sub(r"\s+", " ", tema).strip()

    cap = capas()
    if not tema:
        por_grupo = {}
        for c in cap.values():
            por_grupo[c.get("grupo") or "otros"] = por_grupo.get(c.get("grupo") or "otros", 0) + 1
        orden = sorted(por_grupo.items(), key=lambda kv: -kv[1])
        return {"verbo": "responder",
                "texto": f"{len(cap)} capas con datos y 7 de imagen (WMS), en {len(por_grupo)} grupos: "
                         + ", ".join(f"{g} ({n})" for g, n in orden[:8])
                         + ". Pregúntame «qué tienes de agua» y te las detallo.",
                "acciones": [], "dato": {"capas": len(cap), "grupos": len(por_grupo)}}

    esq = {c["id"]: c for c in (_carga("esquema.json") or {}).get("capas", [])}
    dentro = []
    for cid, c in cap.items():
        pajar = " ".join([_norm(c.get("etiqueta") or ""), _norm(cid.replace("-", " ")),
                          _norm(c.get("grupo") or "")]
                         + [_norm(a) for a in (c.get("alias") or [])])
        campos = (esq.get(cid) or {}).get("campos") or {}
        pajar += " " + _norm(" ".join(str(v.get("etiqueta") or "") for v in campos.values()))
        if tema in pajar:
            dentro.append(c)
    if not dentro:
        img = _imagen_de(tema) if tema else None
        if img:
            return {"verbo": "capa",
                    "texto": f"«{tema}» lo tengo como imagen, no como objetos: {img[1]}. "
                             f"Se pinta en el mapa y no entra en los recuentos. Te la enciendo.",
                    "acciones": [{"tipo": "capa", "id": i, "visible": True} for i in img[0]],
                    "dato": {"tema": tema, "capas": img[0], "tipo": "wms"}}
        sug = sugerir_capas(tema, n=3)
        if sug:
            return {"verbo": "responder",
                    "texto": f"No tengo nada de «{tema}». Lo más parecido: "
                             + ", ".join(cap[k].get("etiqueta") or k for k, _ in sug) + ".",
                    "acciones": [], "dato": {"tema": tema, "n": 0}}
        return None
    dentro.sort(key=lambda c: -(c.get("features") or 0))
    total = sum(c.get("features") or 0 for c in dentro)
    lineas = [f"· {c.get('etiqueta')} — {(c.get('features') or 0):,} ({c.get('organismo') or 's/o'})"
              .replace(",", ".") for c in dentro[:8]]
    texto = f"De «{tema}» tengo {len(dentro)} capas y {total:,} objetos:\n".replace(",", ".") + "\n".join(lineas)
    if len(dentro) > 8:
        texto += f"\n… y {len(dentro) - 8} más. El catálogo completo está en ▦ Catálogo."
    return {"verbo": "responder", "texto": texto, "acciones": [],
            "dato": {"tema": tema, "n": len(dentro), "objetos": total,
                     "capas": [c.get("id") for c in dentro]}}


def rios_del_municipio(texto):
    """El punto medio de un río largo puede quedar a cientos de km del municipio."""
    nombre, geom, _, tipo = _zona_de(texto)
    if tipo != "municipio" or not geom:
        return None
    oeste, sur, este, norte = _bbox(geom)
    rios = _carga("rios_mtn.geojson") or {}
    nombres = set()
    for f in rios.get("features", []):
        rio = f["properties"].get("nombre")
        if not rio or rio in nombres or f["geometry"]["type"] != "LineString":
            continue
        if any(oeste <= x <= este and sur <= y <= norte and _en_geometria(x, y, geom)
               for x, y, *_ in f["geometry"]["coordinates"]):
            nombres.add(rio)
    if not nombres:
        return None
    return {"verbo": "responder",
            "texto": f"Cursos con vértices dentro del término de {nombre} según el MTN del IGN: "
                     + ", ".join(sorted(nombres)) + ". La capa recoge cursos de más de 15 km "
                     "y puede omitir cruces entre vértices.",
            "acciones": [{"tipo": "capa", "id": "rios-mtn", "visible": True}]}


def intencion_local(frase, lat=None, lon=None):
    f = frase.strip()
    t = _norm(f)

    if re.search(r"^que rios? (?:pasan? por|atraviesan?) ", t):
        r = rios_del_municipio(f)
        if r:
            return r

    r = accion_consumo(f) or accion_informe(f)
    if r:
        return r

    # «¿qué tienes de agua?»: el inventario va antes que cualquier verbo, porque la frase pide el
    # catálogo y no un dato.
    r = accion_inventario(f)
    if r:
        return r

    r = accion_aire(f)
    if r:
        return r

    if re.search(r"foto|camara|imagen|trafico|circulacion|atasco|estado del trafico", t):
        r = accion_foto(f)
        if r:
            # «¿cómo está el tráfico?» no se contesta con una cámara a secas: la DGT no publica el
            # estado en abierto, así que se dice lo que hay (imagen + IMD) y lo que no
            if re.search(r"trafico|circulacion|atasco", t) and r.get("verbo") == "foto":
                r["texto"] = ("No tengo el estado del tráfico en vivo (la DGT no lo publica en "
                              "abierto), pero sí la cámara: " + (r.get("texto") or ""))
                r["acciones"] = list(r.get("acciones") or []) + [
                    {"tipo": "capa", "id": "trafico-ccaa", "visible": True}]
            return r

    if re.search(r"\bmix\b|mezcla|cruza|combina|correlacion", t):
        r = accion_mezclar(f)
        if r:
            return r

    # Viaje más barato (tren+vuelo con precios reales) ANTES que la ruta a secas:
    # «más barato de X a Y» también casa el patrón de…a… de accion_ruta, y aquí
    # manda el precio, no el tiempo.
    if re.search(r"\bmas barat[oa]\b|\bviaje barat[oa]\b|\bcuanto cuesta (?:ir|viajar|llegar)\b|"
                 r"\bprecio de (?:ir|viajar|llegar|un viaje)\b|\bvuelos? barat[oa]\b", t) and \
            re.search(r"\b(?:de|desde) .+ (?:a|hasta|hacia) .+", t):
        r = accion_viaje_barato(f)
        if r:
            return r

    if re.search(r"\bruta\b|\bc[oó]mo (llego|voy)\b|\bir (?:de|desde)\b|\bcamino\b", t) or \
            re.search(r"\b(?:de|desde) .+ (?:a|hasta|hacia) .+", t):
        r = accion_ruta(f)
        if r:
            return r

    if re.search(r"\bcerca\b|alrededor", t):
        return accion_cerca(lat, lon)

    r = accion_ruido(f)
    if r:
        return r

    # «¿hay atascos en Barcelona?»: no hay dato de congestión, pero sí cámaras. Va antes que
    # contar, porque «tráfico» también casa con la capa de IMD y la respuesta sería la de 2021.
    r = accion_trafico(f)
    if r:
        return r

    # «gasolineras de Cataluña más baratas»: pide un ranking, no un recuento ni encender la capa.
    r = accion_precio(f)
    if r:
        return r

    # «de qué vive Guissona»: el reparto por ramas del Censo, antes que el modelo lo invente.
    r = accion_tejido(f)
    if r:
        return r

    # «cuántas farmacias hay en Santander»: es un indicador del perfil municipal, no una capa que
    # contar. Va antes de contar porque `accion_contar` no devuelve None cuando no encuentra capa:
    # contesta «no tengo ninguna capa de…» y se queda con la pregunta.
    r = accion_indicador(f)
    if r:
        return r

    # «cuántas paradas de autobús hay en Santander»: contar dentro del término municipal antes
    # de que el patrón de vuelo se quede con el nombre de la ciudad.
    r = accion_contar(f)
    if r:
        return r

    # antes del vuelo: «la renta media de Madrid» no es «llévame a Madrid»
    r = accion_dato(f)
    if r:
        return r

    r = accion_resumen(f)
    if r:
        return r

    if re.search(r"\bkm\b", t):
        r = accion_foto(f)
        if r:
            return r

    r = accion_filtrar(f)
    if r:
        return r

    r = accion_encender(f)
    if r:
        return r

    # sobre el texto normalizado: «llévame» con tilde no casaba con ^lle[vw]ame, y la frase
    # solo funcionaba cuando el LLM la rescataba.
    if RE_IR.search(t) or buscar_municipio(f) or buscar_estacion(f):
        r = accion_volar(f)
        if r:
            return r
    return None


def interpreta_llm(frase, ctx=""):
    clave = None
    for nombre in ("NAN_API_KEY", "api_nan", "API_NAN", "OPENAI_API_KEY"):
        if os.environ.get(nombre):
            clave = os.environ[nombre]
            break
    if not clave:
        for ruta in (os.path.join(os.environ.get("DATOS", "/data"), "nan.key"),
                     os.path.expanduser("~/.hermes/nan.key")):
            if os.path.exists(ruta):
                try:
                    clave = open(ruta).read().strip()
                    break
                except OSError:
                    pass
    if not clave:
        return None
    cuerpo = {"model": MODELO, "reasoning_effort": "minimal", "temperature": 0.1, "max_tokens": 1024,
              "messages": [{"role": "system", "content": SISTEMA + (("\n\nContexto: " + ctx) if ctx else "")},
                           {"role": "user", "content": frase}]}
    req = urllib.request.Request(
        API, data=json.dumps(cuerpo).encode(),
        headers={"Authorization": "Bearer " + clave, "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            datos = json.load(r)
        m = re.search(r"\{.*\}", datos["choices"][0]["message"].get("content", ""), re.S)
        return json.loads(m.group(0)) if m else None
    except Exception:
        return None


def _confianza(frase, r):
    """¿La respuesta se sostiene sola o es relleno que hay que relevar?

    El chat de producción son reglas deterministas + un LLM que solo extrae verbo y entidad,
    sin herramientas. Cuando ese LLM improvisa («no tengo acceso a datos en tiempo real» sobre
    la luz, que está en el visor) o cuando las reglas devuelven el inventario del catálogo, la
    respuesta se marca `baja` y el servidor la releva con el cerebro con herramientas
    (scripts/chat_web.py). No se borra la respuesta de reglas: solo se usa si el otro falla.
    """
    t = _norm(frase)
    txt = (r.get("texto") or "")
    if r.get("via_llm"):
        return "baja" if DOMINIOS.search(t) else "alta"
    if txt.startswith("No te he entendido") or RE_CATALOGO.match(txt) or RE_SIN_RESPUESTA.match(txt):
        return "baja"
    if RE_MAGNITUD.search(t) or RE_CUENCA.search(t) or RE_SUPERLATIVO.search(t):
        return "baja"
    return "alta"


def resolver(frase, lat=None, lon=None, *, usar_modelo=True):
    r = _resolver(frase, lat, lon, usar_modelo=usar_modelo)
    r["confianza"] = _confianza(frase, r)
    return r


def _resolver(frase, lat=None, lon=None, *, usar_modelo=True):
    r = intencion_local(frase, lat, lon)
    if r:
        r["pregunta"] = frase
        return r

    it = interpreta_llm(frase, f"El usuario está en {lat}, {lon}." if lat is not None else "") if usar_modelo else None
    if it:
        verbo, entidad = (it.get("verbo") or "").lower(), it.get("entidad") or ""
        for fn, verbos in ((accion_volar, ("volar",)), (accion_encender, ("encender", "capa")),
                           (accion_foto, ("foto",)), (accion_mezclar, ("mezclar",)),
                           (accion_contar, ("contar", "cuantos", "cuantas")),
                           (accion_filtrar, ("filtrar",))):
            if verbo in verbos:
                r = fn(entidad or frase)
                if r:
                    r["pregunta"] = frase
                    r["via_llm"] = True
                    return r
        if it.get("texto"):
            return {"verbo": "responder", "texto": it["texto"], "acciones": [],
                    "pregunta": frase, "via_llm": True}

    # Antes de rendirse, mirar el catálogo: casi siempre hay algo que se parece a lo pedido, y
    # ofrecerlo (o encender la única que encaja) es mejor que cuatro ejemplos fijos.
    sug = sugerir_capas(frase)
    if sug:
        cap = capas()
        nombres = [cap[k].get("etiqueta") or k for k, _ in sug]
        if len(sug) == 1:
            return {"verbo": "capa",
                    "texto": f"No tengo «{frase.strip()[:70]}» como tal, pero lo más parecido es "
                             f"«{nombres[0]}»: te la enciendo.",
                    "acciones": [{"tipo": "capa", "id": sug[0][0], "visible": True}],
                    "pregunta": frase}
        return {"verbo": "responder",
                "texto": f"No tengo «{frase.strip()[:70]}» como tal. Lo más parecido que hay: "
                         + ", ".join(nombres) + ". Dime cuál y te la enciendo.",
                "acciones": [], "pregunta": frase}
    return {"verbo": "responder",
            "texto": "No te he entendido. Prueba con «llévame a Bilbao», «km 10 de la A-2, foto», "
                     "«gasolineras de Cataluña más baratas» o «enséñame las cámaras».",
            "acciones": [], "pregunta": frase}


# ------------------------------------------------------------------ prueba
PRUEBAS = [
    # La frase que reportó el usuario y que contestaba «no te he entendido»: pide un ranking, no un
    # recuento. Se comprueba con el verbo y con que la capa de carburantes entre en las acciones.
    ("Gasolineras Cataluña más baratas", "responder"),
    ("gasolina más barata en Madrid", "responder"),
    ("precio de la gasolina en Santander", "responder"),
    ("gasolineras de Santander", "capa"),
    ("llévame a Bilbao", "volar"),
    ("cuántas paradas de autobús hay en Santander", "responder"),
    ("cuántas estaciones de autobús hay en Santander capital", "responder"),
    ("cuántos humedales hay en Santander", "responder"),
    ("llévame a Madrid", "volar"),
    ("enséñame las cámaras", "capa"),
    ("km 10 de la A-2 enséñame la foto en tiempo real", "foto"),
    ("hazme un mix de renta con centrales hidráulicas", "mezclar"),
    ("cuánta potencia hidráulica hay en España", "responder"),
    ("qué capas tienes", "responder"),
    ("llévame a Aldeadávila de la Ribera", "volar"),
    ("mezcla renta mediana con eólica", "mezclar"),
    ("muéstrame las centrales nucleares", "filtrar"),
    ("km 200 de la A-4, foto", "foto"),
    ("vamos a Atocha", "volar"),
    ("enséñame los embalses", "capa"),
    ("dónde hay más hidráulica", "responder"),
    ("foto del km 5 de la A-6", "foto"),
    ("llévame a la central de Aldeadávila", "volar"),
    ("qué tienes de transporte", "responder"),
    ("enséñame los trenes", "capa"),
    ("muéstrame los ferris", "capa"),
    ("dónde hay vuelos", "capa"),
    ("ruta de Madrid a Santander en coche", "ruta"),
    ("cómo llego de Bilbao a Zaragoza", "ruta"),
    ("ir de Valencia a Alicante en bici", "ruta"),
    ("ruta de Madrid a Santander en tren", "ruta"),
]


def probar():
    fallos = 0
    for frase, esperado in PRUEBAS:
        r = resolver(frase)
        ok = r["verbo"] == esperado and (r["acciones"] or r["verbo"] in ("responder", "cerca")
                                         or (r.get("dato") or {}).get("pendiente"))
        if not ok:
            fallos += 1
        print(f"{'OK ' if ok else 'FALLA'} {frase[:44]:44s} -> {r['verbo']:9s} "
              f"{len(r['acciones'])} acc · {r['texto'][:76]}")
    print(f"\n{len(PRUEBAS) - fallos}/{len(PRUEBAS)} correctas")
    return 1 if fallos else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--probar" in sys.argv or not args:
        sys.exit(probar())
    for frase in args:
        print(json.dumps(resolver(frase), ensure_ascii=False, indent=1))
