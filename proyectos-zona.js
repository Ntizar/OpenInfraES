import {corregir,contar} from './zona-geometria.js';
const dialog=document.createElement('dialog');
dialog.className='viaje';
dialog.id='zona-dialogo';
dialog.setAttribute('aria-label','Dibuja tu zona');
dialog.innerHTML=`
<header><b>Dibuja tu zona</b><span class="dato"></span><button data-accion="cerrar" aria-label="Cerrar mapa">×</button></header>
<section class="lienzo"><section class="trazo" hidden></section></section>
<aside>
 <section class="botonera">
  <button data-accion="trazar" aria-pressed="false">Dibujar</button>
  <button data-accion="deshacer">Deshacer</button>
  <button data-accion="borrar">Borrar</button>
  <button data-accion="analizar" class="principal">Analizar zona</button>
 </section>
 <p class="guia" role="status"></p>
 <button data-accion="restaurar" hidden>Recuperar dibujo original</button>
 <nav class="tabs" aria-label="Mi zona">
  <button data-vista="chat">Chat IA</button>
  <button data-vista="capas">Capas activas</button>
  <button data-vista="fichas">Resultados</button>
 </nav>
 <section class="vista" data-panel="chat">
  <p class="ayuda">Introduce una pregunta y dibuja tu zona. Con tres puntos ya puedes enviar.</p>
  <section class="mensajes" aria-live="polite"></section>
  <form><input maxlength="400" required aria-label="Pregunta" placeholder="¿Qué hay en esta zona?"><button>Enviar</button></form>
  <section class="ejemplos"><button>¿Qué capas tienen datos aquí?</button><button>¿Qué obras hay?</button><button>¿Qué servicios hay?</button></section>
 </section>
 <section class="vista" data-panel="capas" hidden>
  <input type="search" class="buscar-zona" aria-label="Buscar en el catálogo" placeholder="Buscar en todo el catálogo">
  <p class="aviso-catalogo"></p>
  <section class="opciones-zona"></section>
  <section class="activas-zona"></section>
  <p>Recuento de elementos cargados del visor que tocan el dibujo. Las imágenes y servicios sin geometría local no se pueden contar.</p>
  <button data-accion="capas">Cambiar capas en el visor</button>
 </section>
 <section class="vista" data-panel="fichas" hidden>
 <p class="pendiente">Analiza el dibujo para ver las fichas.</p>
 <section class="salida" hidden>
  <section class="barra"><select aria-label="Periodo de actuaciones" id="z-periodo"><option value="24">24 meses</option><option value="60">5 años</option><option value="todo">Histórico</option></select>
  <select id="z-capa" aria-label="Datos de la zona"><option value="">Todas las capas de referencia</option></select></section>
  <section role="status" class="resumen"></section>
  <p class="fuentes"></p>
  <details><summary>Cómo se cuenta y fuentes</summary>
   <p>Los trazados que tocan o cruzan el límite se cuentan una vez por registro. Los puntos representan una ubicación de referencia. Los expedientes con solo provincia quedan fuera. El periodo usa la fecha de referencia de Hermes o la fecha de fin o inicio declarada por MITECO. El estado actual y el impacto real requieren verificación.</p>
   <p>Consulta la fuente de cada capa en los enlaces inferiores. El chat recibe recuentos y hasta 25 fichas relevantes de la zona. Se reinicia al cambiar los filtros.</p>
   <section class="enlaces"></section>
  </details>
  <section class="barra"><button data-accion="anterior">Anterior</button><small class="pagina"></small><button data-accion="siguiente">Siguiente</button></section>
  <section class="fichas"></section>
 </section>
 </section>
</aside>`;
document.body.append(dialog);
const $=s=>dialog.querySelector(s), btn=k=>$('[data-accion="'+k+'"]');
const trazo=$('.trazo'), guia=$('.guia'), salida=$('.salida'), capa=$('#z-capa'), periodo=$('#z-periodo');
let mapa,forma,objetos,dibujo=false,vertices=[],pincel=null,inicio=0,peticion,chat,hilo=[];
let catalogo,obtener,origen,centro,zoom,previo,activas=[],listo=false,tab='chat',abrirCapas;
const tamanio=25;
function vista(nombre){
  tab=nombre;
  for(const p of dialog.querySelectorAll('[data-panel]'))p.hidden=p.dataset.panel!==nombre;
  for(const b of dialog.querySelectorAll('[data-vista]'))b.setAttribute('aria-pressed',String(b.dataset.vista===nombre));
  $('aside').scrollTop=0;
}
for(const b of dialog.querySelectorAll('[data-vista]'))b.onclick=()=>vista(b.dataset.vista);
const buscarZona=$('.buscar-zona');
const normalizar=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
function explorar(limite=8){
  const lista=$('.opciones-zona'),todas=catalogo();
  lista.replaceChildren();
  const q=normalizar(buscarZona.value.trim());
  const opciones=todas.filter(c=>q?normalizar([c.nombre,c.grupo,c.id].join(' ')).includes(q):c.on);
  $('.aviso-catalogo').textContent=(q?opciones.length+(opciones.length===1?' coincidencia':' coincidencias'):opciones.length+' activas')+' · '+todas.length+' capas del visor. La cobertura depende de la zona y el zoom. Tras cargar, pulsa Analizar zona.';
  for(const c of opciones.slice(0,limite)){
    const b=nodo(lista,'button',(c.on?'Quitar · ':'Añadir · ')+c.nombre);
    b.setAttribute('aria-pressed',String(c.on));
    b.onclick=()=>{c.activar();limpiarResultados();explorar(limite);guia.textContent='Selección actualizada. Analiza cuando se carguen las capas.'};
  }
  if(opciones.length>limite)nodo(lista,'button','Ver más').onclick=()=>explorar(limite+12);
}
buscarZona.oninput=()=>explorar();
function mostrarActivas(){
  explorar();
  const listado=$('.activas-zona');
  listado.replaceChildren();
  $('[data-vista=capas]').textContent='Capas · '+activas.length;
  if(!activas.length)nodo(listado,'p','No has activado capas en el visor. Puedes consultar las capas de referencia.');
  for(const c of activas){
    const fila=nodo(listado,'section','','fila-activa');
    nodo(fila,'b',c.nombre);
    nodo(fila,'span',[c.total==null?'':c.total+' en la zona',c.estado].filter(Boolean).join(' · ')||'Pendiente de analizar');
  }
}
function estadoInicial(){
  activas=obtener().map(({nombre,id})=>({nombre,id}));
  mostrarActivas();
  $('.ayuda').textContent='Dibuja o marca tres vértices. Puedes escribir la pregunta antes de analizar.';
}
function cancelarChat(){
  chat?.abort();hilo=[];$('.mensajes').replaceChildren();$('form button').disabled=false;
}
function anularAjuste(){previo=null;btn('restaurar').hidden=true}

