#!/usr/bin/env python3
"""Servidor de OpenInfraES para NaN CLOUD.

Sirve el sitio estático y una pequeña API de transporte. Sin dependencias: sólo la biblioteca
estándar, para que la imagen arranque siempre y no dependa de instalar nada en el build.

Claves:
- **Range/206 obligatorio**: los PMTiles piden trozos del fichero; sin esto el mapa se queda en
  blanco. `http.server` no lo hace, por eso este servidor.
- **/data es persistente** (5 GiB): ahí van los índices de transporte que se descargan solos la
  primera vez, para no meterlos en la imagen ni en el repo.
- Puerto 3000, que es el que espera NaN CLOUD.
"""
import base64
import hmac
import json
import canal_datos
import contextvars
import html
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = os.path.dirname(os.path.abspath(__file__))
DATOS = os.environ.get("DATOS", "/data")
PUERTO = int(os.environ.get("PORT", "3000"))
GTFS = "https://ntizar.github.io/gtfs-espana/"

# --- dictado por voz ---------------------------------------------------------------------------
# El navegador sólo manda el audio; la transcripción la hace whisper en api.nan.builders. Así el
# micro funciona también donde la Web Speech API no existe o está bloqueada (Firefox, iOS, redes
# que cortan el servicio de dictado de Google). La clave NO sale del servidor.
STT_URL = os.environ.get("NAN_STT_URL", "https://api.nan.builders/v1/audio/transcriptions")
STT_MODELO = os.environ.get("NAN_STT_MODELO", "whisper")
MAX_AUDIO = 20 * 1024 * 1024          # 20 MB: un dictado de 30 s son ~300 KB
EXT_AUDIO = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "mp4", "audio/m4a": "m4a",
             "audio/x-m4a": "m4a", "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/wav": "wav",
             "audio/x-wav": "wav", "audio/aac": "aac", "audio/flac": "flac"}


def clave_nan():
    """La misma clave que usa el chat, por entorno o en /data/nan.key (nunca en el repo)."""
    for nombre in ("NAN_API_KEY", "api_nan", "API_NAN", "OPENAI_API_KEY"):
        valor = os.environ.get(nombre)
        if valor:
            return valor.strip()
    for ruta in (os.path.join(DATOS, "nan.key"), os.path.expanduser("~/.hermes/nan.key")):
        try:
            if os.path.exists(ruta):
                return open(ruta).read().strip()
        except OSError:
            pass
    return None


# --- cerebro con herramientas (dos velocidades) -----------------------------------------------
# Las reglas de `chat_openinfra` son rápidas y saben mover el mapa, pero contestan contando
# objetos y, cuando no entienden, sueltan el inventario del catálogo o dejan que un LLM sin
# herramientas improvise («no tengo acceso a datos en tiempo real» sobre la luz, que está en el
# visor). Cuando una respuesta se marca `confianza: baja`, se releva con `scripts/chat_web.py`:
# qwen4-35b-a3b con las herramientas del MCP federado, que sí suma, ordena y cita la frescura.
# El mapa lo sigue moviendo la regla: las acciones se conservan.
_CEREBRO = {"mod": None, "fallo": False}
_CACHE: dict[str, dict] = {}
_CACHE_MAX = 200
_CACHE_TTL = 120          # segundos; el dato de «ahora» no se sirve dos horas después
# Una pregunta con herramientas puede leer una capa de 12.000 objetos y quedarse 25 s. Dos a la
# vez en la VM (3,9 GB sin swap) es una invitación al OOM: el modelo va de uno en uno.
_LOCK = threading.Lock()

def _redes_gtfs():
    """Cuántas redes GTFS tiene el contenedor en cache (se bajan bajo demanda desde el release)."""
    try:
        d = os.path.expanduser(os.environ.get("OPENINFRAES_GTFS_COMPLETO",
                                              "~/.cache/openinfraes-gtfs-completo"))
        if not os.path.isdir(d):
            return 0
        return sum(1 for x in os.listdir(d) if os.path.exists(os.path.join(d, x, "st.txt.gz")))
    except Exception:
        return -1


def _baja_error():
    """Último fallo al bajar una red del release (URL, TLS, 404...)."""
    try:
        # Sin importar el motor aquí: /api/salud no debe cargar 160 índices solo por preguntar.
        ia = sys.modules.get("chat_openinfra")
        return (getattr(ia, "_TP", {}) or {}).get("baja_error") or ""
    except Exception:
        return ""


def _tp(clave):
    """Un valor del diagnóstico del motor, sin importarlo si aún no está cargado."""
    ia = sys.modules.get("chat_openinfra")
    return (getattr(ia, "_TP", {}) or {}).get(clave) or ""


def _salidas_motivo():
    """Por qué la última consulta de salidas no devolvió nada (red sin stop_times, sin viajes hoy…)."""
    try:
        ia = sys.modules.get("chat_openinfra")
        m = getattr(ia, "_SALIDAS_MOTIVO", {}) or {}
        return [f"{k[0]}/{k[1]}: {v}" for k, v in list(m.items())[-4:]]
    except Exception:
        return []


# --- servidor MCP público -----------------------------------------------------------------------
# El mismo catálogo que sirve el visor, expuesto por JSON-RPC para cualquier cliente MCP (Claude,
# ChatGPT, Gemini, Claude Code, Cursor, VS Code). Stateless: cada POST es una petición completa,
# así que no hay sesión que mantener ni estado que se quede en el contenedor.
_MCP = {"mod": None, "fallo": None}
_MCP_SEGUNDOS = 60            # ventana del límite de peticiones
_MCP_MAX_PETICIONES = 120     # por minuto y por dirección: de sobra para un asistente
_mcp_peticiones: dict = {}
_mcp_cerradura = threading.Lock()


from concurrent.futures import ThreadPoolExecutor, TimeoutError as TiempoAgotado

# Dos trabajos como máximo por motor, incluida la cola. Las peticiones repetidas
# comparten el cálculo y pueden recogerlo una vez terminado.
_motores = {k: ThreadPoolExecutor(max_workers=1) for k in ("es.transporte.ruta", "es.viaje.barato")}
_trabajos = {}
_cierre_trabajos = threading.Lock()


