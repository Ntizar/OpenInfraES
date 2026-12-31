# -*- coding: utf-8 -*-
"""Regenera las cifras de la prosa de los documentos desde el estado real del proyecto.

Problema P1 de la auditoría: el README decía 29 capas, su propia tabla 48 y la biblioteca 28,
mientras el visor tenía 52 y el catálogo 68. Tres universos distintos y ninguna cifra escrita a
mano coincidía con lo medido.

Aquí no hay una cuarta cifra: se cuentan las cosas donde están y se reescriben los documentos.

    python scripts/cifras.py          # reescribe y muestra qué cambió
    python scripts/cifras.py --check  # solo comprueba; rc=1 si algo está desfasado (para el CI)

Universos que se miden, y no se mezclan (la auditoría los separa a propósito):

  capas del visor    objetos del array CAPAS de index.html
  grupos             valores distintos de `grupo` en ese array
  objetos por grupo  features de los ficheros que usa el grupo, sin contar dos veces el mismo
                     fichero (hay capas que son dos filtros del mismo GeoJSON: 400 y 220 kV)
  entradas catálogo  claves de datos/catalogo.json
  organismos         organismos canónicos de datos/catalogo.json
"""
import json
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
DATOS = os.path.join(RAIZ, "datos")

INICIO_TABLA = "<!-- CIFRAS-GRUPOS:INICIO (lo reescribe scripts/cifras.py) -->"
FIN_TABLA = "<!-- CIFRAS-GRUPOS:FIN -->"


def leer_array_capas(html):
    """Capas del array `CAPAS`, aislando cada objeto de primer nivel por conteo de llaves.

    El cierre del array NO se busca con `html.index("];")`: ese es el cierre de la primera
    llamada multilínea que aparezca, el error que ya enterró un bloque de código dentro de
    otra función.
    """
    i = html.index("const CAPAS = [")
    j = html.index("[", i)
    capas, buf, ll = [], "", 0
    for k in range(j + 1, len(html)):
        ch = html[k]
        if ch == "{":
            ll += 1
            if ll == 1:
                buf = "{"
                continue
        elif ch == "}":
            ll -= 1
            if ll == 0:
                capas.append({
                    "id": (re.search(r'id:"([^"]+)"', buf) or [None, ""])[1],
                    "grupo": (re.search(r'grupo:"([^"]+)"', buf) or [None, ""])[1],
                    "fichero": (re.search(r'fichero:"([^"]+)"', buf) or [None, None])[1],
                    "tipo": (re.search(r'tipo:"([^"]+)"', buf) or [None, ""])[1],
                    "arcgis": bool(re.search(r"\bservicioArcgis\s*:", buf)),
                    "on": bool(re.search(r"\bon:true", buf)),
                })
                buf = ""
                continue
        elif ch == "]" and ll == 0:
            break                      # cierre del array CAPAS, ya fuera de todo objeto
        if ll >= 1:
            buf += ch
    return [c for c in capas if c["id"]]


def _features_fichero(ruta_rel):
    """Cuenta features de un GeoJSON del repositorio (la ruta que la capa declara, no una inventada)."""
    ruta = os.path.join(RAIZ, ruta_rel.replace("/", os.sep))
    if not os.path.exists(ruta):
        return None
    try:
        return len(json.load(open(ruta, encoding="utf-8")).get("features", []))
    except Exception:
        return None


def objetos_por_grupo(capas, fuentes):
    """Objetos de cada grupo contando UNA vez cada fichero.

    `l400` y `l220` son dos capas del mismo `simplificado/lineas_hv.geojson`; sumarlas por capa
    duplica la red de transporte. Igual con las cuatro capas de `plantas.geojson`.
    """
    grupos = {}
    for c in capas:
        g = grupos.setdefault(c["grupo"], {"capas": 0, "ficheros": set()})
        g["capas"] += 1
        if c["fichero"]:
            g["ficheros"].add(c["fichero"])

    cache = {}
    salida = []
    for nombre, g in grupos.items():
        total = 0
        for f in g["ficheros"]:
            if f not in cache:
                n = None
                for cid in [c["id"] for c in capas if c["fichero"] == f]:
                    if cid in fuentes and fuentes[cid].get("features"):
                        n = fuentes[cid]["features"]
                        break
                if n is None:
                    n = _features_fichero(f)
                cache[f] = n or 0
            total += cache[f]
        salida.append((nombre, g["capas"], total))
    return salida


