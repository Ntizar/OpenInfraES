"""Revisión reproducible de estilos, fichas y geometrías con el visor real en Chromium.
Ejecutar desde la raíz con un servidor local como en scripts/probar_fichas.py.
No equivale a comprobar la disponibilidad de los servidores de terceros.
"""
import json
import os
import sys
from collections import Counter
from playwright.sync_api import sync_playwright

PRUEBA = """async id => {
  const c=CAPAS.find(x=>x.id===id);
  const fila={id,tipo:c.tipo,control:!!document.querySelector('[data-capa="'+id+'"]')};
  if(!fila.control)throw Error("falta control");
  if(!guia(c).includes('lectura'))throw Error("falta explicación");
  if(['tm','wms','xyz','ogc'].includes(c.tipo)){
    if(!bloqueLeyenda(c))throw Error("falta leyenda externa");
    return {...fila,modo:"servicio"};
  }
  const leer=async url=>{
    const r=await fetch(url);
    if(!r.ok)throw Error(url+" "+r.status);
    return r.json();
  };
  let fs=[];
  if(c.carpeta){
    const idx=await leer(c.carpeta+"/index.json");
    for(const parte of idx.partes){
      const url=c.carpeta+"/"+parte.fichero; const lote=parte.fichero.endsWith(".gz")?JSON.parse(await capasLocales.leerParte(await fetch(url))):await leer(url);
      if(lote.features.length!==parte.n)throw Error(parte.fichero);
      fs=fs.concat(lote.features);
    }
    if(fs.length!==idx.total)throw Error("índice incompleto");
  }else if(cartografia.provincias[id]) fs=JSON.parse(await cartografia.leer(c,VER_DATOS)).features;
  else fs=(await leer(c.fichero)).features;
  if(c.filtro)fs=fs.filter(c.filtro);
  if(c.soloTabla)return {...fila,modo:"tabla",n:fs.length};
  fila.sinGeometria=fs.filter(f=>!f.geometry?.coordinates?.length).length;
  fs=fs.filter(f=>f.geometry?.coordinates?.length);
  if(!fs.length)throw Error("sin geometrías");
  if(c.colorCampo==="clase_mapa")for(const f of fs)f.properties.clase_mapa=cartografia.clasificar(c,f.properties);
  lecturaMapa.tratar(c,fs);
  datos[id]=fs;
  const campo=c.tema?.campo || (c.colorPorEscala?c.escala.campo:c.etiquetaCampo||c.colorCampo);
  const colores=new Set();
  let vacias=0;
  for(const f of fs){
    if(!Object.values(f.properties||{}).some(v=>v!=null && v!==''))vacias++;
    const color=colorDe(c,f.properties);
    if(!CSS.supports("color",color))throw Error("color inválido "+color);
    colores.add(color);
    if(c.tipo!=="punto"&&objetoVector(c,false).style(f).fillColor!==color)throw Error("estilo");
  }
  const ley=bloqueLeyenda(c);
  if(!ley || ley.includes("undefined") || ley.includes("NaN"))throw Error("leyenda");
  if(c.tema && lecturaMapa.filas(c.tema,fs).reduce((a,x)=>a+x.n,0)!==fs.length)throw Error("suma leyenda");
  const muestra=fs.find(f=>f.properties && Object.keys(f.properties).length);
  abrirFicha(muestra.properties,c,mapa.getCenter());
  const panel=document.querySelector("#panel-dato");
  if(panel.hidden||!panel.querySelector(".pd-res")||!panel.querySelector(".pd-k"))throw Error("ficha sin atributos");
  document.querySelector("#panel-dato-x").click();
  INFO_CAPA=null;
  datos[id]=null;
  c.__claveLeyenda=null;
  return {...fila,n:fs.length,modo:c.tema?.valor?"derivado":campo?"valor":"ubicación",campo,colores:colores.size,vacias};
}"""


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        page = browser.new_page()
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        if os.getenv("LEAFLET_LOCAL"):
            page.route("**/leaflet.js", lambda r: r.fulfill(
                path=os.environ["LEAFLET_LOCAL"], content_type="application/javascript",
                headers={"access-control-allow-origin": "*"}))
        page.goto(os.getenv("OPENINFRA_URL", "http://127.0.0.1:8765/"), wait_until="domcontentloaded")
        page.wait_for_function("window.CATALOGO && typeof FUENTES !== 'undefined' && FUENTES")
        filas = []
        for cid in page.evaluate("CAPAS.map(c=>c.id)"):
            try:
                fila = page.evaluate(PRUEBA, cid)
                filas.append(fila)
                print(json.dumps(fila, ensure_ascii=False), flush=True)
            except Exception as e:
                errores.append(f"{cid} {e}")
                print(json.dumps(dict(id=cid, error=str(e))), flush=True)
                page.evaluate("id=>{datos[id]=null}",cid)
        print(Counter(f["modo"] for f in filas), file=sys.stderr)
        if errores:
            raise RuntimeError(errores)


if __name__ == "__main__":
    main()
