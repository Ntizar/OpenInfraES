# -*- coding: utf-8 -*-
"""INE · población oficial por provincia y comunidad, cruzada con las capas del visor.

Datos de la API Tempus3 del INE (`servicios.ine.es/wstempus/js/ES`), sin clave:

    2852  Población por provincias y sexo      (Cifras oficiales del padrón)
    2853  Población por comunidades y ciudades autónomas y sexo

Se cruzan por nombre con los polígonos NUTS3/NUTS2 que ya tiene el visor y se les añade
`poblacion` y una coropleta por habitantes.

    python scripts/ine.py

El cruce es por nombre normalizado: el INE y la capa no siempre coinciden (`A Coruña` /
`Coruña`, `Araba/Álava`), así que el script declara cuántas provincias cruzan y cuáles no.
"""
import json
import os
import re
import unicodedata
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
API = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/%s?nult=1"
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)", "Accept": "application/json"}


ART = {"a", "el", "la", "los", "las", "o", "os", "as", "illes", "islas"}
# Palabras que no distinguen: el INE escribe "Asturias, Principado de" y "Madrid, Comunidad de",
# la capa escribe "Principado de Asturias". Comparando solo las palabras significativas, ambas
# formas dan lo mismo.
RUIDO = ART | {"de", "del", "foral", "principado", "comunidad", "region", "ciudad",
               "autonoma", "autonomas", "uniprovincial"}


