#!/usr/bin/env python3
"""Informe de condicionantes de un punto — superficie de producto (HTML, sin LLM).

Lee es.punto.resumen del MCP (55 capas de emplazamiento), EXCLUYE toda capa con licencia
distinta de «si» y pinta un HTML autocontenido con cita y edad por línea y un bloque
explícito de «lo que no cubre».

Uso:
    python scripts/informe_condicionantes.py --lat 41.3446 --lon -0.6682 --radio 1.5 \
        --nombre "FV rural · Belchite (Zaragoza)" --slug 01_fv_belchite --out informes
"""
import json
import sys
import time
import argparse
import html as _H
from datetime import datetime, timezone
from pathlib import Path

esc = _H.escape

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / 'scripts'))
import mcp_openinfra as m  # noqa: E402

# --- cómo se lee cada condicionante (texto para un técnico, sin prometer más de lo que cubre)
RULES = {
    'red-natura': ('Protección · Red Natura 2000', 'Espacio de la Red Natura 2000 (LIC o ZEPA). Si el punto cae dentro o el proyecto puede afectarle, hay que valorar repercusiones antes de seguir.'),
    'espacios-protegidos': ('Protección · espacio natural', 'Espacio natural protegido inscrito en el Inventario de la Red de Áreas Protegidas.'),
    'humedales': ('Protección · humedal', 'Humedal del Inventario Español de Zonas Húmedas; régimen de protección propio.'),
    'dpmt': ('Protección · Dominio Público Marítimo-Terrestre', 'Franja de DPMT y servidumbre de protección.'),
    'fallas-qafi': ('Riesgo · falla activa (QAFI v4)', 'Traza de falla con actividad cuaternaria según el catálogo QAFI del IGME. A escala 1:1.000.000: indica dónde mirar, no sustituye un estudio geotécnico.'),
    'sismos': ('Riesgo · sismicidad', 'Zona de intensidad sísmica registrada (IGN).'),
    'incendios-effis': ('Riesgo · incendio histórico (EFFIS)', 'Polígono de superficie quemada del registro EFFIS (Copernicus). Es incendio observado por satélite, no la zonificación legal de riesgo de la comunidad autónoma.'),
    'movimientos-terreno': ('Riesgo · movimientos del terreno', 'Registro de movimientos del terreno del IGME.'),
    'aemet-zonas': ('Riesgo · avisos AEMET', 'Zona de aviso meteorológico de AEMET; define el umbral de alertas por fenómenos adversos.'),
    'alertas-gdacs': ('Riesgo · eventos históricos (GDACS)', 'Evento adverso registrado por GDACS cerca del punto.'),
    'arcillas-expansivas-1m': ('Geotecnia · arcillas expansivas', 'Suelo con peligrosidad por arcillas expansivas según el IGME (0-4). Orientativo a 1:1.000.000: la geotecnia del solar se confirma con catas.'),
    'karst-1m': ('Geotecnia · karst', 'Terreno con intensidad de karstificación según el IGME.'),
    'geologia-1m': ('Geotecnia · litología', 'Unidad litológica del Mapa Geológico 1:1.000.000 del IGME.'),
    'permeabilidad-1m': ('Geotecnia · permeabilidad', 'Clase de permeabilidad del terreno (IGME).'),
    'suelos-espana': ('Geotecnia · tipos de suelo', 'Unidad de suelo del mapa de suelos de España (IGN).'),
    'miteco-agua-zi-arpsi': ('Agua · inundación (ARPSI)', 'Área de riesgo potencial significativo de inundación declarada por el MITECO.'),
    'miteco-agua-zi-laminas-q50': ('Agua · inundación T=50 años', 'Zona inundable con periodo de retorno de 50 años según el MITECO.'),
    'miteco-agua-zi-dana-dph-propuesto': ('Agua · DANA / dominio público hidráulico propuesto', 'Zona afectada por DANA o dominio público hidráulico propuesto (MITECO).'),
    'demarcaciones': ('Agua · demarcación hidrográfica', 'Demarcación hidrográfica competente para el informe, la autorización de vertido y la expropiación.'),
    'embalses': ('Agua · embalse', 'Embalse inventariado (MITECO).'),
    'presas': ('Agua · presa', 'Presa inventariada; posibles afecciones a la zona de servidumbre.'),
    'edar': ('Agua · EDAR', 'Estación depuradora de aguas residuales.'),
    'etap': ('Agua · ETAP', 'Estación de tratamiento de agua potable.'),
    'desaladoras': ('Agua · desaladora', 'Planta desaladora.'),
    'aforos': ('Agua · estación de aforo', 'Estación de aforo del SAIH-ROEA; mide caudales reales del cauce.'),
    'rios': ('Agua · cauce modelado (GloFAS)', 'Trazado de cauce modelado por GloFAS; cifra indicativa de caudal.'),
    'rios-mtn': ('Agua · río (IGN, cartografía oficial)', 'Trazado de río del Mapa Topográfico Nacional.'),
    'masas-subterraneas': ('Agua · masa de agua subterránea', 'Masa de agua subterránea declarada; puede afectar a vertidos, sondeos y extracciones.'),
    'patrimonio-ign': ('Patrimonio · bien cultural', 'Bien cultural inventariado (IGN). Si está a menos de 50 m, mira si es BIC o yacimiento arqueológico: la cautela arqueológica puede ser general.'),
    'ciudad-mineria': ('Patrimonio · minería histórica', 'Sección minera histórica inventariada.'),
    'l400': ('Red eléctrica · linea 400 kV', 'Trazado de línea de 400 kV (OpenStreetMap). La distancia a la línea no dice si hay capacidad de evacuación: eso depende del nodo de la red y no se evalúa aquí.'),
    'l220': ('Red eléctrica · linea 220 kV', 'Trazado de línea de 220 kV (OpenStreetMap).'),
    'interelec': ('Red eléctrica · interconexión', 'Interconexión eléctrica.'),
    'eolicos': ('Red eléctrica · parque eólico existente', 'Parque eólico ya construido en el entorno.'),
    'solares': ('Red eléctrica · planta solar existente', 'Planta solar ya construida en el entorno.'),
    'gasoductos': ('Infraestructura · gasoducto', 'Trazado de gasoducto; zona de expropiación y servidumbre.'),
    'conducciones-combustible': ('Infraestructura · conducción de combustible', 'Conducción de hidrocarburos inventariada.'),
    'regas': ('Infraestructura · regasificación', 'Planta de regasificación.'),
    'gasalm': ('Infraestructura · almacenamiento de gas', 'Almacenamiento de gas.'),
    'refinerias': ('Infraestructura · refinería', 'Refinería.'),
    'h2red': ('Infraestructura · hidrógeno', 'Infraestructura de hidrógeno (red o planta).'),
    'puentes-rce': ('Transporte · puente de la RCE', 'Puente o viaducto de la Red de Carreteras del Estado.'),
    'trafico-imd': ('Transporte · IMD', 'Intensidad media diaria de tráfico de la red del Estado: sirve para accesos y para el estudio acústico.'),
    'peajes': ('Transporte · peaje', 'Peaje existente.'),
    'nap-lineas-cercanias': ('Transporte · cercanías', 'Línea de cercanías del NAP.'),
    'nap-lineas-metro': ('Transporte · metro', 'Línea de metro del NAP.'),
    'sanidad-ign': ('Servicios · sanidad', 'Hospital o centro de salud: áreas de sensibilidad acústica y de recarga.'),
    'dgt-electrolineras': ('Servicios · recarga eléctrica', 'Punto de recarga eléctrica abierto al público.'),
    'carburantes': ('Servicios · carburante', 'Estación de servicio; posible afección por olores y servidumbre.'),
    'ciudad-logistica': ('Servicios · nodo logístico', 'Nodo logístico inventariado.'),
}