def atender_viaje(nombre, args, funcion, espera=8):
    clave = (nombre, json.dumps(args, sort_keys=True, ensure_ascii=False))
    with _cierre_trabajos:
        for k, (f, inicio) in list(_trabajos.items()):
            if f.done() and time.monotonic() - inicio > 120:
                del _trabajos[k]
        if clave not in _trabajos:
            if sum(k[0] == nombre and not v[0].done() for k, v in _trabajos.items()) >= 2:
                return mcp_mod().error(nombre, "Motor ocupado. Reintenta en unos segundos.")
            if len(_trabajos) >= 64:
                viejo = next(k for k, v in _trabajos.items() if v[0].done())
                del _trabajos[viejo]
            _trabajos[clave] = (_motores[nombre].submit(contextvars.copy_context().run, funcion, args), time.monotonic())
        futuro, _ = _trabajos[clave]
    recoger = True
    try:
        return futuro.result(timeout=espera)
    except TiempoAgotado:
        if futuro.done():
            return futuro.result()
        recoger = False
        msg = "Cálculo en curso. Repite la misma consulta en unos segundos para recoger el resultado."
        return {"content": [{"type": "text", "text": msg}], "isError": False,
                "structuredData": {"estado": "pendiente", "reintentar_en_s": 5},
                "meta": {"toolName": nombre, "aviso": [msg]}}
    finally:
        if recoger and futuro.done():
            with _cierre_trabajos:
                if _trabajos.get(clave, (None,))[0] is futuro:
                    del _trabajos[clave]


def mcp_mod():
    """Carga perezosa del servidor MCP. Si falla, /mcp contesta 503 y el resto del sitio sigue."""
    if _MCP["mod"] is not None or _MCP["fallo"]:
        return _MCP["mod"]
    try:
        ruta = os.path.join(RAIZ, "scripts")
        if ruta not in sys.path:
            sys.path.insert(0, ruta)
        import mcp_openinfra  # noqa: E402
        mcp_openinfra.ATENDER = atender_viaje
        _MCP["mod"] = mcp_openinfra
    except Exception as e:  # noqa: BLE001
        _MCP["fallo"] = f"{type(e).__name__}: {e}"
        return None
    return _MCP["mod"]


def _mcp_limite(ip: str) -> bool:
    """True si puede entrar. Ventana deslizante por minuto; sin estado que persista en disco."""
    ahora = time.time()
    with _mcp_cerradura:
        if len(_mcp_peticiones) > 5000:      # no dejar crecer el registro de IPs para siempre
            for k in [k for k, v in _mcp_peticiones.items() if not v or ahora - v[-1] > _MCP_SEGUNDOS]:
                _mcp_peticiones.pop(k, None)
        marca = _mcp_peticiones.setdefault(ip, [])
        marca[:] = [t for t in marca if ahora - t < _MCP_SEGUNDOS]
        if len(marca) >= _MCP_MAX_PETICIONES:
            return False
        marca.append(ahora)
        return True


def cerebro():
    """Carga perezosa de chat_web. Si falta o falla, se devuelve None y manda la regla."""
    if _CEREBRO["mod"] is not None or _CEREBRO["fallo"]:
        return _CEREBRO["mod"]
    try:
        ruta = os.path.join(RAIZ, "scripts")
        if ruta not in sys.path:
            sys.path.insert(0, ruta)
        import chat_web  # noqa: E402
        # La clave del contenedor puede estar solo en /data/nan.key: se comparte con el cerebro
        # para no tener dos lecturas distintas de la misma clave.
        chat_web.CLAVE = clave_nan() or chat_web.CLAVE
        chat_web.mcp.ATENDER = atender_viaje
        _CEREBRO["mod"] = chat_web
    except Exception:
        _CEREBRO["fallo"] = True
    return _CEREBRO["mod"]


def relevar(pregunta: str, intencion: dict, historial: list | None = None,
            lat: float | None = None, lon: float | None = None) -> dict:
    """El modelo es el cerebro; las reglas son el atajo.

    1. Orden pura de visor («llévame a Bilbao», «km 12 de la A-2, foto»): la regla la resuelve en
       milisegundos y ya trae la acción. No se gasta el turno de un modelo.
    2. Todo lo demás: qwen4-35b-a3b con las herramientas del MCP (datos + es.visor.*), con el hilo de la
       conversación. Entiende la pregunta, elige herramienta y mueve el mapa.
    3. Si el modelo no está o falla, se devuelve la respuesta de reglas tal cual: nunca un error.
    """
    historial = historial or []
    from scripts.od_analisis import consulta
    try:
        od = consulta(pregunta)
    except (OSError,ValueError,KeyError):
        od = None
    if od:
        return od
    if (intencion.get("dato") or {}).get("consumo_local"):
        intencion["via"] = "reglas"
        return intencion
    # El viaje barato es determinista y se sostiene solo (precios reales): gana al
    # modelo aunque no haya opciones que dibujar, igual que una orden de visor.
    barato = (intencion.get("dato") or {}).get("viaje_barato")
    if RE_ORDEN.match(pregunta) and intencion.get("confianza") == "alta" \
            and (intencion.get("acciones") or barato):
        intencion["via"] = "reglas"
        return intencion
    r = pensar(pregunta, historial, lat, lon)
    if r is not None:
        # NO se reaprovechan las acciones de la regla cuando contesta el modelo: la regla había
        # encendido «Líneas 400 kV» para una pregunta de recarga de coche y el usuario acababa
        # con la capa equivocada en pantalla. Si el modelo quería una capa, la pide él.
        return r
    return intencion


def pensar(pregunta: str, historial: list, lat: float | None = None,
           lon: float | None = None) -> dict | None:
    """Un turno del modelo con herramientas. None si no hay modelo o no contesta nada útil."""
    mod = cerebro()
    if mod is None:
        return None
    mensajes = [{"role": m["role"], "content": m["content"]} for m in historial][-6:]
    mensajes.append({"role": "user", "content": pregunta})
    contexto = ""
    if lat is not None and lon is not None:
        # Sin esto, «paradas de metro cerca» no tenía de dónde tirar: el navegador manda la
        # posición, pero el modelo no la veía y pedía la ubicación al usuario.
        contexto = (f"Ubicación del usuario ahora mismo: lat {lat:.5f}, lon {lon:.5f}. "
                    "Cuando pregunte por lo que hay cerca, «aquí», «a mi alrededor» o «cómo llego», "
                    "usa esas coordenadas con es.visor.cerca o es.transporte.ruta. No se las pidas.")
    # Misma entrada efectiva, incluidos los seis mensajes, roles y posición exacta.
    clave = json.dumps([canal_datos.revision(), getattr(mod, "MODELO", ""), mensajes, lat, lon], ensure_ascii=False)
    with _LOCK:
        # Revisar después de esperar evita inferencias duplicadas simultáneas.
        guardado = _CACHE.get(clave)
        if guardado and time.monotonic() - guardado["_t"] < _CACHE_TTL:
            return dict(guardado)
        try:
            d = mod.responder(mensajes, contexto=contexto, lat=lat, lon=lon)
        except Exception:
            return None
        texto = (d.get("answer") or "").strip()
        if len(texto) < 15:
            return None
        avisos = d.get("avisos") or []
        trazas = d.get("traza") or []
        if avisos and not texto.startswith("AVISO:"):
            texto = "AVISO: " + " · ".join(avisos) + "\n" + texto
        fiable = bool(trazas) and not avisos and not trazas[-1].get("error")
        r = {"verbo": "responder", "texto": texto, "confianza": "alta" if fiable else "baja", "via": "llm",
             "acciones": d.get("acciones") or [], "traza": (d.get("traza") or [])[:6],
             "fuentes": d.get("fuentes") or [], "avisos": d.get("avisos") or [], "uso": d.get("uso") or {}}
        if not fiable:
            return r
        _CACHE.pop(clave, None)
        if len(_CACHE) >= _CACHE_MAX:
            _CACHE.pop(next(iter(_CACHE)))
        r["_t"] = time.monotonic()
        _CACHE[clave] = r
        return dict(r)


