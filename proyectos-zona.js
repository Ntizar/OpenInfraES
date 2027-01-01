const dialog=document.createElement('dialog');
dialog.id='zona-dialogo';
dialog.setAttribute('aria-label','Dibuja tu zona');
dialog.innerHTML=`
<header><b>Dibuja tu zona</b><span class="dato"></span><button data-accion="cerrar" aria-label="Cerrar mapa">×</button></header>
<section class="lienzo"><section id="visor-zona"></section><section class="trazo" hidden></section></section>
<aside>
 <section class="botonera">
  <button data-accion="trazar" aria-pressed="false">Dibujar</button>
  <button data-accion="deshacer">Deshacer</button>
  <button data-accion="borrar">Borrar</button>
  <button data-accion="analizar" class="principal">Analizar zona</button>
 </section>
 <p class="guia" role="status"></p>
 <section class="salida" hidden>
  <section class="barra"><select aria-label="Periodo de actuaciones" id="z-periodo"><option value="24">24 meses</option><option value="60">5 años</option><option value="todo">Histórico</option></select>
  <select id="z-capa" aria-label="Datos de la zona"><option value="">Todas las capas</option></select></section>
  <section role="status" class="resumen"></section>
  <h3>Pregunta a tu zona</h3>
  <section class="mensajes" aria-live="polite"></section>
  <form><input maxlength="400" required aria-label="Pregunta" placeholder="¿Qué actuaciones hay aquí?"><button>Enviar</button></form>
  <p class="fuentes"></p>
  <details><summary>Cómo se cuenta y fuentes</summary>
   <p>Los trazados que tocan o cruzan el límite se cuentan una vez por registro. Los puntos representan una ubicación de referencia. Los expedientes con solo provincia quedan fuera. El periodo usa la fecha de referencia de Hermes o la fecha de fin o inicio declarada por MITECO. El estado actual y el impacto real requieren verificación.</p>
   <p>Fuentes · Ministerio de Transportes (Hermes), MITECO, IGN y Renfe. El chat recibe recuentos y hasta 25 fichas relevantes de la zona. Se reinicia al cambiar los filtros.</p>
   <section class="enlaces"></section>
  </details>
  <section class="barra"><button data-accion="anterior">Anterior</button><small class="pagina"></small><button data-accion="siguiente">Siguiente</button></section>
  <section class="fichas"></section>
 </section>
</aside>`;
document.body.append(dialog);
const $=s=>dialog.querySelector(s), btn=k=>$('[data-accion="'+k+'"]');
const trazo=$('.trazo'), guia=$('.guia'), salida=$('.salida'), capa=$('#z-capa'), periodo=$('#z-periodo');
let mapa,forma,objetos,dibujo=false,vertices=[],pincel=null,inicio=0,peticion,chat,hilo=[];
const tamanio=25;
function nodo(p,t,texto,clase=''){
  const n=document.createElement(t);n.textContent=texto;n.className=clase;p.append(n);return n;
}
function refrescar(){requestAnimationFrame(()=>mapa.invalidateSize({pan:false}))}
function editar(valor){
  dibujo=valor;
  trazo.hidden=!valor;
  btn('trazar').setAttribute('aria-pressed',String(valor));
  btn('trazar').textContent=valor?'Mover mapa':'Dibujar';
  guia.textContent=valor?'Arrastra para dibujar a mano alzada o toca varios puntos. El último se une al primero.':'Acerca el mapa y pulsa Dibujar. También puedes cambiar el zoom entre trazos.';
  if(valor)limpiarResultados();
}
function limpiarResultados(){
  peticion?.abort();chat?.abort();objetos.clearLayers();
  salida.hidden=true;dialog.classList.remove('resultados');
  capa.value='';inicio=0;refrescar();
}
function pintar(){
  forma.clearLayers();
  const estilo={color:'#f47b13',weight:3,fillOpacity:.16,interactive:false};
  if(vertices.length>1)(vertices.length>2?L.polygon:L.polyline)(vertices,estilo).addTo(forma);
  for(const p of vertices)L.circleMarker(p,{...estilo,radius:3,fillColor:'#fff',fillOpacity:1}).addTo(forma);
  btn('analizar').disabled=vertices.length<3;
  btn('deshacer').disabled=btn('borrar').disabled=!vertices.length;
  const r=Math.PI/180;
  const area=Math.abs(vertices.reduce((v,p,i)=>{
    const b=vertices[(i+1)%vertices.length];
    return v+(b.lng-p.lng)*r*(Math.sin(p.lat*r)+Math.sin(b.lat*r));
  },0))*6371**2/2;
  $('.dato').textContent=vertices.length<3?'':area.toLocaleString('es-ES',{maximumFractionDigits:2})+' km²';
}
function punto(e){const r=trazo.getBoundingClientRect();return L.point(e.clientX-r.left,e.clientY-r.top)}
trazo.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return;
  trazo.setPointerCapture(e.pointerId);
  pincel={id:e.pointerId,previos:vertices.slice(),puntos:[punto(e)]};
};
trazo.onpointermove=e=>{
  if(!pincel||pincel.id!==e.pointerId)return;
  const p=punto(e),lista=pincel.puntos;
  if(lista.at(-1).distanceTo(p)<5)return;
  lista.push(p);
  vertices=pincel.previos.concat(L.LineUtil.simplify(lista,2).map(pt=>mapa.containerPointToLatLng(pt)));
  pintar();
};
trazo.onpointercancel=()=>{if(pincel){vertices=pincel.previos;pincel=null;pintar()}};
trazo.onpointerup=e=>{
  if(!pincel||pincel.id!==e.pointerId)return;
  const {previos,puntos}=pincel;pincel=null;
  const ultimo=punto(e);
  if(puntos.length===1){
    if(vertices.length>=3&&mapa.latLngToContainerPoint(vertices[0]).distanceTo(ultimo)<10)return analizar();
    vertices.push(mapa.containerPointToLatLng(ultimo));
  }else{
    puntos.push(ultimo);
    while(puntos.length>3&&puntos[0].distanceTo(puntos.at(-1))<9)puntos.pop();
    let tolerancia=2,nuevos;
    do{nuevos=L.LineUtil.simplify(puntos,tolerancia);tolerancia*=1.5}while(nuevos.length>120);
    vertices=previos.concat(nuevos.map(pt=>mapa.containerPointToLatLng(pt)));
  }
  if(vertices.length>120){vertices=previos;guia.textContent='Máximo de 120 puntos. Simplifica el contorno.'}
  pintar();
};
function parametros(){
  return {poligono:vertices.map(p=>[+p.lng.toFixed(7),+p.lat.toFixed(7)]),periodo:periodo.value,capa:capa.value,inicio,limite:tamanio};
}
async function consultar(datos,signal){
  const res=await fetch('api/proyectos/zona',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(datos),signal});
  if(res.status===404)throw Error('Esta función necesita el servidor de OpenInfraES.');
  const r=await res.json();
  if(!res.ok)throw Error(r.error||'No se pudo consultar la zona.');
  return r;
}
function ficha(f,capas){
  const referencia=f.capa==='hermes-proyectos-cef';
  const color=referencia?'#8557df':(f.capa.startsWith('hermes-')||f.capa.startsWith('miteco-'))?'#b34010':'#007990';
  const item=nodo($('.fichas'),'button',f.nombre,'ficha');
  nodo(item,'small',[capas[f.capa],f.tipo,f.municipio,f.referencia,f.fecha,f.estado].filter(Boolean).join(' · '));
  if(Number.isFinite(f.presupuesto_actuacion_eur))nodo(item,'small',f.presupuesto_actuacion_eur.toLocaleString('es-ES',{style:'currency',currency:'EUR'})+' · actuación completa');
  const marca=L.geoJSON(f.geometria,{style:{color,weight:4},pointToLayer:(_,p)=>L.circleMarker(p,{radius:6,color:'#fff',weight:1.5,fillColor:color,fillOpacity:1})}).addTo(objetos);
  const etiqueta=document.createElement('span');etiqueta.textContent=f.nombre;
  marca.bindPopup(etiqueta);
  item.onclick=()=>{mapa.fitBounds(marca.getBounds(),{maxZoom:15,padding:[36,36]});marca.getLayers()[0].openPopup()};
}
async function analizar(reset=true){
  if(vertices.length<3)return;
  editar(false);
  if(reset){inicio=0;hilo=[];chat?.abort();$('.mensajes').replaceChildren();$('form button').disabled=false}
  peticion?.abort();peticion=new AbortController();
  const {signal}=peticion;
  guia.textContent='Cruzando el polígono con las capas…';
  salida.hidden=true;objetos.clearLayers();
  try{
    const r=await consultar(parametros(),signal);
    if(signal.aborted)return;
    salida.hidden=false;dialog.classList.add('resultados');refrescar();
    if(reset)setTimeout(()=>{if(!signal.aborted)mapa.fitBounds(forma.getBounds(),{padding:[16,16],animate:false})},50);
    if(capa.options.length===1)for(const [k,v] of Object.entries(r.capas))capa.add(new Option(v,k));
    const cef=r.recuento['hermes-proyectos-cef']||0;
    guia.textContent='El mapa muestra las fichas de esta página. Las referencias CEF pueden corresponder a actuaciones fuera de la zona.';
    const resumen=$('.resumen');resumen.replaceChildren();
    nodo(resumen,'b','Actuaciones · '+r.actuaciones+'   /   Referencias CEF · '+cef+'   /   Servicios · '+(r.total-r.actuaciones-cef));
    nodo(resumen,'p',Object.entries(r.recuento).filter(([,n])=>n).map(([k,n])=>r.capas[k]+' '+n).join(' · ')||'Sin coincidencias en las capas consultadas.');
    if(r.omitidas.length)nodo(resumen,'p','Sin datos: '+r.omitidas.map(k=>r.capas[k]).join(', '),'fallo');
    if(!r.actuaciones&&periodo.value!=='todo')nodo(resumen,'button','Incluir histórico').onclick=()=>{periodo.value='todo';analizar()};
    $('.fuentes').textContent='Equipamientos sin filtro de fecha. Datos parciales.';
    $('.enlaces').replaceChildren();
    for(const k of Object.keys(r.recuento)){
      const a=nodo($('.enlaces'),'a',r.capas[k]+' ↗ ');
      a.href='./#z='+mapa.getZoom()+'&lat='+mapa.getCenter().lat+'&lng='+mapa.getCenter().lng+'&c='+k;a.target='_blank';a.rel='noopener';
    }
    $('.pagina').textContent=r.total?(inicio+1)+'–'+Math.min(inicio+tamanio,r.total)+' de '+r.total:'0';
    btn('anterior').disabled=!inicio;btn('siguiente').disabled=inicio+tamanio>=r.total;
    $('.fichas').replaceChildren();for(const f of r.resultados)ficha(f,r.capas);
    $('aside').scrollTop=0;
  }catch(e){if(!signal.aborted){guia.textContent=e.message;dialog.classList.remove('resultados');refrescar()}}
}
$('form').onsubmit=async e=>{
  e.preventDefault();
  const campo=$('form input'),q=campo.value.trim();if(!q)return;
  campo.value='';chat?.abort();chat=new AbortController();const {signal}=chat;
  nodo($('.mensajes'),'p',q,'yo');
  const respuesta=nodo($('.mensajes'),'p','Consultando la zona…');
  $('form button').disabled=true;respuesta.scrollIntoView({block:'nearest'});
  try{
    const r=await consultar({...parametros(),pregunta:q,historial:hilo.slice(-3)},signal);
    if(signal.aborted)return;
    respuesta.textContent=(r.modo==='recuento'?'Recuento directo de las capas · ':'')+r.texto;
    hilo.push([q,r.texto.slice(0,550)]);
  }catch(e){if(!signal.aborted)respuesta.textContent='No se pudo responder. Inténtalo otra vez.'}
  finally{if(!signal.aborted){$('form button').disabled=false;respuesta.scrollIntoView({block:'nearest'})}}
};
btn('cerrar').onclick=()=>dialog.close();
dialog.onclose=()=>{peticion?.abort();chat?.abort();$('form button').disabled=false};
btn('trazar').onclick=()=>editar(!dibujo);
btn('deshacer').onclick=()=>{limpiarResultados();vertices.pop();pintar();editar(true)};
btn('borrar').onclick=()=>{limpiarResultados();vertices=[];pintar();editar(false)};
btn('analizar').onclick=()=>analizar();
btn('anterior').onclick=()=>{inicio-=tamanio;analizar(false)};
btn('siguiente').onclick=()=>{inicio+=tamanio;analizar(false)};
periodo.onchange=capa.onchange=()=>analizar();
export function abrir(){
  dialog.showModal();
  if(mapa){refrescar();return}
  const hash=new URLSearchParams(location.hash.slice(1));
  const lat=+hash.get('lat'),lng=+hash.get('lng'),z=+hash.get('z');
  const situado=lat>=26&&lat<=45&&lng>=-19&&lng<=5;
  mapa=L.map('visor-zona',{maxZoom:19,minZoom:4}).setView(situado?[lat,lng]:[40,-3.6],situado?Math.min(18,Math.max(5,z)):6);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(mapa);
  forma=L.featureGroup().addTo(mapa);objetos=L.layerGroup().addTo(mapa);
  new ResizeObserver(refrescar).observe($('.lienzo'));
  pintar();editar(false);
}
