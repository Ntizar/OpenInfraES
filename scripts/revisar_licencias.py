"""Inventario preventivo. No concede derechos ni autoriza la explotación comercial."""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def revisar(cid, ficha):
    texto = str(ficha.get("licencia") or "").lower()
    if cid == "opensky-vuelos" or re.search(r"by[- ]nc|no comercial|noncommercial", texto):
        return "exigir autorización"
    if not texto.strip() or re.search(r"pendiente|condiciones del editor|sin cláusula|reservad", texto):
        return "aclarar condiciones"
    if "odbl" in texto:
        return "revisar base derivada y oferta de acceso"
    if re.search(r"cc[- ]by[- ]4\.0|37/2007", texto):
        return "verificar atribución, vigencia y condiciones"
    return "revisión individual"


def main(ids):
    fichas = json.loads((RAIZ / "datos/fuentes.json").read_text(encoding="utf-8"))["capas"]
    alertas = False
    for cid in sorted(ids or fichas):
        ficha = fichas.get(cid, {})
        estado = revisar(cid, ficha) if ficha else "sin ficha local"
        print(json.dumps(dict(id=cid, revision=estado, licencia=ficha.get("licencia"),
                              url=ficha.get("url")), ensure_ascii=False))
        alertas |= estado in ("exigir autorización", "aclarar condiciones", "sin ficha local")
    return int(alertas)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