ORDEN = [
    'Protección', 'Riesgo', 'Agua', 'Patrimonio', 'Red eléctrica', 'Geotecnia', 'Infraestructura',
    'Transporte', 'Servicios',
]
PESO = {k: i for i, k in enumerate(ORDEN)}


def filtrar_por_licencia(capas, frescura):
    """Devuelve (vistas, excluidas). Solo pasa la capa cuya licencia evaluada es «si».

    El MCP sirve las 12 capas de licencia «no» porque el visor y el chat son informativos
    (decisión del 21/12/2026, documentada en _exigible). El informe se vende: aquí no pasan.
    """
    vistas, excluidas = [], []
    for c in capas:
        f = frescura.get(c['capa']) or {}
        est = f.get('licencia_estado')
        if est and est != 'si':
            excluidas.append((c['capa'], f.get('licencia')))
            continue
        vistas.append((c, f))
    return vistas, excluidas


def fmt_dist(d):
    if d is None:
        return '—'
    if d <= 0.0005:
        return 'dentro'
    if d < 1:
        return '%.0f m' % (d * 1000)
    return '%.1f km' % d


def bloque_no_cubierto():
    capas = json.load(open(REPO / 'datos/catalogo.json'))['capas']
    inn = sorted(k for k in capas if k.startswith('inundacion-'))
    sin_punto = [k for k in inn if capas[k].get('features') is None]
    filas = [
        ('Inundabilidad fluvial (T=10, 50, 100 y 500) y costera',
         'Hay %d capas en el catálogo y las %d sin geometría consultable (son WMS / imagen, no geometría). '
         'No se puede responder «¿está su parcela en zona inundable?» por punto. Pregunta al SNCZI / organismo de cuenca.'
         % (len(inn), len(sin_punto))),
        ('Catastro parcelario', 'No hay capa de parceles. Sin referencia catastral no se dice qué finca está afectada.'),
        ('Vías pecuarias', 'No hay capa. En suelo rústico suele ser el primer condicionante a revisar con el GIF de la CCAA.'),
        ('Servidumbres aeronáuticas', 'No hay capa. Se consulta a AESA / ENAIRE y al planeamiento.'),
        ('Qué hay conectado a la red y capacidad de evacuación', 'Las capas de generación e interconexión de REE tienen licencia de no reutilización: se han excluido del informe. La capacidad de un nudo solo la publica REE y cotiza a parte.'),
        ('Planeamiento urbanístico', 'No hay capa. La clasificación del suelo y la normativa municipal la da el ayuntamiento.'),
        ('Fauna, vegetación, arqueología y geotecnia de campo', 'Requiere trabajo de campo y expediente. Este informe no sustituye una EIA ni una prospección.'),
    ]
    out = []
    for t, txt in filas:
        out.append('<tr><td><strong>%s</strong></td><td>%s</td></tr>' % (t, txt))
    return '\n'.join(out)


