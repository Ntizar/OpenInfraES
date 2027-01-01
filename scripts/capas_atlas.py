"""Traslada al visor y al MCP ocho lecturas del Atlas de Madrid, sin duplicar la captura."""
from pathlib import Path
import json

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "datos"
AYTO, CAM = "Ayuntamiento de Madrid", "Comunidad de Madrid"
POL = dict(siniestros="pol2025_0", fallecidos_24h="pol2025_2", ingresos_mas_24h="pol2025_3",
           con_peaton="pol2025_4", con_bicicleta="pol2025_5", con_vmu="pol2025_6",
           con_motocicleta="pol2025_7", positivo_alcohol="pol2025_8", nocturnos="pol2025_9",
           personas_implicadas_filas="pol2025_1", con_lesividad_1_a_7="pol2025_10",
           siniestros_2024="pol2024_0", siniestros_2023="pol2023_0")
DESGLOSE = {modo+"_"+tipo: f"dgt2024_{4+3*i+j}"
            for i,modo in enumerate(("bicicletas","vmp","ciclomotores","motocicletas","turismos",
                                     "furgonetas","camiones","autobus","otros","peatones"))
            for j,tipo in enumerate(("fallecidos","heridos_graves","heridos_leves"))}
CAPAS = [
    ("dgt", "Siniestros con víctimas · municipios 2024", "municipio", "DGT",
     dict(siniestros_con_victimas="dgt2024_34", fallecidos="dgt2024_35",
          hospitalizados="dgt2024_36", no_hospitalizados="dgt2024_37", **DESGLOSE),
     [1, 10, 50, 200], "DGT 2024. Las ausencias se conservan como nulos."),
    ("distritos", "Siniestros por distrito · 2025", "distrito", AYTO, POL, [500, 800, 1200, 1600],
     "Policía Municipal. Distrito del expediente. Las categorías pueden solaparse."),
    ("barrios", "Siniestros por barrio · 2025", "barrio", AYTO, POL, [50, 100, 200, 400],
     "Solo expedientes con posición compatible con el distrito. Las categorías pueden solaparse."),
    ("cuadricula", "Siniestros en celdas de 250 m · 2025", "celda", AYTO, {"siniestros":"pol2025_0"},
     [2, 5, 10, 25], "Centro de celda UTM de 250 m con siniestros asignables a barrio. Posición aproximada."),
    ("vivienda", "Compraventas de vivienda · 2025", "municipio", CAM,
     {"nueva":"nueva2025", "usada":"usada2025",
      **{f"{tipo}_{y}":f"{tipo}{y}" for y in range(2024,2019,-1) for tipo in ("nueva","usada")}}, [10, 50, 200, 1000], "Suma de los cuatro trimestres, por municipio."),
    ("afiliacion", "Afiliación a la Seguridad Social · dic 2025", "municipio", CAM,
     {"afiliados":"afiliados2025"}, [500, 2000, 10000, 50000], "Último día de diciembre de 2025. Afiliados por municipio."),
    ("dea", "Desfibriladores externos por municipio", "municipio", CAM, {"desfibriladores":"dea"},
     [5, 20, 50, 200], "Registros geolocalizados fuera del ámbito sanitario. No indica disponibilidad horaria."),
    ("educacion", "Centros educativos por municipio", "municipio", CAM, {"centros":"educacion"},
     [2, 5, 20, 100], "Centros en alta con coordenadas. Recuento de centros, sin información sobre plazas."),
]


def guardar(ruta, datos):
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8")


def poligono(coords):
    multi = isinstance(coords[0][0][0], list)
    for pol in coords if multi else [coords]:
        for n, anillo in enumerate(pol):
            if anillo[0] != anillo[-1] or len(anillo) < 4:
                raise ValueError("Anillo abierto o degenerado")
            area = sum(x*y2 - x2*y for (x,y),(x2,y2) in zip(anillo,anillo[1:]))
            if (area < 0) != bool(n):
                anillo.reverse()
    return dict(type="MultiPolygon" if multi else "Polygon", coordinates=coords)


