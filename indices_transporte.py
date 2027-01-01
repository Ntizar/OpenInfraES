"""Índices GTFS locales. Una descarga por clave dentro del proceso."""
from collections import OrderedDict
import json
import http.client
import os
from pathlib import Path
import tempfile
import threading
import urllib.request


class IndicesTransporte:
    def __init__(self, capacidad=16):
        self.capacidad = capacidad
        self._cache = OrderedDict()
        self._lock = threading.Lock()
        # Número fijo de cierres aunque se consulten miles de redes distintas.
        self._turnos = [threading.Lock() for _ in range(32)]

    def leer(self, raiz, origen, relativo):
        destino = Path(raiz, relativo)
        with self._turnos[hash(destino) % len(self._turnos)]:
            try:
                datos = None
                if not destino.exists():
                    datos = self._descargar(destino, origen + relativo)
                stat = destino.stat()
                firma = (stat.st_ino, stat.st_mtime_ns, stat.st_size)
                with self._lock:
                    entrada = self._cache.get(destino)
                    if entrada and entrada[0] == firma:
                        self._cache.move_to_end(destino)
                        return entrada[1]
                if datos is None:
                    with destino.open(encoding="utf-8") as archivo:
                        datos = json.load(archivo)
                with self._lock:
                    self._cache[destino] = (firma, datos)
                    self._cache.move_to_end(destino)
                    if len(self._cache) > self.capacidad:
                        self._cache.popitem(last=False)
                return datos
            except (OSError, ValueError, http.client.HTTPException):
                return None

    @staticmethod
    def _descargar(destino, url):
        destino.parent.mkdir(parents=True, exist_ok=True)
        peticion = urllib.request.Request(url, headers={"User-Agent": "OpenInfraES"})
        temporal = None
        try:
            with urllib.request.urlopen(peticion, timeout=120) as respuesta:
                with tempfile.NamedTemporaryFile(dir=destino.parent, delete=False) as salida:
                    temporal = Path(salida.name)
                    while bloque := respuesta.read(1 << 20):
                        salida.write(bloque)
            with temporal.open(encoding="utf-8") as archivo:
                datos = json.load(archivo)
            if not isinstance(datos, (dict, list)):
                raise ValueError("Índice GTFS inválido")
            os.replace(temporal, destino)
            return datos
        finally:
            if temporal:
                temporal.unlink(missing_ok=True)
