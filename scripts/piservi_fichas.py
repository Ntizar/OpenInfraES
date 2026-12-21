# -*- coding: utf-8 -*-
"""Fichas técnicas de las instalaciones de servicio (PISERVI, Adif).

Qué es: además del punto en el mapa, el portal PISERVI publica una ficha por instalación con
lo que de verdad necesitan los operadores y quien planifica: datos de explotación (tráfico,
horarios, vías totales, electrificación, longitud máxima), información general (titular,
explotador, contacto, normativa), instalaciones de servicio (vías con y sin andén, vías de
mercancías con longitud útil, naves, cambiadores, restricciones temporales), servicios
básicos y auxiliares (con prestador y condiciones económicas) y condiciones de prestación
(Declaración sobre la Red), más el identificador de la imagen del esquema de vías.

De dónde sale: `GET /pse/apiRest/portalPiservi/obtenerFichaEspacio/{IDESPACIO}?idioma=es`
para cada instalación (1.976 llamadas), y `formatoFichaInstalacion/{IDESPACIO}?idioma=es`
para las etiquetas de cada tipo de ficha (6 tipos: viajeros, mercancías, cercanías, mixta,
cercanías mixta y simplificada). Mismo Akamai y mismas cabeceras que `scripts/piservi.py`:
una llamada cada ~0,5 s, con reintentos espaciados si contesta 403/429/5xx. La descarga es
reanudable: cada respuesta se guarda en caché por id y las siguientes tandas empiezan por lo
que falte. La imagen del esquema NO se descarga aquí: son ~1.400 de ~300 KB y el repo ya
está al límite de GitHub Pages; se sirven al vuelo con el proxy `/api/piservi/esquema/{id}`
de `servidor_nan.py`.

Salida:
    datos/piservi_fichas.json          # "_meta" + secciones + etiquetas + tablas + fichas
    datos/piservi_fichas_recibo.json   # recibo con sha256 y recuento

Uso:
    python scripts/piservi_fichas.py --descargar --limite 350   # una tanda (reanudable)
    python scripts/piservi_fichas.py --descargar                # todo lo que falte
    python scripts/piservi_fichas.py                            # construye desde la caché
    python scripts/piservi_fichas.py --probar                   # cuenta sin escribir
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "datos")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piservi as P  # noqa: E402  (cabeceras y API del portal PISERVI)

CACHE = os.environ.get("PISERVI_CACHE") or os.path.join(RAIZ, ".cache", "piservi")
FICHERO = "piservi_fichas.json"
RECIBO = "piservi_fichas_recibo.json"
CAPA = "piservi-instalaciones"
PAUSA = 0.45          # segundos entre llamadas (Akamai corta ráfagas)
ESPERAS = (15, 30, 45)  # reintentos si contesta 403/429/5xx


def _pide(ruta, intentos=4, timeout=45):
    """GET a la API de PISERVI con reintentos espaciados; devuelve bytes."""
    url = P.API + ruta
    ultimo = None
    for n in range(intentos):
        try:
            req = urllib.request.Request(url, headers=P.CABECERAS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            ultimo = e
            if e.code in (403, 429, 500, 502, 503, 504) and n < intentos - 1:
                espera = ESPERAS[min(n, len(ESPERAS) - 1)]
                print("     HTTP %s en %s: espero %s s" % (e.code, ruta.split("/")[0], espera),
                      flush=True)
                time.sleep(espera)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            ultimo = e
            if n < intentos - 1:
                time.sleep(ESPERAS[min(n, len(ESPERAS) - 1)])
                continue
            raise
    raise ultimo


def _slug(tipo):
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in tipo).lower()


def _ids():
    geo = json.load(open(os.path.join(DATOS, "piservi_instalaciones.geojson"), encoding="utf-8"))
    return [str(f["properties"]["id"]) for f in geo["features"] if f["properties"].get("id")]


def descargar(limite=0, pausa=PAUSA):
    """Baja las fichas que falten a la caché. Reanudable: no vuelve a pedir lo que ya está."""
    fichas_dir = os.path.join(CACHE, "fichas")
    form_dir = os.path.join(CACHE, "formatos")
    os.makedirs(fichas_dir, exist_ok=True)
    os.makedirs(form_dir, exist_ok=True)
    ids = _ids()
    faltan = [i for i in ids if not os.path.exists(os.path.join(fichas_dir, i + ".json"))]
    if limite:
        faltan = faltan[:limite]
    print("   %d instalaciones · %d fichas por bajar · caché %s" % (len(ids), len(faltan), CACHE),
          flush=True)
    hechas = errores = 0
    t0 = time.time()
    for i in faltan:
        try:
            b = _pide("obtenerFichaEspacio/%s?idioma=es" % i)
            d = json.loads(b)
        except Exception as e:  # noqa: BLE001 — un id malo no para la tanda
            errores += 1
            print("   fallo %s: %s" % (i, str(e)[:90]), flush=True)
            continue
        with open(os.path.join(fichas_dir, i + ".json"), "wb") as fh:
            fh.write(b)
        hechas += 1
        tipo = (d.get("TIPO_FICHA") or "").strip()
        ruta_fmt = os.path.join(form_dir, _slug(tipo) + ".json")
        if tipo and not os.path.exists(ruta_fmt):
            try:
                bf = _pide("formatoFichaInstalacion/%s?idioma=es" % i)
                json.loads(bf)  # si no es JSON no se guarda
                with open(ruta_fmt, "wb") as fh:
                    fh.write(bf)
                print("   formato nuevo: %s" % tipo, flush=True)
                time.sleep(pausa)
            except Exception as e:  # noqa: BLE001
                print("   formato %s falló: %s" % (tipo, str(e)[:90]), flush=True)
        time.sleep(pausa)
        if hechas % 40 == 0:
            print("   %d/%d en %.0f s" % (hechas, len(faltan), time.time() - t0), flush=True)
    print("   tanda: %d bajadas, %d fallos, %.0f s" % (hechas, errores, time.time() - t0))


# --------------------------------------------------------------------------------------------
# Estructura de la ficha: qué campos y qué listas van en cada bloque del visor
# --------------------------------------------------------------------------------------------
SECCIONES = [
    ("informacion_general", "Información general", [
        ("nombre", ("NOMBRE",), "Nombre"),
        ("codigo", ("CODIGO",), "Código"),
        ("tipo_instalacion", ("TIPO_INSTALACION_DESC", "TIPO_INSTALACION"), "Tipo de instalación"),
        ("categoria", ("CATEGORIA",), "Categoría (1-6)"),
        ("area_territorial", ("AREA_TERRITORIAL",), "Área territorial Adif"),
        ("titular", ("TITULAR",), "Titular"),
        ("explotador", ("EXPLOTADOR",), "Explotador"),
        ("complejo", ("COMPLEJO", "DATOS_COMPLEJO"), "Perteneciente a complejo"),
        ("direccion", ("DIRECCION_POSTAL",), "Dirección postal"),
        ("codigo_postal", ("CODIGO_POSTAL",), "Código postal"),
        ("municipio", ("MUNICIPIO",), "Municipio"),
        ("provincia", ("PROVINCIA",), "Provincia"),
        ("comunidad", ("COMUNIDAD",), "Comunidad autónoma"),
        ("telefono", ("TELEFONO", "TELF_GEN_MERCANCIAS"), "Teléfono"),
        ("email", ("EMAIL", "EMAIL_GEN_MERCANCIAS"), "Email"),
        ("fecha_actualizacion", ("FECHA_ULTIMA_ACTUALIZACION",), "Última actualización"),
        ("corredor_eu_rfc", ("CORREDOR_EU_RFC",), "Corredor EU RFC"),
    ], []),
    ("explotacion", "Datos de explotación", [
        ("horario_laborable", ("HORARIO_LABORABLE",), "Horario laborables (S/N)"),
        ("horario_sabado", ("HORARIO_SABADO",), "Horario sábados (S/N)"),
        ("horario_festivo", ("HORARIO_FESTIVO",), "Horario festivos (S/N)"),
        ("horario_viajeros", ("HORARIO_VIAJEROS",), "Horario de la estación"),
        ("horario_merc_ffcc", ("HORARIO_MERC_FFCC",), "Horario de acceso por ferrocarril"),
        ("horario_merc_carretera", ("HORARIO_MERC_CARRETERA",), "Horario de acceso por carretera"),
        ("viajeros_anyo", ("VIAJEROS_ANYO_EXPLOTACION",), "Viajeros al año (año de referencia)"),
        ("viajeros_av", ("NUM_VIAJEROS_AV",), "Viajeros AV / Larga Distancia"),
        ("viajeros_md", ("NUM_VIAJEROS_MD",), "Viajeros Media Distancia / Interurbanos"),
        ("viajeros_urb", ("NUM_VIAJEROS_URB",), "Viajeros Urbanos / Cercanías"),
        ("viajeros_ram", ("NUM_VIAJEROS_ANCHO_MET",), "Viajeros Red Ancho Métrico (RAM)"),
        ("trenes_anyo", ("TRENES_ANYO_EXPLOTACION",), "Trenes al año (año de referencia)"),
        ("trenes_av", ("NUM_TRENES_AV",), "Trenes AV / Larga Distancia"),
        ("trenes_md", ("NUM_TRENES_MD",), "Trenes Media Distancia / Interurbanos"),
        ("trenes_urb", ("NUM_TRENES_URB",), "Trenes Urbanos / Cercanías"),
        ("trenes_exp", ("NUM_TRENES_EXP",), "Trenes expedidos al año (mercancías)"),
        ("trenes_rec", ("NUM_TRENES_REC",), "Trenes recibidos al año (mercancías)"),
        ("num_vias", ("NUM_VIAS",), "Nº de vías"),
        ("total_vias", ("TOTAL_NUM_VIAS",), "Nº total de vías de la instalación"),
        ("ancho", ("ANCHO",), "Ancho"),
        ("electrificacion", ("ELECTRIFICACION",), "Electrificación"),
        ("long_max_re", ("LONG_MAX_RE",), "Longitud máxima"),
        ("trenes_22_5t", ("ADMITE_22_5_TONELADAS",), "Admite trenes de hasta 22,5 t por eje"),
        ("trenes_740m", ("TRATAMIENTO_TRENES_740M",), "Tratamiento de trenes de 740 m"),
        ("grua_portico", ("GRUA_PORTICO",), "Dispone de grúas pórtico"),
        ("carga_contenedor", ("CARGA_DESCARGA_CONTENEDOR",), "Carga/descarga de contenedores"),
        ("carga_semiremolque", ("CARGA_DESCARGA_SEMIREMOLQUE",), "Carga/descarga de semirremolques"),
        ("carga_caja_movil", ("CARGA_DESCARGA_CAJA_MOVIL",), "Carga/descarga de cajas móviles"),
        ("ertms", ("ERTMS",), "ERTMS"),
        ("estacion_coordinada", ("ESTACION_COORDINADA",), "Estación coordinada"),
        ("osp", ("PRESTACION_SERVICIO_OSP",), "Servicios sujetos a OSP"),
        ("actividad", ("ACTIVIDAD",), "Actividad"),
    ], ["lineas_ejes"]),
    ("instalaciones", "Instalaciones de servicio", [], [
        "vias_con_anden", "vias_sin_anden", "vias_merc", "merc_resumen", "naves",
        "instalaciones_rel", "restricciones"]),
    ("servicios", "Servicios y productos", [], [
        "serv_viaj_basico", "serv_viaj_aux", "serv_merc_basico", "serv_merc_aux",
        "serv_merc_pelig", "otros_servicios"]),
    ("condiciones", "Condiciones de prestación", [
        ("normativa_nacional", ("URL_NORMATIVA_NACIONAL",), "Normativa nacional"),
        ("normativa_europea", ("URL_NORMATIVA_EUROPEA",), "Normativa europea"),
        ("condiciones_acceso", ("URL_CONDICIONES_ACCESO",), "Condiciones de acceso"),
        ("solicitud_capacidad", ("URL_SOLICITUD_CAPACIDAD",), "Solicitud de capacidad (SYACIS)"),
        ("url_cercanias", ("URL_CERCANIAS",), "URL Cercanías"),
    ], ["condiciones"]),
]

# tablas: id -> (clave original en la ficha, título, columnas en orden)
TABLAS = [
    ("lineas_ejes", "LISTA_LINEA_EJES", "Líneas y ejes que acceden",
     ["LINEAS", "EJE", "ELECTRIFICACION", "RESTCAPACIDAD1", "RESTCAPACIDAD2"]),
    ("vias_con_anden", "LISTA_INSTALACION_VIAJEROS_CON_ANDEN", "Vías con andén",
     ["NUMERO", "TIPO", "ANCHO", "LONGITUD", "LONGITUDUTIL", "CATENARIASINO", "TENSION",
      "ALTURA", "ANDENSINO"]),
    ("vias_sin_anden", "LISTA_INSTALACION_VIAJEROS_SIN_ANDEN", "Vías sin andén (apartado diurno)",
     ["NUMERO", "TIPO", "ANCHO", "LONGITUD", "LONGITUDUTIL", "CATENARIASINO", "TENSION"]),
    ("vias_merc", "LISTA_INSTALACION_MERCANCIAS", "Vías de mercancías",
     ["NUMERO", "TIPO", "ANCHO", "ANCHURA", "LONGITUDUTIL", "LONGITUDCARGADESCARGA", "CATENARIA",
      "LONGITUDCATENARIA", "CAMBIOSMANUALTELEMANDADO", "NUMERODESVÍOS", "TIPOPLAYA", "TIPOACABADO",
      "SUPERFICIE"]),
    ("merc_resumen", "LISTA_RESUMEN_INSTAL_MERC", "Resumen de vías de mercancías",
     ["TIPOVIA", "NUMEROVIAS", "LONGITUDMAX", "LONGITUDTOTAL", "DOTACION"]),
    ("naves", "LISTA_NAVES", "Naves y superficies descubiertas",
     ["NUMERO", "TIPO", "PAVIMENTO", "SUPERFICIE", "ELECTRICIDAD", "ILUMINACION", "AGUA", "FFCC",
      "CI"]),
    ("instalaciones_rel", "LISTA_INSTALACION_REL", "Instalaciones de servicio colindantes",
     ["TIPOINSTALACION", "ENLACEINSTALACION"]),
    # el portal reparte las restricciones en tres listas según el tipo de ficha; se juntan
    ("restricciones", ("LISTA_CAMBIOS_PREVISTOS", "LISTA_CAMBIOS_MERC", "LISTA_CAMBIOS_VIAJ"),
     "Restricciones temporales de capacidad",
     ["SERVICIO_AFECTADO", "TIPO_INCIDENCIA", "FINICIO", "FFINPREVISTA", "SUPRESION_TOTAL_PRESTACION",
      "OPCIONES_PRESTACION", "LIMITACION_PRESTACION", "DESCRIPCION"]),
    ("serv_viaj_basico", "LISTA_SERVICIO_ESPACIO_VIAJ_BASICO", "Servicios básicos · viajeros",
     ["BASICOS", "DESCRIPCION", "PRESTADOR", "CONDICIONESECONOMICAS", "CONDICIONESECONOMICAS2"]),
    ("serv_viaj_aux", "LISTA_SERVICIO_ESPACIO_VIAJ_AUX", "Servicios auxiliares · viajeros",
     ["AUXILIARES", "DESCRIPCION", "PRESTADOR", "CONDICIONESECONOMICAS", "CONDICIONESECONOMICAS2"]),
    ("serv_merc_basico", "LISTA_SERVICIO_ESPACIO_MERC_BASICO", "Servicios básicos · mercancías",
     ["BASICOS", "DESCRIPCION", "PRESTADOR", "CONDICIONESECONOMICAS", "CONDICIONESECONOMICAS2",
      "CONDICIONESPRESTACION", "CONDICIONESPRESTACION2"]),
    ("serv_merc_aux", "LISTA_SERVICIO_ESPACIO_MERC_AUX", "Servicios auxiliares · mercancías",
     ["AUXILIARES", "DESCRIPCION", "PRESTADOR", "CONDICIONESECONOMICAS", "CONDICIONESECONOMICAS2",
      "CONDICIONESPRESTACION", "CONDICIONESPRESTACION2"]),
    ("serv_merc_pelig", "LISTA_SERVICIO_ESPACIO_MERC_P", "Mercancías peligrosas",
     ["DESCRIPCION", "SINO"]),
    ("otros_servicios", "LISTA_OTRO_SERVICIO", "Otros servicios y productos",
     ["SERVICIOSPRODUCTOS", "INFORMACION"]),
    ("condiciones", "LISTA_CONDICIONES", "Condiciones de prestación",
     ["CONDICIONES", "INFORMACIONVIAJEROS", "INFORMACIONVIAJEROS2", "INFORMACIONMERCANCIAS",
      "INFORMACIONMERCANCIAS2"]),
]

# Etiquetas de columna propias (las de los formatos no las traen o son ambiguas).
# {a1}/{a2} son los años de la Declaración sobre la Red que anuncia la propia ficha (2026/2027).
COLS = {
    "CONDICIONES": "Condición",
    "INFORMACIONVIAJEROS": "DR {a1} · viajeros",
    "INFORMACIONVIAJEROS2": "DR {a2} · viajeros",
    "INFORMACIONMERCANCIAS": "DR {a1} · mercancías",
    "INFORMACIONMERCANCIAS2": "DR {a2} · mercancías",
    "CONDICIONESECONOMICAS": "Económicas {a1}",
    "CONDICIONESECONOMICAS2": "Económicas {a2}",
    "CONDICIONESPRESTACION": "Prestación {a1}",
    "CONDICIONESPRESTACION2": "Prestación {a2}",
    "INFORMACION": "Enlace",
    "ENLACEINSTALACION": "Enlace",
    "SINO": "Sí / No",
    "ANDENSINO": "Andén (Sí/No)",
    "CATENARIASINO": "Catenaria (Sí/No)",
    "CATENARIA": "Catenaria",
    "TENSION": "Tensión (kV)",
    "ALTURA": "Altura (m)",
    "ANCHURA": "Anchura (m)",
    "LONGITUD": "Longitud (m)",
    "LONGITUDUTIL": "Longitud útil (m)",
    "LONGITUDCARGADESCARGA": "Longitud carga/descarga (m)",
    "LONGITUDCATENARIA": "Longitud catenaria (m)",
    "LONGITUDMAX": "Longitud máxima (m)",
    "LONGITUDTOTAL": "Longitud total (m)",
    "NUMEROVIAS": "Nº de vías",
    "NUMERODESVÍOS": "Nº de desvíos",
    "NUMERO": "Nº",
    "SUPERFICIE": "Superficie (m²)",
    "CAMBIOSMANUALTELEMANDADO": "Cambios manual/telemandado",
    "TIPOPLAYA": "Tipo de playa",
    "TIPOACABADO": "Tipo de acabado",
    "PAVIMENTO": "Pavimento",
    "ILUMINACION": "Iluminación",
    "ELECTRICIDAD": "Electricidad",
    "FFCC": "FFCC",
    "CI": "CI",
    "AGUA": "Agua",
    "DOTACION": "Dotación",
    "TIPOVIA": "Funcionalidad de las vías",
    "PRESTADOR": "Prestador",
    "BASICOS": "Básicos",
    "AUXILIARES": "Auxiliares",
    "DESCRIPCION": "Observaciones",
    "SERVICIOSPRODUCTOS": "Servicios y productos",
    "TIPOINSTALACION": "Instalación",
    "LINEAS": "Líneas",
    "EJE": "Eje",
    "RESTCAPACIDAD1": "Restricción capacidad {a1}",
    "RESTCAPACIDAD2": "Restricción capacidad {a2}",
    "SERVICIO_AFECTADO": "Servicios afectados",
    "TIPO_INCIDENCIA": "Tipo de incidencia",
    "FINICIO": "Fecha inicio",
    "FFINPREVISTA": "Fecha fin prevista",
    "SUPRESION_TOTAL_PRESTACION": "Supresión total de la prestación",
    "OPCIONES_PRESTACION": "Otras opciones de prestación",
    "LIMITACION_PRESTACION": "Limitaciones en la prestación",
}


def _etiquetas_formatos(form_dir):
    """Etiquetas de campos y columnas tal como las trae el portal (formatoFichaInstalacion)."""
    lab = {}

    def andar(x):
        if isinstance(x, dict):
            k, e = x.get("id"), x.get("etiqueta")
            if isinstance(k, str) and isinstance(e, str) and e.strip():
                lab.setdefault(k.upper(), e.strip())
            for v in x.values():
                andar(v)
        elif isinstance(x, list):
            for v in x:
                andar(v)

    for ruta in sorted(glob.glob(os.path.join(form_dir, "*.json"))):
        try:
            andar(json.load(open(ruta, encoding="utf-8")))
        except Exception:  # noqa: BLE001
            continue
    return lab


def _txt(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return "Sí" if v else "No"
    if isinstance(v, (int, float)):
        return v
    s = " ".join(str(v).split())
    if s in ("", "-", "NULL", "null"):
        return None
    return s


def construye(probar=False):
    fichas_dir = os.path.join(CACHE, "fichas")
    form_dir = os.path.join(CACHE, "formatos")
    etq = _etiquetas_formatos(form_dir)
    ids = _ids()
    fichas, formatos, sin_ficha = {}, set(), 0
    for i in ids:
        ruta = os.path.join(fichas_dir, i + ".json")
        if not os.path.exists(ruta):
            sin_ficha += 1
            continue
        try:
            d = json.load(open(ruta, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            sin_ficha += 1
            continue
        c, t = {}, {}
        for _, _, campos, _ in SECCIONES:
            for clave, origen, _et in campos:
                for o in origen:
                    v = _txt(d.get(o))
                    if v is not None:
                        c[clave] = v
                        break
        a1, a2 = c.get("a1"), c.get("a2")
        if d.get("ANYODECLARACIONRED1") is not None:
            c["a1"] = str(d["ANYODECLARACIONRED1"])
        if d.get("ANYODECLARACIONRED2") is not None:
            c["a2"] = str(d["ANYODECLARACIONRED2"])
        usadas = set()
        for tid, clave, _titulo, cols in TABLAS:
            filas = []
            for k in (clave if isinstance(clave, tuple) else (clave,)):
                usadas.add(k)
                for fila in d.get(k) or []:
                    if not isinstance(fila, dict):
                        continue
                    vals = [_txt(fila.get(col)) for col in cols]
                    if all(v is None for v in vals):
                        continue
                    while vals and vals[-1] is None:
                        vals.pop()
                    if vals and vals not in filas:
                        filas.append(vals)
            if filas:
                t[tid] = filas
        # listas no previstas: se guardan tal cual (sin "ID" ni etiquetas *.DESC)
        for k, v in d.items():
            if isinstance(v, list) and v and isinstance(v[0], dict) and k not in usadas \
                    and k not in ("LISTA_ESTADISTICA_ESPACIO",):
                cols = [x for x in v[0] if x != "ID" and not x.endswith(".DESC")]
                if not cols:
                    continue
                filas = []
                for fila in v:
                    vals = [_txt(fila.get(col)) for col in cols]
                    if all(x is None for x in vals):
                        continue
                    while vals and vals[-1] is None:
                        vals.pop()
                    if vals not in filas:
                        filas.append(vals)
                if filas:
                    t["x_" + k.lower()] = filas
                    TABLAS_EXTRA[k] = cols
        f = {"f": (d.get("TIPO_FICHA") or "").strip()}
        formatos.add(f["f"])
        if c:
            f["c"] = c
        if t:
            f["t"] = t
        esq, foto = d.get("FOTO_ESQUEMA_VIAS"), d.get("FOTO_AEREA")
        if esq:
            f["esq"] = int(esq)
        if foto:
            f["foto"] = int(foto)
        fichas[i] = f

    # etiquetas de los campos escalares (nuestras primero, del portal después)
    etiquetas = {}
    for _, _, campos, _ in SECCIONES:
        for clave, _origen, et in campos:
            etiquetas[clave] = et
    tablas_sal = {}
    for tid, _clave, titulo, cols in TABLAS:
        tablas_sal[tid] = {
            "titulo": titulo,
            "nota": "",
            "columnas": [[col, COLS.get(col) or etq.get(col.upper()) or col.lower()] for col in cols],
        }
    for clave, cols in TABLAS_EXTRA.items():
        tid = "x_" + clave.lower()
        if tid in tablas_sal:
            continue
        tablas_sal[tid] = {
            "titulo": etq.get(clave.upper()) or clave.replace("LISTA_", "").replace("_", " ").title(),
            "columnas": [[col, COLS.get(col) or etq.get(col.upper()) or col.lower()] for col in cols],
        }
    TABLAS_EXTRA.clear()

    salida = {
        "_meta": {
            "titulo": "Fichas técnicas de las instalaciones de servicio (PISERVI, Adif)",
            "capa": CAPA,
            "fuente": "Adif · Portal de Instalaciones de Servicio (PISERVI)",
            "url": "https://piservi.adif.es/piservi/map",
            "servicio": P.API + "obtenerFichaEspacio/{IDESPACIO}?idioma=es",
            "descargado": datetime.date.today().isoformat(),
            "instalaciones": len(ids),
            "con_ficha": len(fichas),
            "sin_ficha": sin_ficha,
            "con_esquema_de_vias": sum(1 for f in fichas.values() if f.get("esq")),
            "con_foto_aerea": sum(1 for f in fichas.values() if f.get("foto")),
            "formatos": sorted(x for x in formatos if x),
            "licencia": ("pendiente de confirmar con Adif; el dato es el que el portal publica "
                         "por obligación del Reglamento (UE) 2017/2177"),
            "nota": ("Las imágenes (esquema de vías y foto aérea) NO están en este fichero: se "
                     "piden al vuelo con /api/piservi/esquema/{id} y solo en la app de NaN. Los "
                     "campos {a1} y {a2} son los años que anuncia la ficha (por ejemplo 2026 y "
                     "2027) y sustituyen a {a1}/{a2} en los títulos de columna."),
        },
        "secciones": [
            {"id": sid, "titulo": tit, "campos": [c[0] for c in campos], "tablas": tabs}
            for sid, tit, campos, tabs in SECCIONES
        ] + [{"id": "esquema", "titulo": "Esquema de vías", "campos": [], "tablas": [],
              "imagen": True}],
        "etiquetas": etiquetas,
        "tablas": tablas_sal,
        "fichas": fichas,
    }
    texto = json.dumps(salida, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sha = hashlib.sha256(texto).hexdigest()
    print("   %d fichas · %d sin ficha · %d con esquema · %d con foto · %.1f MB (sha %s…)"
          % (len(fichas), sin_ficha, salida["_meta"]["con_esquema_de_vias"],
             salida["_meta"]["con_foto_aerea"], len(texto) / 1048576, sha[:10]))
    if probar:
        return
    with open(os.path.join(DATOS, FICHERO), "wb") as fh:
        fh.write(texto)
    recibo = {
        "capa": CAPA,
        "titulo": "Fichas técnicas de las instalaciones de servicio (PISERVI, Adif)",
        "fuente": "Adif",
        "editor": "Adif · Portal de Instalaciones de Servicio (PISERVI)",
        "producto": ("Ficha por instalación: información general, datos de explotación, "
                     "instalaciones de servicio (vías, naves), servicios y condiciones de "
                     "prestación"),
        "url": "https://piservi.adif.es/piservi/map",
        "servicio": P.API + "obtenerFichaEspacio/{IDESPACIO}?idioma=es",
        "licencia": salida["_meta"]["licencia"],
        "fichas": len(fichas),
        "sin_ficha": sin_ficha,
        "con_esquema_de_vias": salida["_meta"]["con_esquema_de_vias"],
        "con_foto_aerea": salida["_meta"]["con_foto_aerea"],
        "formatos": salida["_meta"]["formatos"],
        "descargado": datetime.date.today().isoformat(),
        "metodo": ("GET obtenerFichaEspacio/{IDESPACIO}?idioma=es para cada instalación, uno "
                   "cada ~0,5 s con reintentos espaciados; etiquetas de formatoFichaInstalacion. "
                   "Se descartan huecos, 'ID' internos y la estadística horaria "
                   "(LISTA_ESTADISTICA_ESPACIO)"),
        "imagenes": ("No se copian: el esquema de vías (y la foto aérea) se piden al vuelo con "
                     "/api/piservi/esquema/{FOTO_ESQUEMA_VIAS} desde la app de NaN"),
        "atribucion": "© Adif · Portal de Instalaciones de Servicio (PISERVI)",
        "sha256": sha,
        "bytes": len(texto),
        "huella_de": FICHERO,
        "sellado": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
    }
    with open(os.path.join(DATOS, RECIBO), "w", encoding="utf-8") as fh:
        json.dump(recibo, fh, ensure_ascii=False, indent=1)
    print("   -> datos/%s" % FICHERO)


TABLAS_EXTRA = {}


def main():
    ap = argparse.ArgumentParser(description="Fichas técnicas de instalaciones PISERVI (Adif).")
    ap.add_argument("--descargar", action="store_true", help="baja las fichas que falten a la caché")
    ap.add_argument("--limite", type=int, default=0, help="máximo de fichas nuevas en esta tanda")
    ap.add_argument("--pausa", type=float, default=PAUSA, help="segundos entre llamadas")
    ap.add_argument("--probar", action="store_true", help="cuenta y no escribe")
    a = ap.parse_args()
    if a.descargar:
        descargar(a.limite, a.pausa)
    construye(a.probar)


if __name__ == "__main__":
    main()
