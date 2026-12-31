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
    for variante,oficial in {"argandaderey":"argandadelrey","paracuellosdeljarama":"paracuellosdejarama","sanagustindeguadalix":"sanagustindelguadalix","sanlorenzodelescorial":"sanlorenzodeelescorial"}.items():
        nombres[variante]=nombres[oficial]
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
    print("Sin municipio",faltan[""])
    for c in conteos.values():
        for k in ["energia","co2"]:
            if c[k+"_validos"]:
                c[k+"_pct_efg"]=round(100*c[k+"_efg"]/c[k+"_validos"],2)
    return dict(datos=dict(conteos),sin_asignar=sin_asignar,sin_municipio=faltan[""],fuente=CEEE)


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
            if tipo=="POP":
                # Réplica R2023A a 100 m. Conservar la procedencia y la precisión del derivado.
                url=f"https://data.source.coop/nlebovits/ghsl/pop-{year}"
                paths=[]
                for tile in ["R4_C18","R4_C19","R5_C18","R5_C19","R6_C17","R6_C18","R6_C19"]:
                    filename=f"GHS_POP_E{year}_GLOBE_R2023A_54009_100_V1_0_{tile}.tif"
                    raster=Path(d)/filename
                    bajar(f"{url}/pop-{year}-{tile}/{filename}",raster)
                    paths.append(raster)
            else:
                bajar(url,path)
                if not zipfile.is_zipfile(path): raise ValueError("JRC no ha entregado el ZIP")
                with zipfile.ZipFile(path) as z:
                    tif=next(k for k in z.namelist() if k.lower().endswith(".tif"))
                    with z.open(tif) as src, open(Path(d)/"r.tif","wb") as dst:
                        import shutil
                        shutil.copyfileobj(src,dst)
                paths=[Path(d)/"r.tif"]
            areas=gp.read_file("datos/municipios.geojson")[["cod_ine","geometry"]].to_crs("ESRI:54009")
            areas.geometry=areas.geometry.make_valid()
            totales=Counter()
            for raster in paths:
                with rasterio.open(raster) as r:
                    if abs(r.res[0]-(100 if tipo=="POP" else 1000))>1:raise ValueError("Resolución inválida")
                    x1,y1,x2,y2=r.bounds
                    zona=areas.cx[x1:x2,y1:y2]
                    if zona.empty:continue
                    filas=exact_extract(r,zona,["sum","count"],include_cols=["cod_ine"],output="pandas")
                    for cod,total,n in filas[["cod_ine","sum","count"]].itertuples(index=False,name=None):
                        if n>0 and total>=0:totales[str(cod).zfill(5)]+=total
            datos={k:round(v,2) for k,v in sorted(totales.items())}
            print(tipo,year,len(datos),sum(datos.values()))
            if len(datos)<8000:raise ValueError("Cobertura incompleta")
            resultado=dict(datos=datos,fuente=url,unidad="hab" if tipo=="POP" else "m²")
        (OUT/f"{tipo}-{year}.json").write_text(json.dumps(resultado,ensure_ascii=False,separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    import sys
    generar(*sys.argv[1:])