def medidas():
    html = open(os.path.join(RAIZ, "index.html"), encoding="utf-8").read()
    # Las capas `wms` son imagen servida por otro: se pintan, pero no tienen objetos ni entran
    # en el recuento de capas con datos (si no, «104 capas» pasaría a 107 y el desglose por
    # grupo tendría filas con 0 objetos).
    todas = leer_array_capas(html)
    capas = [c for c in todas if c.get("tipo") != "wms"]

    fuentes = json.load(open(os.path.join(DATOS, "fuentes.json"), encoding="utf-8"))
    cat = fuentes.get("capas", {})

    if __package__:
        from .estado_catalogo import resumen
    else:
        from estado_catalogo import resumen
    estado = resumen(json.load(open(os.path.join(DATOS, "catalogo.json"), encoding="utf-8")))
    organismos = estado["organismos"]
    campos = 0
    ruta_esq = os.path.join(DATOS, "esquema.json")
    if os.path.exists(ruta_esq):
        e = json.load(open(ruta_esq, encoding="utf-8"))
        campos = len({k for c in e.get("capas", []) for k in (c.get("campos") or {})})

    # El tamaño se mide SOLO sobre lo que está en git. Medido con os.walk entra lo que cada
    # máquina tenga sin comitear (cachés, temporales, recibos a medias) y el número deja de
    # cuadrar en la CI: el README decía 637 MB y allí había 625, así que validar.py se ponía
    # rojo en cada refresco automático y GitHub mandaba un correo por hora. Lo comiteado es
    # igual en todas partes.
    tamano = 0
    try:
        # --others --exclude-standard: lo que `git add -A` metería en el commit aunque todavía no
        # esté indexado. Sin esto, el refresco que crea un fichero nuevo mide sin él y el README
        # nace desfasado; con esto, la cifra es la que tendrá el commit.
        listado = subprocess.run(["git", "-C", RAIZ, "ls-files", "-z", "--cached", "--others",
                                  "--exclude-standard", "datos"],
                                 capture_output=True, timeout=120)
        rutas = [x for x in listado.stdout.split(b"\0") if x]
        if listado.returncode == 0 and rutas:
            for rel in rutas:
                f = os.path.join(RAIZ, rel.decode("utf-8"))
                try:
                    tamano += os.path.getsize(f)
                except OSError:
                    pass
        else:
            raise OSError("git no devuelve la lista")
    except Exception:  # noqa: BLE001
        tamano = 0
        for raiz, _, ficheros in os.walk(DATOS):
            for f in ficheros:
                try:
                    tamano += os.path.getsize(os.path.join(raiz, f))
                except OSError:
                    pass

    # Las herramientas del MCP se cuentan en su propio fichero: el README las cita y no puede
    # quedarse con un número viejo cuando se añade una.
    herramientas = 0
    ruta_mcp = os.path.join(RAIZ, "scripts", "mcp_openinfra.py")
    if os.path.exists(ruta_mcp):
        fuente = open(ruta_mcp, encoding="utf-8").read()
        trozo = fuente.split("HERRAMIENTAS = [", 1)[-1]
        herramientas = len(re.findall(r'^\s{8}"name":\s*"[a-z0-9._]+",', trozo, re.M))

    # El barrido del INE: cuántas series se recogieron y cuántas son buscables de verdad.
    ine = {"series": 0, "buscables": 0, "operaciones": 0}
    ruta_ine = os.path.join(DATOS, "ine", "descubiertas.json")
    if os.path.exists(ruta_ine):
        d = json.load(open(ruta_ine, encoding="utf-8"))
        r = d.get("resumen") or {}
        ine = {"series": r.get("series") or len(d.get("series") or []),
               "buscables": r.get("buscables") or len(d.get("series") or []),
               "operaciones": d.get("operaciones") or 0}

    from scripts.geo_federada import catalogo as catalogo_geo
    detalle = objetos_por_grupo(capas, cat)
    return {
        "capas": len(capas),
        "temas_visor": len({c["grupo"] for c in todas}),
        "arcgis": sum(c["arcgis"] for c in todas if c["tipo"] == "wms"),
        "grupos": len({c["grupo"] for c in capas} - {"Cantabria"}),
        "entradas": estado["entradas"],
        "fichas": len(cat),
        "organismos": organismos,
        "wms": len(todas) - len(capas),
        "objetos": sum(o for _, _, o in detalle),
        "campos": campos,
        "tamano_mb": int(round(tamano / (1024 * 1024))),
        "herramientas": herramientas,
        "consultas_geo": len(catalogo_geo()),
        "ine": ine,
        "detalle": detalle,
    }


def _miles(n):
    return format(n, ",").replace(",", ".")


def tabla_grupos(v):
    filas = ["| Grupo | Capas | Objetos |", "|---|---:|---:|"]
    for nombre, n, obj in v["detalle"]:
        filas.append("| **%s** | %d | %s |" % (nombre, n, _miles(obj)))
    filas.append("| **Total** | **%d** | **%s** |" % (v["capas"], _miles(sum(o for _, _, o in v["detalle"]))))
    return "\n".join(filas)