def consulta_panel_nap(pregunta):
    """Los formularios también funcionan cuando el proveedor del modelo no responde."""
    viaje = re.fullmatch(r"¿Cómo voy en transporte público de (.{2,100}?) a (.{2,100}?)(?: a las (\d\d:\d\d)| ahora)\? Compara líneas directas del NAP y alternativas con transbordos\.", pregunta)
    linea = re.search(r" Consulta en el NAP la red (\d+), ruta (.{1,80}) y sus horarios\.$", pregunta)
    if not viaje and not linea:
        return None
    m = mcp_mod()
    if not m:
        return None
    if viaje:
        origen, destino, hora = viaje.groups()
        args = dict(origen=origen, destino=destino, hora=hora)
        r = atender_viaje("es.transporte.ruta", args, m.t_transporte_ruta, espera=35)
        datos = r.get("structuredData") or {}
        texto = r["content"][0]["text"].split("\n\nFuentes:")[0]
        if not datos.get("opciones") and not datos.get("directas_nap"):
            _, nota = m.resumen_directas(args)
            texto += nota
        return dict(texto=texto, verbo="responder", acciones=datos.get("acciones", []), via="nap")
    red, rid = linea.groups()
    d = m.t_nap(dict(vista="lineas", red=red, ruta=rid)).get("structuredData") or {}
    if not d.get("resultados"):
        return dict(texto="No encuentro esa ruta en el índice local.", via="nap", acciones=[])
    f = d["resultados"][0]
    sec = f["secuencia"]
    texto = f"{f['linea'] or rid} · {f['primera']} → {f['ultima']}. {len(sec)} paradas indexadas."
    for h in sec[0]["horarios"][:6]:
        if "pasos" in h:
            detalle = ", ".join(h["pasos"][:12]) + ("…" if len(h["pasos"]) > 12 else "")
        else:
            detalle = f"{h['primera']}–{h['ultima']}"
            if h.get("frecuencia_min"):
                detalle += f" · cada {h['frecuencia_min']} min aprox."
        texto += f"\n{h['dia'].capitalize()} · {detalle}"
    if not sec[0]["horarios"]:
        texto += " Sin horas para esta línea en la parada inicial."
    else:
        texto += "\nPerfil de la parada inicial. Las franjas pueden agrupar sentidos. Confirma la fecha con el operador."
    return dict(texto=texto, verbo="responder", via="nap", acciones=[],
                fuentes=[dict(organismo="NAP", capa="Red "+red, enlace_productor=d["fuente"])])


def normaliza_historial(crudo) -> list:
    """El hilo que manda el navegador: solo user/assistant, texto corto y como mucho 6 turnos."""
    if not isinstance(crudo, list):
        return []
    limpio = []
    for m in crudo[-6:]:
        if not isinstance(m, dict):
            continue
        rol = m.get("role")
        texto = m.get("content")
        if rol in ("user", "assistant") and isinstance(texto, str) and texto.strip():
            limpio.append({"role": rol, "content": texto.strip()[:500]})
    return limpio


# Orden pura de visor: aquí la regla gana al modelo por precio y por precisión.
RE_ORDEN = re.compile(r"^\s*(?:ll[eé]vame|lleva|ve a|ir a|vamos a|ens[ée][ñn]ame|mu[eé]strame|"
                      r"muestra|abre|enciende|apaga|quita|a[ñn]ade|pon|km \d|foto|"
                      r"c[oó]mo (?:ir|viajar|llegar) m[aá]s barat[oa]|"
                      r"cu[aá]nto cuesta (?:ir|viajar|llegar)|viaje m[aá]s barat[oa]|"
                      r"m[aá]s barat[oa] de .+ a )\b", re.I)


