from base import *
order='od2018 od2004 etapas2018 etapas2004 enlaces2018 enlaces2004 parking ser tiques gtfs flota trenes dotacion2026 dotacion2025 dotacion2024 dotacion2023 dotacion2022 velocidad calidad empleo alumnos colegios hospitales actividad espera viviendas emvs bici'.split()
index=[]
for k in order:
    d=json.loads((OUT/(k+'.json')).read_bytes())
    index.append(dict(id=k,titulo=d['titulo'],campos=d['campos'],registros=len(d['filas'])))
(OUT/'indice.json').write_text(json.dumps(index,ensure_ascii=False,indent=1),encoding='utf8')
print(len(index),sum(t['registros'] for t in index))
