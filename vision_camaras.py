# -*- coding: utf-8 -*-
"""Mirar una cámara de tráfico y contar qué se ve. Sin clave nueva: la misma API del sistema.

El endpoint de chat no acepta imágenes (`/v1/chat/completions` con `image_url` devuelve vacío), pero
la **Responses API** sí: `POST /v1/responses` con `input_image` y `qwen4-35b-a3b` contesta en ~3 s.
Eso es lo que usa Hermes para `vision_analyze`, así que es el camino que funciona de verdad.
(Medido 23-dic-2026 con cámaras DGT reales: qwen4-35b-a3b = 3,3 s y 0 créditos; deepseek-v4-flash =
8-10 s y necesita `max_output_tokens` 4000 porque razona; mimo-v2.6-flash quedó fuera de uso.)

    from vision_camaras import mirar
    print(mirar("https://.../sc29.gif"))

Reglas de la casa:
- Se responde **solo lo que se ve**. Noche, lluvia o imagen sucia → se dice y no se inventa.
- No se afirma «no hay accidente» como verdad absoluta: se dice «no se distingue».
- Caché de 2 minutos por URL: dos preguntas seguidas no pagan dos veces la misma foto.
"""
import base64
import re
import json
import os
import time
import urllib.request

API = "https://api.nan.builders/v1/responses"
MODELO = "qwen4-35b-a3b"
UA = "OpenInfraES/1.0 (+https://openinfraes-ntizar-ntizar.apps.nan.builders)"
TIMEOUT = 25
_TTL = 120
CACHE = {}


def _clave():
    """La misma cascada que `chat_openinfra.interpreta_llm`: env y luego el fichero.

    En producción la clave no está en una variable de entorno, está en `$DATOS/nan.key`; buscando
    solo `OPENAI_API_KEY` la visión funcionaba en local y devolvía None desplegada.
    """
    for nombre in ("NAN_API_KEY", "api_nan", "API_NAN", "OPENAI_API_KEY"):
        if os.environ.get(nombre):
            return os.environ[nombre]
    for ruta in (os.path.join(os.environ.get("DATOS", "/data"), "nan.key"),
                 os.path.expanduser("~/.hermes/nan.key")):
        if os.path.exists(ruta):
            try:
                return open(ruta).read().strip()
            except OSError:
                pass
    return ""


def disponible():
    """¿Se puede mirar aquí? Sirve para /api/salud: sin clave no se miente diciendo que sí.

    No exige Pillow: el SCT sirve la misma cámara en JPEG pidiendo `.jpg` en vez de `.gif`.
    """
    return bool(_clave())


def _pide(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _jpg(url, timeout=20):
    """Devuelve JPEG. El SCT publica .gif y la API no traga GIF: la misma cámara está en .jpg.

    Sin Pillow (producción no lo tiene) no hay conversión posible, así que se pide el JPEG de origen;
    si la fuente solo da GIF y no hay Pillow, se devuelve None y el chat no dice que ha mirado.
    """
    if url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    candidatos = [url]
    if url.lower().endswith(".gif"):
        candidatos.insert(0, url[:-4] + ".jpg")
    for u in candidatos:
        try:
            crudo = _pide(u, timeout)
        except Exception:
            continue
        if crudo[:3] == b"\xff\xd8\xff":
            return crudo
        try:
            from PIL import Image
            import io as _io
            im = Image.open(_io.BytesIO(crudo)).convert("RGB")
            out = _io.BytesIO()
            im.save(out, "JPEG", quality=85)
            return out.getvalue()
        except Exception:
            continue
    return None


def _limpia(txt):
    """Quita el preámbulo de cortesía y la numeración: el chat habla, no transcribe una lista."""
    t = " ".join((txt or "").split())
    t = re.sub(r"^(aqu[ií] tienes[^:]*:|claro[,.]?|por supuesto[,.]?|respuesta:|descripci[oó]n:)\s*",
               "", t, flags=re.I)
    t = re.sub(r"\b[12]\.\s+", " ", t)
    return t.strip(" ·").strip()


def mirar(url, pregunta=None, timeout=TIMEOUT):
    """Devuelve una frase con lo que se ve, o None si no se pudo mirar."""
    if not url or not _clave():
        return None
    ahora = time.time()
    prev = CACHE.get(url)
    if prev and ahora - prev[0] < _TTL:
        return prev[1]
    # Prompt corto a propósito: el modelo razona antes de contestar y con un texto largo se gastaba
    # el presupuesto de salida razonando, así que la respuesta llegaba vacía.
    pregunta = pregunta or (
        "Cámara de tráfico. En dos frases, solo lo que se ve: cuántos vehículos, si hay retención, "
        "vehículo parado o accidente, si es de día o de noche, y si se distingue algo que no sea "
        "turismo, furgoneta o camión. Si está oscuro, borroso o no se distingue, dilo.")
    try:
        img = _jpg(url)
        if not img:
            return None
        b = base64.b64encode(img).decode()
        # 1200 basta con qwen4-35b-a3b (medido 23-dic-2026). Con deepseek-v4-flash hacían falta 4000:
        # razona antes de contestar y con 1200 devolvía `status: incomplete` y texto vacío.
        cuerpo = {"model": MODELO, "max_output_tokens": 1200, "input": [{"role": "user", "content": [
            {"type": "input_text", "text": pregunta},
            {"type": "input_image", "image_url": "data:image/jpeg;base64," + b}]}]}
        req = urllib.request.Request(
            API, data=json.dumps(cuerpo).encode(),
            headers={"Content-Type": "application/json", "User-Agent": UA,
                     "Authorization": "Bearer " + _clave()})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
        texto = ""
        for it in d.get("output") or []:
            for c in it.get("content") or []:
                if c.get("type") in ("output_text", "text"):
                    texto += c.get("text", "")
        texto = _limpia(texto)
        if not texto:
            return None
        CACHE[url] = (ahora, texto)
        return texto
    except Exception:
        return None


if __name__ == "__main__":
    import sys
    for u in sys.argv[1:] or ["https://mct.gencat.cat/mct2bo/RenderService?sctidcam=sc29.gif"]:
        t = time.time()
        print(u, "->", mirar(u), "(%.1fs)" % (time.time() - t))
