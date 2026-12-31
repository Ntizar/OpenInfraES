"""Genera indicadores municipales. No guarda direcciones ni referencias catastrales."""
import csv, io, json, os, re, subprocess, tempfile, unicodedata, zipfile
from pathlib import Path
from collections import Counter, defaultdict

OUT = Path("indicadores")
CEEE = "https://datos.comunidad.madrid/catalogo/dataset/971ee067-8ec1-47a1-a973-f1f3704d5d20/resource/4e42b49c-bb6b-485a-a7b7-8f760f356855/download/registro_certificados_eficiencia_energetica_2026.csv"


def bajar(url, path):
    subprocess.run(["curl","-fsSL","--retry","2","--max-time","300","-o",str(path),url],check=True)


def clave(nombre):
    n = " ".join(reversed(nombre.casefold().split(",")))
    return re.sub("[^a-z0-9]","",unicodedata.normalize("NFD",n))


def certificados(f, municipios):
    nombres = {}
    for x in municipios:
        for nombre in [x["nombre"],x["nombre"].replace(",",""),x["nombre"].split(",")[0]]:
            k=clave(nombre)
            if k in nombres and nombres[k]!=x["cod_ine"]:continue
            nombres[k]=x["cod_ine"]
    f.seek(0)
    dialecto = ";" if f.readline().count(";")>5 else ","
    f.seek(0)
    reader=csv.DictReader(f,delimiter=dialecto)
    reader.fieldnames=[k.strip().lower() for k in reader.fieldnames]
    if not {"edif_muni","cal_norenovglobal","cal_co2global"} <= set(reader.fieldnames):
        raise ValueError("Cabeceras no reconocidas")
    conteos=defaultdict(Counter)
    sin_asignar=0
    faltan=Counter()
    for fila in reader:
        cod=nombres.get(clave(fila["edif_muni"] or ""))
        if not cod:
            sin_asignar+=1
            faltan[clave(fila["edif_muni"] or "")]+=1
            continue
        c=conteos[cod]
        c["registros"]+=1
        for campo,prefijo in [("cal_norenovglobal","energia"),("cal_co2global","co2")]:
            letra=(fila[campo] or "").strip().upper()
            if letra in list("ABCDEFG"):
                c[prefijo+"_"+letra]+=1
                c[prefijo+"_validos"]+=1
                if letra in "EFG":
                    c[prefijo+"_efg"]+=1
    print("Claves municipales sin asignar", [(k,v) for k,v in faltan.most_common(30) if v>=30])
    for c in conteos.values():
        for k in ["energia","co2"]:
            if c[k+"_validos"]:
                c[k+"_pct_efg"]=round(100*c[k+"_efg"]/c[k+"_validos"],2)
    return dict(datos=dict(conteos),sin_asignar=sin_asignar,fuente=CEEE)


def generar(tipo,year):
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"descarga"
        if tipo=="CEEE":
            bajar(CEEE,path)
            muni=json.loads(Path("datos/municipios/28.geojson").read_text())["features"]
            with path.open("rb") as f:
                try:
                    f.read(65536).decode("utf-8-sig")
                    enc="utf-8-sig"
                except UnicodeDecodeError:
                    enc="cp1252"
            with path.open(encoding=enc,errors="replace",newline="") as f:
                resultado=certificados(f,[x["properties"] for x in muni])
            print("Municipios",len(resultado["datos"]),"Sin asignar",resultado["sin_asignar"])
            if not any("energia_pct_efg" in x for x in resultado["datos"].values()):
                raise ValueError("Sin calificaciones")
        else:
            import geopandas as gp
            import rasterio
            from exactextract import exact_extract
            base=f"GHS_{tipo}_E{year}_GLOBE_R2023A_54009_1000"
            url=f"https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_{tipo}_GLOBE_R2023A/{base}/V1-0/{base}_V1_0.zip"
            for host in ["jeodpp.jrc.ec.europa.eu","cidportal.jrc.ec.europa.eu"]:
                link=url.replace("jeodpp.jrc.ec.europa.eu",host)
                try:
                    bajar(link,path)
                    if zipfile.is_zipfile(path):
                        url=link
                        break
                    with path.open("rb") as f:
                        print("Respuesta ajena al producto",host,path.stat().st_size,repr(f.read(180)))
                except subprocess.CalledProcessError:
                    continue
            else:
                raise ValueError("No se obtuvo una distribución ZIP del JRC")
            with zipfile.ZipFile(path) as z:
                tif=next(k for k in z.namelist() if k.lower().endswith(".tif"))
                with z.open(tif) as src, open(Path(d)/"r.tif","wb") as dst:
                    import shutil
                    shutil.copyfileobj(src,dst)
            with rasterio.open(Path(d)/"r.tif") as r:
                areas=gp.read_file("datos/municipios.geojson")[["cod_ine","geometry"]].to_crs(r.crs)
                areas.geometry=areas.geometry.make_valid()
                if abs(r.res[0]-1000)>1: raise ValueError("Resolución distinta de 1 km")
                filas=exact_extract(r,areas,["sum","count"],include_cols=["cod_ine"],output="pandas")
                datos={str(x.cod_ine).zfill(5):round(float(x.sum),2) for x in filas.itertuples() if x.count>0 and x.sum>=0}
                if len(datos)<8000:raise ValueError("Cobertura incompleta")
                resultado=dict(datos=datos,fuente=url,unidad="hab" if tipo=="POP" else "m²")
                print(tipo,year,len(datos),sum(datos.values()))
        (OUT/f"{tipo}-{year}.json").write_text(json.dumps(resultado,ensure_ascii=False,separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    import sys
    generar(*sys.argv[1:])
