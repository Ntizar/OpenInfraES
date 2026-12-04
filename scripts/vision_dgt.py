#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Barrido de las cámaras de la DGT y parte de tráfico en texto.

Lee `datos/dgt_camaras.geojson` (DATEX2 del NAP), descarga cada frame y le pide a
`qwen4-35b-a3b` (modelo sin contador de NaN) un JSON de una línea con lo que se ve.
Escribe un JSONL incremental —si el proceso muere, lo hecho queda— y al final un
resumen en `--parte`.

Uso:
    python3 scripts/vision_dgt.py --workers 5 --salida /home/nan/data/vision/parte.jsonl
    python3 scripts/vision_dgt.py --red A --limite 200      # solo red principal, prueba

Reglas aprendidas a golpes (no las cambies sin medir):
- `max_tokens` >= 1000: con 400 el razonamiento se come la salida y vuelve vacía.
- Concurrencia 4-5: a 7 la API devuelve 429 en la mitad de las peticiones.
- El modelo envuelve el JSON en ```json aunque se le pida que no: hay que limpiarlo.
- Los campos cerrados (escena/vehiculos/retencion) aguantan 3 de 3 sobre el mismo frame;
  el texto libre varía. Los avisos se hacen con los cerrados.
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEOJSON = os.path.join(RAIZ, "datos", "dgt_camaras.geojson")
API = "https://api.nan.builders/v1/chat/completions"
MODELO = "qwen4-35b-a3b"
UA = "OpenInfraES/1.0 (+https://openinfraes-ntizar-ntizar.apps.nan.builders)"
PROMPT = (
    "Mira esta cámara de tráfico y devuelve SOLO un JSON de una línea, sin markdown:\n"
    '{"escena":"dia|noche|no_se_ve","vehiculos":"ninguno|pocos|denso|parado",'
    '"retencion":"no|dudoso|si","incidente":"texto corto o ninguno","nota":"max 12 palabras"}'
)


def clave():
    for nombre in ("NAN_API_KEY", "api_nan", "API_NAN", "OPENAI_API_KEY"):
        if os.environ.get(nombre):
            return os.environ[nombre]
    for ruta in (os.path.join(os.environ.get("DATOS", "/data"), "nan.key"),
                 os.path.expanduser("~/.hermes/nan.key")):
        if os.path.exists(ruta):
            return open(ruta).read().strip()
    env = os.path.expanduser("~/.hermes/.env")
    if os.path.exists(env):
        m = re.search(r"^OPENAI_API_KEY\s*=\s*(.+)$", open(env).read(), re.M)
        if m:
            return m.group(1).strip().strip('"').strip("'")
    return ""


def descarga(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        crudo = r.read()
    if crudo[:3] != b"\xff\xd8\xff":
        raise ValueError("no es JPEG")
    return crudo


def mira(p, key, intentos=3, timeout=90):
    t0 = time.time()
    for k in range(intentos):
        try:
            crudo = descarga(p["imagen"])
            b = base64.b64encode(crudo).decode()
            cuerpo = {"model": MODELO, "max_tokens": 1000, "temperature": 0,
                      "messages": [{"role": "user", "content": [
                          {"type": "text", "text": PROMPT},
                          {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}}]}]}
            req = urllib.request.Request(API, data=json.dumps(cuerpo).encode(), headers={
                "Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = json.load(r)
            txt = (d["choices"][0]["message"].get("content") or "").strip()
            txt = re.sub(r"^```(?:json)?|```$", "", txt, flags=re.M).strip()
            try:
                visto = json.loads(txt)
            except ValueError:
                visto = {"crudo": txt[:160]}
            return {"carretera": p["carretera"], "km": p["km"], "provincia": p["provincia"],
                    "destino": p.get("destino"), "imagen": p["imagen"],
                    "kb": round(len(crudo) / 1024, 1), "s": round(time.time() - t0, 2),
                    "visto": visto, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(2 + 3 * k)
                continue
            return {"carretera": p["carretera"], "km": p["km"], "error": "HTTP %s" % e.code}
        except Exception as e:  # red, JPEG, JSON raro
            if k == intentos - 1:
                return {"carretera": p["carretera"], "km": p["km"], "error": str(e)[:80]}
            time.sleep(1 + k)
    return {"carretera": p["carretera"], "km": p["km"], "error": "agotado"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limite", type=int, default=0, help="0 = todas")
    ap.add_argument("--red", default="", help="A = solo A-/AP-; todo lo demás, todas")
    ap.add_argument("--provincia", default="", help="filtra por provincia (mayúsculas)")
    ap.add_argument("--salida", default="/home/nan/data/vision/parte.jsonl")
    ap.add_argument("--parte", default="", help="fichero donde escribir el resumen JSON")
    a = ap.parse_args()

    key = clave()
    if not key:
        sys.exit("sin clave de API (nan.key o OPENAI_API_KEY)")
    camaras = [f["properties"] for f in json.load(open(GEOJSON))["features"]]
    if a.red.upper() == "A":
        camaras = [p for p in camaras if p["carretera"].startswith(("A-", "AP-"))]
    if a.provincia:
        camaras = [p for p in camaras if p["provincia"].upper() == a.provincia.upper()]
    if a.limite:
        camaras = camaras[:a.limite]

    os.makedirs(os.path.dirname(a.salida), exist_ok=True)
    done = set()
    if os.path.exists(a.salida):
        for linea in open(a.salida):
            try:
                d = json.loads(linea)
                done.add((d.get("carretera"), d.get("km")))
            except ValueError:
                pass
    pend = [p for p in camaras if (p["carretera"], p["km"]) not in done]
    print("cámaras: %d · ya hechas: %d · pendientes: %d · workers: %d"
          % (len(camaras), len(done), len(pend), a.workers), flush=True)

    t0 = time.time()
    hechas = 0
    with open(a.salida, "a") as f, ThreadPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(lambda p: mira(p, key), pend):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            hechas += 1
            if hechas % 50 == 0:
                ritmo = (time.time() - t0) / hechas
                print("%d/%d · %.2f s/cámara · quedan %.0f min"
                      % (hechas, len(pend), ritmo, ritmo * (len(pend) - hechas) / 60), flush=True)

    # resumen
    todos = []
    for linea in open(a.salida):
        try:
            todos.append(json.loads(linea))
        except ValueError:
            pass
    ok = [d for d in todos if "error" not in d]
    cerrados = [d["visto"] for d in ok if isinstance(d.get("visto"), dict) and "vehiculos" in d["visto"]]
    resumen = {
        "cuando": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "camaras": len(todos), "miradas": len(ok), "fallos": len(todos) - len(ok),
        "segundos": round(time.time() - t0, 1),
        "por_vehiculos": {}, "por_retencion": {}, "por_escena": {},
        "atascos": [{"carretera": d["carretera"], "km": d["km"], "provincia": d["provincia"],
                     "visto": d["visto"]} for d in ok
                    if isinstance(d.get("visto"), dict) and
                    (d["visto"].get("vehiculos") in ("denso", "parado") or
                     d["visto"].get("retencion") in ("si", "dudoso"))],
        "incidentes": [{"carretera": d["carretera"], "km": d["km"], "provincia": d["provincia"],
                        "visto": d["visto"]} for d in ok
                       if isinstance(d.get("visto"), dict) and
                       (d["visto"].get("incidente") or "ninguno").lower() not in ("ninguno", "none", "")],
    }
    for c in cerrados:
        for campo in ("vehiculos", "retencion", "escena"):
            clave_campo = "por_" + campo
            resumen[clave_campo][c.get(campo)] = resumen[clave_campo].get(c.get(campo), 0) + 1
    salida_parte = a.parte or a.salida.replace(".jsonl", "-resumen.json")
    json.dump(resumen, open(salida_parte, "w"), ensure_ascii=False, indent=1)
    print("resumen: %s" % salida_parte)
    print("miradas %d · fallos %d · %.0f s" % (resumen["miradas"], resumen["fallos"], resumen["segundos"]))
    print("vehículos:", resumen["por_vehiculos"])
    print("retención:", resumen["por_retencion"])


if __name__ == "__main__":
    main()