def main():
    atlas = json.loads((BASE/"atlas_madrid.json").read_bytes())
    limites = json.loads((BASE/"atlas_limites.json").read_bytes())
    grid = json.loads((BASE/"atlas_trafico.json").read_bytes())
    bloques = []
    for clave, titulo, nivel, entidad, campos, cortes, nota in CAPAS:
        cid = "madrid-" + clave
        punto = nivel == "celda"
        principal = "compraventas" if clave == "vivienda" else next(iter(campos))
        color = ["#dbeafe","#93c5fd","#3b82f6","#1d4ed8","#312e81"] if entidad == CAM else [
            "#fef3c7","#fdba74","#f97316","#dc2626","#881337"]
        tramos = ["< "+str(cortes[0])] + [f"{i}–{j-1}" for i,j in zip(cortes,cortes[1:])] + ["≥ "+str(cortes[-1])]
        colores = dict(zip(tramos,color))
        colores["Sin dato"] = "#94a3b8"
        url = atlas["meta"][next(iter(campos.values()))]["url"]
        features = []
        filas = enumerate(grid, 1) if punto else atlas["datos"][nivel].items()
        for codigo, fila in filas:
            if punto:
                lon, lat, cuenta = fila
                geom = dict(type="Point", coordinates=[lon,lat])
                p = dict(nombre=f"Celda {codigo} · 250 m", siniestros=cuenta, municipio="Madrid")
            else:
                geom = poligono(limites[codigo])
                p = {k:fila.get(v) for k,v in campos.items()}
                p.update(nombre=fila["nombre"], codigo=codigo, area_km2=fila["area"],
                         municipio=fila["nombre"] if nivel=="municipio" else "Madrid")
                if nivel=="barrio":
                    p.update(barrio=fila["nombre"], distrito=fila["distrito"])
                if nivel=="distrito":
                    p["distrito"]=fila["nombre"]
                if clave=="vivienda":
                    p[principal]=None if None in (p["nueva"],p["usada"]) else p["nueva"]+p["usada"]
            valor = p[principal]
            p.update(provincia="Madrid", ccaa="Madrid", tramo="Sin dato" if valor is None else tramos[sum(valor>=c for c in cortes)])
            features.append(dict(type="Feature", properties=p, geometry=geom))
        if entidad==AYTO and sum(f["properties"]["siniestros"] for f in features) != atlas["control"]["2025"][1 if nivel=="distrito" else 2]:
            raise ValueError(f"{cid}: no cuadra con el control de Policía")
        fecha = "2024" if clave=="dgt" else atlas["fecha"] if clave in ("dea","educacion") else "2025"
        guardar(BASE/(cid+".geojson"), dict(type="FeatureCollection", features=features))
        guardar(BASE/(cid+"_recibo.json"), dict(capa=cid, titulo=titulo, fuente=entidad, editor=entidad,
                producto=titulo, url=url, licencia="CC BY 4.0" if entidad==CAM else "Reutilización con atribución",
                crs="EPSG:4326", features=len(features), descargado=atlas["fecha"], fecha_dato=fecha,
                metodo=nota+" Elaboración OpenInfraES a partir del Atlas de Madrid.", ambito=nivel,
                limites=atlas["limites"] if nivel!="municipio" else "datos/municipios/28.geojson"))
        claves=list(dict.fromkeys([principal,*campos]))
        if not punto:
            claves+=["codigo","area_km2"]
        if nivel=="barrio":
            claves+=["distrito"]
        etiquetas={k:k.replace("_"," ").capitalize() for k in claves}
        etiquetas.update(area_km2="Superficie (km²)",nocturnos="Siniestros de 22 a 6 h",con_vmu="Con VMU",
                          ingresos_mas_24h="Ingresos de más de 24 h", fallecidos_24h="Fallecidos a 24 h")
        for k,v in campos.items():
            if k in DESGLOSE or k.startswith(("nueva_", "usada_")):
                etiquetas[k]=atlas["meta"][v]["nombre"].split(" · ")[-1]
        etiquetas.update(codigo="Código",con_peaton="Con peatón",siniestros_con_victimas="Siniestros con víctimas",
                         personas_implicadas_filas="Personas implicadas (filas)",con_lesividad_1_a_7="Siniestros con lesividad 1 a 7")
        js=lambda obj:json.dumps(obj,ensure_ascii=False,separators=(",",":"))
        bloques.append(f'''  {{ id:"{cid}", grupo:"Madrid", label:{js(titulo)}, tipo:"{"punto" if punto else "poligono"}", on:false,
    color:"{color[2]}", fichero:"datos/{cid}.geojson", zoomMin:{12 if punto else 8}, radio:4, peso:1, opacidad:0.68,
    colorCampo:"tramo", colores:{js(colores)}, popupTitulo:"nombre",
    campos:{js(claves)}, etiquetas:{js(etiquetas)} }},''')
        print(cid,len(features),principal,sum(f["properties"][principal] or 0 for f in features))
    visor=RAIZ/"visor-inventario.js"
    html=visor.read_text(encoding="utf-8")
    inicio,fin="  /* ATLAS_MADRID_INICIO */","  /* ATLAS_MADRID_FIN */"
    if inicio not in html:
        marca='  { id:"madrid-semaforos"'
        html=html.replace(marca,inicio+"\n"+fin+"\n"+marca)
    html=html[:html.index(inicio)]+inicio+"\n"+"\n".join(bloques)+"\n"+html[html.index(fin):]
    visor.write_text(html,encoding="utf-8")


if __name__=="__main__":
    main()
