"""Genera teselas locales para un ámbito continuo con GDAL 3 y NumPy.

Desde la raíz, en una copia de publicación y fuera del repositorio de datos:
  /usr/bin/python3 scripts/relieve_cnig.py terreno.tif 2024-06-01 Madrid --mds superficie.tif
Usa la fecha de captura y un nombre de ámbito único. Para varias hojas
contiguas prepara un VRT por producto. Solo combina vuelos coetáneos.
Publicar visor-inventario.js y teselas-cnig/ juntos. No subir teselas a Git.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import subprocess
import tempfile
from osgeo import gdal, osr
import numpy as np

gdal.UseExceptions()
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("mdt")
p.add_argument("fecha", type=date.fromisoformat)
p.add_argument("zona")
p.add_argument("--mds")
p.add_argument("--zoom", type=int, default=18, choices=range(12, 20))
a = p.parse_args()
if not a.zona.isascii() or not a.zona.isalnum():
    p.error("Zona alfanumérica sin espacios")
html = Path("visor-inventario.js")
s = html.read_text()
marca = "const CAPAS = ["
if s.count(marca) != 1:
    p.error("No se reconoce el registro del visor")
base = Path("teselas-cnig") / a.zona
if base.exists() or '"cnig-'+a.zona+'-' in s:
    p.error("El ámbito ya existe")
t = gdal.Open(a.mdt)
g = t.GetGeoTransform()
crs = t.GetSpatialRef()
if not crs or not crs.IsProjected() or crs.GetLinearUnits() != 1 or g[2] or g[4] or g[1] <= 0 or g[5] >= 0:
    p.error("Se requiere una malla proyectada en metros, norte arriba")
m = gdal.Open(a.mds) if a.mds else None
if m and (m.GetGeoTransform()!=g or not crs.IsSame(m.GetSpatialRef()) or
          (m.RasterXSize,m.RasterYSize)!=(t.RasterXSize,t.RasterYSize)):
    p.error("MDT y MDS deben compartir malla y CRS")
w = osr.SpatialReference()
w.ImportFromEPSG(4326)
w.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
x,y,X,Y = osr.CoordinateTransformation(crs,w).TransformBounds(
    g[0],g[3]+g[5]*t.RasterYSize,g[0]+g[1]*t.RasterXSize,g[3],21)
capas = []

def publicar(ds, clave, titulo, paleta):
    carpeta = base / clave
    carpeta.mkdir(parents=True)
    escala = tmp / "colores.txt"
    escala.write_text(paleta + "\nnv 0 0 0 0\n")
    png = tmp / "rgba.tif"
    gdal.DEMProcessing(str(png), ds, "color-relief", colorFilename=str(escala), addAlpha=True)
    subprocess.run(["gdal2tiles.py","--xyz","-q","-w","none","-z",f"12-{a.zoom}",
                    str(png),str(carpeta)],check=True)
    estado = carpeta / "estado.json"
    estado.write_text(json.dumps(dict(fecha=str(a.fecha),zoom_min=12,zoom_max=a.zoom,limites=[Y,x,y,X])))
    capas.append(dict(id=f"cnig-{a.zona}-{clave}",grupo="Relieve",
        subgrupo="Altimetría y formas del relieve",label=titulo+" · "+a.zona,
        tipo="xyz",on=False,opacidad=.78,ocultaHasta=12,zoomMin=12,zoomMax=19,
        fichero=str(estado),plantilla=str(carpeta)+"/{z}/{x}/{y}.png",
        atribucion="IGN · PNOA · elaboración OpenInfraES",
        nota=f"Malla original {g[1]:g} × {-g[5]:g} m · {a.fecha}. Valor y color RGB (interpolado) · "+paleta.replace("\n"," / ")))

with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    relieve = "-100 15 50 130\n0 0 133 155\n500 80 165 82\n1200 219 169 91\n2500 156 85 51\n3800 255 255 255"
    publicar(t,"mdt","Terreno (m)",relieve)
    for k,n,col in [
        ("aspect","Orientación (° desde norte)","0 0 110 190\n90 240 175 40\n180 227 72 44\n270 96 55 155\n360 0 110 190"),
        ("roughness","Rugosidad local 3×3 (m)","0 10 92 155\n1 54 178 165\n5 254 163 38\n20 190 44 31"),
        ("slope","Pendiente local (%)","0 0 122 163\n5 103 184 102\n15 255 190 44\n40 209 58 26")]:
        ds = gdal.DEMProcessing(str(tmp/(k+".tif")),t,k,**({"slopeFormat":"percent"} if k=="slope" else {}))
        publicar(ds,k,n,col)
    if m:
        publicar(m,"mds","Superficie (m)",relieve)
        h = gdal.GetDriverByName("GTiff").Create(str(tmp/"h.tif"),t.RasterXSize,t.RasterYSize,1,gdal.GDT_Float32)
        h.SetSpatialRef(crs)
        h.SetGeoTransform(g)
        b = h.GetRasterBand(1)
        b.SetNoDataValue(-9999)
        for j in range(0,t.RasterYSize,128):
            win = (0,j,t.RasterXSize,min(128,t.RasterYSize-j))
            z = m.GetRasterBand(1).ReadAsArray(*win).astype(float)-t.GetRasterBand(1).ReadAsArray(*win)
            for src in (m,t):
                z[src.GetRasterBand(1).GetMaskBand().ReadAsArray(*win)==0] = -9999
            z[~np.isfinite(z)] = -9999
            b.WriteArray(z,0,j)
        h.FlushCache()
        publicar(h,"altura","MDS − MDT · objetos sin clasificar (m)","-1 135 135 135\n0 15 80 145\n5 55 174 158\n20 249 167 41\n60 207 48 30")
html.write_text(s.replace(marca,marca+"\n  "+",\n  ".join(json.dumps(c,ensure_ascii=False) for c in capas)+","))