CSS = """
:root{--ink:#16181d;--mut:#5c6472;--line:#e2e5ea;--bg:#fff;--soft:#f6f7f9;--warn:#b4520a;--ok:#1c6b46}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:960px;margin:0 auto;padding:40px 28px 64px}
.head{border-bottom:2px solid var(--ink);padding-bottom:14px;margin-bottom:8px}
.badge{display:inline-block;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--warn);border:1px solid var(--warn);border-radius:2px;padding:2px 7px;margin-bottom:10px}
h1{font-size:27px;line-height:1.15;margin:0 0 6px;letter-spacing:-.01em}
.sub{color:var(--mut);font-size:14px}
.ficha{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--line);border:1px solid var(--line);margin:22px 0 6px}
.ficha div{background:var(--bg);padding:11px 12px}
.ficha .k{font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--mut)}
.ficha .v{font-size:17px;font-weight:600;margin-top:2px}
h2{font-size:12px;letter-spacing:.13em;text-transform:uppercase;margin:36px 0 12px;padding-bottom:7px;border-bottom:1px solid var(--line)}
.card{border:1px solid var(--line);border-left:3px solid var(--ink);padding:13px 15px;margin-bottom:9px;page-break-inside:avoid}
.card.p0{border-left-color:#b3261e}.card.p1{border-left-color:#b4520a}.card.p2{border-left-color:#1c6b46}
.card .t{font-weight:600;font-size:15px}
.card .w{color:var(--ink);margin:3px 0 8px}
.card .cite{font-size:12px;color:var(--mut);line-height:1.45}
.pill{display:inline-block;font-size:11px;border:1px solid var(--line);background:var(--soft);border-radius:99px;padding:1px 8px;margin:0 4px 3px 0;color:var(--mut)}
table{width:100%;border-collapse:collapse;font-size:12.5px}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
.cite a,.cite{overflow-wrap:anywhere;word-break:break-word}
@media (max-width:640px){.ficha{grid-template-columns:repeat(2,1fr)}.wrap{padding:24px 16px 48px}h1{font-size:23px}}
th{text-align:left;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--mut);font-weight:600;border-bottom:1px solid var(--ink);padding:7px 8px}
td{padding:8px;border-bottom:1px solid var(--line);vertical-align:top}
td.c{text-align:center}
.edad{font-variant-numeric:tabular-nums}
.old{color:var(--warn)}
.gap{background:var(--soft);border:1px solid var(--line);padding:4px 14px 14px;margin-top:10px}
.gap table{font-size:12.5px}
.gap td{border-bottom:1px solid #e8ebef}
.note{font-size:12.5px;color:var(--mut);margin-top:10px}
.foot{margin-top:40px;border-top:1px solid var(--line);padding-top:14px;font-size:11.5px;color:var(--mut)}
@media print{body{font-size:11px}.wrap{padding:0}.ficha{grid-template-columns:repeat(4,1fr)}h2{margin-top:18px}.card{padding:8px 10px}}
"""


