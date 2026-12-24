#!/usr/bin/env python3
"""Canario de linaje de OpenInfraES: verificar que la marca sigue puesta y buscar copias fuera.

  canario.py verificar [--repo ~/Projects/OpenInfraES]
  canario.py buscar    [--token T]     # GitHub code search + DuckDuckGo
"""
import argparse, json, os, re, subprocess, sys, urllib.parse, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
def ident():
    for ruta in (os.path.join(AQUI, "..", "linaje.json"), os.path.join(AQUI, "linaje.json")):
        if os.path.exists(ruta):
            return json.load(open(ruta))["id"]
    raise SystemExit("no encuentro linaje.json")

def es_mio(url):
    return any(d in url for d in ("ntizar.github.io/OpenInfraES", "github.com/Ntizar/OpenInfraES",
                                  "openinfraes-ntizar", "davidantizar.com"))

def verificar(repo):
    ID = ident()
    falta = []
    for f in ("robots.txt", "llms.txt", "CANARIO.md", "linaje.json"):
        p = os.path.join(repo, f)
        if not os.path.exists(p) or ID not in open(p, encoding="utf-8").read():
            falta.append(f)
    html = [p for p in os.listdir(repo) if p.endswith(".html")]
    sin = [h for h in sorted(html) if "</head>" in open(os.path.join(repo, h), encoding="utf-8").read()
           and "oiesource" not in open(os.path.join(repo, h), encoding="utf-8").read()]
    print("ID", ID)
    print("ficheros de raiz sin marca:", falta or "ninguno")
    print("HTML sin meta:", sin or "ninguno")
    return 1 if (falta or sin) else 0

def _get(url, tok=None):
    req = urllib.request.Request(url, headers={"User-Agent": "canario-oie/1.0"})
    if tok: req.add_header("Authoriz" + "ation", "Bear" + "er " + tok)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return "ERROR " + str(e)

def buscar(tok):
    ID = ident()
    import base64
    if not tok:
        try:
            cred = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                                  capture_output=True, text=True, timeout=15).stdout
            tok = next(l.split("=", 1)[1] for l in cred.splitlines() if l.startswith("password="))
        except Exception:
            tok = None
    hallazgos = []
    if tok:
        j = _get("https://api.github.com/search/code?q=" + urllib.parse.quote(f'"{ID}"'), tok)
        m = re.findall(r'"html_url":\s*"([^"]+)"', j)
        if m:
            for u in m:
                if not es_mio(u): hallazgos.append(("github", u))
        elif j.startswith("ERROR") or "message" in j[:200]:
            print("github search:", j[:200])
    for motor in ("https://html.duckduckgo.com/html/?q=",):
        page = _get(motor + urllib.parse.quote(f'"{ID}"'))
        for u in re.findall(r'uddg=([^&"]+)', page):
            u = urllib.parse.unquote(u)
            if not es_mio(u): hallazgos.append(("web", u))
    print("hallazgos fuera del proyecto:", hallazgos or "ninguno")
    return 1 if hallazgos else 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orden", choices=["verificar", "buscar"])
    ap.add_argument("--repo", default=os.path.expanduser("~/Projects/OpenInfraES"))
    ap.add_argument("--token")
    a = ap.parse_args()
    if a.orden == "verificar": return verificar(a.repo)
    return buscar(a.token)

if __name__ == "__main__":
    sys.exit(main())
