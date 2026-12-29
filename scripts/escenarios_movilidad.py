"""Escenarios incrementales, demanda 08–09 h y dimensionamiento preliminar."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "historico"
PARAMS = {
    # Nombre, valor inicial, mínimo, máximo
    "dia_perfil": ("Día de marzo 2025 del perfil distrital", 18, 18, 24),
    "anio": ("Año objetivo", 2030, 2026, 2060),
    "hogar": ("Personas por vivienda", 2.7, .1, 10),
    "traslados": ("Residentes trasladados dentro de la región (%)", 0, 0, 100),
    "servicios": ("Expediciones adicionales de bus por hora", 0, 0, 1000),
    "tasa": ("Viajes diarios por persona", 2.7, 0, 10),
    "coche": ("Viajes en coche (%)", 46, 0, 100),
    "tp": ("Transporte público (%)", 30, 0, 100),
    "ocupacion": ("Personas por coche", 1.25, 1, 8),
    "crecimiento": ("Tráfico de fondo anual desde 2024 (%)", 0, -5, 5),
    "punta": ("IMD en hora punta (%)", 7, 1, 20),
    "capacidad": ("Capacidad por carril (veh/h)", 1800, 500, 3000),
    "bus": ("Cuota del autobús dentro del TP (%)", 50, 0, 100),
    "plazas": ("Plazas útiles por autobús", 65, 1, 250),
    "libres": ("Plazas libres de bus aprovechables por hora", 0, 0, 100000),
    "pr": ("Usuarios de TP que llegan en coche (%)", 10, 0, 100),
    "aparcamiento": ("Plazas P+R libres al inicio de la punta", 0, 0, 100000),
}
INTEGERS = {"dia_perfil","servicios","anio","plazas","libres","aparcamiento"}
SITES = ["canaveral","cerros","ahijones","berrocales","valdecarros"]
NOTICE = ("Simulación incremental sin calibrar, 08–09 h. Viviendas adicionales ocupadas, no entregas previstas. "
          "No sumar secciones sucesivas. El índice mide presión teórica, no colas. "
          "Bus y P+R son equivalentes agregados sin asignación a líneas ni recintos.")

def read(file):
    return json.loads((ROOT/file).read_bytes())

def number(value,lo,hi,integer=False):
    if type(value) not in (int,float) or not lo<=value<=hi or (integer and type(value)!=int):
        raise ValueError(f"Se requiere un valor entre {lo} y {hi}")
    return value

def profile(code,day):
    """Perfil observado independiente del escenario de viviendas."""
    if not code.startswith("79"):
        return []
    origin=int(code)-7901
    trips=read(f"od/2025-03-{day}.json")["viajes"]
    direct=read("od/emt.json")["directos"]
    services={21:["LA","VV"],22:["SA"],23:["FE"]}.get(day,["LA","LJ"])
    hours=[]
    for h in range(24):
        total=gap=pairs=0
        for dest in range(21):
            if dest==origin:
                continue
            key=origin*21+dest
            count=trips[key][h]
            if count is None:
                continue
            pairs+=1
            total+=count
            if not any(direct[s].get(str(key),[0]*24)[h] for s in services):
                gap+=count
        hours.append(dict(zona=code,dia=day,hora=h,pares=pairs,
                          viajes=total if pairs else None,sin_emt=gap if pairs else None))
    return hours

def simulate(args):
    unknown=set(args)-set(PARAMS)-set(SITES)-{'zona','viviendas'}
    if unknown:
        raise ValueError("Parámetro desconocido")
    p={k:number(args.get(k,v),lo,hi,k in INTEGERS) for k,(_,v,lo,hi) in PARAMS.items()}
    if p['tp']+p['coche']>100:
        raise ValueError("Coche y transporte público suman más del 100 %")
    s=read('sureste.json')
    z=args.get('zona')
    if z is not None:
        if not isinstance(z,str) or z not in read('movilidad-madrid.json')['zonas'] or set(SITES)&set(args):
            raise ValueError("Usa una zona ZT84 válida sin mezclarla con desarrollos")
        homes=[number(args.get('viviendas',1000),0,1000000,True)]
        names=[z]
        targets=[z]
    else:
        if 'viviendas' in args:
            raise ValueError("Indica zona para usar viviendas o distribuye por desarrollo")
        homes=[number(args.get(k,10000 if k=='berrocales' and not set(SITES)&set(args) else 0),0,1000000,True) for k in SITES]
        names=[v['nombre'] for v in s['ambitos']]
        targets=['7919']*4+['7918']
    if z and z not in ('7918','7919'):
        rows=read('estudios/etapas2018.json')['filas']
        sample={r[2]:r[4] for r in rows if r[0]==z}
        if 8 not in sample:
            raise ValueError("Sin muestra publicada de las 08 h en esta zona")
        total=read('movilidad-madrid.json')['zonas'][z]['viajes']
        flows=[[r[2],r[3],r[6]] for r in read('estudios/od2018.json')['filas']
               if r[0]==z and r[2]!=z and r[4]==8]
        # Los viajes internos y los pares suprimidos no se extrapolan.
        od={z:(sum(r[2] for r in flows),total,flows)}
        source="EDM 2018 · solo pares externos publicados con al menos diez casos. Cobertura parcial."
    else:
        od={k[3:]:(d['horas'][8],d['total'],d['destinos']) for k,d in s['od'].items()}
        source="Telefonía MITMA · 18–20 marzo 2025, salidas externas por distrito. Todos los modos."
    sites=[]
    weights=[]
    dest={}
    for i,(name,count,area) in enumerate(zip(names,homes,targets)):
        population=count*p['hogar']
        daily=population*p['tasa']
        h,total,flows=od[area]
        peak=daily*h/total
        vehicles=peak*p['coche']/100/p['ocupacion']
        transit=peak*p['tp']/100
        sites.append(dict(nombre=name,zt84=area,viviendas=count,habitantes=round(population,2),
                          viajes_dia=round(daily,2),externos_h=round(peak,2),
                          coches_h=round(vehicles,2),tp_h=round(transit,2)))
        if not z:
            weights.append(daily*p['coche']/100/p['ocupacion'] /
                           (s['ambitos'][i]['hab']*2.7*.46/1.25))
        for code,label,n in flows:
            key=(code,label)
            dest[key]=dest.get(key,0)+daily*n/total
    trips=sum(homes)*p['hogar']*p['tasa']
    peak=sum(n*p['hogar']*p['tasa']*od[a][0]/od[a][1] for n,a in zip(homes,targets))
    tp=peak*p['tp']/100
    bus=tp*p['bus']/100
    parking=tp*p['pr']/100/p['ocupacion']
    totals=dict(viviendas=sum(homes),habitantes=round(sum(homes)*p['hogar'],2),
                viajes_dia=round(trips,2),externos_h=round(peak,2),
                coches_h=round(peak*p['coche']/100/p['ocupacion'],2),tp_h=round(tp,2),
                otros_h=round(peak*(100-p['coche']-p['tp'])/100,2),
                viajeros_bus_h=round(bus,2),expediciones_extra_h=math.ceil(max(0,bus-p['libres'])/p['plazas']),
                plazas_pr=math.ceil(parking),deficit_pr=max(0,math.ceil(parking)-p['aparcamiento']))
    totals.update(habitantes_netos_region=round(sum(homes)*p['hogar']*(1-p['traslados']/100),2),
                  oferta_bus_h=p['libres']+p['servicios']*p['plazas'],
                  saldo_bus_h=round(p['libres']+p['servicios']*p['plazas']-bus,2))
    totals['expediciones_extra_h']=max(0,totals['expediciones_extra_h']-p['servicios'])
    missing = bool(z and not flows)
    if missing:
        source += " Sin pares externos publicados a las 08 h. Demanda horaria desconocida."
        for row in [totals,*sites]:
            for k in row:
                if (k.endswith("_h") and k!="oferta_bus_h") or k in ("plazas_pr","deficit_pr"):
                    row[k]=None
    sections=[]
    for r in ([] if z else s['secciones']):
        lanes=list(map(int,r['osm']))
        background=r['imd'][-1]*(1+p['crecimiento']/100)**(p['anio']-2024)
        base=background*p['punta']/100/sum(lanes)/p['capacidad']
        extra=sum(v*w for v,w in zip(r['porZona'],weights))
        # La edición histórica solo conserva el reparto direccional de la mezcla completa.
        shares=[n/sum(r['hora']) for n in r['hora']]
        direction=[extra*q for q in shares]
        inc=max(v/l for v,l in zip(direction,lanes))/p['capacidad']
        # Contraste retrospectivo del supuesto de crecimiento, independiente del escenario residencial.
        previous=r['imd'][-2]*(1+p['crecimiento']/100)
        # No se conoce la correspondencia de los sentidos del catálogo.
        catalog=list(map(int,r['lanes'].split('+'))) if r['lanes'] else []
        variants=[lanes]
        if catalog and catalog!=lanes:
            variants.extend([catalog,catalog[::-1]])
        ratios=[(background*p['punta']/100/sum(ls)+max(v/l for v,l in zip(direction,ls)))/p['capacidad'] for ls in variants]
        sections.append(dict(error_2024_pct=round(100*(previous/r['imd'][-1]-1),2),id=r['id'],via=r['via'],pk=r['pk'],imd_fondo=round(background),
            base=round(base,4),extra_h=round(extra,2),indice=round(base+inc,4),
            exceso_h=round(max(0,max(v-(1-base)*l*p['capacidad'] for v,l in zip(direction,lanes))),1),
            cuota_coche_limite_pct=round(min(100, max(0, (1-base)*p['coche']/inc)),2) if inc and base<1 else None,
            reparto_estimado=sum(v>0 for v in r['hora'])>1,
            catalogo=catalog or None, indice_min=round(min(ratios),4),indice_max=round(max(ratios),4),
            cambia_diagnostico=min(ratios)<1<=max(ratios),
            carriles=lanes,contrastar=bool(r['lanes'] and r['lanes']!='+'.join(r['osm']))))
    destinations=[dict(codigo=k[0],nombre=k[1],viajes_h=round(v,2),coches_h=round(v*p['coche']/100/p['ocupacion'],2),
                       tp_h=round(v*p['tp']/100,2)) for k,v in sorted(dest.items(),key=lambda x:-x[1]) if v>0]
    validation={}
    if sections:
        for i in range(1,7):
            err=[100*(r['imd'][i-1]/r['imd'][i]-1) for r in s['secciones'] if r['imd'][i] and r['imd'][i-1]]
            if err:
                validation[str(2018+i)]=round(sum(map(abs,err))/len(err),2)
    cam=read('empleo-cam.json')
    code="28079" if not z or z.startswith('79') else z
    employment={}
    if code in cam['municipios']:
        rec=cam['municipios'][code]
        employment=dict(municipio=rec['nombre'],ine=code,fuente=cam['fuente'],
                        nota="Centro de trabajo a 31/12 (suma aproximada de seis regímenes redondeados) y residencia a 01/01 siguiente. Ámbito municipal. La diferencia no mide desplazamientos.",
                        centro_url=cam['urls'][0],residencia_url=cam['urls'][1])
        for year,(work,home) in sorted(rec['serie'].items()):
            employment['centro_'+year]=work
            employment['residencia_'+str(int(year)+1)]=home
    districts=[z] if z else sorted(set(a for a,n in zip(targets,homes) if n))
    hourly=[r for a in districts for r in profile(a,p["dia_perfil"])]
    note=("Telefonía MITMA · viajes de todos los modos a otros distritos de Madrid, marzo 2025. "
          "Sin EMT indica viajes en pares sin expedición directa en esa hora según GTFS base dic 2026–dic 2027, "
          "sin excepciones. No implica falta de Metro o tren ni demanda capturable. Se omiten pares sin dato. "
          "El día cambia solo el perfil observado, no la proyección residencial.") if hourly else ""
    return dict(perfil_horario=hourly,nota_perfil=note,empleo=employment,mape_persistencia_pct=validation,parametros=p,totales=totals,ambitos=sites,secciones=sections,destinos=destinations,
                sin_destino_h=None if missing else round(max(0,peak-sum(dest.values())),2),origen=source,
                aviso=NOTICE+(" Sin asignación viaria para ZT84." if z else
                " Índices centrales con carriles OSM. Si discrepa el catálogo, los extremos ensayan ambas orientaciones. Sin catálogo no hay contraste. Se reutilizan rutas OSM fijas y el reparto por sentido del escenario completo."))
