from base import *
links=[
 "https://losberrocales.es/proyecto-berrocales/",
 "https://madridcrece.madrid.es/autorizado-ejecucion-simultanea-etapa-1-de-valdecarros/",
 "https://es.linkedin.com/posts/los-ahijones_losahijones-madrid-vivienda-activity-7538162148359753728-U-Ig",
 "https://loscerros.es/wp-content/uploads/2026/10/261005-REV-Entrevista-gerente-Nuevo-Sureste-1.pdf#page=1",
 "https://www.comunidad.madrid/sites/default/files/aud/transportes/38_comprimido.pdf#page=4",
 "https://www.renfe.com/es/es/cercanias/cercanias-madrid/rodajes/unidad-465",
 "https://www.renfe.com/es/es/cercanias/cercanias-madrid/rodajes/unidad-446",
 "https://www.comunidad.madrid/hospital/henares/noticia/hospital-publico-henares-reconoce-labor-profesionales-su-18o-aniversario"
]
def ficha(key,title,fields,note,data):
    refs=sorted(set(row[-1] for row in data))
    d=dict(id=key,titulo=title,campos=fields+['Fuente'],nota=note,fuentes=[dict(url=links[i]) for i in refs],
           filas=[r[:-1]+[refs.index(r[-1])+1] for r in data])
    (OUT/(key+'.json')).write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
ficha('viviendas','Sureste · hitos residenciales',['Ámbito','Fecha','Estado','Hito','Viviendas'],
      'Corte del 28/12/2026. Hitos de las juntas y el Ayuntamiento. No sumar etapas con entregas. Sin calendario completo de ocupación.',
      [['Berrocales','2026','Entregadas','Primeras entregas',110,0],
       ['Berrocales','2026','En obras','Más de 2.500 en construcción',None,0],
       ['Los Ahijones','2027 S2','Previsión','Primeros residentes',None,2],
       ['Los Cerros','2028 T1','Previsión','Primeras entregas',None,3],
       ['Valdecarros','2026-10-05','Autorización','Etapa 1 · simultaneidad de urbanización y edificación',2500,1]])
ficha('trenes','Capacidad ferroviaria de referencia',['Red','Serie','Composición o rango','Asientos','Plazas totales'],
      'Fichas técnicas de la Comunidad de Madrid y Renfe. Valores de referencia, sin asignar a circulaciones concretas.',
      [['Metro','7000','6 coches',178,1094,4],['Cercanías','Civia','Extremo inferior de la familia',126,414,5],
       ['Cercanías','Civia','Extremo superior de la familia',277,997,5],['Cercanías','446','Más de 700 plazas',None,None,6]])
ficha('actividad','Actividad hospitalaria · Henares',['Centro','Año','Consultas externas','Urgencias','Ingresos'],
      'Balance oficial de actividad del Hospital Universitario del Henares. No sumar actos para obtener viajeros únicos.',
      [['Hospital Universitario del Henares',2025,281426,127430,15918,7]])