def genera(nombre, lat, lon, radio_km, etiqueta, out=None, indexable=False):
    t0 = time.time()
    r = m.t_punto_resumen({'lat': lat, 'lon': lon, 'radio_km': radio_km, 'limite': 40, 'por_capa': 3})
    dt = time.time() - t0
    sd = r['structuredData']
    meta = r['meta']
    fres = {f['capa']: f for f in meta.get('frescura', [])}
    capas = sd['capas']
    fecha = datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M UTC')

    # 1) fuera las capas con licencia no reutilizable (superficie del producto)
    vistas, excluidas = filtrar_por_licencia(capas, fres)

    # 2) ordenar por grupo y calcular línea de cita
    def orden(item):
        c, f = item
        et = c.get('etiqueta') or ''
        for k, (tit, _) in RULES.items():
            if k == c['capa']:
                et = tit
                break
        return (PESO.get(et.split(' · ')[0], 99), -c.get('n', 0))

    vistas.sort(key=orden)

    cards = []
    filas = []
    for c, f in vistas:
        cid = c['capa']
        tit, porq = RULES.get(cid, (c.get('etiqueta'), 'Capa del catálogo de emplazamiento.'))
        grupo = tit.split(' · ')[0]
        # hallazgo
        objs = c.get('objetos') or []
        nombres = [o.get('nombre') for o in objs if o.get('nombre')]
        dmin = min([o.get('distancia_km') or 0 for o in objs], default=0)
        det = c.get('n', 0)
        texto = '%s: %s' % (det, '; '.join(nombres[:3]) if nombres else 'sin nombre en el registro')
        if cid == 'incendios-effis' and nombres:
            try:
                if '_effis_idx' not in globals():
                    fe = json.load(open(REPO / 'datos/incendios_effis.geojson'))['features']
                    globals()['_effis_idx'] = {str(f['properties'].get('id')): f['properties'] for f in fe}
                idx = globals()['_effis_idx']
                partes = []
                for nm in nombres[:3]:
                    pp = idx.get(str(nm))
                    if pp:
                        ha = pp.get('hectareas')
                        partes.append('incendio del %s, %s ha, %s (%s)' % (
                            pp.get('fecha'), ('%.1f' % ha) if isinstance(ha, (int, float)) else 'sin ha',
                            pp.get('municipio') or 'sin municipio', pp.get('provincia') or ''))
                if partes:
                    texto = '%s: %s' % (det, '; '.join(partes))
            except Exception:
                pass
        afeccion = 'dentro / ' + fmt_dist(dmin) if dmin <= 0.0005 else fmt_dist(dmin)

        edad = f.get('edad_dias')
        lic = f.get('licencia') or 'sin declarar'
        url = f.get('url') or ''
        fecha_dato = f.get('fecha_dato') or f.get('fecha_descarga') or 'sin fecha'
        org = f.get('organismo') or ''
        if edad is None:
            edad_txt = 'sin fecha'
            edad_html = '<span class="edad old">sin fecha declarada</span>'
            aviso = ' <span class="pill">sin edad declarada</span>'
        else:
            venc = edad > 180
            edad_txt = '%d d' % edad
            edad_html = '<span class="edad%s">%d d</span>' % (' old' if venc else '', edad)
            aviso = ' <span class="pill">dato viejo</span>' if venc else ''

        prio = 'p0' if grupo in ('Protección', 'Riesgo') and dmin <= 0.0005 else ('p1' if grupo in ('Protección', 'Riesgo', 'Patrimonio') else 'p2')
        if cid in ('red-natura', 'espacios-protegidos', 'humedales', 'dpmt'):
            prio = 'p0'
        if cid in ('fallas-qafi', 'incendios-effis'):
            prio = 'p0' if dmin <= 1 else 'p1'

        cards.append(
            '<div class="card %s"><div class="t">%s</div><div class="w">%s. %s%s</div>'
            '<div class="cite">%s · %s · <a href="%s">%s</a> · licencia %s · dato de %s, %s</div></div>'
            % (prio, esc(tit), esc(texto), porq, aviso, esc(org), esc(f.get('titulo') or cid), url, esc(url[:78]), esc(lic), fecha_dato, edad_txt)
        )
        filas.append(
            '<tr><td><strong>%s</strong></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class="c" title="%s · %s">%s</td></tr>'
            % (esc(tit.split(' · ')[-1]), esc(texto), afeccion, esc(org), esc(lic.split(' · ')[0]), fecha_dato, cid, edad_txt, edad_html)
        )

    consultadas = sd.get('capas_consultadas')
    con_dato = sd.get('capas_con_algo')
    sin_dato = (consultadas or 0) - (con_dato or 0)

    # fuentes únicas
    fuentes = []
    for c, f in vistas:
        fuentes.append(
            '<tr><td class="c">%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class="c">%s</td></tr>'
            % (c['capa'], f.get('organismo') or '', f.get('titulo') or '',
               '<a href="%s">enlace</a>' % f.get('url') if f.get('url') else '—',
               esc(f.get('licencia') or ''), f.get('fecha_dato') or f.get('fecha_descarga') or 'sin fecha'))

    html = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="%(robots)s">
