"""Transporte HTTP de MCP, lotes JSON-RPC y métricas de proceso."""
import html
import json
import threading
import time

_MCP_SEGUNDOS = 60            # ventana del límite de peticiones
_MCP_MAX_PETICIONES = 120     # por minuto y por dirección: de sobra para un asistente
_mcp_peticiones: dict = {}
_mcp_cerradura = threading.Lock()


def admitir_consulta(ip: str) -> bool:
    """True si puede entrar. Ventana deslizante por minuto; sin estado que persista en disco."""
    ahora = time.monotonic()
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
    resultado = r.get("result") if isinstance(r.get("result"), dict) else {}
    fallo = "error" in r or bool(resultado.get("isError"))
    with _metricas_lock:
        _metricas["peticiones"]+=1
        _metricas["errores"]+=int(fallo)
        _metricas["ms_total"]+=duracion
        _metricas["max_ms"]=max(_metricas["max_ms"],duracion)
    # No registrar coordenadas, texto libre ni argumentos de la petición.
    nombre = (resultado.get("meta") or {}).get("toolName")
    print(json.dumps(dict(evento="mcp",herramienta=nombre,ms=duracion,error=fallo)),flush=True)
    return respuesta

def metricas_mcp():
    with _metricas_lock:
        d=dict(_metricas)
    ms=d.pop("ms_total")
    d["media_ms"]=round(ms/d["peticiones"],1) if d["peticiones"] else None
    return d

class TransporteMCP:
    """El servidor proporciona el motor mediante motor_mcp y las respuestas HTTP."""

    def _mcp_ip(self) -> str:
        """Detrás de Cloudflare la dirección real viene en la cabecera, no en client_address."""
        ip = (self.headers.get("CF-Connecting-IP") or self.headers.get("X-Forwarded-For")
              or self.client_address[0] or "?")
        return ip.split(",")[0].strip()

    def pagina_mcp(self):
        """GET /mcp: la página para las personas que están leyendo la dirección del conector."""
        mod = self.motor_mcp()
        if mod is None:
            return self._html("<!doctype html><html lang=\"es\"><body><p>El servidor MCP no está "
                              "disponible ahora mismo.</p></body></html>", 503)
        try:
            return self._html(mod.pagina_html())
        except Exception as e:  # noqa: BLE001
            return self._html("<pre>%s</pre>" % html.escape(str(e)), 500)

    def info_mcp(self):
        """GET /api/mcp: qué hay detrás, para quien comprueba antes de conectar."""
        from scripts.zona_dibujada import CAPAS as CAPAS_ZONA
        mod = self.motor_mcp()
        if mod is None:
            return self._json({"error": "el servidor MCP no está disponible"}, 503)
        try:
            return self._json({
                "servidor": mod.SERVIDOR,
                "version": mod.VERSION,
                "contratos": {"v1":"/mcp/v1"},
                "max_lote":50,
                "herramientas": len(mod.HERRAMIENTAS),
                "capas": len(mod.catalogo()["capas"]),  # compatibilidad v1
                "vistas_visor": len(mod._capas_visor()),
                "capas_poligono": len(CAPAS_ZONA),
                "registros_catalogo": len(mod.catalogo()["capas"]),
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
        mod = self.motor_mcp()
        if mod is None:
            return self._json({"jsonrpc": "2.0", "id": None,
                               "error": {"code": -32000,
                                         "message": "el servidor MCP no está disponible"}}, 503)
        if not admitir_consulta(self._mcp_ip()):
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
            visibles = [r for r in respuestas if r is not None]
            if visibles:
                return self._json(visibles)
            return self._aceptar_notificacion()
        try:
            respuesta = ejecutar_rpc(mod,peticion)
        except Exception as e:  # noqa: BLE001
            return self._json({"jsonrpc": "2.0", "id": peticion.get("id") if isinstance(peticion, dict) else None,
                               "error": {"code": -32603, "message": f"fallo interno: {e}"}}, 500)
        if respuesta is None:      # notificación: se acepta y no se contesta
            return self._aceptar_notificacion()
        self._json(respuesta)

    def _aceptar_notificacion(self):
        self.send_response(202)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", "0")
        self.end_headers()
