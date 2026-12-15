"""Genera un manifiesto de trabajo sin sobrescribir ninguna comunidad."""
import json
import sys
from regional import HERE, DATA, read


def plantilla(zone):
    codes = read(DATA / "gis-codigos.json")
    target = {k for k, v in codes.items() if v[2] == zone}
    if not target:
        raise ValueError("Usa el código INE autonómico de dos dígitos")
    profile = [x["properties"] for x in read(DATA / "perfil_municipal.geojson")["features"]
               if x["properties"]["cod_ine"] in target]
    missing = sorted(target - {x["cod_ine"] for x in profile})
    return dict(ccaa=zone, nombre=profile[0]["ccaa"], provincias=sorted({k[:2] for k in target}),
                municipios=len(target), pendientes_perfil=missing,
                geometria="PENDIENTE-limites-"+zone+".geojson", clave="codigo",
                tablas=[read(HERE / "13.json")["tablas"][0]], puntos=[])


if __name__ == "__main__":
    print(json.dumps(plantilla(sys.argv[1]), indent=2, ensure_ascii=False))
