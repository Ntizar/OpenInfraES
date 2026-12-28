from base import *
from collections import Counter
import shapely
from pyproj import Transformer
lim=json.loads((I/'zt84').read_bytes())['features']
polys=[shapely.make_valid(shapely.geometry.shape(f['geometry'])) for f in lim]
tree=shapely.STRtree(polys)
def zone(p):
    matches=tree.query(p,predicate='within')
    return str(lim[matches[0]]['properties']['CD_ZT84']) if len(matches)==1 else ''

def build():
    tr=Transformer.from_crs(25830,4326,always_xy=True)
    for k,f in [('colegios','centros_educativos'),('hospitales','centros_servicios_establecimientos_sanitarios')]:
        data={}
        for r in rows(f):
            if k=='colegios':
                if r[29]!='ALTA':continue
                info=[r[16],r[4],' '.join(r[1].split()),r[0]]
                xy=r[27:29]
            else:
                if not r[1].startswith('Hospital'):continue
                info=[r[5],r[1],' '.join(r[6:9]),r[0]]
                xy=r[11:13]
            try:
                x,y=tr.transform(*map(float,xy))
                if not (-4.65<x<-3 and 39.8<y<41.2):x=y=None
            except ValueError:x=y=None
            z=zone(shapely.Point(x,y)) if x else ''
            data[r[0]]=[z,*info,round(x,6) if x else None,round(y,6) if y else None]
        publish(k,'Centros educativos en alta' if k=='colegios' else 'Hospitales registrados por zona',
            ['ZT84','Municipio','Tipo','Centro' if k=='colegios' else 'Dirección','Registro','Longitud','Latitud'],sorted(data.values()),
            'Comunidad de Madrid · registro por código. Coordenadas UTM 30N transformadas. Sin zona si falta localización fiable. No mide afluencia.',[f,'zt84'])
    f='lista_espera_consultas_externas_por_hospitales'
    publish('espera','Consultas externas · lista de espera',['Año','Indicador','Pacientes'],
        sorted([[r[0],r[1],int(r[6])] for r in rows(f) if r[5]=='Pacientes' and r[6].isdigit()],reverse=True),
        'Comunidad de Madrid. Pacientes en espera, no consultas realizadas ni viajes diarios.',[f])
    for key,f in [('empleo','afiliados_por_ubicacion_y_rama'),('alumnos','alumnos_no_universitarios_por_tipo_y_regimen')]:
        data=[]
        for r in rows(f):
            if r[1]!='Municipios' or r[4]!='Total' or (key=='alumnos' and r[5]!='Total'):continue
            val=r[-3]
            data.append([r[0],r[3],'28'+r[2][:3],int(val) if val.isdigit() else None,r[-1]])
        publish(key,'Afiliación por centro de trabajo' if key=='empleo' else 'Alumnado no universitario',
                ['Año','Municipio','INE','Afiliaciones' if key=='empleo' else 'Alumnos','Estado'],sorted(data,reverse=True),
                'Comunidad de Madrid. Escala municipal, sin reparto artificial por distritos. '+('Afiliaciones a 31 de diciembre por ubicación del trabajo.' if key=='empleo' else 'Año final del curso. Total publicado de regímenes.'),[f])
    f='dump218228_25'
    c=Counter()
    for r in list(rows(f,','))[1:]:
        c['79'+r[3].zfill(2),r[4],r[7],r[8],r[10].split(' ',1)[-1]]+=int(r[-1])
    publish('ser','SER · plazas por calle, barrio y tipo',['ZT84','Distrito','Barrio','Calle','Tipo','Plazas'],
        ([*k,v] for k,v in sorted(c.items())),'Ayuntamiento de Madrid. Inventario a 30/11/2026, sin ocupación observada.',[f])
    f='dump300526_1'
    publish('emvs','Viviendas construidas y rehabilitadas por EMVS',['ZT84','Año','Distrito','Actuación','Viviendas'],
        sorted([['79'+r[2].zfill(2) if r[2].isdigit() and 1<=int(r[2])<=21 else '',r[4],r[3],r[5],int(r[1])] for r in list(rows(f,','))[1:]],reverse=True),
        'Ayuntamiento de Madrid. Histórico de actuaciones EMVS. Las rehabilitaciones no son vivienda nueva.',[f])
if __name__=='__main__':build()