function nodo(p,t,texto,clase=''){
  const n=document.createElement(t);n.textContent=texto;n.className=clase;p.append(n);return n;
}
function refrescar(){requestAnimationFrame(()=>{if(dialog.open)mapa.invalidateSize({pan:true,animate:false})})}
function editar(valor){
  dibujo=valor;
  trazo.hidden=!valor;
  btn('trazar').setAttribute('aria-pressed',String(valor));
  btn('trazar').textContent=valor?'Mover mapa':'Dibujar';
  guia.textContent=valor?'Arrastra para dibujar a mano alzada o toca varios puntos. El último se une al primero.':'Acerca el mapa y pulsa Dibujar. También puedes cambiar el zoom entre trazos.';
  if(valor)limpiarResultados();
}
function limpiarResultados(){
  peticion?.abort();cancelarChat();objetos.clearLayers();listo=false;$('[data-vista=fichas]').textContent='Datos';estadoInicial();$('.pendiente').hidden=false;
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
function reparar(){
  const puntos=vertices.map(p=>[p.lng,p.lat]);
  const {pts,cambios}=corregir(puntos);
  if(!cambios)return;
  previo=vertices.slice();btn('restaurar').hidden=false;
  vertices=pts.map(([lng,lat])=>L.latLng(lat,lng));pintar();
}
btn('restaurar').onclick=()=>{vertices=previo;anularAjuste();editar(true);pintar()};
function punto(e){const r=trazo.getBoundingClientRect();return L.point(e.clientX-r.left,e.clientY-r.top)}
trazo.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return;
  trazo.setPointerCapture(e.pointerId);
  const pos=punto(e);
  const cerca=vertices.findIndex(v=>mapa.latLngToContainerPoint(v).distanceTo(pos)<10);
  pincel={id:e.pointerId,previos:vertices.slice(),puntos:[pos],cerca};
};
trazo.onpointermove=e=>{
  if(!pincel||pincel.id!==e.pointerId)return;
  const p=punto(e),lista=pincel.puntos;
  if(lista.at(-1).distanceTo(p)<5)return;
  lista.push(p);
  if(pincel.cerca>=0){vertices[pincel.cerca]=mapa.containerPointToLatLng(p);pintar();return}
  vertices=pincel.previos.concat(L.LineUtil.simplify(lista,2).map(pt=>mapa.containerPointToLatLng(pt)));
  pintar();
};
trazo.onpointercancel=()=>{if(pincel){vertices=pincel.previos;pincel=null;pintar()}};
trazo.onpointerup=e=>{
  if(!pincel||pincel.id!==e.pointerId)return;
  const {previos,puntos,cerca}=pincel;pincel=null;
  anularAjuste();
  if(cerca>=0&&(puntos.length>1||cerca!==0)){pintar();return}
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
  const pages=location.hostname.endsWith('.github.io');
  const res=await fetch((pages?'https://openinfraes-ntizar-ntizar.apps.nan.builders/':'')+'api/proyectos/zona',{method:'POST',headers:{'Content-Type':pages?'text/plain':'application/json'},body:JSON.stringify(datos),signal});
  if(res.status===404)throw Error('Esta función necesita el servidor de OpenInfraES.');
  const r=await res.json();
  if(!res.ok)throw Error(r.error||'No se pudo consultar la zona.');
  return r;
}
function ficha(f,capas){
  const referencia=f.capa==='hermes-proyectos-cef';
  const color=referencia?'#8557df':(f.capa.startsWith('hermes-')||f.capa.startsWith('miteco-'))?'#b34010':['#007990','#035ed2','#b82167','#267b34','#7241c9'][Object.keys(capas).indexOf(f.capa)%5];
  const item=nodo($('.fichas'),'button',f.nombre,'ficha');
  nodo(item,'small',[capas[f.capa],f.tipo==='yes'?'':f.tipo,f.municipio,f.referencia,f.fecha,f.estado].filter(Boolean).join(' · '));
  if(Number.isFinite(f.presupuesto_actuacion_eur))nodo(item,'small',f.presupuesto_actuacion_eur.toLocaleString('es-ES',{style:'currency',currency:'EUR'})+' · actuación completa');
  const marca=L.geoJSON(f.geometria,{style:{color,weight:4},pointToLayer:(_,p)=>L.circleMarker(p,{radius:6,color:'#fff',weight:1.5,fillColor:color,fillOpacity:1})}).addTo(objetos);
  const etiqueta=document.createElement('span');etiqueta.textContent=capas[f.capa]+' · '+f.nombre;
  marca.bindPopup(etiqueta);
  item.onclick=()=>{mapa.fitBounds(marca.getBounds(),{maxZoom:15,padding:[36,36]});marca.getLayers()[0].openPopup()};
}
async function analizar(reset=true, destino=tab){
  if(vertices.length<3)return;
  reparar();editar(false);
  if(reset){inicio=0;cancelarChat();listo=false}
  peticion?.abort();peticion=new AbortController();
  const {signal}=peticion;
  guia.textContent='Cruzando el polígono con las capas…';
  salida.hidden=true;objetos.clearLayers();
  try{
    const params=parametros();
    const [r,cuentas]=await Promise.all([consultar(params,signal),reset?contar(obtener(),params.poligono,signal):activas]);
    if(signal.aborted)return;
    listo=true;activas=cuentas;mostrarActivas();
    $('.pendiente').hidden=true;
    salida.hidden=false;dialog.classList.add('resultados');refrescar();
    if(reset)setTimeout(()=>{if(!signal.aborted)mapa.fitBounds(forma.getBounds(),{padding:[16,16],animate:false})},50);
    if(capa.options.length===1)for(const [k,v] of Object.entries(r.capas))capa.add(new Option(v,k));
    const cef=r.recuento['hermes-proyectos-cef']||0;
    const presentes=Object.entries(r.recuento).filter(([,n])=>n);
    $('[data-vista=fichas]').textContent='Datos · '+presentes.length;
    const conDatos=activas.filter(c=>c.total>0);
    guia.textContent=(previo?'Cruces corregidos. Revisa el contorno. ':'')+r.total+' registros · '+presentes.length+' de '+Object.keys(r.recuento).length+' capas consultadas con datos. Mapa: '+r.resultados.length+' fichas de esta página.'+(activas.length>24?' El chat recibe las primeras 24.':'');
    $('.ayuda').textContent=(conDatos.length?'En tu mapa: '+conDatos.slice(0,3).map(c=>c.nombre+' ('+c.total+')').join(', ')+'. ':'')+(presentes.length?'En Datos puedes ver '+presentes.slice(0,3).map(([k])=>r.capas[k]).join(', ')+(presentes.length>3?' y más.':'.'):'Sin coincidencias en las fuentes consultadas.')+' En Capas puedes buscar más fuentes.';
    const resumen=$('.resumen');resumen.replaceChildren();
    nodo(resumen,'b','Actuaciones · '+r.actuaciones+'   /   Referencias CEF · '+cef+'   /   Otros registros · '+(r.total-r.actuaciones-cef));
    const accesos=nodo(resumen,'section','','opciones-zona');
    if(capa.value)nodo(accesos,'button','Volver a todas las capas').onclick=()=>{capa.value='';analizar()};
    else for(const [k,n] of presentes){
      nodo(accesos,'button',r.capas[k]+' · '+n+'  ›').onclick=()=>{capa.value=k;analizar()};
    }
    if(!presentes.length)nodo(resumen,'p','Sin coincidencias en las capas consultadas.');
    if(r.omitidas.length)nodo(resumen,'p','Sin datos: '+r.omitidas.map(k=>r.capas[k]).join(', '),'fallo');
    if(!r.actuaciones&&periodo.value!=='todo')nodo(resumen,'button','Incluir histórico').onclick=()=>{periodo.value='todo';analizar()};
    $('.fuentes').textContent='Solo se aplica el periodo a las actuaciones y referencias CEF. El catálogo completo se explora en Capas.';
    $('.enlaces').replaceChildren();
    for(const k of Object.keys(r.recuento)){
      const a=nodo($('.enlaces'),'a',r.capas[k]+' ↗ ');
      a.href='./#z='+mapa.getZoom()+'&lat='+mapa.getCenter().lat+'&lng='+mapa.getCenter().lng+'&c='+k;a.target='_blank';a.rel='noopener';
    }
    $('.pagina').textContent=r.total?(inicio+1)+'–'+Math.min(inicio+tamanio,r.total)+' de '+r.total:'0';
    btn('anterior').disabled=!inicio;btn('siguiente').disabled=inicio+tamanio>=r.total;
    $('.fichas').replaceChildren();for(const f of r.resultados)ficha(f,r.capas);
    vista(destino);return true;
  }catch(e){if(!signal.aborted){guia.textContent=e.message+' Pulsa Dibujar y arrastra un vértice para corregirlo.';listo=false;dialog.classList.remove('resultados');refrescar()}}
}
$('form').onsubmit=async e=>{
  e.preventDefault();
  const campo=$('form input'),q=campo.value.trim();if(!q)return;
  if(vertices.length<3){guia.textContent='Faltan puntos. Pulsa Dibujar y marca al menos tres.';return}
  if(!listo&&!await analizar(true,'chat'))return;
  campo.value='';chat?.abort();chat=new AbortController();const {signal}=chat;
  nodo($('.mensajes'),'p',q,'yo');
  const respuesta=nodo($('.mensajes'),'p','Consultando la zona…');
  $('form button').disabled=true;respuesta.scrollIntoView({block:'nearest'});
  try{
    const r=await consultar({...parametros(),pregunta:q,historial:hilo.slice(-3),total_activas:activas.length,activas:activas.slice(0,128).map(c=>({nombre:c.nombre.slice(0,80),total:c.total,estado:c.estado}))},signal);
    if(signal.aborted)return;
    respuesta.textContent=(r.modo==='recuento'?'IA no disponible. Recuento directo · ':'')+r.texto.replace(/^#+ */gm,'').replace(/\*\*/g,'');
    hilo.push([q,r.texto.slice(0,550)]);
  }catch(e){if(!signal.aborted)respuesta.textContent='No se pudo responder. Inténtalo otra vez.'}
  finally{if(!signal.aborted){$('form button').disabled=false;respuesta.scrollIntoView({block:'nearest'})}}
};
for(const b of dialog.querySelectorAll('.ejemplos button'))b.onclick=()=>{$('form input').value=b.textContent;$('form').requestSubmit()};
btn('cerrar').onclick=()=>dialog.close();
btn('capas').onclick=()=>dialog.close('capas');
dialog.onclose=()=>{
  peticion?.abort();cancelarChat();pincel=null;
  mapa.removeLayer(forma);mapa.removeLayer(objetos);
  origen.replaceWith(mapa.getContainer());
  mapa.invalidateSize({pan:false});mapa.setView(centro,zoom,{animate:false});
  if(dialog.returnValue==='capas')abrirCapas();
};
btn('trazar').onclick=()=>editar(!dibujo);
btn('deshacer').onclick=()=>{anularAjuste();vertices.pop();pintar();editar(true)};
btn('borrar').onclick=()=>{anularAjuste();limpiarResultados();vertices=[];pintar();editar(false)};
btn('analizar').onclick=()=>analizar(true,'chat');
btn('anterior').onclick=()=>{inicio-=tamanio;analizar(false)};
btn('siguiente').onclick=()=>{inicio+=tamanio;analizar(false)};
periodo.onchange=capa.onchange=()=>analizar();
const observer=new ResizeObserver(refrescar);
observer.observe($('.lienzo'));
export function abrir(original,seleccion,capas,inventario){
  catalogo=inventario;
  if(dialog.open)return;
  mapa=original;obtener=seleccion;abrirCapas=capas;
  centro=mapa.getCenter();zoom=mapa.getZoom();
  origen=document.createComment('posición del visor');
  mapa.getContainer().before(origen);
  $('.lienzo').prepend(mapa.getContainer());
  dialog.returnValue='';dialog.showModal();
  mapa.invalidateSize({pan:false});mapa.setView(centro,zoom,{animate:false});
  forma=L.featureGroup().addTo(mapa);objetos=L.layerGroup().addTo(mapa);
  limpiarResultados();pintar();editar(false);vista('chat');
  if(vertices.length>=3)analizar(true,'chat');
}