<title>Informe de condicionantes · %(etq)s</title>
<style>%(css)s</style></head><body><div class="wrap">
<div class="head">
  <div class="badge">Muestra de prototipo · no es un documento oficial</div>
  <h1>Informe de condicionantes del emplazamiento</h1>
  <div class="sub">%(etq)s · punto %(lat)s, %(lon)s · radio %(radio)s km · %(fecha)s</div>
</div>
<div class="ficha">
  <div><div class="k">Capas de emplazamiento</div><div class="v">%(consultadas)s</div></div>
  <div><div class="k">Con algún dato en el radio</div><div class="v">%(con_dato)s</div></div>
  <div><div class="k">Objetos devueltos</div><div class="v">%(objetos)s</div></div>
  <div><div class="k">Tiempo de consulta</div><div class="v">%(ms)s ms</div></div>
</div>
<p class="note">Se han consultado <strong>%(consultadas)s capas</strong> de emplazamiento y %(con_dato)s tienen algo que decir del punto. En <strong>%(sin_dato)s</strong> el catálogo no tiene registro en el radio (tampoco lo tiene fuera). Se han excluido por licencia %(nex)s capas.</p>

<h2>1. Lo que pesa</h2>
%(cards)s

<h2>2. Condicionantes con su cita</h2>
<div class="tw"><table>
<thead><tr><th>Condicionante</th><th>Qué hay</th><th>Afección</th><th>Fuente</th><th>Licencia</th><th>Dato</th><th>Edad</th></tr></thead>
<tbody>
%(filas)s
</tbody></table></div>
<p class="note">Distancias en línea recta al punto. En polígonos, «dentro» significa que el punto cae en el polígono. Las escalas geológicas y de suelos son 1:1.000.000: orientativas.</p>

<h2>3. Lo que este informe no cubre</h2>
<div class="gap"><div class="tw"><table><tbody>
%(gap)s
</tbody></table></div></div>

