#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Barre las 166 operaciones del INE y se queda con la serie «total» de cada tabla.

No hay lista escrita a mano: se pregunta al INE qué operaciones tiene, cuáles son sus tablas
principales y, dentro de cada tabla, qué serie es la del total nacional. Lo único que se decide
aquí son las reglas de elección (qué serie gana cuando hay veinte) y los filtros de calidad:

  - la serie tiene que ser la del total (nacional o de la tabla), no un desglose por sexo o edad;
  - tiene que traer al menos 4 puntos y uno de ellos de los últimos 3 años, o es una serie muerta;
  - se descarta lo que el INE marca como secreto estadístico.

Salida: datos/ine/descubiertas.json (una fila por serie elegida, con operación, tabla, unidad y
escala). Cache en datos/ine/.cache: el barrido tarda minutos y no se repite si ya está bajado.

    python scripts/ine_catalogo.py [--refrescar] [--limite N]
"""
import datetime
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos", "ine")
# La cache del barrido NO va en el repo: son miles de ficheros y el tamaño de datos/ entra en las
# cifras de la prosa (cifras.py lo mide), así que metida ahí desestabiliza el validador.
CACHE = os.environ.get("INE_CACHE") or os.path.expanduser("~/.cache/openinfraes-ine")
API = "https://servicios.ine.es/wstempus/js/ES/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; OpenInfraES/1.0)", "Accept": "application/json"}
ESPERA = 0.12          # cortesía con el INE: ~8 peticiones/s como mucho
# Las series de una misma tabla se piden en paralelo: en serie, un barrido amplio se va a dos horas
# y el INE aguanta cinco peticiones a la vez sin despeinarse. La cache es un fichero por serie, así
# que no se pisan entre hilos.
HILOS = 5
REFRESCAR = "--refrescar" in sys.argv

# Marcas de que una serie NO es el total sino un desglose. Si el nombre las lleva y hay otra
# candidata, gana la otra; si no hay otra, se acepta y el nombre propio lo delata en la ficha.
DESGLOSE = ("hombres", "mujeres", "varones", "ambos sexos", "espanola", "extranjera",
            "anos", "edad", "hasta", "mas de", "menos de", "nacionalidad", "pais de",
            "nivel de educacion", "ocupacion", "sector", "tipo de", "clase", "grupo")
BUENO = ("total nacional", "total", "ambos sexos", "todas las edades", "total.")


def normaliza(s):
    s = unicodedata.normalize("NFD", str(s or ""))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def pide(ruta, cache=None):
    """GET a Tempus3 con cache en disco y tres intentos."""
    if cache and not REFRESCAR:
        f = os.path.join(CACHE, cache + ".json")
        if os.path.exists(f) and os.path.getsize(f) > 2:
            try:
                return json.load(open(f, encoding="utf-8"))
            except Exception:  # noqa: BLE001
                pass
    url = API + urllib.parse.quote(ruta, safe="/?&=:,")
    ultimo = None
    for intento in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                crudo = r.read()
            d = json.loads(crudo)
            if cache:
                os.makedirs(CACHE, exist_ok=True)
                with open(os.path.join(CACHE, cache + ".json"), "w", encoding="utf-8") as f:
                    f.write(crudo.decode("utf-8"))
            time.sleep(ESPERA)
            return d
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(1.5 * (intento + 1))
    raise ultimo


def _trae_varias(codigos):
    """Pide varias series a la vez y devuelve [(cod, datos, error)] en el mismo orden."""
    def una(cod):
        try:
            return cod, pide("DATOS_SERIE/%s?nult=40" % cod, "datos_%s" % cod), None
        except Exception as e:  # noqa: BLE001
            return cod, None, e
    with ThreadPoolExecutor(max_workers=HILOS) as ex:
        return list(ex.map(una, codigos))


def puntua(nombre):
    """Cuanto más alto, más «total» es la serie. Negativo si es un desglose."""
    n = normaliza(nombre)
    p = 0
    if "total nacional" in n:
        p += 40
    elif n.startswith("nacional"):
        p += 30
    if re.search(r"\btotal\b", n):
        p += 12
    if "ambos sexos" in n:
        p += 6
    for mal in DESGLOSE:
        if mal in n:
            p -= 25
    p -= len(n.split())          # a igualdad, el nombre más corto (el total)
    return p


def es_total(nombre):
    """¿Esta serie es el total o un trozo? Solo entran totales: los desgloses van aparte."""
    n = normaliza(nombre)
    # «Nacional. Establecimientos hoteleros. 03063-Denia.» empieza por «nacional» y es un municipio:
    # el código de cinco cifras delante del guion lo delata.
    if re.search(r"\b\d{4,5}\s*-", n):
        return False
    return ("total nacional" in n or n.startswith("total") or n.startswith("nacional")
            or " total." in n or n.endswith(" total"))


def periodo_de(datos):
    """(periodicidad, periodo del último dato) a partir de los códigos FK_Periodo del INE."""
    vistos = {d.get("FK_Periodo") for d in datos if d.get("Valor") is not None}
    if vistos & {19, 20, 21, 22}:
        return "trimestral"
    if any(isinstance(v, int) and 1 <= v <= 12 for v in vistos):
        return "mensual"
    if 28 in vistos:
        return "anual"
    return "otra"


def etiqueta(anyo, fk):
    if fk == 28:
        return str(anyo)
    if fk in (19, 20, 21, 22):
        return "%sT%d" % (anyo, fk - 18)
    if isinstance(fk, int) and 1 <= fk <= 12:
        return "%s-%02d" % (anyo, fk)
    return "%s-P%s" % (anyo, fk)


def main():
    # El barrido son ~1.000 peticiones al INE: en el workflow horario solo corre si el fichero
    # tiene más de siete días, y así las otras 23 vueltas salen en el acto.
    if "--si-caduca" in sys.argv:
        ruta = os.path.join(DATOS, "descubiertas.json")
        if os.path.exists(ruta):
            dias = (time.time() - os.path.getmtime(ruta)) / 86400
            if dias < 7:
                print("barrido del INE al día (%.1f días): no toca" % dias)
                return
    limite = None
    if "--limite" in sys.argv:
        limite = int(sys.argv[sys.argv.index("--limite") + 1])
    os.makedirs(CACHE, exist_ok=True)

    unidades = {u["Id"]: u["Nombre"] for u in pide("UNIDADES", "unidades")}
    escalas = {e["Id"]: (e["Nombre"], float(str(e.get("Factor", "1E0")).replace(",", ".")))
               for e in pide("ESCALAS", "escalas")}

    ops = pide("OPERACIONES_DISPONIBLES", "operaciones")
    print("operaciones: %d" % len(ops), flush=True)
    if limite:
        ops = ops[:limite]

    series, tablas_vistas, descartes = [], 0, {}
    for i, op in enumerate(ops, 1):
        oid, onom = op["Id"], op.get("Nombre", "")
        try:
            tablas = pide("TABLAS_OPERACION/%s" % oid, "tablas_%s" % oid)
        except Exception as e:  # noqa: BLE001
            descartes["tablas_error"] = descartes.get("tablas_error", 0) + 1
            print("  ! op %s (%s): %s" % (oid, onom[:40], str(e)[:50]), flush=True)
            continue
        if not isinstance(tablas, list) or not tablas:
            continue
        # Hasta cinco tablas por operación. De cada una se mira si tiene serie del total: si no
        # la tiene (tablas por provincia o municipio), se descarta. Antes de esto entraban
        # «Santa Cruz de Tenerife. Vivienda segunda mano» como si fuera un dato de España.
        # Primero las tablas que se anuncian como «Total Nacional»; después, el orden en que las
        # da el INE, que es el suyo de relevancia. Ordenar por longitud del nombre metía «Plazo
        # medio» delante de «Hipotecas constituidas» y la búsqueda no encontraba lo importante.
        orden = sorted(enumerate(tablas),
                       key=lambda par: (0 if "total nacional" in normaliza(par[1].get("Nombre"))
                                        else 1, par[0]))
        cogidas = 0
        for _pos, t in orden[:12]:
            if cogidas >= 5:
                break
            tid = t["Id"]
            tablas_vistas += 1
            try:
                ss = pide("SERIES_TABLA/%s" % tid, "series_%s" % tid)
            except Exception:  # noqa: BLE001
                descartes["series_error"] = descartes.get("series_error", 0) + 1
                continue
            if not isinstance(ss, list) or not ss:
                continue
            totales = [x for x in ss if es_total(x.get("Nombre"))]
            if not totales:
                descartes["sin_total"] = descartes.get("sin_total", 0) + 1
                continue
            totales.sort(key=lambda x: puntua(x.get("Nombre")), reverse=True)
            # El total manda, pero detrás entran hasta tres desgloses (sexo, edad, nacionalidad):
            # son la mitad del valor del INE y el clasificador ya los marca como tales para que no
            # salgan los primeros al buscar.
            resto = [x for x in ss if x not in totales]
            resto.sort(key=lambda x: (len(str(x.get("Nombre") or "")), x.get("COD") or ""))
            elegidas = totales[:3] + resto[:3]
            puestas = 0
            pend = [c for c in elegidas
                    if c.get("COD") and not any(x["serie"] == c["COD"] for x in series)]
            for cand, (cod, d, err) in zip(pend, _trae_varias([c["COD"] for c in pend])):
                if err is not None:
                    descartes["datos_error"] = descartes.get("datos_error", 0) + 1
                    continue
                datos = [x for x in (d.get("Data") or []) if x.get("Valor") is not None]
                if len(datos) < 4:
                    descartes["corta"] = descartes.get("corta", 0) + 1
                    continue
                ult = max(datos, key=lambda x: (x.get("Anyo") or 0, x.get("FK_Periodo") or 0))
                if (ult.get("Anyo") or 0) < datetime.date.today().year - 3:
                    descartes["vieja"] = descartes.get("vieja", 0) + 1
                    continue
                und = unidades.get(d.get("FK_Unidad"), "")
                esc_nom, esc_val = escalas.get(d.get("FK_Escala"), ("Unidades", 1.0))
                series.append({
                    "serie": cod,
                    "nombre": d.get("Nombre") or cand.get("Nombre"),
                    "operacion_id": oid, "operacion": onom,
                    "tabla": tid, "tabla_nombre": t.get("Nombre"),
                    "unidad": und, "escala": esc_nom, "factor": esc_val,
                    "periodicidad": periodo_de(datos),
                    "n": len(datos),
                    "ultimo": {"p": etiqueta(ult.get("Anyo"), ult.get("FK_Periodo")),
                               "v": round((ult["Valor"] or 0) * esc_val, 4)},
                    "url": "https://www.ine.es/jaxiT3/Tabla.htm?t=%s" % tid,
                })
                puestas += 1
            if puestas:
                cogidas += 1
        if i % 10 == 0:
            print("  %d/%d ops · %d tablas · %d series" % (i, len(ops), tablas_vistas, len(series)),
                  flush=True)

    salida = {
        "generado": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "api": API,
        "licencia": "CC BY 4.0",
        "operaciones": len(ops),
        "tablas": tablas_vistas,
        "series": series,
        "descartes": descartes,
        "nota": ("Serie «total» de cada tabla principal de cada operación, elegida por nombre y "
                 "descartando desgloses, series cortas y series sin dato en los últimos 3 años."),
    }
    os.makedirs(DATOS, exist_ok=True)
    with open(os.path.join(DATOS, "descubiertas.json"), "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=1)
    print("\n%d series · %d tablas · %d operaciones · descartes %s"
          % (len(series), tablas_vistas, len(ops), descartes), flush=True)
    print("-> datos/ine/descubiertas.json", flush=True)

    # El barrido elige por reglas; quien decide qué se puede buscar es el clasificador: quita
    # ponderaciones y duplicados y marca índices y desgloses. Sin esto, «alquiler» devuelve un peso.
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import ine_limpia
        ine_limpia.main()
    except Exception as e:  # noqa: BLE001
        print("aviso: no se pudo clasificar el barrido (%s)" % e, flush=True)


if __name__ == "__main__":
    main()
