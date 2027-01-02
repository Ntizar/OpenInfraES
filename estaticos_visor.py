"""Entrega de archivos del visor, con revalidación y rangos para teselas."""
import hashlib
import os
import re
from functools import lru_cache
from pathlib import Path

import canal_datos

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

def resolver_ruta(ruta, raiz):
    """Normaliza y evita salir de raiz con ../"""
    ruta = os.path.normpath("/" + ruta).lstrip("/")
    # La raíz de despliegue contiene también el backend y herramientas internas.
    partes = ruta.lower().split("/")
    if any(p.startswith(".") or p in {"scripts", "tests", "__pycache__", "node_modules"} for p in partes):
        return None
    if partes[-1] in {"dockerfile", "makefile", "procfile"} or partes[-1].endswith(
            (".py", ".pyc", ".sh", ".pem", ".key", ".sqlite", ".sqlite3", ".db", ".bak", ".log")):
        return None
    destino = os.path.join(raiz, ruta)
    if os.path.realpath(destino) != os.path.join(os.path.realpath(raiz), ruta):
        return None
    return destino


# --- estáticos con soporte de Range ---
def sirve_fichero(self, destino):
    stat = os.stat(destino)
    tam = stat.st_size
    ext = os.path.splitext(destino)[1].lower()
    ctype = MIME.get(ext, "application/octet-stream")
    rango = self.headers.get("Range")
    # Revalidar sin almacenar copias adicionales ni releer varios MB en cada petición.
    etiqueta = f'W/"{stat.st_mtime_ns:x}-{stat.st_ctime_ns:x}-{tam:x}"'
    cache = "no-cache" if ext in {".html", ".js", ".css"} or self.path.startswith("/datos/") else "public, max-age=300"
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
        m = re.fullmatch(r"bytes=([0-9]{0,20})-([0-9]{0,20})", rango)
        if m and any(m.groups()):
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


RECURSOS = (
    "index.html", "ia.js", "proyectos-zona.js", "series-territorio.js", "territorio/capas-locales.js", "vendor/leaflet-1.9.4/leaflet.js", "vendor/leaflet-1.9.4/leaflet.css",
    "diseno/base.css", "diseno/visor.css", "diseno/visor-paneles.css",
    "paneles-visor.js", "visor-fichas.js", "visor-render.js", "visor-fondos.js",
    "visor-inventario.js", "visor-indicadores.js", "visor-memoria.js",
    "visor-busqueda.js", "visor-capas.js", "carga-visor.js", "visor-luz.js",
)


@lru_cache(maxsize=2)
def _huella(raiz, firmas):
    digest = hashlib.sha256()
    for nombre, _, _ in firmas:
        digest.update(nombre.encode() + b"\0")
        digest.update(hashlib.sha256((raiz / nombre).read_bytes()).digest())
    return digest.hexdigest()


def revision_visor(raiz):
    """Identifica los recursos servidos independientemente del paquete de datos."""
    return _revision(raiz, RECURSOS)


def revision_servidor(raiz):
    """Huella de los módulos HTTP y sus motores principales."""
    return _revision(raiz, ("servidor_nan.py", "estaticos_visor.py", "transporte_mcp.py",
                            "indices_transporte.py", "servicio_chat.py", "chat_openinfra.py",
                            "scripts/chat_web.py", "scripts/contexto_visor.py", "scripts/vistas_dinamicas.json",
                            "scripts/mcp_reparto.py", "scripts/mcp_proyectos.py",
                            "scripts/consulta_zona_ia.py", "scripts/indice_zona.py", "scripts/zona_dibujada.py", "canal_datos.py", "scripts/mcp_openinfra.py"))


def _revision(raiz, recursos):
    raiz = Path(raiz)
    firmas = []
    for nombre in recursos:
        stat = (raiz / nombre).stat()
        if not stat.st_size:
            raise ValueError(f"Recurso vacío: {nombre}")
        firmas.append((nombre, stat.st_size, stat.st_mtime_ns))
    return _huella(raiz, tuple(firmas))