# cada patrón tiene que casar con lo que hay escrito; el grupo 2 es la cifra vieja y el 3 lo que
# viene detrás (para no comerse la frase)
PATRONES = [
    (r"\| Definiciones del visor \| \*\*\d+\*\* \|",
     lambda m,v: f"| Definiciones del visor | **{v['capas'] + v['wms']}** |"),
    (r"\| Temas del visor \| \*\*\d+\*\* \|",
     lambda m,v: f"| Temas del visor | **{v['temas_visor']}** |"),
    (r"\| Imágenes remotas \| \*\*\d+ WMS y \d+ ArcGIS\*\* \|",
     lambda m,v: f"| Imágenes remotas | **{v['wms'] - v['arcgis']} WMS y {v['arcgis']} ArcGIS** |"),
    # README, cabecera completa: capas, grupos, objetos, campos y organismos
    (r"(\*\*)(\d+)( capas en \d+ grupos temáticos\*\* · )([\d.]+)( objetos · )([\d.]+)( campos distintos · )(\d+)( organismos)",
     lambda m, v: f"**{v['capas']} capas en {v['grupos']} grupos temáticos** · "
                  f"{_miles(v['objetos'])} objetos · {_miles(v['campos'])} campos distintos · "
                  f"{v['organismos']} organismos"),
    # README, cabecera de capas
    (r"(\*\*)(\d+)( capas en \d+ grupos temáticos\*\*)",
     lambda m, v: f"{m.group(1)}{v['capas']} capas en {v['grupos']} grupos temáticos**"),
    (r"(Con )(\d+)( capas en \d+\n)", lambda m, v: f"{m.group(1)}{v['capas']} capas en {v['grupos']}\n"),
    (r"\| Consultas geográficas configuradas \| \d+ \|",
     lambda m, v: f"| Consultas geográficas configuradas | {v['consultas_geo']} |"),
    # tablas de estado
    (r"\| Definiciones de capas del visor \| \*\*\d+\*\* \(\d+ no WMS y \d+ WMS\) \|",
     lambda m, v: f"| Definiciones de capas del visor | **{v['capas']+v['wms']}** ({v['capas']} no WMS y {v['wms']} WMS) |"),
    (r"\| Capas en el visor \| \*\*\d+\*\* \(\d+ indexadas y \d+ WMS\) \|",
     lambda m, v: f"| Capas en el visor | **{v['capas']+v['wms']}** ({v['capas']} indexadas y {v['wms']} WMS) |"),
    (r"(\| Capas en el visor \| \*\*)(\d+)(\*\* \|)",
     lambda m, v: f"{m.group(1)}{v['capas']}{m.group(3)}"),
    (r"(\| Objetos \| \*\*)([\d.]+)(\*\* \|)",
     lambda m, v: f"{m.group(1)}{_miles(v['objetos'])}{m.group(3)}"),
    (r"(\| Campos distintos documentados \| \*\*)([\d.]+)(\*\* \|)",
     lambda m, v: f"{m.group(1)}{_miles(v['campos'])}{m.group(3)}"),
    (r"(\| Entradas en el catálogo \| \*\*)(\d+)(\*\* \|)",
     lambda m, v: f"{m.group(1)}{v['entradas']}{m.group(3)}"),
    (r"(\| Capas servidas por WMS \(imagen\) \| )(\d+)( \|)",
     lambda m, v: f"{m.group(1)}{v['wms']}{m.group(3)}"),
    # README, las wms citadas en prosa: «Hoy 7, como el ruido…». El número sale del visor.
    (r"(\bHoy )(\d+)(, como el ruido)", lambda m, v: f"{m.group(1)}{v['wms']}{m.group(3)}"),
    (r"(\| Tamaño de `datos/` \| )([\d.]+)( MB \|)",
     lambda m, v: f"{m.group(1)}{v['tamano_mb']}{m.group(3)}"),
    # README, el catálogo citado en prosa: «—N entradas, incluidas las que no son capa—»
    (r"(—)(\d+)( entradas, incluidas)", lambda m, v: f"{m.group(1)}{v['entradas']}{m.group(3)}"),
    # README, el MCP y el barrido del INE: las herramientas se cuentan del propio servidor y las
    # series del fichero del barrido, para que añadir una no obligue a acordarse del README.
    (r"(\b)(\d+)( herramientas sobre las mismas capas)",
     lambda m, v: f"{m.group(1)}{v['herramientas']}{m.group(3)}"),
    (r"(busca en las )(\d+)( operaciones del INE)",
     lambda m, v: f"{m.group(1)}{v['ine']['operaciones']}{m.group(3)}"),
    (r"(\*\*)([\d.]+)( series buscables\*\* de )([\d.]+)",
     lambda m, v: f"{m.group(1)}{_miles(v['ine']['buscables'])}{m.group(3)}{_miles(v['ine']['series'])}"),
    (r"(\| Grupos temáticos \| \*\*)(\d+)(\*\*)",
     lambda m, v: f"{m.group(1)}{v['grupos']}{m.group(3)}"),
    (r"(\| Capas documentadas en `fuentes.json` \| \*\*)(\d+)(\*\* \|)",
     lambda m, v: f"{m.group(1)}{v['fichas']}{m.group(3)}"),
    (r"(\| Organismos citados \| \*\*)(\d+)(\*\*)",
     lambda m, v: f"{m.group(1)}{v['organismos']}{m.group(3)}"),
    # README, inventario y catálogo en las tablas de ficheros
    (r"(\| `datos/` \| )([\d.]+)( MB de GeoJSON)",
     lambda m, v: f"{m.group(1)}{v['tamano_mb']}{m.group(3)}"),
    (r"(\| `datos/catalogo.json` \|.*\| )(\d+)( entradas \|)",
     lambda m, v: f"{m.group(1)}{v['entradas']}{m.group(3)}"),
    (r"(\| `datos/capas.json` \|.*\| )(\d+)( capas \|)",
     lambda m, v: f"{m.group(1)}{v['capas']}{m.group(3)}"),
    (r"(Recorrer )(\d+)( ficheros)", lambda m, v: f"{m.group(1)}{v['capas']}{m.group(3)}"),
    # README, catálogo navegable y chat
    (r"(las )(\d+)( capas, sus )([\d.]+)( campos)",
     lambda m, v: f"{m.group(1)}{v['capas']}{m.group(3)}{_miles(v['campos'])}{m.group(5)}"),
    (r"(las )(\d+)( capas con su grupo)",
     lambda m, v: f"{m.group(1)}{v['capas']}{m.group(3)}"),
    (r"(sin descargar )(\d+)( MB)", lambda m, v: f"{m.group(1)}{v['tamano_mb']}{m.group(3)}"),
    (r"(comprueban: )(\d+)( capas en el visor)",
     lambda m, v: f"{m.group(1)}{v['capas']}{m.group(3)}"),
    # PROYECTO, titular: «**99 capas en 17 grupos.**»
    (r"(\*\*)(\d+)( capas en \d+ grupos\.\*\*)",
     lambda m, v: f"{m.group(1)}{v['capas']} capas en {v['grupos']} grupos.**"),
    # biblioteca
    (r"(\*\*)(\d+)( capas en el visor\*\* y \*\*)(\d+)( entradas documentadas\*\*)",
     lambda m, v: f"{m.group(1)}{v['capas']} capas en el visor** y **{v['entradas']} entradas documentadas**"),
]

