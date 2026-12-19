// Solo se importa al desplegar la ficha. Las promesas se comparten entre consultas.
const cargas = new Map();
function cargar(nombre,version) {
  const ruta="indice/"+nombre+".json?v="+encodeURIComponent(version);
  if (!cargas.has(ruta)) cargas.set(ruta,fetch(ruta).then(r=>{
    if(!r.ok) throw Error(r.status);
    return r.json();
  }).catch(e=>{cargas.delete(ruta);throw e}));
  return cargas.get(ruta);
}
const nodo=(tag,texto,clase="")=>Object.assign(document.createElement(tag),{textContent:texto,className:clase});
const numero=v=>Number.isFinite(v)?v.toLocaleString("es-ES",{maximumFractionDigits:2}):"Sin dato";
function fuente(url,titulo) {
  const a=nodo("a",titulo+" ↗");
  if(/^https?:\/\//i.test(url)) Object.assign(a,{href:url,target:"_blank",rel:"noopener"});
  return a;
}
function fila(nombre,valor){
  const div=nodo("div","","pd-k");
  div.append(nombre,nodo("span",valor));
  return div;
}
function energia(codigo,version) {
  const caja=nodo("details","");
  caja.append(nodo("summary","Certificación energética · fichero 2026"));
  const salida=nodo("div","");
  caja.append(salida);
  caja.ontoggle=async()=>{
    if(!caja.open) return;
    salida.textContent="Cargando…";
    try {
      const datos=await cargar("cee",version), g=datos.grupos[codigo];
      if(!caja.isConnected) return;
      salida.textContent=g?numero(g.registros)+" registros":"Sin registros asignados a este municipio";
      if(g) for(const [k,n] of [["consumo","Consumo"],["emisiones","Emisiones"]]){
        salida.append(nodo("div",n,"pd-sec"));
        for(const letra of [..."ABCDEFG","sin_dato"])
          salida.append(fila(nodo("span",letra==="sin_dato"?"Sin letra":letra),numero(g[k][letra]??0)));
      }
      salida.append(nodo("p",datos.aviso,"pd-nota"),fuente(datos.fuente,"Comunidad de Madrid"));
      caja.ontoggle=null;
    } catch {salida.textContent="Cierra y abre para reintentar."}
  };
  return caja;
}
function catastro(codigo,version){
  const bloque=nodo("details","");
  const salida=nodo("div","");
  bloque.append(nodo("summary","Catastro · edificios, parcelas y direcciones"),salida);
  bloque.ontoggle=async()=>{
    if(!bloque.open) return;
    salida.textContent="Buscando descargas…";
    try {
      const ficha=(await cargar("catastro",version)).madrid[codigo];
      if(!bloque.isConnected) return;
      salida.textContent="INE "+codigo+" · Catastro "+ficha.codigo_catastro;
      for(const tipo of ["edificios","parcelas","direcciones"]){
        const p=nodo("p","");
        p.append(fuente(ficha[tipo],"ZIP · "+tipo));
        salida.append(p);
      }
      salida.append(fuente("https://www.catastro.hacienda.gob.es/webinspire/index.html","Catastro INSPIRE"));
      bloque.ontoggle=null;
    } catch {salida.textContent="Cierra y abre para reintentar."}
  };
  return bloque;
}
export async function mostrar(caja,nivel,codigo,version){
  const {niveles,grupos,fecha}=await cargar("territorios",version);
  function ver(tipo,id){
    if(!caja.isConnected) return;
    const {filas,campos}=niveles[tipo], row=filas[id];
    if(!row){caja.textContent="Sin ficha para este código.";return}
    const [nombre,ref,...valores]=row;
    const keys=Object.keys(campos);
    const nav=nodo("select","");
    nav.setAttribute("aria-label","Consultar otro territorio");
    const opcion=(t,c)=>nav.add(new Option(t+" · "+niveles[t].filas[c][0],t+"/"+c));
    if(tipo!=="municipio") opcion("municipio","28079");
    if(tipo==="barrio") opcion("distrito",id.slice(0,2));
    opcion(tipo,id);
    if(tipo==="municipio"&&id==="28079")
      for(const d of Object.keys(niveles.distrito.filas).sort()) opcion("distrito",d);
    if(tipo==="distrito")
      for(const b of Object.keys(niveles.barrio.filas).sort()) if(b.startsWith(id)) opcion("barrio",b);
    nav.value=tipo+"/"+id;
    nav.onchange=()=>{ver(...nav.value.split("/"));caja.querySelector("select")?.focus({preventScroll:true})};
    caja.replaceChildren(nodo("strong",nombre+" · "+tipo+" "+id));
    if(nav.length>1) caja.append(nav);
    caja.append(nodo("p","Atlas "+fecha+(ref?" · Referencia de población "+ref:"")+" · Pulsa cada indicador para ver su fuente.","pd-nota"));
    for(const [grupo,lista] of Object.entries(grupos)){
      caja.append(nodo("div",grupo,"pd-sec"));
      for(const k of lista){
        if(!campos[k]) continue;
        const [titulo,unidad,url]=campos[k],v=valores[keys.indexOf(k)];
        caja.append(fila(fuente(url,titulo),numero(v)+(v==null||unidad==="registros"?"":" "+unidad)));
      }
    }
    if(tipo==="municipio") caja.append(energia(id,version),catastro(id,version));
  }
  ver(nivel,codigo);
}
