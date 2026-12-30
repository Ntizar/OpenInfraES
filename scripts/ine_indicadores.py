# -*- coding: utf-8 -*-
"""INE · indicadores de coyuntura desde la API Tempus3 (fuente original, sin intermediarios).

Qué hace
--------
Baja de `servicios.ine.es/wstempus/js/ES` una lista curada de series oficiales —mercado
laboral, precios, PIB, demografía, vivienda, turismo, pobreza y empresas— y escribe:

    datos/ine/indicadores.json           las series normalizadas (último dato + historia corta)
    datos/ine/_recibo_indicadores.json   qué se bajó, cuándo, con qué resultado

Por qué así
-----------
- **No se copian valores de terceros**: cada punto sale de `DATOS_SERIE/{código}` del INE, y el
  nombre de la serie, la unidad y la escala se leen de la propia respuesta (`FK_Unidad`,
  `FK_Escala`) contra los catálogos `UNIDADES` y `ESCALAS` del INE. Nada se escribe a mano.
- **Cada indicador declara su operación y su tabla**, para poder citarlo y para que la ficha del
  visor y el MCP digan de dónde viene.
- **Si una serie falla, no tumba el resto**: se anota en el recibo y se sigue. El estado del
  recibo es `ok` solo si fallaron cero; `parcial` si alguna falló.

Cómo se usa
-----------
    python scripts/ine_indicadores.py              # baja todo (~2-3 min)
    python scripts/ine_indicadores.py --probar     # 3 series, para ver que la API responde
    python scripts/ine_indicadores.py --si-caduca  # sale en el acto si ya está el de hoy
    python scripts/ine_indicadores.py --listar     # qué indicadores hay, sin tocar la red

Periodicidad de los datos: el INE publica cada operación a su ritmo (EPA trimestral, IPC mensual,
PIB trimestral, padrón anual...). Este script no inventa frecuencias: las declara a mano en el
catálogo y el recibo guarda la fecha de la última observación de cada serie.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import http.client
import urllib.error
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos", "ine")
SALIDA = os.path.join(DATOS, "indicadores.json")
RECIBO = os.path.join(DATOS, "_recibo_indicadores.json")

API = "https://servicios.ine.es/wstempus/js/ES/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)", "Accept": "application/json"}
REINTENTOS = 3
ESPERA = 2.0          # segundos entre reintentos (x intento)
PAUSA = 0.15          # entre series, para no martillear el INE
PUNTOS = 16           # observaciones guardadas por serie

# ---------------------------------------------------------------------------
# Catálogo nacional: series explícitas, una por concepto.
# (id, título, serie, unidad tal y como la publica el INE, periodicidad, operación, tabla)
# ---------------------------------------------------------------------------
NACIONAL = [
    ("parados-epa", "Parados (EPA)", "EPA387800", "personas", "trimestral",
     "Encuesta de Población Activa (EPA)", 65218),
    ("ocupados-epa", "Ocupados (EPA)", "EPA387796", "personas", "trimestral",
     "Encuesta de Población Activa (EPA)", 65109),
    ("activos-epa", "Activos (EPA)", "EPA387794", "personas", "trimestral",
     "Encuesta de Población Activa (EPA)", 65080),
    ("inactivos-epa", "Inactivos (EPA)", "EPA387805", "personas", "trimestral",
     "Encuesta de Población Activa (EPA)", 65253),
    ("tasa-paro-epa", "Tasa de paro (EPA)", "EPA452434", "porcentaje", "trimestral",
     "Encuesta de Población Activa (EPA)", 14506),
    ("ipc-indice", "IPC general (índice)", "IPC290751", "índice", "mensual",
     "Índice de Precios de Consumo (IPC)", 24077),
    ("ipc-anual", "IPC · variación anual", "IPC290750", "porcentaje", "mensual",
     "Índice de Precios de Consumo (IPC)", 76134),
    ("ipc-mensual", "IPC · variación mensual", "IPC290752", "porcentaje", "mensual",
     "Índice de Precios de Consumo (IPC)", 76134),
    ("pib-nivel", "PIB a precios de mercado", "CNTR6548", "millones de euros", "trimestral",
     "Contabilidad Nacional Trimestral (CNTR)", 67821),
    ("pib-anual", "PIB · variación anual", "CNTR6551", "porcentaje", "trimestral",
     "Contabilidad Nacional Trimestral (CNTR)", 67821),
    ("pib-trimestral", "PIB · variación trimestral", "CNTR6550", "porcentaje", "trimestral",
     "Contabilidad Nacional Trimestral (CNTR)", 67821),
    ("pib-volumen-anual", "PIB en volumen · variación anual", "CNTR6723", "porcentaje", "trimestral",
     "Contabilidad Nacional Trimestral (CNTR)", 67822),
    ("esperanza-vida", "Esperanza de vida al nacer", "TM2177", "años", "anual",
     "Tablas de Mortalidad", 27150),
    ("pobreza", "Tasa de riesgo de pobreza", "ECV4740", "porcentaje", "anual",
     "Encuesta de Condiciones de Vida (ECV)", 9958),
    ("ipv-anual", "IPV · variación anual", "IPV1279", "porcentaje", "anual",
     "Índice de Precios de la Vivienda (IPV)", 79540),
    ("turistas", "Turistas internacionales (FRONTUR)", "FREG4583609", "personas", "anual",
     "Movimientos Turísticos en Fronteras (FRONTUR)", 23981),
    ("empresas", "Empresas activas (DIRCE)", "DIR1", "empresas", "anual",
     "Directorio Central de Empresas (DIRCE)", 39375),
    ("coste-laboral", "Coste laboral por trabajador (ETCL)", "ETCL13720", "euros", "trimestral",
     "Encuesta Trimestral de Coste Laboral (ETCL)", 11221),
    ("nacimientos", "Nacimientos", "MNP80475153", "personas", "anual",
     "Estadística de Nacimientos", 58929),
]

# ---------------------------------------------------------------------------
# Familias territoriales: se resuelve el código de cada comunidad dentro de la tabla,
# así no hay 76 códigos escritos a mano que se queden viejos.
# ---------------------------------------------------------------------------
TERRITORIOS = [
    # (nombre en el INE, nombre corto, alias extra, código INE de CCAA — el mismo de nuts2)
    ("Total Nacional", "España", ["total nacional", "nacional"], None),
    ("Andalucía", "Andalucía", [], "01"),
    ("Aragón", "Aragón", [], "02"),
    ("Asturias, Principado de", "Asturias", ["asturias"], "03"),
    ("Balears, Illes", "Baleares", ["balears", "baleares"], "04"),
    ("Canarias", "Canarias", [], "05"),
    ("Cantabria", "Cantabria", [], "06"),
    ("Castilla y León", "Castilla y León", [], "07"),
    ("Castilla - La Mancha", "Castilla-La Mancha", ["castilla - la mancha", "castilla-la mancha"], "08"),
    ("Cataluña", "Cataluña", ["cataluna", "catalunya"], "09"),
    ("Comunitat Valenciana", "C. Valenciana", ["comunitat valenciana", "valenciana"], "10"),
    ("Extremadura", "Extremadura", [], "11"),
    ("Galicia", "Galicia", [], "12"),
    ("Madrid, Comunidad de", "Madrid", ["madrid"], "13"),
    ("Murcia, Región de", "Murcia", ["murcia"], "14"),
    ("Navarra, Comunidad Foral de", "Navarra", ["navarra"], "15"),
    ("País Vasco", "País Vasco", ["pais vasco"], "16"),
    ("Rioja, La", "La Rioja", ["rioja"], "17"),
    ("Ceuta", "Ceuta", [], "18"),
    ("Melilla", "Melilla", [], "19"),
]
COD_TERRITORIO = {corto: cod for _, corto, _, cod in TERRITORIOS}

FAMILIAS = [
    {
        "id": "tasa-paro-ccaa",
        "titulo": "Tasa de paro por comunidad autónoma (EPA)",
        "tabla": 14506,
        "unidad": "porcentaje",
        "periodicidad": "trimestral",
        "operacion": "Encuesta de Población Activa (EPA)",
        "contiene": ["ambos sexos", "total."],
        "excluye": ["menores", "25 a 54", "55 y"],
    },
    {
        "id": "pib-ccaa",
        "titulo": "PIB a precios de mercado por comunidad autónoma",
        "tabla": 80109,
        "unidad": "miles de euros",
        "periodicidad": "anual",
        "operacion": "Contabilidad Regional de España (CRE)",
        "contiene": ["dato base", "precios corrientes"],
        "excluye": ["estructura", "variacion", "per capita"],
    },
    {
        "id": "ipv-ccaa",
        "titulo": "Índice de Precios de Vivienda · variación anual por comunidad",
        "tabla": 79540,
        "unidad": "porcentaje",
        "periodicidad": "trimestral",
        "operacion": "Índice de Precios de la Vivienda (IPV)",
        "contiene": ["variacion anual", "general"],
        "excluye": ["nueva", "segunda mano"],
    },
    {
        "id": "ipc-ccaa",
        "titulo": "IPC general · variación anual por comunidad",
        "tabla": 76136,
        "unidad": "porcentaje",
        "periodicidad": "mensual",
        "operacion": "Índice de Precios de Consumo (IPC)",
        # IPC base 2025. Leer la tasa anual del INE, nunca el nivel o la mensual.
        "contiene": ["general", "anual"],
        "excluye": ["repercusion", "acumulad", "sin alimentos", "sin energia"],
    },
]


# ---------------------------------------------------------------------------
# utilidades
# ---------------------------------------------------------------------------
def norm(s):
    """Minúsculas sin tildes ni signos: para comparar nombres del INE con los nuestros."""
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def validar_tabla(series):
    if not isinstance(series, list) or not series or not all(
        isinstance(s, dict) and s.get("COD") and s.get("Nombre") for s in series
    ):
        detalle = str(series)[:160] if isinstance(series, dict) else type(series).__name__
        raise ValueError(f"INE: tabla de series vacía o con formato inesperado ({detalle})")


def cobertura(d):
    return ({("nacional", k) for k in d["indicadores"]} |
            {(k, t) for k, bloque in d["territorial"].items() for t in bloque["territorios"]})


def pide(parte, timeout=150):
    """GET a la API del INE con reintentos. Devuelve el JSON ya parseado."""
    url = API + urllib.parse.quote(parte, safe="/?&=:")
    ultimo = None
    for intento in range(1, REINTENTOS + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                resultado = json.loads(r.read())
                if parte.startswith(("SERIES_TABLA/", "DATOS_TABLA/")):
                    validar_tabla(resultado)
                return resultado
        except (OSError, http.client.HTTPException, ValueError) as e:
            ultimo = e
            if intento < REINTENTOS:
                time.sleep(ESPERA * intento)
    raise RuntimeError(f"{parte}: {type(ultimo).__name__}: {ultimo}")


def catalogos():
    """Unidades y escalas del INE: {'Personas': {...}} para traducir FK_Unidad/FK_Escala."""
    unidades = {u["Id"]: u["Nombre"] for u in pide("UNIDADES")}
    escalas = {e["Id"]: (e["Nombre"].strip(), e["Factor"]) for e in pide("ESCALAS")}
    return unidades, escalas


def etiqueta_periodo(anyo, fk):
    """FK_Periodo del INE → etiqueta legible. 1-12 meses, 19-22 trimestres, 28 anual."""
    if 1 <= fk <= 12:
        return f"{anyo}-{fk:02d}"
    if 19 <= fk <= 22:
        return f"{anyo}T{fk - 18}"
    if fk == 28:
        return str(anyo)
    return f"{anyo}-P{fk}"


def factor_escala(factor):
    """'1E3' → 1000.0; si no se entiende, 1.0 (se dice en el JSON con la escala cruda)."""
    try:
        return float(str(factor).replace("E", "e"))
    except (TypeError, ValueError):
        return 1.0


def normaliza_serie(bruto, unidades, escalas):
    """Respuesta de DATOS_SERIE → (meta, puntos). Valor YA multiplicado por la escala.

    La unidad y la escala las declara el propio INE por serie (`FK_Unidad`, `FK_Escala`): se
    traducen con los catálogos UNIDADES y ESCALAS y el valor se lleva a la unidad BASE (personas,
    euros, años...). Así «2.591,2 miles de personas» se publica como 2.591.200 personas y no hay
    dos formas de leer la misma cifra.
    """
    unidad = unidades.get(bruto.get("FK_Unidad"), None)
    nombre_escala, factor = escalas.get(bruto.get("FK_Escala"), ("", "1E0"))
    mult = factor_escala(factor)
    puntos = []
    for d in bruto.get("Data") or []:
        if d.get("Secreto"):
            continue
        valor = d.get("Valor")
        if valor is None:
            continue
        puntos.append({
            "p": etiqueta_periodo(d.get("Anyo"), d.get("FK_Periodo")),
            "v": round(valor * mult, 4),
        })
    puntos.sort(key=lambda x: (x["p"].replace("T", "-0"), x["p"]))
    meta = {
        "serie": bruto.get("COD"),
        "serie_nombre": (bruto.get("Nombre") or "").strip(),
        "unidad": unidad,
        "escala_ine": nombre_escala or None,
        "factor": mult,
    }
    return meta, puntos


def variacion(puntos, unidad=None):
    """Cambio entre los dos últimos puntos: puntos porcentuales si la serie ya es un %, si no %.

    Mezclar las dos cosas fue un error de la primera versión: el IPC anual pasaba de 4,9 % a
    4,1 % y el campo decía «-16,33 %», que es el cambio relativo de una tasa, no lo que se lee
    en una tabla del INE.
    """
    if len(puntos) < 2:
        return None, None
    a, b = puntos[-2]["v"], puntos[-1]["v"]
    if unidad and any(t in str(unidad).lower() for t in ("tasa", "porcentaje", "puntos")):
        return None, round(b - a, 2)
    if not a:
        return None, None
    return round((b - a) / abs(a) * 100, 2), None


def recorta(puntos, n=PUNTOS):
    return puntos[-n:]


def baja_serie(codigo, n=PUNTOS):
    """Baja y normaliza una serie concreta. Devuelve dict listo para el JSON."""
    bruto = pide(f"DATOS_SERIE/{urllib.parse.quote(codigo)}?nult={max(n, 2)}")
    if isinstance(bruto, list):     # algunas respuestas vienen como lista de una serie
        bruto = bruto[0] if bruto else {}
    return bruto


def resuelve_familia(familia):
    """Elige, dentro de la tabla, la serie de cada territorio. Devuelve {territorio: codigo}."""
    tabla = familia["tabla"]
    if familia["id"] == "ipc-ccaa":
        # La tabla de índices y tasas supera el tamaño de una página.
        # DATOS_TABLA permite pedir solo la última observación de cada serie.
        series = pide(f"DATOS_TABLA/{tabla}?nult=1")
        validar_tabla(series)
    else:
        series = pide(f"SERIES_TABLA/{tabla}")
    contiene = [norm(t) for t in familia["contiene"]]
    excluye = [norm(t) for t in familia["excluye"]]
    elegidos = {}
    for nombre_ine, nombre_corto, extra, _cod in TERRITORIOS:
        alias = [norm(nombre_ine)] + [norm(a) for a in extra]
        candidatos = []
        for s in series:
            n = norm(s.get("Nombre"))
            if not any(a and a in n for a in alias):
                continue
            if not all(t in n for t in contiene):
                continue
            if any(t in n for t in excluye):
                continue
            candidatos.append((len(n), s.get("COD"), s.get("Nombre")))
        if candidatos:
            candidatos.sort()
            elegidos[nombre_corto] = candidatos[0][1]
    return elegidos


# ---------------------------------------------------------------------------
# construcción
# ---------------------------------------------------------------------------
def construye(limite=None):
    t0 = time.time()
    hoy = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    unidades, escalas = catalogos()
    salida = {
        "generado": hoy,
        "fuente": "INE · API Tempus3 (servicios.ine.es/wstempus/js/ES)",
        "licencia": "CC BY 4.0 · © Instituto Nacional de Estadística",
        "nota": ("Cada indicador enlaza a la serie oficial del INE. El valor va multiplicado por "
                 "la escala que declara el propio INE (p. ej. miles de personas)."),
        "indicadores": {},
        "territorial": {},
    }
    errores = []

    for i, (id_, titulo, codigo, unidad, per, operacion, tabla) in enumerate(NACIONAL):
        if limite and i >= limite:
            break
        try:
            bruto = baja_serie(codigo)
            meta, puntos = normaliza_serie(bruto, unidades, escalas)
            if not puntos:
                raise RuntimeError("sin observaciones")
            var_pct, var_pp = variacion(puntos, meta.get("unidad") or unidad)
            salida["indicadores"][id_] = {
                "titulo": titulo,
                "unidad": meta.get("unidad") or unidad,
                "periodicidad": per,
                "operacion": operacion,
                "tabla": tabla,
                "ambito": "nacional",
                **meta,
                "ultimo": puntos[-1],
                "anterior": puntos[-2] if len(puntos) > 1 else None,
                "variacion_pct": var_pct,
                "variacion_pp": var_pp,
                "datos": recorta(puntos),
                "url": f"https://www.ine.es/jaxiT3/Tabla.htm?t={tabla}",
            }
        except Exception as e:  # noqa: BLE001
            errores.append({"id": id_, "serie": codigo, "error": f"{type(e).__name__}: {e}"})
        time.sleep(PAUSA)

    for familia in FAMILIAS:
        if limite:
            continue
        try:
            codigos = resuelve_familia(familia)
            if not codigos or (familia["id"] == "ipc-ccaa" and len(codigos) != len(TERRITORIOS)):
                raise ValueError("Sin series coincidentes en la tabla")
            bloque = {
                "titulo": familia["titulo"],
                "unidad": familia["unidad"],
                "periodicidad": familia["periodicidad"],
                "operacion": familia["operacion"],
                "tabla": familia["tabla"],
                "url": f"https://www.ine.es/jaxiT3/Tabla.htm?t={familia['tabla']}",
                "territorios": {},
            }
            for territorio, codigo in codigos.items():
                try:
                    bruto = baja_serie(codigo, n=10)
                    meta, puntos = normaliza_serie(bruto, unidades, escalas)
                    if not puntos:
                        raise ValueError("Serie territorial sin observaciones")
                    var_pct, var_pp = variacion(puntos, meta.get("unidad") or familia["unidad"])
                    bloque["territorios"][territorio] = {
                        "cod_ine": COD_TERRITORIO.get(territorio),
                        "serie": codigo,
                        "unidad": meta.get("unidad") or familia["unidad"],
                        "ultimo": puntos[-1],
                        "anterior": puntos[-2] if len(puntos) > 1 else None,
                        "variacion_pct": var_pct,
                        "variacion_pp": var_pp,
                        "datos": recorta(puntos, 10),
                    }
                except Exception as e:  # noqa: BLE001
                    errores.append({"familia": familia["id"], "territorio": territorio,
                                    "serie": codigo, "error": f"{type(e).__name__}: {e}"})
                time.sleep(PAUSA)
            if bloque["territorios"]:
                salida["territorial"][familia["id"]] = bloque
        except Exception as e:  # noqa: BLE001
            errores.append({"familia": familia["id"], "error": f"{type(e).__name__}: {e}"})

    recibo = {
        "estado": "ok" if not errores else "parcial",
        "generado": hoy,
        "segundos": round(time.time() - t0, 1),
        "indicadores": len(salida["indicadores"]),
        "familias": len(salida["territorial"]),
        "series_territoriales": sum(len(f["territorios"]) for f in salida["territorial"].values()),
        "errores": errores[:20],
        "n_errores": len(errores),
        "fuente": salida["fuente"],
        "licencia": salida["licencia"],
    }
    return salida, recibo


def main():
    ap = argparse.ArgumentParser(description="Indicadores del INE para OpenInfraES")
    ap.add_argument("--probar", action="store_true", help="3 series y di si responde")
    ap.add_argument("--si-caduca", action="store_true", help="no hace nada si ya está el de hoy")
    ap.add_argument("--listar", action="store_true", help="lista el catálogo sin red")
    args = ap.parse_args()

    if args.listar:
        print(f"Nacional: {len(NACIONAL)} indicadores")
        for id_, titulo, codigo, unidad, per, _, tabla in NACIONAL:
            print(f"  {id_:22s} {codigo:12s} {unidad:20s} {titulo}")
        print(f"\nFamilias territoriales: {len(FAMILIAS)}")
        for f in FAMILIAS:
            print(f"  {f['id']:22s} tabla {f['tabla']:<8} {f['titulo']}")
        return 0

    if args.si_caduca and os.path.exists(SALIDA):
        try:
            with open(SALIDA, encoding="utf-8") as f:
                anterior = json.load(f)
                hoy_json = anterior.get("generado", "")[:10]
                if anterior.get("territorial", {}).get("ipc-ccaa", {}).get("tabla") != 76136:
                    hoy_json = ""
            if hoy_json == dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"):
                print(f"ine_indicadores: ya está el de hoy ({hoy_json}), nada que hacer")
                return 0
        except (ValueError, OSError):
            pass

    salida, recibo = construye(limite=3 if args.probar else None)
    os.makedirs(DATOS, exist_ok=True)
    if not args.probar:
        if os.path.isfile(SALIDA):
            with open(SALIDA, encoding="utf-8") as f:
                anterior = json.load(f)
            faltan = cobertura(anterior) - cobertura(salida)
            if faltan or recibo["n_errores"]:
                print(f"::warning::INE parcial. Se conserva la edición previa. Faltan {sorted(faltan)[:5]}. "
                      f"Errores: {recibo['errores'][:3]}")
                return 0
        if recibo["n_errores"]:
            print("INE sin edición completa:", recibo["errores"][:3])
            return 1
        with open(SALIDA, "w", encoding="utf-8") as f:
            json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
        with open(RECIBO, "w", encoding="utf-8") as f:
            json.dump(recibo, f, ensure_ascii=False, indent=1)
    print(f"ine_indicadores: {recibo['indicadores']} indicadores, "
          f"{recibo['familias']} familias, {recibo['series_territoriales']} series territoriales, "
          f"{recibo['n_errores']} errores, {recibo['segundos']}s → {recibo['estado']}")
    for e in recibo["errores"][:5]:
        print("  ", json.dumps(e, ensure_ascii=False)[:160])
    return 0 if recibo["estado"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
