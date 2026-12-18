"""python scripts/base_nap.py ../gtfs-espana  (checkout del pipeline de Ntizar)."""
import json
import subprocess
import sys
from pathlib import Path


def generar(repo):
    sha = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    redes = []
    for r in json.loads((repo / "data/manifiesto.json").read_text()):
        redes.append(dict(id=r["conjunto"], nombre=r["nombre"], modos=[r["tipo"]], regiones=[],
                          operadores=[], archivos=[dict(tipoFicheroNombre="GTFS-ZIP", ficheroId=r["fichero"],
                          numeroViajes=r["viajes"], numeroRutas=r["rutas"], numeroParadas=r["paradas"],
                          fechaActualizacion=r["actualizado"], validado=r["valido"])]))
    for red in redes:
        red["indices"] = [k for k in ("lineas", "paradas", "horarios")
                          if (Path(__file__).resolve().parents[1] / "datos" / "gtfs" / k / f'{red["id"]}.json').is_file()]
    empresas = sorted(set(json.loads((repo / "operadores.json").read_text())) - {"(sin operador)"})
    return dict(fuente="https://github.com/Ntizar/gtfs-espana/tree/" + sha,
                consulta=None, redes=redes, empresas=empresas)


if __name__ == "__main__":
    destino = Path(__file__).resolve().parents[1] / "datos/nap_base.json"
    destino.write_text(json.dumps(generar(Path(sys.argv[1])), ensure_ascii=False, separators=(",", ":")))