def transcribe(audio, tipo):
    """Devuelve (texto, fallo). Multipart a mano: el servidor no tiene dependencias a propósito."""
    clave = clave_nan()
    if not clave:
        return None, "el servidor no tiene clave del modelo"
    ext = EXT_AUDIO.get(tipo, "webm")
    b = "----openinfraes" + uuid.uuid4().hex
    campos = [("model", STT_MODELO), ("language", "es"), ("response_format", "json")]
    partes = []
    for nombre, valor in campos:
        partes.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                       % (b, nombre, valor)).encode())
    partes.append(("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"dictado.%s\"\r\n"
                   "Content-Type: %s\r\n\r\n" % (b, ext, tipo)).encode())
    partes.append(audio)
    partes.append(("\r\n--%s--\r\n" % b).encode())
    req = urllib.request.Request(
        STT_URL, data=b"".join(partes),
        headers={"Authorization": "Bearer " + clave,
                 "Content-Type": "multipart/form-data; boundary=" + b,
                 "User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            datos = json.load(r)
    except urllib.error.HTTPError as e:
        detalle = e.read()[:300].decode("utf-8", "replace")
        return None, "el transcriptor respondió %s: %s" % (e.code, detalle)
    except Exception as e:
        return None, "no pude hablar con el transcriptor: %s" % e
    return (datos.get("text") or "").strip(), None

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".geojson": "application/geo+json",
    ".pmtiles": "application/octet-stream",
    ".mbtiles": "application/octet-stream",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".csv": "text/csv; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".woff2": "font/woff2",
    ".ico": "image/x-icon",
}

_cache = {}
_lock = threading.Lock()


def ruta_segura(ruta):
    """Normaliza y evita salir de RAIZ con ../"""
    ruta = os.path.normpath("/" + ruta).lstrip("/")
    # La raíz de despliegue contiene también el backend y herramientas internas.
    partes = ruta.lower().split("/")
    if any(p.startswith(".") or p in {"scripts", "tests", "__pycache__", "node_modules"} for p in partes):
        return None
    if partes[-1] in {"dockerfile", "makefile", "procfile"} or partes[-1].endswith(
            (".py", ".pyc", ".sh", ".pem", ".key", ".sqlite", ".sqlite3", ".db", ".bak", ".log")):
        return None
    destino = os.path.join(RAIZ, ruta)
    if os.path.realpath(destino) != os.path.join(os.path.realpath(RAIZ), ruta):
        return None
    return destino


# --- imágenes de PISERVI (esquema de vías y foto aérea) ---------------------------------------
# No se copian al repo (son ~1.400 de ~300 KB y GitHub Pages está en su límite): se piden al
# vuelo a Adif, una cada 0,4 s, y se guardan en /data para no repetir. El id es el
# FOTO_ESQUEMA_VIAS/FOTO_AEREA que trae datos/piservi_fichas.json.
PISERVI_IMAGEN = "https://piservi.adif.es/pse/apiRest/portalPiservi/obtenerImagen/"
PISERVI_CACHE = os.path.join(DATOS, "piservi_imagenes")
_piservi_cerradura = threading.Lock()
_piservi_ultima = [0.0]


def imagen_piservi(foto):
    """Bytes de la imagen `foto` de PISERVI; caché en /data, pausa de 0,4 s entre bajadas."""
    os.makedirs(PISERVI_CACHE, exist_ok=True)
    destino = os.path.join(PISERVI_CACHE, foto + ".jpg")
    if os.path.exists(destino):
        with open(destino, "rb") as f:
            return f.read()
    with _piservi_cerradura:
        if os.path.exists(destino):
            with open(destino, "rb") as f:
                return f.read()
        espera = 0.4 - (time.time() - _piservi_ultima[0])
        if espera > 0:
            time.sleep(espera)
        _piservi_ultima[0] = time.time()
        from scripts import piservi as pv
        req = urllib.request.Request(PISERVI_IMAGEN + foto, headers=pv.CABECERAS)
        with urllib.request.urlopen(req, timeout=30) as r:
            crudo = r.read().strip()
        texto = crudo.decode("utf-8", "replace").strip()
        if texto.startswith('"') and texto.endswith('"'):
            texto = texto[1:-1]
        img = base64.b64decode(texto, validate=False)
        if not (img.startswith(b"\xff\xd8") or img.startswith(b"\x89PNG")):
            raise ValueError("PISERVI no devolvió una imagen")
        with open(destino + ".tmp", "wb") as f:
            f.write(img)
        os.replace(destino + ".tmp", destino)
    return img


def carga_json(relativo):
    """Índice de transporte en /data, descargado de la web si falta."""
    with _lock:
        if relativo in _cache:
            return _cache[relativo]
    destino = os.path.join(DATOS, relativo)
    if not os.path.exists(destino):
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        try:
            req = urllib.request.Request(GTFS + relativo, headers={"User-Agent": "OpenInfraES"})
            with urllib.request.urlopen(req, timeout=120) as r, open(destino + ".tmp", "wb") as f:
                while True:
                    trozo = r.read(1 << 20)
                    if not trozo:
                        break
                    f.write(trozo)
            os.replace(destino + ".tmp", destino)
        except Exception as e:
            print(f"no pude descargar {relativo}: {e}", flush=True)
            return None
    try:
        with open(destino, encoding="utf-8") as f:
            datos = json.load(f)
    except Exception:
        return None
    with _lock:
        _cache[relativo] = datos
    return datos


from threading import Lock as _GalLock
_gal_lock = _GalLock()
_gal_cache = {}

def almanaque_galileo():
    import time, re, urllib.request
    base = "https://www.gsc-europa.eu"
    def leer(url):
        req = urllib.request.Request(url, headers={"User-Agent":"OpenInfraES/1.0 (+https://ntizar.github.io/OpenInfraES/)"})
        with urllib.request.urlopen(req, timeout=7) as r:
            return r.read(512000).decode("utf-8-sig")
    with _gal_lock:
        if _gal_cache.get("hasta", 0) <= time.monotonic():
            try:
                pagina = leer(base + "/gsc-products/almanac")
                ruta = max(re.findall(r"/sites/default/files/sites/all/files/\d{4}-\d\d-\d\d\.xml", pagina))
                xml = leer(base + ruta)
                if "SVID" not in xml or "<!DOCTYPE" in xml.upper():
                    raise ValueError()
                _gal_cache.update(datos={"xml":xml, "fecha":ruta.split("/")[-1][:10]}, hasta=time.monotonic()+21600)
            except Exception:
                if not _gal_cache.get("datos"):
                    import json
                    try:
                        with open(os.path.join(RAIZ, "galileo", "almanaque.json"), encoding="utf-8") as f:
                            _gal_cache["datos"] = json.load(f)
                    except (OSError, ValueError):
                        pass
                elif _gal_cache.get("datos"):
                    _gal_cache["datos"] = dict(_gal_cache["datos"], respaldo=True)
                _gal_cache["hasta"] = time.monotonic()+300
        return _gal_cache.get("datos")

_metricas_lock = threading.Lock()
_metricas = {"peticiones":0,"errores":0,"ms_total":0,"max_ms":0}

def ejecutar_rpc(mod, peticion):
    inicio=time.monotonic()
    try:
        respuesta=mod.manejar(peticion)
    except Exception:
        respuesta={"jsonrpc":"2.0","id":peticion.get("id") if isinstance(peticion,dict) else None,
                   "error":{"code":-32603,"message":"Fallo interno al procesar la petición"}}
    duracion=round((time.monotonic()-inicio)*1000)
    r=respuesta or {}
    fallo="error" in r or bool(r.get("result",{}).get("isError"))
    with _metricas_lock:
        _metricas["peticiones"]+=1
        _metricas["errores"]+=int(fallo)
        _metricas["ms_total"]+=duracion
        _metricas["max_ms"]=max(_metricas["max_ms"],duracion)
    # No registrar coordenadas, texto libre ni argumentos de la petición.
    nombre=r.get("result",{}).get("meta",{}).get("toolName")
    print(json.dumps(dict(evento="mcp",herramienta=nombre,ms=duracion,error=fallo)),flush=True)
    return respuesta

def metricas_mcp():
    with _metricas_lock:
        d=dict(_metricas)
    ms=d.pop("ms_total")
    d["media_ms"]=round(ms/d["peticiones"],1) if d["peticiones"] else None
    return d

class Handler(BaseHTTPRequestHandler):
    # La pasarela autentica usuarios y sustituye la cabecera entrante.
    # Nunca enviar la clave al navegador. Si falta la clave, cerrar el acceso.
    def parse_request(self):
        if not super().parse_request():
            return False
        self.privado = os.environ.get("OPENINFRA_PRIVADO", "0") != "0"
        if not self.privado:
            return True
        clave = os.environ.get("OPENINFRA_CLAVE_PROXY", "").strip()
        valores = self.headers.get_all("X-OpenInfra-Proxy", [])
        if len(clave) >= 32 and len(valores) == 1 and hmac.compare_digest(
                valores[0].encode(), clave.encode()):
            return True
        self.close_connection = True
        self.send_error(403)
        return False

    def send_header(self, keyword, value):
        if getattr(self, "privado", False) and keyword.lower() in (
                "cache-control", "access-control-allow-origin"):
            return
        super().send_header(keyword, value)

    def end_headers(self):
        if getattr(self, "privado", False):
            super().send_header("Cache-Control", "private, no-store")
        super().end_headers()

    def handle_one_request(self):
        token = canal_datos.fijar()
        try:
            super().handle_one_request()
        finally:
            canal_datos.liberar(token)

    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _json(self, obj, codigo=200):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _html(self, cuerpo: str, codigo=200):
        data = cuerpo.encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "public, max-age=300")
        self.end_headers()
        self.wfile.write(data)

    def _mcp_ip(self) -> str:
        """Detrás de Cloudflare la dirección real viene en la cabecera, no en client_address."""
        ip = (self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For")
              or self.client_address[0] or "?")
        return ip.split(",")[0].strip()

    def pagina_mcp(self):
        """GET /mcp: la página para las personas que están leyendo la dirección del conector."""
        mod = mcp_mod()
        if mod is None:
            return self._html("<!doctype html><html lang=\"es\"><body><p>El servidor MCP no está "
                              "disponible ahora mismo.</p></body></html>", 503)
        try:
            return self._html(mod.pagina_html())
        except Exception as e:  # noqa: BLE001
            return self._html("<pre>%s</pre>" % html.escape(str(e)), 500)

    def info_mcp(self):
        """GET /api/mcp: qué hay detrás, para quien comprueba antes de conectar."""
        mod = mcp_mod()
        if mod is None:
            return self._json({"error": "el servidor MCP no está disponible",
                               "detalle": _MCP["fallo"]}, 503)
        try:
            return self._json({
                "servidor": mod.SERVIDOR,
                "version": mod.VERSION,
                "contratos": {"v1":"/mcp/v1"},
                "max_lote":50,
                "herramientas": len(mod.HERRAMIENTAS),
                "capas": len(mod.catalogo()["capas"]),
                "transporte": "Streamable HTTP · POST JSON-RPC 2.0 en /mcp",
                "autenticacion": None,
                "limite_peticiones": f"{_MCP_MAX_PETICIONES} por minuto y por dirección",
                "pagina": "/mcp",
                "visor": mod.VISOR,
                "ejemplo": {"method": "tools/list", "params": {}},
            })
        except Exception as e:  # noqa: BLE001
            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def rpc_mcp(self):
        """POST /mcp: JSON-RPC 2.0 del servidor MCP. Sin sesión, sin estado, sin clave."""
        mod = mcp_mod()
        if mod is None:
            return self._json({"jsonrpc": "2.0", "id": None,
                               "error": {"code": -32000,
                                         "message": "el servidor MCP no está disponible: %s" % _MCP["fallo"]}}, 503)
        if not _mcp_limite(self._mcp_ip()):
            self.send_response(429)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Retry-After", "60")
            self.send_header("Access-Control-Allow-Origin", "*")
            cuerpo = json.dumps({"jsonrpc": "2.0", "id": None,
                                 "error": {"code": -32029, "message": "demasiadas peticiones; "
                                          "espera un minuto"}}).encode()
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        largo = int(self.headers.get("Content-Length") or 0)
        if largo <= 0 or largo > 262144:
            self._drena(largo)
            return self._json({"jsonrpc": "2.0", "id": None,
                               "error": {"code": -32600, "message": "cuerpo vacío o demasiado grande"}}, 400)
        try:
            peticion = json.loads(self.rfile.read(largo) or b"{}")
        except Exception as e:  # noqa: BLE001
            return self._json({"jsonrpc": "2.0", "id": None,
                               "error": {"code": -32700, "message": f"json inválido: {e}"}}, 400)
        if isinstance(peticion, list):
            # Lotes: se resuelven una a una y se contestan en orden. Un lote vacío es error.
            if not peticion:
                return self._json({"jsonrpc": "2.0", "id": None,
                                   "error": {"code": -32600, "message": "lote vacío"}}, 400)
            if len(peticion)>50:
                return self._json({"jsonrpc":"2.0","id":None,"error":{"code":-32600,"message":"Máximo 50 elementos por lote"}},400)
            respuestas = [ejecutar_rpc(mod,p) for p in peticion]
            return self._json([r for r in respuestas if r is not None])
        try:
            respuesta = ejecutar_rpc(mod,peticion)
        except Exception as e:  # noqa: BLE001
            return self._json({"jsonrpc": "2.0", "id": peticion.get("id") if isinstance(peticion, dict) else None,
                               "error": {"code": -32603, "message": f"fallo interno: {e}"}}, 500)
        if respuesta is None:      # notificación: se acepta y no se contesta
            self.send_response(202)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._json(respuesta)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        if self.path.split("?")[0] == "/api/galileo":
            alm = almanaque_galileo()
            return self._json(alm or {"error":"GSC no disponible"}, 200 if alm else 503)
        ruta = self.path.split("?")[0]
        if ruta in ("/health", "/status", "/status/fuentes", "/datos/status.json"):
            from scripts.estado_catalogo import leer
            try:
                revision = canal_datos.revision()
                path = canal_datos.ruta("catalogo.json") or os.path.join(RAIZ, "datos", "catalogo.json")
                if ruta=="/status/fuentes":
                    from scripts.estado_catalogo import incidencias
                    with open(path,encoding="utf-8") as f:
                        return self._json(dict(incidencias(json.load(f)),revision=revision))
                resumen = leer(str(path), revision)
                if ruta == "/datos/status.json":
                    return self._json(resumen)
                if ruta == "/health":
                    for nombre in ("index.html","vendor/leaflet-1.9.4/leaflet.js","vendor/leaflet-1.9.4/leaflet.css","paneles-visor.js","visor-fichas.js","visor-render.js","visor-fondos.js","visor-inventario.js","visor-indicadores.js","visor-memoria.js","visor-busqueda.js","visor-capas.js"):
                        if not os.path.getsize(os.path.join(RAIZ,nombre)):
                            raise ValueError("Recurso vacío")
                    return self._json({"estado":"ok", "revision":revision})
                return self._json(dict(resumen, estado="ok", revision=revision,
                    mcp=metricas_mcp(),gtfs=dict(indices=_estado_indices,redes_en_cache=_redes_gtfs())))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                return self._json({"estado":"degradado","error":"Catálogo no disponible o incoherente"},503)
        if ruta in ("/mcp", "/mcp/", "/mcp/v1"):
            return self.pagina_mcp()
        if ruta == "/api/mcp":
            return self.info_mcp()
        if ruta.startswith("/api/"):
            return self.api(ruta)

        if ruta == "/":
            ruta = "/index.html"
        if ruta in ("/territorio", "/territorio/"):
            self.send_response(302)
            self.send_header("Location", "/territorio/index.html")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        # Un solo mapa: el viejo visor de transporte redirige al principal con sus capas puestas.
        if ruta == "/transporte.html":
            self.send_response(302)
            self.send_header("Location", "/index.html?transporte=paradas,rail,ferry,aereo")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        destino = ruta_segura(ruta)
        if ruta.startswith("/datos/"):
            destino = canal_datos.ruta(ruta[7:]) or destino
        if not destino or not os.path.isfile(destino):
            return self._json({"error": "no encontrado", "ruta": ruta}, 404)
        self.sirve_fichero(str(destino))

    # --- estáticos con soporte de Range ---
    def sirve_fichero(self, destino):
        stat = os.stat(destino)
        tam = stat.st_size
        ext = os.path.splitext(destino)[1].lower()
        ctype = MIME.get(ext, "application/octet-stream")
        rango = self.headers.get("Range")
        # Revalidar sin almacenar copias adicionales ni releer varios MB en cada petición.
        etiqueta = f'W/"{stat.st_mtime_ns:x}-{stat.st_ctime_ns:x}-{tam:x}"'
        cache = "no-cache" if ext == ".html" or self.path.startswith("/datos/") else "public, max-age=300"
        previas = {v.strip().removeprefix("W/") for v in self.headers.get("If-None-Match", "").split(",")}
        if not rango and ("*" in previas or etiqueta[2:] in previas):
            self.send_response(304)
            self.send_header("ETag", etiqueta)
            self.send_header("Cache-Control", cache)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("X-OpenInfraES-Datos", canal_datos.revision())
            self.end_headers()
            return

        inicio, fin = 0, tam - 1
        parcial = False
        if rango:
            m = re.match(r"bytes=(\d*)-(\d*)", rango)
            if m:
                a, b = m.group(1), m.group(2)
                if a:
                    inicio = int(a)
                    fin = int(b) if b else tam - 1
                elif b:
                    inicio = max(0, tam - int(b))
                fin = min(fin, tam - 1)
                if inicio > fin or inicio >= tam:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{tam}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                parcial = True

        longitud = fin - inicio + 1
        self.send_response(206 if parcial else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(longitud))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("X-OpenInfraES-Datos", canal_datos.revision())
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", cache)
        self.send_header("ETag", etiqueta)
        if parcial:
            self.send_header("Content-Range", f"bytes {inicio}-{fin}/{tam}")
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(destino, "rb") as f:
            f.seek(inicio)
            restante = longitud
            while restante > 0:
                trozo = f.read(min(1 << 16, restante))
                if not trozo:
                    break
                self.wfile.write(trozo)
                restante -= len(trozo)

    def do_HEAD(self):
        self.do_GET()

    def _drena(self, largo):
        """Tira el cuerpo que no se va a leer. Sin esto, con keep-alive el cuerpo sobrante se pega
        a la petición siguiente y el servidor contesta 501 «Unsupported method» (visto en vivo:
        un POST a una ruta inexistente dejaba la conexión de Cloudflare envenenada)."""
        resto = max(0, int(largo or 0))
        while resto > 0:
            trozo = self.rfile.read(min(resto, 65536))
            if not trozo:
                break
            resto -= len(trozo)

    def do_POST(self):
        if self.path.split("?")[0] == "/api/movilidad-rural":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if not 0 < n <= 2048:
                    self.close_connection = True
                    return self._json({"error":"Tamaño incorrecto"}, 400)
                from scripts.movilidad_rural import rural
                return self._json(rural(json.loads(self.rfile.read(n))))
            except (ValueError, RecursionError) as exc:
                return self._json({"error":str(exc)[:180]}, 400)
            except ImportError:
                return self._json({"error":"OR-Tools no disponible"}, 503)
        if self.path.split("?")[0] == "/api/flota-mixta":
            try:
                largo = int(self.headers.get("Content-Length") or 0)
                if not 0 < largo <= 1024:
                    self.close_connection = True
                    return self._json({"error":"Tamaño incorrecto"}, 400)
                from scripts.flota_mixta import optimizar
                return self._json(optimizar(json.loads(self.rfile.read(largo))))
            except (ValueError, RecursionError):
                return self._json({"error":"Revisa los parámetros o reintenta el cálculo."}, 400)
            except ImportError:
                return self._json({"error":"OR-Tools no instalado en este servidor."}, 503)
        ruta = self.path.split("?")[0]
        if ruta in ("/mcp", "/api/mcp", "/mcp/v1"):
            return self.rpc_mcp()
        if ruta == "/api/transcribir":
            return self._transcribir()
        if ruta != "/api/chat":
            self._drena(self.headers.get("Content-Length") or 0)
            return self._json({"error": "endpoint desconocido", "ruta": ruta}, 404)
        try:
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 8192:
                self._drena(largo)
                return self._json({"error": "petición demasiado grande"}, 413)
            cuerpo = json.loads(self.rfile.read(largo) or b"{}")
        except Exception as e:
            return self._json({"error": "json inválido: %s" % e}, 400)

        pregunta = (cuerpo.get("q") or "").strip()[:600]
        if not pregunta:
            return self._json({"error": "falta la pregunta"}, 400)

        viaje_nap = consulta_panel_nap(pregunta)
        if viaje_nap is not None:
            return self._json(viaje_nap)

        lat = cuerpo.get("lat")
        lon = cuerpo.get("lon")
        lat = float(lat) if lat is not None else None
        lon = float(lon) if lon is not None else None

        # El hilo de la conversación: sin esto, «y en Asturias?» no significa nada.
        historial = normaliza_historial(cuerpo.get("historial"))

        ctx = ""
        if lat is not None and lon is not None:
            ctx = "El usuario está en %.5f, %.5f." % (lat, lon)

        # 1) Asistente del visor completo: catálogo de 104 capas, 8.128 municipios, 1.977 cámaras y
        #    5.797 plantas. Devuelve ACCIONES ejecutables; el modelo solo entra si las reglas
        #    deterministas no reconocen la frase.
        try:
            import chat_openinfra as CI
        except Exception:
            CI = None
        if CI is not None:
            try:
                intencion = CI.resolver(pregunta, lat, lon, usar_modelo=False)
            except Exception as e:
                return self._json({"error": "el asistente falló: %s" % e}, 500)
            intencion["pregunta"] = pregunta
            # Si la regla contesta de relleno (inventario, «no tengo acceso», un recuento donde
            # se pedía una magnitud), la releva el cerebro con herramientas antes de salir.
            intencion = relevar(pregunta, intencion, historial, lat, lon)
            # Compatibilidad: transporte/chat.js sigue leyendo {accion, lugar, lugares}. El visor
            # nuevo lee {verbo, texto, acciones}. Se mandan los dos, no se rompe ninguno.
            mapa_accion = {"volar": "ir", "cerca": "cerca", "capa": "capas", "filtrar": "capas",
                           "mezclar": "capas", "foto": "ficha"}
            intencion.setdefault("accion", mapa_accion.get(intencion.get("verbo"), "responder"))
            if intencion.get("verbo") == "volar":
                for a in intencion.get("acciones") or []:
                    if a.get("tipo") == "volar":
                        intencion.setdefault("lugar", a.get("etiqueta") or "")
            intencion.setdefault("lugares", [])
            return self._json(intencion)

        # 2) Respaldo: el chat del visor de transporte (5 verbos sobre el índice de paradas).
        try:
            import chat_transporte as CT
        except Exception as e:
            return self._json({"error": "módulo de chat no disponible: %s" % e}, 503)

        try:
            intencion = CT.interpreta(pregunta, ctx)
        except RuntimeError as e:
            return self._json({"error": str(e)}, 503)
        except Exception as e:
            return self._json({"error": "el modelo no respondió: %s" % e}, 502)

        lugar = (intencion.get("lugar") or "").strip()
        if intencion.get("accion") in ("ir", "ruta") and lugar:
            indice = carga_json("busqueda.json")
            if indice:
                intencion["lugares"] = CT.busca_lugar(indice, lugar, 5)

        intencion["pregunta"] = pregunta
        return self._json(intencion)

    def _transcribir(self):
        """POST /api/transcribir — el cuerpo es el audio crudo (audio/webm, mp4, ogg, wav…)."""
        tipo = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        largo = int(self.headers.get("Content-Length") or 0)
        if not tipo.startswith("audio/"):
            self._drena(largo)
            return self._json({"error": "manda el audio en el cuerpo con Content-Type audio/*"}, 415)
        if largo > MAX_AUDIO:
            self._drena(largo)
            return self._json({"error": "audio demasiado grande (máximo 20 MB)"}, 413)
        audio = self.rfile.read(largo) if largo else b""
        if len(audio) < 512:
            return self._json({"error": "audio vacío o cortado"}, 400)
        texto, fallo = transcribe(audio, tipo)
        if fallo:
            return self._json({"error": fallo}, 502)
        if not texto:
            return self._json({"texto": "", "aviso": "no se entendió nada"}, 200)
        return self._json({"texto": texto})

    # --- API ---
    def api(self, ruta):
        if ruta.startswith("/api/piservi/esquema/"):
            foto = ruta[len("/api/piservi/esquema/"):]
            if not re.fullmatch(r"[0-9]{1,9}", foto):
                return self._json({"error": "Indica el número de imagen de PISERVI"}, 400)
            if not _mcp_limite(self._mcp_ip()):
                return self._json({"error": "Demasiadas consultas"}, 429)
            try:
                img = imagen_piservi(foto)
            except urllib.error.HTTPError as e:
                return self._json({"error": "PISERVI contestó %s" % e.code}, 502)
            except Exception:  # noqa: BLE001 — red, timeout o imagen inesperada
                return self._json({"error": "No se pudo traer la imagen de PISERVI"}, 502)
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(img)))
            self.send_header("Cache-Control", "public, max-age=604800")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(img)
            return
        if ruta == "/api/inundacion":
            from scripts.inundacion import consultar
            from urllib.parse import parse_qs, urlsplit
            if not _mcp_limite(self._mcp_ip()):
                return self._json({"error": "Demasiadas consultas"}, 429)
            try:
                q = parse_qs(urlsplit(self.path).query, max_num_fields=5, keep_blank_values=True)
                resultado = consultar({k: v[0] for k, v in q.items()})
                return self._json(resultado, 503 if "error" in resultado else 200)
            except ValueError:
                return self._json({"error": "Indica lat y lon o cp"}, 400)
        if ruta == "/api/nap":
            from scripts.directorio_nap import consultar
            from urllib.parse import parse_qs, urlsplit
            try:
                q = parse_qs(urlsplit(self.path).query, max_num_fields=9)
                if set(q) - {"vista", "q", "formato", "limit", "offset", "red", "ruta", "origen", "destino"} or any(len(v) != 1 for v in q.values()):
                    raise ValueError
                return self._json(consultar({k: v[0] for k, v in q.items()}))
            except FileNotFoundError:
                return self._json({"error": "Red sin índices locales"}, 404)
            except ValueError:
                return self._json({"error": "Revisa red, vista, q, formato, limit (1–50) y offset"}, 400)
            except OSError:
                return self._json({"error": "Directorio no disponible"}, 503)
        if ruta == "/api/fuentes":
            from urllib.parse import parse_qs, urlsplit
            q = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
            if set(q) - {"capa"} or len(q.get("capa", [])) > 1:
                return self._json({"error": "Usa un único parámetro capa"}, 400)
            mod = mcp_mod()
            if mod is None:
                return self._json({"error": "Catálogo no disponible"}, 503)
            try:
                datos = mod.consultar_fuentes(q.get("capa", [None])[0])
            except KeyError:
                return self._json({"error": "Capa desconocida"}, 404)
            except (OSError, ValueError, mod.FaltaFichero):
                return self._json({"error": "No se pudo leer el catálogo"}, 503)
            return self._json(datos)
        if ruta == "/api/salud":
            ram, disco = {}, {}
            try:
                with open("/proc/meminfo") as f:
                    for linea in f:
                        k = linea.split(":")[0]
                        if k in ("MemTotal", "MemAvailable"):
                            ram[k] = int(linea.split()[1]) // 1024
            except Exception:
                pass
            try:
                st = os.statvfs(DATOS)
                disco = {"libre_mb": st.f_bavail * st.f_frsize // (1 << 20),
                         "total_mb": st.f_blocks * st.f_frsize // (1 << 20)}
            except Exception:
                pass
            vision = False
            try:
                import vision_camaras
                vision = vision_camaras.disponible()
            except Exception:
                pass
            return self._json({
                "estado": "ok",
                "sitio": "OpenInfraES",
                "publicacion": canal_datos.estado(),
                "datos": os.path.isdir(DATOS),
                "vision": vision,
                # Sin forzar la carga: dice si el cerebro con herramientas ya está dentro.
                "cerebro": "llm" if _CEREBRO["mod"] is not None else (
                    "reglas (sin modelo)" if _CEREBRO["fallo"] else "sin cargar"),
                "herramientas": len(getattr(_CEREBRO["mod"], "HERRAMIENTAS_API", []) or []),
                "ram_mb": ram,
                "disco": disco,
                # Estado de las redes GTFS bajadas bajo demanda: sin esto, «no hay horarios» desde
                # fuera del contenedor es indistinguible de «no se pudo bajar la red».
                "redes_gtfs": _redes_gtfs(),
                "baja_error": _baja_error(),
                "salidas_motivo": _salidas_motivo(),
                "meta_error": _tp("meta_error"),
                "t_plan": _tp("t_plan"),
                "vuelos": self._vuelos(),
                "indices": sorted(os.listdir(DATOS)) if os.path.isdir(DATOS) else [],
            })
        if ruta == "/api/horarios":
            return self.api_horarios()
        if ruta == "/api/parada":
            return self.api_parada()
        return self._json({"error": "endpoint desconocido", "ruta": ruta}, 404)

    def _vuelos(self):
        """Cuántos vuelos reales tiene cargados el planificador. Sin esto, «no hay combinación»
        para ir a Mallorca es indistinguible de «no se ha encontrado el snapshot de vuelos»."""
        try:
            import chat_openinfra as CI
            p = CI.planificador_tp()
            n = len((p.vuelos or {}).get("vuelos") or []) if getattr(p, "vuelos", None) else 0
            return {"n": n, "red": bool(p and p.red("AENA"))}
        except Exception as e:  # noqa: BLE001
            return {"error": f"{type(e).__name__}: {e}"}

    def api_parada(self):
        """Paradas junto a un punto con sus líneas y horas. Es lo que se abre al tocar el mapa.

        Sale de los índices del GTFS que ya tiene el planificador: no se inventa nada ni se
        machaca el NAP a peticiones.
        """
        from urllib.parse import parse_qs, urlparse
        q = parse_qs(urlparse(self.path).query)
        try:
            lat = float((q.get("lat") or [""])[0])
            lon = float((q.get("lon") or [""])[0])
        except ValueError:
            return self._json({"error": "lat y lon obligatorios"}, 400)
        try:
            radio = max(50, min(3000, int((q.get("r") or ["400"])[0])))
        except ValueError:
            radio = 400
        import chat_openinfra as ia
        paradas = ia.parada_cerca(lat, lon, radio, 5, num_salidas=15, semana=True)
        if not paradas and not ia._TP.get("motor"):
            return self._json({"paradas": [], "motivo": ia._TP.get("error") or "motor sin cargar"})
        return self._json({"lat": lat, "lon": lon, "paradas": paradas})

    def api_horarios(self):
        """Consulta los horarios de una red desde /data (se descargan la primera vez)."""
        from urllib.parse import parse_qs, urlparse
        q = parse_qs(urlparse(self.path).query)
        cid = (q.get("cid") or [""])[0]
        if not re.fullmatch(r"\d{1,6}", cid or ""):
            return self._json({"error": "cid obligatorio y numérico"}, 400)
        d = carga_json(f"horarios/{cid}.json")
        if d is None:
            return self._json({"error": "sin horarios para esa red"}, 404)
        return self._json({"cid": cid, "paradas": len(d)})


def precalienta_transporte():
    """Carga el motor de transporte en cuanto arranca el contenedor, no cuando llega el primer
    curioso. Medido: la primera consulta en frío tardaba 30,8 s y las siguientes 0,05 s."""
    import time
    t0 = time.time()
    try:
        import chat_openinfra as ia
        if ia.planificador_tp():
            print(f"motor de transporte listo en {time.time() - t0:.1f}s", flush=True)
            redes = ia.precalienta_redes(region="madrid")
            print(f"redes precargadas: {len(redes)} en {time.time() - t0:.1f}s · "
                  f"{', '.join(f'{c}:{s}s' for c, s in redes[:6])}", flush=True)
            # Los 165.000 nombres de parada se normalizan una vez: si no, la primera pregunta de
            # «cómo llego a…» paga 2-4 s de índice antes de planificar nada.
            nombres = ia._nombres_tp()
            print(f"nombres de parada listos: {len(nombres)} en {time.time() - t0:.1f}s", flush=True)
        else:
            print(f"motor de transporte no disponible: {ia._TP.get('error')}", flush=True)
    except Exception as e:
        print(f"precalentado del transporte falló: {type(e).__name__}: {e}", flush=True)


_estado_indices = "pendiente"

def prepara_indices():
    """Descomprime los índices del GTFS ANTES de aceptar la primera petición.

    Son 9 MB de tar.gz: si se extraen dentro de una consulta, el usuario que llega primero paga
    la descompresión (medido: 84 s en Barcelona) y, si llegan dos a la vez, los dos escriben el
    mismo directorio. Aquí se paga una vez, al arrancar, y el healthcheck tiene 15 s de margen.
    """
    import time
    t0 = time.time()
    aqui = os.path.dirname(os.path.abspath(__file__))
    global _estado_indices
    gtfs_dir = os.environ.get("GTFS_DIR", os.path.join(aqui, "tp"))
    if not os.path.isdir(gtfs_dir):
        gtfs_dir = os.path.expanduser("~/Projects/gtfs-espana")
    try:
        if gtfs_dir not in sys.path:
            sys.path.insert(0, gtfs_dir)
        import planifica  # noqa: F401  (importar ya resuelve y extrae los índices)
        _estado_indices="listos" if os.path.isdir(os.path.join(planifica.AQUI,"paradas")) else "incompletos"
        print(f"índices del transporte listos en {time.time() - t0:.1f}s", flush=True)
    except Exception as e:
        _estado_indices="no disponibles"
        print(f"no he podido preparar los índices: {type(e).__name__}: {e}", flush=True)


def main():
    os.makedirs(DATOS, exist_ok=True)
    canal_datos.iniciar(DATOS)
    if os.getenv("NAP_API_KEY"):
        from scripts.directorio_nap import refrescar
        threading.Thread(target=refrescar, daemon=True).start()
    def transporte():
        prepara_indices()
        precalienta_transporte()
    threading.Thread(target=transporte, daemon=True).start()
    srv = ThreadingHTTPServer(("0.0.0.0", PUERTO), Handler)
    print(f"OpenInfraES en 0.0.0.0:{PUERTO} · datos en {DATOS}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
