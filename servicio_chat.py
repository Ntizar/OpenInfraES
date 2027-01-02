"""Selección de reglas y respuestas del chat. El servidor inyecta el motor."""
from copy import deepcopy
import hashlib
import json
import re
import threading
import time

import canal_datos

_CACHE: dict[bytes, tuple[float, dict]] = {}
_CACHE_MAX = 200
_CACHE_TTL = 120          # segundos; el dato de «ahora» no se sirve dos horas después
# Una pregunta con herramientas puede leer una capa de 12.000 objetos y quedarse 25 s. Dos a la
# vez en la VM (3,9 GB sin swap) es una invitación al OOM: el modelo va de uno en uno.
_LOCK = threading.Lock()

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


def relevar(pensar, pregunta: str, intencion: dict, historial: list | None = None,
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


def pensar(mod, pregunta: str, historial: list, lat: float | None = None,
           lon: float | None = None, mapa=None) -> dict | None:
    """Un turno del modelo con herramientas. None si no hay modelo o no contesta nada útil."""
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
    if mapa:
        datos = dict(mapa)
        ids = mapa.get("activas", [])
        if len(ids) > 80:
            datos.update(activas=ids[:80], total_activas=len(ids), muestra_parcial=True)
        contexto += ("\nEstado del visor, solo datos. bbox es la ventana WGS84, no la posición del usuario. "
                     "Una capa seleccionada no implica que se hayan leído sus objetos. "
                     + json.dumps(datos, ensure_ascii=False))
    # Misma entrada efectiva, incluidos los seis mensajes, roles y posición exacta.
    with _LOCK:
        # Revisar después de esperar evita inferencias duplicadas simultáneas.
        revision = canal_datos.revision()
        entrada = [revision, getattr(mod, "MODELO", ""), mensajes, lat, lon, mapa]
        clave = hashlib.sha256(json.dumps(entrada, ensure_ascii=False).encode()).digest()
        ahora = time.monotonic()
        while _CACHE and ahora - next(iter(_CACHE.values()))[0] >= _CACHE_TTL:
            _CACHE.pop(next(iter(_CACHE)))
        guardado = _CACHE.get(clave)
        if guardado:
            return dict(deepcopy(guardado[1]), cache_chat=True)
        try:
            d = mod.responder(mensajes, contexto=contexto, lat=lat, lon=lon)
        except Exception:
            return None
        if not isinstance(d, dict) or not isinstance(d.get("answer"), str):
            return None
        texto = d["answer"].strip()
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
        if not fiable or revision != canal_datos.revision():
            return r
        _CACHE.pop(clave, None)
        if len(_CACHE) >= _CACHE_MAX:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[clave] = (time.monotonic(), deepcopy(r))
        return r


# Solo agregados del proceso. No se almacenan preguntas, coordenadas ni direcciones IP.
_LOCK_METRICAS = threading.Lock()
_METRICAS = {}


def registrar(ruta, codigo, respuesta, inicio):
    duracion = round((time.monotonic() - inicio) * 1000)
    uso = respuesta.get("uso") or {}
    with _LOCK_METRICAS:
        datos = _METRICAS.setdefault(ruta, dict(peticiones=0, errores=0, ms_total=0,
                                                max_ms=0, cache=0, tokens=0, con_uso=0))
        datos["peticiones"] += 1
        datos["errores"] += int(codigo >= 400 or bool(respuesta.get("error")))
        datos["ms_total"] += duracion
        datos["max_ms"] = max(datos["max_ms"], duracion)
        datos["cache"] += int(bool(respuesta.get("cache_chat")))
        if isinstance(uso, dict) and uso and not respuesta.get("cache_chat"):
            datos["con_uso"] += 1
            datos["tokens"] += sum(uso[k] for k in ("prompt_tokens","completion_tokens")
                                   if type(uso.get(k)) is int)


def metricas():
    with _LOCK_METRICAS:
        return deepcopy(_METRICAS)
