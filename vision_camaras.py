# -*- coding: utf-8 -*-
"""Mirar una cámara de tráfico y contar qué se ve. Sin clave nueva: la misma API del sistema.

El endpoint de chat no acepta imágenes (`/v1/chat/completions` con `image_url` devuelve vacío), pero
la **Responses API** sí: `POST /v1/responses` con `input_image` y `mimo-v2.6-flash` contesta en 3-8 s.
Eso es lo que usa Hermes para `vision_analyze`, así que es el camino que funciona de verdad.

    from vision_camaras import mirar
    print(mirar("https://.../sc29.gif"))

Reglas de la casa:
- Se responde **solo lo que se ve**. Noche, lluvia o imagen sucia → se dice y no se inventa.
- No se afirma «no hay accidente» como verdad absoluta: se dice «no se distingue».
- Caché de 2 minutos por URL: dos preguntas seguidas no pagan dos veces la misma foto.
"""
import base64
import io
import json
import os
import time
import urllib.request

API = "https://api.nan.builders/v1/responses"
MODELO = "mimo-v2.6-flash"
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
    """¿Se puede mirar aquí? Sirve para /api/salud: sin clave no se miente diciendo que sí."""
    try:
        import PIL  # noqa: F401
    except Exception:
        return False
    return bool(_clave())


def _jpg(url, timeout=20):
    """Descarga la imagen y la deja en JPEG. El SCT sirve GIF y la API no los traga."""
    # El SCT publica las URLs en http:// y el puerto 80 no responde desde la VM: se fuerza https.
    if url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        crudo = r.read()
    if crudo[:4] == b"\xff\xd8\xff":
        return crudo
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(crudo)).convert("RGB")
        out = io.BytesIO()
        im.save(out, "JPEG", quality=85)
        return out.getvalue()
    except Exception:
        return crudo


def mirar(url, pregunta=None, timeout=TIMEOUT):
    """Devuelve una frase con lo que se ve, o None si no se pudo mirar."""
    if not url or not _clave():
        return None
    ahora = time.time()
    prev = CACHE.get(url)
    if prev and ahora - prev[0] < _TTL:
        return prev[1]
    pregunta = pregunta or (
        "Cámara de tráfico. Responde en dos frases y solo con lo que se ve: cuántos vehículos hay, "
        "si la calzada está despejada, con retención o con un vehículo parado, si hay algún indicio "
        "de accidente, y si es de día o de noche. Di también si se distingue algún vehículo que no "
        "sea un turismo, furgoneta o camión (militar, maquinaria, algo fuera de lo normal); si no se "
        "distingue, di «no se distingue». Si la imagen está oscura o borrosa, dilo. No supongas lo "
        "que no se vea.")
    try:
        b = base64.b64encode(_jpg(url)).decode()
        cuerpo = {"model": MODELO, "max_output_tokens": 140, "input": [{"role": "user", "content": [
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
        texto = " ".join((texto or "").split())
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