<h2>4. Cómo leerlo y límites</h2>
<p class="note"><strong>Qué es:</strong> un inventario con cita de los datos territoriales públicos que el catálogo de OpenInfraES puede consultar por punto, en un radio de %(radio)s km, en la fecha de consulta.<br>
<strong>Qué no es:</strong> no es un informe oficial, no está firmado por técnico competente, no es una evaluación ambiental (ni EIA ni consulta previa) y no sustituye al planeamiento urbanístico ni a las consultas a los organismos. Sirve para saber qué preguntar y a quién, no para acreditar.<br>
<strong>Edad:</strong> cada línea lleva la fecha del dato y su edad en días. Un dato de más de 180 días aparece marcado: la norma que lo regula puede haber cambiado desde entonces.<br>
<strong>Licencias:</strong> se han excluido las capas cuyo organismo prohíbe la reutilización. Las que están sin evaluar salen con el aviso.</p>

<h2>5. Fuentes</h2>
<div class="tw"><table>
<thead><tr><th>Id</th><th>Organismo</th><th>Producto</th><th>Enlace</th><th>Licencia</th><th>Dato</th></tr></thead>
<tbody>%(fuentes)s</tbody></table></div>

<div class="foot">
Generado con OpenInfraES desde es.punto.resumen del MCP (v1, 55 capas de emplazamiento) el %(fecha)s.
Punto pedido: %(lat)s, %(lon)s · radio %(radio)s km · latencia %(ms)s ms.<br>
%(disclaimer)s
</div>
</div></body></html>"""

    html = html % dict(
        robots=('index,follow' if indexable else 'noindex,follow'), etq=etiqueta, lat=lat, lon=lon, radio=radio_km, fecha=fecha, css=CSS,
        consultadas=consultadas, con_dato=con_dato, objetos=sd.get('objetos'),
        ms=meta.get('latencyMs') or int(dt * 1000), sin_dato=sin_dato, nex=len(excluidas),
        cards='\n'.join(cards), filas='\n'.join(filas), gap=bloque_no_cubierto(),
        fuentes='\n'.join(fuentes),
        disclaimer='<strong>Prototipo de muestra.</strong> No apto para uso comercial ni para presentar ante administración. Los datos son de los organismos citados y conservan su licencia.',
    )
    destino = Path(out) if out else REPO / 'informes'
    destino.mkdir(parents=True, exist_ok=True)
    p = destino / (nombre + '.html')
    p.write_text(html, encoding='utf-8')
    return p, dict(t=round(dt, 2), objetos=sd.get('objetos'), capas=con_dato, consultadas=consultadas,
                   excluidas=excluidas, ms=meta.get('latencyMs'))


CASOS = [
    ('01_fv_belchite', 41.3446, -0.6682, 1.5, 'FV rural · Belchite (Zaragoza)'),
    ('02_urbano_medina', 41.3083, -4.9158, 1.0, 'Urbano · Medina del Campo (Valladolid)'),
    ('03_evacuacion_caceres', 39.3685, -5.4443, 2.0, 'Evacuación · norte de Cáceres (línea 400 kV)'),
]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Informe de condicionantes de un punto (HTML)')
    ap.add_argument('--lat', type=float)
    ap.add_argument('--lon', type=float)
    ap.add_argument('--radio', type=float, default=1.0)
    ap.add_argument('--nombre', default='Punto')
    ap.add_argument('--slug', default='punto')
    ap.add_argument('--out', default=str(REPO / 'informes'))
    ap.add_argument('--indexable', action='store_true')
    ap.add_argument('--casos', action='store_true', help='genera los tres casos de muestra')
    a = ap.parse_args()
    if a.casos:
        for nombre, la, lo, ra, etq in CASOS:
            p, info = genera(nombre, la, lo, ra, etq, out=a.out, indexable=a.indexable)
            print(nombre, p, json.dumps(info, ensure_ascii=False))
    else:
        if a.lat is None or a.lon is None:
            ap.error('pasa --lat y --lon, o --casos para los tres de muestra')
        p, info = genera(a.slug, a.lat, a.lon, a.radio, a.nombre, out=a.out, indexable=a.indexable)
        print(a.slug, p, json.dumps(info, ensure_ascii=False))