def normaliza(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.lower().replace(",", " ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    palabras = [p for p in s.split() if p and p not in RUIDO]
    return " ".join(sorted(palabras))


def candidatos(s):
    """Claves posibles: el nombre entero, cada mitad de un 'X/Y' y cada variante sin ruido."""
    salida = []
    for trozo in [str(s or "")] + re.split(r"/", str(s or "")):
        n = normaliza(trozo)
        if n and n not in salida:
            salida.append(n)
    return salida


def descarga(tabla):
    url = API % tabla
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        return json.loads(r.read())


def poblacion(tabla):
    """Devuelve {nombre_normalizado: habitantes} usando la serie 'Total habitantes'."""
    salida = {}
    for reg in descarga(tabla):
        nom = reg.get("Nombre") or ""
        # 'Albacete. Total. Total habitantes. Personas.'
        if "Total habitantes" not in nom:
            continue
        partes = [p.strip() for p in nom.split(".")]
        if len(partes) < 2 or partes[1].lower() != "total":
            continue
        clave_nom = partes[0]
        valor = (reg.get("Data") or [{}])[0].get("Valor")
        if valor is None:
            continue
        if clave_nom.lower().startswith("total nacional"):
            salida["__total__"] = int(valor)
            continue
        for k in candidatos(clave_nom):
            salida[k] = int(valor)
    return salida


def aplica_codigo(fichero, pobl, etiqueta):
    """Cruza por cod_ine. Es la via correcta: el nombre cambia, el codigo no."""
    ruta = os.path.join(DATOS, fichero)
    if not os.path.exists(ruta):
        print("  falta %s" % fichero)
        return 0
    d = json.load(open(ruta, encoding="utf-8"))
    puestos = sin = 0
    for f in d["features"]:
        p = f["properties"]
        pob = pobl.get(p.get("cod_ine"))
        if pob:
            p["poblacion"] = pob
            puestos += 1
        else:
            sin += 1
    vals = sorted(f["properties"]["poblacion"] for f in d["features"]
                  if f["properties"].get("poblacion"))
    if vals:
        cortes = [vals[int(len(vals) * q)] for q in (0.25, 0.5, 0.75)]
        tramos = ["#fef3c7", "#fbbf24", "#f59e0b", "#b45309"]
        nombres = ["baja", "media-baja", "media-alta", "alta"]
        for f in d["features"]:
            v = f["properties"].get("poblacion")
            if not v:
                continue
            i = sum(1 for c in cortes if v >= c)
            f["properties"]["color"] = tramos[i]
            f["properties"]["tramo_poblacion"] = nombres[i]
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    print("  %-14s %2d con población · %d sin · %d KB" % (
        etiqueta, puestos, sin, os.path.getsize(ruta) // 1024))
    return puestos


def aplica(fichero, pobl, etiqueta):
    ruta = os.path.join(DATOS, fichero)
    if not os.path.exists(ruta):
        print("  falta %s" % fichero)
        return None
    d = json.load(open(ruta, encoding="utf-8"))
    puestos = sin = 0
    faltan = []
    for f in d["features"]:
        p = f["properties"]
        hallado = None
        for clave in candidatos(p.get("nombre") or p.get("nom_demar")):
            if clave in pobl:
                hallado = pobl[clave]
                break
        if hallado is not None:
            p["poblacion"] = hallado
            puestos += 1
        else:
            sin += 1
            faltan.append(p.get("nombre"))
    if not puestos:
        print("  %s: ninguna coincidencia" % etiqueta)
        return None
    # coropleta por habitantes (cuartiles)
    vals = sorted(f["properties"]["poblacion"] for f in d["features"]
                  if f["properties"].get("poblacion"))
    cortes = [vals[int(len(vals) * q)] for q in (0.25, 0.5, 0.75)]
    tramos = ["#fef3c7", "#fbbf24", "#f59e0b", "#b45309"]
    nombres = ["baja", "media-baja", "media-alta", "alta"]
    for f in d["features"]:
        v = f["properties"].get("poblacion")
        if v is None:
            continue
        i = sum(1 for c in cortes if v >= c)
        f["properties"]["color"] = tramos[i]
        f["properties"]["tramo_poblacion"] = nombres[i]
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    print("  %s: %d con población · %d sin cruzar · %d KB" % (
        etiqueta, puestos, sin, os.path.getsize(ruta) // 1024))
    if faltan:
        print("   sin cruzar: %s" % ", ".join(str(x) for x in faltan[:8]))
    return puestos



def paro_ccaa():
    """Tasa de paro (EPA) por comunidad, tabla 14506. Se queda la serie 'Total' de cada una.

    El nombre del registro no tiene formato fijo: unas veces es
    <<Tasa de paro... Ambos sexos. Andalucia. Total>> y otras <<Andalucia. Ambos sexos. De 25 a 54>>.
    Asi que se busca el nombre de la comunidad en cualquier posicion y se exige que aparezca
    <<Total>> como grupo de edad.
    """
    from normaliza import CCAA, EXTRA_CCAA
    idx = {normaliza(nom): cod for cod, (nom, _) in CCAA.items()}
    # El INE llama a Valencia de tres formas según la tabla; en la EPA escribe «Comunitat
    # Valenciana» y sin alias la comunidad se quedaba fuera (18 de 19 con paro).
    for alias in ("comunitat valenciana", "comunidad valenciana"):
        idx.setdefault(alias, "17")
    salida = {}
    for reg in descarga(14506):
        nom = reg.get("Nombre") or ""
        if "Total" not in nom:
            continue
        valor = (reg.get("Data") or [{}])[0].get("Valor")
        if valor is None:
            continue
        partes = [t.strip().rstrip(".") for t in nom.split(".")]
        for trozo in partes:
            cod = idx.get(normaliza(trozo)) or EXTRA_CCAA.get(normaliza(trozo))
            if cod:
                salida[cod] = round(float(valor), 2)
                break
    return salida


def densidad(fichero, etiqueta):
    """habitantes por km2, con la superficie del propio poligono."""
    ruta = os.path.join(DATOS, fichero)
    if not os.path.exists(ruta):
        return
    d = json.load(open(ruta, encoding="utf-8"))
    n = 0
    for f in d["features"]:
        p = f["properties"]
        hab, sup = p.get("poblacion"), p.get("superficie_km2")
        if hab and sup:
            p["densidad"] = round(hab / sup, 1)
            n += 1
    # coropleta por densidad
    vals = sorted(f["properties"]["densidad"] for f in d["features"] if f["properties"].get("densidad"))
    if vals:
        cortes = [vals[int(len(vals) * q)] for q in (0.25, 0.5, 0.75)]
        tramos = ["#dbeafe", "#93c5fd", "#3b82f6", "#1e40af"]
        nombres = ["muy baja", "baja", "alta", "muy alta"]
        for f in d["features"]:
            v = f["properties"].get("densidad")
            if not v:
                continue
            i = sum(1 for c in cortes if v >= c)
            f["properties"]["color_densidad"] = tramos[i]
            f["properties"]["tramo_densidad"] = nombres[i]
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    print("  %-14s %2d con densidad" % (etiqueta, n))


def aplica_paro(fichero, paro, etiqueta):
    ruta = os.path.join(DATOS, fichero)
    if not os.path.exists(ruta):
        return
    d = json.load(open(ruta, encoding="utf-8"))
    n = 0
    for f in d["features"]:
        v = paro.get(f["properties"].get("cod_ine"))
        if v is not None:
            f["properties"]["paro_pct"] = v
            n += 1
    # coropleta de paro: rojo cuanto mas alto
    vals = sorted(f["properties"]["paro_pct"] for f in d["features"] if f["properties"].get("paro_pct"))
    if vals:
        cortes = [vals[int(len(vals) * q)] for q in (0.25, 0.5, 0.75)]
        tramos = ["#fef2f2", "#fca5a5", "#ef4444", "#991b1b"]
        nombres = ["bajo", "medio-bajo", "medio-alto", "alto"]
        for f in d["features"]:
            v = f["properties"].get("paro_pct")
            if v is None:
                continue
            i = sum(1 for c in cortes if v >= c)
            f["properties"]["color_paro"] = tramos[i]
            f["properties"]["tramo_paro"] = nombres[i]
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    print("  %-14s %2d con tasa de paro" % (etiqueta, n))


def aplica_campo(fichero, valores, campo, paleta, nombres, etiqueta):
    """Pinta un campo numérico por NOMBRE de comunidad, con cuartiles.

    `valores` viene como {nombre normalizado: número}. Se cruza por `normaliza(nombre)` y no por
    `cod_ine`: el código de esta capa no es el oficial del INE (Madrid es 12 aquí y 13 allí), así
    que unir por código pone el PIB de Madrid sobre la población del País Vasco.
    """
    ruta = os.path.join(DATOS, fichero)
    if not os.path.exists(ruta) or not valores:
        return
    d = json.load(open(ruta, encoding="utf-8"))
    n = 0
    for f in d["features"]:
        clave = normaliza(f["properties"].get("nombre"))
        v = valores.get(clave)
        if v is not None:
            f["properties"][campo] = v
            n += 1
    vals = sorted(f["properties"][campo] for f in d["features"]
                  if f["properties"].get(campo) is not None)
    if len(vals) > 3:
        cortes = [vals[int(len(vals) * q)] for q in (0.25, 0.5, 0.75)]
        for f in d["features"]:
            v = f["properties"].get(campo)
            if v is None:
                continue
            i = sum(1 for c in cortes if v >= c)
            f["properties"]["color_" + campo] = paleta[i]
            f["properties"]["tramo_" + campo] = nombres[i]
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
    print("  %-14s %2d con %s" % (etiqueta, n, campo))


# El nombre con el que el INE llama a una comunidad no siempre es el del GeoJSON.
ALIAS_TERRITORIO = {"c valenciana": "valencia", "comunitat valenciana": "valencia"}


def indicadores_territoriales():
    """Lee datos/ine/indicadores.json (lo deja scripts/ine_indicadores.py) por familia.

    Devuelve {familia: {valores: {nombre normalizado: cifra}, periodo, unidad}}. Si el fichero no
    está —clon recién bajado, cron que aún no ha pasado— se devuelve vacío y el padrón se publica
    igual.
    """
    ruta = os.path.join(DATOS, "ine", "indicadores.json")
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as f:
        d = json.load(f)
    salida = {}
    for fid, fam in (d.get("territorial") or {}).items():
        valores, periodo = {}, None
        for nombre, t in (fam.get("territorios") or {}).items():
            u = t.get("ultimo") or {}
            if u.get("v") is None:
                continue
            clave = normaliza(nombre)
            valores[ALIAS_TERRITORIO.get(clave, clave)] = u["v"]
            if not periodo or str(u.get("p")) > str(periodo):
                periodo = u.get("p")
        if valores:
            salida[fid] = {"valores": valores, "periodo": periodo,
                           "unidad": fam.get("unidad"), "titulo": fam.get("titulo")}
    return salida


def aplica_pib(fichero, pib, etiqueta):
    """PIB por comunidad: nivel en euros y per cápita con la población del propio GeoJSON."""
    ruta = os.path.join(DATOS, fichero)
    if not os.path.exists(ruta) or not pib:
        return
    d = json.load(open(ruta, encoding="utf-8"))
    pc = {}
    for f in d["features"]:
        p = f["properties"]
        clave, pob = normaliza(p.get("nombre")), p.get("poblacion")
        if clave in pib and pob:
            pc[clave] = round(pib[clave] / pob)
    aplica_campo(fichero, {c: round(v) for c, v in pib.items()}, "pib_eur",
                 ["#f0fdf4", "#86efac", "#22c55e", "#166534"],
                 ["bajo", "medio-bajo", "medio-alto", "alto"], etiqueta)
    aplica_campo(fichero, pc, "pib_pc",
                 ["#f0fdf4", "#86efac", "#22c55e", "#166534"],
                 ["bajo", "medio-bajo", "medio-alto", "alto"], etiqueta)
    print("  %-14s %2d con PIB per cápita" % (etiqueta, len(pc)))


def main():
    print("  INE · Cifras oficiales del padrón")
    prov_nom = poblacion(2852)
    com_nom = poblacion(2853)
    # traducir nombre -> codigo INE con la misma tabla que usa la normalizacion
    import sys
    sys.path.insert(0, os.path.join(RAIZ, "scripts"))
    from normaliza import PROVINCIAS, CCAA
    # El padrón nombra algunas comunidades de otra forma («Comunitat Valenciana», «Balears»,
    # «Castilla León y») y el cruce por nombre se dejaba fuera Valencia, Baleares y Castilla y León.
    alias_padron = {"valencia": ["comunitat valenciana", "comunidad valenciana"],
                    "baleares": ["balears", "illes balears", "balears illes"],
                    "castilla y leon": ["castilla leon y", "castilla y leon"]}

    def busca_padron(tabla, nom):
        clave = normaliza(nom)
        if clave in tabla:
            return tabla[clave]
        for a in alias_padron.get(clave, []):
            if a in tabla:
                return tabla[a]
        return None

    prov = {cod: busca_padron(prov_nom, nom) for cod, (nom, _) in PROVINCIAS.items()}
    com = {cod: busca_padron(com_nom, nom) for cod, (nom, _) in CCAA.items()}
    prov = {k: v for k, v in prov.items() if v}
    com = {k: v for k, v in com.items() if v}
    print("  provincias con dato: %d · comunidades con dato: %d" % (len(prov), len(com)))

    aplica_codigo("nuts3_es.geojson", prov, "provincias")
    aplica_codigo("nuts2_es.geojson", com, "comunidades")
    densidad("nuts3_es.geojson", "provincias")
    densidad("nuts2_es.geojson", "comunidades")
    try:
        paro = paro_ccaa()
        print("  EPA: %d comunidades con tasa de paro" % len(paro))
        aplica_paro("nuts2_es.geojson", paro, "comunidades")
    except Exception as e:
        print("  EPA no disponible:", str(e)[:60])

    # PIB y precio de la vivienda por comunidad, de datos/ine/indicadores.json (API Tempus3).
    # Son campos del mismo GeoJSON: el visor los pinta con color_pib_pc / color_ipv_var y la ficha
    # los enseña con su periodo. Si el fichero no está, el padrón se publica igual.
    ind = indicadores_territoriales()
    pib = (ind.get("pib-ccaa") or {}).get("valores") or {}
    ipv = (ind.get("ipv-ccaa") or {}).get("valores") or {}
    if pib:
        print("  PIB: %d comunidades, dato de %s" % (len(pib), ind["pib-ccaa"]["periodo"]))
        aplica_pib("nuts2_es.geojson", pib, "comunidades")
    else:
        print("  PIB: sin datos (falta datos/ine/indicadores.json)")
    if ipv:
        print("  IPV: %d comunidades, dato de %s" % (len(ipv), ind["ipv-ccaa"]["periodo"]))
        aplica_campo("nuts2_es.geojson", ipv, "ipv_var",
                     ["#fefce8", "#fde047", "#f59e0b", "#b45309"],
                     ["bajo", "medio-bajo", "medio-alto", "alto"], "comunidades")
    else:
        print("  IPV: sin datos")
    ipc = (ind.get("ipc-ccaa") or {}).get("valores") or {}
    if ipc:
        print("  IPC: %d comunidades, dato de %s" % (len(ipc), ind["ipc-ccaa"]["periodo"]))
        aplica_campo("nuts2_es.geojson", ipc, "ipc_var",
                     ["#eff6ff", "#93c5fd", "#3b82f6", "#1e3a8a"],
                     ["bajo", "medio-bajo", "medio-alto", "alto"], "comunidades")
    else:
        print("  IPC: sin datos")

    # cortes de los tramos, para que la leyenda del visor muestre RANGOS y no solo etiquetas
    cortes = {}
    for fichero, clave in (("nuts3_es.geojson", "provincias"), ("nuts2_es.geojson", "comunidades")):
        ruta = os.path.join(DATOS, fichero)
        if not os.path.exists(ruta):
            continue
        d = json.load(open(ruta, encoding="utf-8"))
        for campo, nombre in (("poblacion", "poblacion"), ("densidad", "densidad"),
                              ("paro_pct", "paro"), ("pib_pc", "pib_pc"), ("ipv_var", "ipv_var"),
                              ("ipc_var", "ipc_var")):
            vals = sorted(f["properties"][campo] for f in d["features"]
                          if f["properties"].get(campo) is not None)
            if len(vals) > 3:
                cortes[clave + "_" + nombre] = [round(vals[int(len(vals) * q)], 1)
                                                for q in (0.25, 0.5, 0.75)]
                cortes[clave + "_" + nombre + "_min"] = round(vals[0], 1)
                cortes[clave + "_" + nombre + "_max"] = round(vals[-1], 1)

    recibo = {
        "fuente": "INE · Cifras Oficiales de Población (padrón)",
        "cortes": cortes,
        "url": "https://www.ine.es/jaxiT3/Tabla.htm?t=2852",
        "api": "servicios.ine.es/wstempus/js/ES/DATOS_TABLA/2852",
        "tablas": {"provincias": 2852, "comunidades": 2853},
        "total_nacional": prov.get("__total__"),
        "provincias_con_dato": len([k for k in prov if k != "__total__"]),
        "nota": "Cruce por nombre normalizado; el INE no da código de municipio en esta tabla.",
        "enriquecido": {
            "pib": {"fuente": "INE · Contabilidad Regional (tabla 80109)",
                    "periodo": (ind.get("pib-ccaa") or {}).get("periodo"),
                    "campos": ["pib_eur", "pib_pc"] if pib else []},
            "ipv": {"fuente": "INE · IPV (tabla 79540)",
                    "periodo": (ind.get("ipv-ccaa") or {}).get("periodo"),
                    "campos": ["ipv_var"] if ipv else []},
            "ipc": {"fuente": "INE · IPC (tabla 24078)",
                    "periodo": (ind.get("ipc-ccaa") or {}).get("periodo"),
                    "campos": ["ipc_var"] if ipc else []},
            "como_citar": "INE · Contabilidad Regional de España e IPV · API Tempus3 · CC BY 4.0",
        },
    }
    json.dump(recibo, open(os.path.join(DATOS, "ine_recibo.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("  recibo -> datos/ine_recibo.json")


if __name__ == "__main__":
    main()