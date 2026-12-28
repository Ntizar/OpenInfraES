from pathlib import Path
import base64
from paquetes import verificar
def portable(nombre):
    html=Path(nombre+'.html').read_text()
    verificar(nombre,html)
    return html.replace('<script src="../../seguridad.js"></script>','<script>'+Path("../../seguridad.js").read_text()+'</script>').replace('<link rel="stylesheet" href="../estudios.css"><script defer src="../estudios.js"></script>', '')
p=portable('series').replace('href="observatorio.html"','href="#" onclick="parent.postMessage(\'escenarios\',\'*\');return false"')
o=portable('observatorio').replace('href="series.html"','href="#" onclick="parent.postMessage(\'series\',\'*\');return false"')
out='''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OpenInfraES · Observatorio de transporte</title><style>body{background:#07101b;margin:0}iframe{position:fixed;inset:0;width:100%%;height:100%%;border:none}</style><iframe title="Observatorio"></iframe><script>
const pages={series:"%s",escenarios:"%s"},frame=document.querySelector("iframe")
function view(k){frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob(pages[k]),c=>c.charCodeAt(0)))}
onmessage=e=>{if(e.source===frame.contentWindow&&['series','escenarios'].includes(e.data))view(e.data)}
view('series')</script></html>'''%tuple(base64.b64encode(x.encode()).decode() for x in [p,o])
Path('OpenInfraES-Series.html').write_text(out)