DOCS = ["README.md", os.path.join("docs", "BIBLIOTECA.md"), os.path.join("docs", "PROYECTO.md")]


def main():
    solo_check = "--check" in sys.argv
    v = medidas()
    print("  medido: %d capas · %d grupos · %d entradas de catálogo · %d organismos" % (
        v["capas"], v["grupos"], v["entradas"], v["organismos"]))

    cambios = 0
    desfases = []
    for doc in DOCS:
        ruta = os.path.join(RAIZ, doc)
        if not os.path.exists(ruta):
            continue
        texto = open(ruta, encoding="utf-8").read()
        nuevo = texto

        # la tabla de grupos se regenera ENTERA entre sus marcas: sumar a mano los objetos de cada
        # grupo es lo que dejó el 18.292 del README frente a los 75.130 que salen de contar
        if INICIO_TABLA in nuevo and FIN_TABLA in nuevo:
            ini = nuevo.index(INICIO_TABLA) + len(INICIO_TABLA)
            fin = nuevo.index(FIN_TABLA)
            nueva_tabla = "\n" + tabla_grupos(v) + "\n"
            if nuevo[ini:fin] != nueva_tabla:
                if solo_check:
                    desfases.append("%s: tabla de grupos desfasada" % doc)
                nuevo = nuevo[:ini] + nueva_tabla + nuevo[fin:]
                cambios += 1

        for patron, construir in PATRONES:
            for m in list(re.finditer(patron, nuevo)):
                reemplazo = construir(m, v)
                if reemplazo != m.group(0):
                    if solo_check:
                        desfases.append("%s: %r -> %r" % (doc, m.group(0)[:60], reemplazo[:60]))
                    nuevo = nuevo.replace(m.group(0), reemplazo, 1)
                    cambios += 1

        if not solo_check and nuevo != texto:
            open(ruta, "w", encoding="utf-8").write(nuevo)
            print("  %-26s actualizado" % doc)

    if solo_check:
        if desfases:
            print("  DESFASADO (%d):" % len(desfases))
            for d in desfases[:10]:
                print("   ", d)
            return 1
        print("  cifras coherentes")
        return 0

    print("  %d cifras reescritas" % cambios)
    return 0


if __name__ == "__main__":
    sys.exit(main())
