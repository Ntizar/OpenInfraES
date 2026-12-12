"""Regenera el inventario de revisión desde el último catálogo local."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def main():
    catalogo = json.loads((RAIZ / "datos/catalogo.json").read_text(encoding="utf-8"))
    directos = set(catalogo["con_enlace_productor"])
    capas = catalogo["capas"]
    lineas = [
        "# Revisión de fuentes",
        "",
        f"Catálogo del {catalogo['generado'][:10]}. Las {len(capas)} entradas incluyen alias.",
        f"Hay {len(directos)} con enlace candidato al productor según organismo, dominio y ruta.",
        "La validación de dominio no certifica el contenido de cada descarga.",
        "Cada fila indica qué comprobar. Las fechas ausentes no se sustituyen por la descarga.",
        "",
        "| Capa | Organismo | Revisar | Enlace declarado |",
        "|---|---|---|---|",
    ]
    for cid in catalogo["orden_prioridad"]:
        c = capas[cid]
        revisar = []
        if cid not in directos:
            revisar.append("origen directo")
        if not c.get("fecha_dato"):
            revisar.append("fecha del dato")
        if c["caducado"]:
            revisar.append("vigencia")
        if c["licencia"]["estado"] != "si":
            revisar.append("licencia")
        if not revisar:
            continue
        url = c.get("endpoint") or ""
        enlace = f"[Consultar](<{url}>)" if url.startswith(("https://", "http://")) else "Sin URL"
        lineas.append(f"| {cid} | {c['organismo']} | {', '.join(revisar)} | {enlace} |")
    (RAIZ / "docs/REVISION-FUENTES.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
