'use strict';
(()=>{
const $=id=>document.getElementById(id),fmt=(x,n=0)=>Number.isFinite(x)?x.toLocaleString('es-ES',{maximumFractionDigits:n,minimumFractionDigits:n}):'s/d';
const add=(el,tag,t)=>{const a=document.createElement(tag);a.textContent=t;el.append(a);return a};
const modes={
 viajes:['Viajes entre distritos','¿Qué destinos atraen más viajes?','Selecciona un origen en el mapa. Compara los viajes de salida por hora durante la semana del 18 al 24 de marzo de 2025.'],
 linea:['Nueva línea · L11','¿Dónde se llenaría una nueva línea?','Corredor hipotético inspirado en la L11. Un sentido, de distrito a distrito. Pulsa sobre el mapa para añadir o quitar paradas.'],
 sureste:['Sureste 2030–2040','¿Qué secciones alcanzarían antes su capacidad?','Diez aforos del sureste. La fecha es una etiqueta de escenario. El porcentaje de desarrollo se modifica por separado.'],
 anillos:['M-30 a M-50','¿Dónde ha cambiado el tráfico?','M-30 · 2024–25. M-40 y M-45 · 2023–24. M-50 · 2017–18. Elige una vía. Cada sección tiene su propia unidad de observación.'],
 auto:['Coche autónomo','¿Cuánto tráfico añade la circulación en vacío?','Viajes de conductor estimados a partir de telefonía y EDM. Selecciona el distrito de origen.'],
 acceso:['Accesibilidad','¿Qué población queda al alcance?','Aproximación entre centros de distritos. Compara dos velocidades puerta a puerta y elige un origen en el mapa.']
};
const profile={laborable:[18,19,20],martes:[18],miercoles:[19],jueves:[20],viernes:[21],sabado:[22],domingo:[23],lunes:[24]};
const days=['Media mar–jue','Mar 18','Mié 19','Jue 20','Vie 21','Sáb 22','Dom 23','Lun 24'];
const params=new URLSearchParams(location.search);
function applyTheme(theme){
 document.documentElement.dataset.tema=theme;
 $('back').hash='t='+theme;
 $('theme').setAttribute('aria-label',theme==='oscuro'?'Activar tema claro':'Activar tema oscuro');
}
applyTheme(document.documentElement.dataset.tema);
$('theme').onclick=()=>{
 const t=document.documentElement.dataset.tema==='oscuro'?'claro':'oscuro';
 applyTheme(t);
 const url=new URL(location.href);url.searchParams.set('t',t);
 history.replaceState(null,'',url);
};
let mode=Object.hasOwn(modes,params.get('caso'))?params.get('caso'):'linea';
const stopsDefault=['7911','7902','7903','7904','7915'];
let stops,fields,rows,headers,p,source,request,bounds,seq=0,ready=false,focus=0;
let area=[],drawing=false;
const ids=Array.from({length:21},(_,i)=>String(7901+i)),geo={},names={},centres={},data={},cache=new Map();
async function get(path){
 if(!cache.has(path))cache.set(path,fetch(path).then(r=>{if(!r.ok)throw Error('Falta '+path);return r.json()}).catch(e=>{cache.delete(path);throw e}));
 return cache.get(path);
}
const maps=[0,1].map(i=>L.map('m'+i,{zoomSnap:.25,zoomAnimation:false,attributionControl:false,scrollWheelZoom:false}).setView([40.42,-3.69],10));
const layers=maps.map(m=>L.layerGroup().addTo(m));
let syncing=false;
maps.forEach((m,i)=>{
 L.control.scale({imperial:false}).addTo(m);
 m.on('move',()=>{if(syncing||!m.getSize().x)return;syncing=true;maps[1-i].setView(m.getCenter(),m.getZoom(),{animate:false});syncing=false});
});
function fit(){
 const m=maps.find(m=>m.getContainer().offsetWidth);
 if(m&&bounds?.isValid()){
   m.fitBounds(bounds,{padding:[28,28],maxZoom:13,animate:false});
   for(const other of maps)if(other!==m)other.setView(m.getCenter(),m.getZoom(),{animate:false});
 }
}
function mobile(i){
 focus=i;document.querySelector('.maps').classList.toggle('second',!!i);
 Array.from($('mobile').children).forEach((b,k)=>b.setAttribute('aria-pressed',k===i));
 syncing=true;maps.forEach(m=>m.invalidateSize({pan:false}));maps[i].setView(maps[1-i].getCenter(),maps[1-i].getZoom(),{animate:false});syncing=false;
}
Array.from($('mobile').children).forEach((b,i)=>b.onclick=()=>mobile(i));
window.addEventListener('resize',()=>mobile(focus));
$('fit').onclick=fit;
const palettes=[['#dbeaf3','#92c5de','#398dbd','#125997','#102b48'],['#fff1c8','#f9c670','#ec8839','#c04b21','#86263b']];
function legend(i,labels,colors){
 const box=document.querySelectorAll('.legend')[i];box.replaceChildren();
 labels.forEach((t,k)=>{const s=add(box,'span','');add(s,'i','').style.background=colors[k];s.append(t)});
}
function ramp(x,cuts,i=0){return Number.isFinite(x)?palettes[i][cuts.filter(n=>x>=n).length]:'#9ba7b0'}
function tip(layer,t){
 const a=document.createElement('span');a.textContent=t;
 layer.bindTooltip(a,{sticky:true,opacity:1});return layer;
}
function districts(i,values,cuts,unit,click){
 for(const id of ids){
  const v=values?.[id],selected=id===p.origen;
  const layer=L.geoJSON(geo[id],{style:{className:values?(selected?'selected':'thematic'):'district',color:selected?'#0c2947':'#859aaa',weight:selected?3:1,fillColor:values?ramp(v,cuts):'#f8fafc',fillOpacity:.9}}).addTo(layers[i]);
  tip(layer,names[id]+(values?' · '+fmt(v,unit==='min'?1:0)+' '+unit:''));
  if(click)layer.on('click',()=>click(id));
 }
}
const point=(i,xy,col,r,t)=>tip(L.circleMarker(xy,{radius:r,color:'white',weight:1.6,fillColor:col,fillOpacity:1}).addTo(layers[i]),t);
function captions(a,b){$('cap0').textContent='A · '+a;$('cap1').textContent='B · '+b}
function stats(items){$('stats').replaceChildren();for(const [k,v] of items){const a=add($('stats'),'article','');add(a,'small',k);add(a,'b',v)}}
function table(title,cols,records){
 headers=cols;rows=records;$('tableTitle').textContent=title;
 $('table').replaceChildren();const h=$('table').createTHead().insertRow(),b=$('table').createTBody();
 cols.forEach(c=>add(h,'th',c));for(const row of rows){const tr=b.insertRow();row.forEach(v=>add(tr,'td',typeof v==='string'?v:fmt(v,2)))}
}
function describe(reading,method,links){
 $('explain').textContent=reading;$('method').replaceChildren();add($('method'),'p',method);
 source=links;
 for(const [label,path] of links){const a=add($('method'),'a',label);a.href=path;a.target='_blank';a.rel='noopener';$('method').append(' · ')}
}
function settings(init){
 $('controls').replaceChildren();$('tools').replaceChildren();fields={};
 const value=(k,v)=>init&&params.has(k)?params.get(k):v;
 function option(k,title,values,labels,v){
  const l=add($('controls'),'label',title);l.className='wide';
  const a=fields[k]=add(l,'select','');a.id=k;
  values.forEach((x,i)=>a.add(new Option(labels[i],x)));a.value=String(value(k,v));if(a.selectedIndex<0)a.value=v;
  a.onchange=()=>render(k==='via');
 }
 function num(k,title,v,min,max,step=1){
  const a=fields[k]=add(add($('controls'),'label',title),'input','');
  Object.assign(a,{id:k,type:'number',min,max,step,value:value(k,v)});a.oninput=()=>render();
 }
 if(['viajes','auto','acceso'].includes(mode))option('origen','Origen',ids,ids.map(k=>names[k]),'7919');
 if(['viajes','linea','auto'].includes(mode)){
  option('perfil','Día A · marzo 2025',Object.keys(profile),days,'laborable');
  if(mode==='viajes')option('otro','Día B',Object.keys(profile),days,'domingo');
  option('hora','Franja horaria',Array.from({length:24},(_,i)=>i),Array.from({length:24},(_,i)=>i+':00 – '+(i+1)+':00'),8);
 }
 if(mode==='linea'){
  num('actual','TP actual · min',45,1,240);num('bordo','A bordo · min',22,1,240);
  num('acceso','Acceso · min',10,0,120);num('frecuencia','Intervalo · min',10,1,120);
  num('plazas','Plazas / salida',70,1,3000);num('cobertura','Cobertura %',30,0,100);
  num('beta','Sensib. / min',.04,.001,.2,.001);num('km','Km por coche',9,0,150,.5);
  num('longitud','Km de línea',12,0,200,.5);num('energia','kWh / veh·km TP',2,0,100,.1);
  num('factor','g CO₂ / km auto',160,0,800);num('red','g CO₂ / kWh',130,0,1200);
  num('valor','€/h de tiempo',12,0,150);num('coste','€/veh·km TP',6,0,300,.5);
  const a=value('paradas',stopsDefault.join(',')).split(',');
  stops=a.length<=8&&a.every(k=>ids.includes(k))&&new Set(a).size===a.length?a:stopsDefault.slice();
  add($('tools'),'h2','Orden de paradas');add($('tools'),'ol','').id='stops';
  const sel=add($('tools'),'select','');sel.setAttribute('aria-label','Distrito de parada');ids.forEach(k=>sel.add(new Option(names[k],k)));
  for(const [title,fn] of [['Añadir / quitar',()=>toggle(sel.value)],['Invertir',()=>{stops.reverse();render()}],['Limpiar',()=>{stops=[];render()}],['Sureste',()=>{stops=['7919','7913','7903','7901'];render(true)}]]){
   add($('tools'),'button',title).onclick=fn;
  }
 }
 if(['viajes','auto','acceso'].includes(mode)){
  const draw=add($('tools'),'button','Dibujar ámbito');
  draw.onclick=()=>{drawing=!drawing;draw.textContent=drawing?'Finalizar dibujo':'Dibujar ámbito';draw.setAttribute('aria-pressed',drawing);render()};
  add($('tools'),'button','Deshacer vértice').onclick=()=>{area.pop();render()};
  add($('tools'),'button','Quitar ámbito').onclick=()=>{area=[];drawing=false;draw.textContent='Dibujar ámbito';draw.setAttribute('aria-pressed',false);render()};
  add($('tools'),'p','Marca de 3 a 30 vértices. Se incluyen destinos cuyo centro quede dentro del polígono.').className='fine';
 }
 if(mode==='auto'){num('adopcion','Adopción %',35,0,100);num('vacio','Km vacíos / ocupados %',25,0,200);num('inducida','Inducción %',10,0,150);num('compartido','Ocupación relativa',1,1,4,.1)}
 if(mode==='acceso'){num('v1','A · km/h',16,1,120);num('v2','B · km/h',24,1,120);num('espera','Acceso y espera · min',10,0,90);num('umbral','Límite · min',30,1,120);num('desvio','Factor de rodeo',1.3,1,3,.1)}
 if(mode==='sureste'){option('year','Horizonte supuesto',[2030,2040],['2030','2040'],2030);num('avance','Desarrollo %',50,0,100,25);fields.year.onchange=()=>{fields.avance.value=fields.year.value==='2030'?50:100;render()}}
 if(mode==='anillos'){option('via','Corredor',['M-30','M-40','M-45','M-50'],['M-30','M-40','M-45','M-50'],'M-40');num('extra','Tráfico adicional %',0,-50,100)}
}
function toggle(k){
 if(stops.includes(k))stops=stops.filter(x=>x!==k);else if(stops.length<8)stops.push(k);else{$('status').textContent='Máximo ocho distritos.';return}
 render();
}
function pick(id){if(!drawing){fields.origen.value=id;render()}}
function inside(pt){
 let hit=false;
 for(let i=0,j=area.length-1;i<area.length;j=i++){
  const [y,x]=area[i],[v,u]=area[j];
  if((y>pt.lat)!==(v>pt.lat)&&pt.lng<(u-x)*(pt.lat-y)/(v-y)+x)hit=!hit;
 }
 return hit;
}
function drawArea(){
 for(const g of layers){
  if(area.length) L.polyline(area,{color:'#752e91',weight:3,interactive:false}).addTo(g);
  if(area.length>2)L.polygon(area,{color:'#752e91',weight:2,fillOpacity:.08,interactive:false}).addTo(g);
  area.forEach(pt=>L.circleMarker(pt,{radius:3,color:'#752e91',interactive:false}).addTo(g));
 }
}
maps.forEach(m=>m.on('click',e=>{
 if(!drawing||area.length>=30)return;
 area.push([+e.latlng.lat.toFixed(5),+e.latlng.lng.toFixed(5)]);render();
}));
function call(name,args){return {jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'es.movilidad.'+name,arguments:args}}}
const odLinks=[['EDM 2018 y padrón','movilidad-madrid.json'],['Zonas CRTM','../datos/crtm-esm24.geojson'],['Ajuste de cuotas','od/ajuste.json']];
function mapLabel(i,xy,t){
 const a=document.createElement('span');a.textContent=t;
 L.marker(xy,{interactive:false,icon:L.divIcon({className:'place',html:a,iconSize:[116,18],iconAnchor:[58,-10]})}).addTo(layers[i]);
}
function line(){
 $('stops').replaceChildren();stops.forEach(k=>add($('stops'),'li',names[k]));
 maps.forEach((_,i)=>{
  districts(i,null,null,null,toggle);
  stops.forEach((k,j)=>tip(L.marker(centres[k],{icon:L.divIcon({className:'num',html:String(j+1),iconSize:[25,25]})}).addTo(layers[i]).on('click',()=>toggle(k)),names[k]));
 });
 if(stops.length>=2)bounds=L.latLngBounds(stops.map(k=>centres[k])).pad(.29);
 maps.forEach((_,i)=>stops.forEach((k,j)=>{if(j===0||j===stops.length-1)mapLabel(i,centres[k],names[k])}));
 captions('Solicitudes por tramo','Pasajeros admitidos');
 if(stops.length<2)throw Error('Marca entre dos y ocho distritos distintos.');
 const r=corredor(data,stops,p),range=[.5,1.5].map(x=>corredor(data,stops,{...p,beta:p.beta*x}).viajeros);
 const max=r.solicitudes.indexOf(Math.max(...r.solicitudes));
 const cuts=[.4,.7,.9,1];
 maps.forEach((_,i)=>{
  legend(i,['<40 %','40–70','70–90','90–100','≥100 %'],palettes[i]);
  (i?r.carga:r.solicitudes).forEach((q,j)=>{
   const a=stops[j],b=stops[j+1];
   L.polyline([centres[a],centres[b]],{className:'borde-tramo',color:'#17334e',weight:11,interactive:false}).addTo(layers[i]);const layer=L.polyline([centres[a],centres[b]],{color:ramp(q/r.capacidad,cuts,i),weight:8}).addTo(layers[i]);
   tip(layer,names[a]+' → '+names[b]+' · '+fmt(q)+' / '+fmt(r.capacidad)+' plazas');
  });
 });
 const energia=p.longitud*60/p.frecuencia*p.energia,co2=(r.vehiculos*p.km*p.factor-energia*p.red)/1000;
 stats([['Viajeros / h',fmt(r.viajeros)],['Coches evitados / h',fmt(r.vehiculos)],['Plazas / h',fmt(r.capacidad)],['CO₂ evitado · kg/h',fmt(co2,1)]]);
 table('Demanda y captación por relación · un sentido',['Origen','Destino','Viajes/h','Solicitudes/h','Admitidos/h','Coches/h','TP previo min','Nuevo min','Cuota'],r.pares.map(x=>[names[x.o],names[x.d],x.viajes,x.demanda,x.viajeros,x.coches,x.actual,x.nuevo,x.base]));
 const box=$('segments');box.hidden=false;
 add(box,'h2','Carga por tramo y efecto de un corte');
 const grid=add(add(box,'div',''),'table','');grid.parentElement.className='scroll';
 const h=grid.createTHead().insertRow();
 for(const t of ['Tramo','Solicitudes/h','Admitidos/h','Ocupación','Plazas libres/h'])add(h,'th',t);
 const tb=grid.createTBody();
 r.carga.forEach((q,i)=>{
  const tr=tb.insertRow();
  for(const v of [names[stops[i]]+' → '+names[stops[i+1]],fmt(r.solicitudes[i]),fmt(q),fmt(100*q/r.capacidad,1)+' %',fmt(Math.max(0,r.capacidad-q))])add(tr,'td',v);
 });
 add(box,'small','Un corte de un tramo interrumpe los viajes admitidos que lo atraviesan. No se supone un desvío automático. Los mismos viajeros pueden figurar en varios tramos.');
 const road=Object.entries(r.vias).sort((a,b)=>b[1]-a[1]).slice(0,5);
 if(road.length){
  add(box,'h2','Vías asociadas a los conductores captados');
  add(box,'p',road.map(([v,q])=>v+' · '+fmt(q)+' veh/h').join('   /   '));
  add(box,'small','Reparto indicativo por itinerarios OSM. Un vehículo puede circular por varias vías. No sumar ni restar directamente de la IMD.');
 }
 const args={paradas:stops};for(const k of ['perfil','hora','actual','bordo','acceso','frecuencia','plazas','cobertura','beta'])args[k]=p[k];
 request=call('linea',args);
 describe('El tramo más solicitado es '+names[stops[max]]+' → '+names[stops[max+1]]+' ('+fmt(100*r.solicitudes[max]/r.capacidad)+' %). Quedan sin atender '+fmt(r.demanda-r.viajeros)+' solicitudes/h. Con β entre 0,5 y 1,5 veces el elegido, la captación va de '+fmt(Math.min(...range,r.viajeros))+' a '+fmt(Math.max(...range,r.viajeros))+' viajes/h. El servicio consume '+fmt(energia,1)+' kWh/h. El ahorro de tiempo de quienes ya usaban TP es '+fmt(r.horas,1)+' h/h ('+fmt(r.horas*p.valor)+' €/h), con '+fmt(p.coste*p.longitud*60/p.frecuencia)+' €/h de operación. No es una evaluación de rentabilidad social.',
 'Escenario exploratorio · Las líneas unen centros de recuadros distritales, sin trazado de obra. La cobertura se aplica a los viajes OD de telefonía. Las cuotas EDM 2018 de conductor y TP definen el mercado. La alternativa pesa cuota TP × exp[β × (tiempo previo − nuevo)]. Se divide ese peso entre la suma de dicho peso y el mercado modal. Tiempos de extremo a extremo prorrateados por saltos, más accesos y medio intervalo en la alternativa. Cada par se limita por su tramo más cargado. Un conductor captado suprime un coche. CO₂ evitado = kilómetros de coche retirados × factor menos consumo del servicio × factor eléctrico. Sin retornos, inversión ni ciclo de vida. MAE de referencia del ajuste de cuota: '+fmt(data.ajuste.mae_pp,2)+' puntos en '+data.ajuste.pares+' pares. La sensibilidad no es un intervalo de confianza ni mide el error de captación.',[...odLinks,...data.dias.map(x=>['Telefonía · origen',x.url]),['Rutas OSM','od/rutas-od.json'],['Motor MCP','https://github.com/Ntizar/OpenInfraES/blob/main/scripts/linea_od.py']]);
}
function zones(){
 const o=p.origen,z=data.zonas[o],access=mode==='acceso',auto=mode==='auto',A={},B={},list=[];
 const trips=(days,d)=>{
  const obs=days.map(x=>x.viajes[21*(o-7901)+(d-7901)][p.hora]);
  return obs.every(Number.isFinite)?obs.reduce((a,b)=>a+b)/obs.length:null;
 };
 for(const d of ids){
  if(d===o||area.length>=3&&!inside(centres[d]))continue;
  const km=centres[o].distanceTo(centres[d])/1000;
  let a,b;
  if(access){
   a=p.espera+km*p.desvio*60/p.v1;b=p.espera+km*p.desvio*60/p.v2;
  }else{
   a=trips(data.dias,d);
   if(auto){
    const driver=d in z.coche&&z.destinos[d]?z.coche[d]/z.destinos[d]:data.ajuste.cuotas[o+'-'+d];
    if(a==null||!Number.isFinite(driver))a=b=null;
    else{a*=driver*km*1.3;b=a*(1+p.adopcion/100*((1+p.inducida/100)*(1+p.vacio/100)/p.compartido-1))}
   }else b=trips(data.otros,d);
  }
  A[d]=a;B[d]=b;
  list.push([names[d],a,b,a==null||b==null?null:b-a,data.zonas[d].p2024]);
 }
 const usable=ids.filter(k=>Number.isFinite(A[k])&&Number.isFinite(B[k]));
 if(!usable.length){maps.forEach((_,i)=>districts(i,null,null,null,pick));drawArea();throw Error('No hay destinos comparables. Amplía el ámbito o cambia de hora.')}
 const sum=obj=>usable.reduce((s,k)=>s+(access?(obj[k]<=p.umbral?data.zonas[k].p2024:0):obj[k]),0);
 const a=sum(A),b=sum(B),u=access?'min':auto?'veh·km/h':'viajes/h';
 const cuts=access?[15,30,45,60]:auto?[500,1500,3000,6000]:[100,300,600,1200];
 captions(access?p.v1+' km/h':auto?'Vehículos actuales · modelo':fields.perfil.selectedOptions[0].text,access?p.v2+' km/h':auto?'Con automatización':fields.otro.selectedOptions[0].text);
 [A,B].forEach((obj,i)=>{
  districts(i,obj,cuts,u,pick);
  const top=usable.slice().sort((x,y)=>access?obj[x]-obj[y]:obj[y]-obj[x]).slice(0,5);
  for(const k of top)if(access||obj[k]>0)tip(L.polyline([centres[o],centres[k]],{color:'#f47b20',weight:access?2:1+5*obj[k]/Math.max(1,obj[top[0]]),dashArray:'5 4',interactive:false}).addTo(layers[i]),names[k]);
  mapLabel(i,centres[o],names[o]);mapLabel(i,centres[top[0]],names[top[0]]);
  legend(i,['< '+cuts[0],...cuts.map(x=>'≥ '+x),'s/d · origen','5 destinos'],[...palettes[0],'#9ba7b0','#f47b20']);
 });
 drawArea();
 const label=access?'Habitantes':u;
 stats([['A · '+label,fmt(a)],['B · '+label,fmt(b)],['Cambio',fmt(b-a)],['Pares válidos',usable.length+' / '+list.length]]);
 list.sort((a,b)=>Math.abs(b[3]??-0)-Math.abs(a[3]??-0));
 table(names[o]+' · se excluyen viajes internos',['Destino','A · '+u,'B · '+u,'Δ B − A','Padrón 2024'],list);
 describe(names[o]+' · '+(access?'Población de otros distritos cuyo centro queda a '+p.umbral+' min o menos. Las líneas naranjas unen los cinco más próximos.':'Mayor diferencia absoluta hacia '+list[0][0]+'. En naranja, los cinco destinos con más volumen.')+' Las sumas solo incluyen pares con ambos datos. Unidad del mapa: '+u+'.',
 access?'Se aplica tiempo = acceso y espera + 60 × distancia en línea recta × rodeo / velocidad. Se cuenta toda la población del distrito cuando su centro entra en el umbral. No representa isócronas de red ni empleos.':auto?'Telefonía × cuota de conductor EDM o estimada × distancia entre centros × 1,3. La fracción automatizada se multiplica por (1 + inducción) × (1 + km vacíos por km ocupado) / ocupación relativa. Se supone el mismo origen y destino. No estima congestión ni redistribución espacial de la flota.':'Telefonía del Ministerio. La media laborable usa martes, miércoles y jueves. Son viajes estimados, no personas únicas. Las diferencias entre días no identifican una causa. Si falta una observación se excluye el par de la comparación.',[...odLinks,...[...new Set([...(data.dias||[]),...(data.otros||[])])].map(x=>['Viajes · '+x.url.split('/').pop().slice(0,8),x.url])]);
}
function southeast(){
 const stage=p.avance/25,sec=data.se.secciones;
 captions('Base · IMD 2024','Escenario '+p.year+' · '+p.avance+' %');
 const list=sec.map(s=>[s.via+' · PK '+s.pk,s.imd.at(-1),s.indices[0],s.indices[stage],s.indices[stage]-s.indices[0],s.lanes||s.osm.join('+')+' OSM']).sort((a,b)=>b[3]-a[3]);
 [0,stage].forEach((k,i)=>{
  for(const r of data.se.rutas)L.polyline(r.xy.map(([x,y])=>[y,x]),{color:'#788ca1',weight:1.6,opacity:.35,interactive:false}).addTo(layers[i]);
  data.se.ambitos.forEach(a=>point(i,a.p.slice().reverse(),'#1b3853',5,a.nombre+' · saldo potencial '+fmt(a.hab)+' hab.'));
  data.se.ambitos.forEach(a=>mapLabel(i,a.p.slice().reverse(),a.nombre));
  sec.forEach(s=>{const v=s.indices[k];point(i,[s.y,s.x],v>=1?'#bd3425':v>=.85?'#eb9223':'#07827b',9,s.via+' PK '+s.pk+' · '+fmt(100*v,1)+' %')});
  legend(i,['<85 %','85–100 %','≥100 %','Desarrollo','Rutas OSM'],['#07827b','#eb9223','#bd3425','#1b3853','#788ca1']);
 });
 bounds=L.latLngBounds(sec.map(s=>[s.y,s.x]).concat(data.se.ambitos.map(a=>a.p.slice().reverse())));
 stats([['Base ≥100 %',list.filter(r=>r[2]>=1).length],['Escenario ≥100 %',list.filter(r=>r[3]>=1).length],['Mayor presión',fmt(list[0][3]*100)+' %'],['Desarrollo',p.avance+' %']]);
 table('Carga / capacidad por sección · 08–09 h',['Sección','IMD 2024','Base','Escenario','Cambio','Carriles'],list);
 describe('El mayor índice corresponde a '+list[0][0]+'. Un valor de 1 indica que el flujo modelizado iguala la capacidad supuesta. Las líneas son itinerarios de referencia y los puntos son aforos, no tramos completos.',
 'IMD × 7 % más viajes asignados según el saldo de cinco desarrollos. Capacidad de referencia de 1.800 veh/h por carril. Se consultan las cinco etapas del modelo existente. Los valores iniciales de 50 % para 2030 y 100 % para 2040 son hipótesis editables, sin calendario oficial ni aforos de giro de validación. © OpenStreetMap contributors · ODbL.',[['Estudio completo','../?estudio=movilidad&modo=sureste'],['Datos y procedencia','sureste.json'],['Metodología','https://github.com/Ntizar/OpenInfraES/tree/main/scripts/sureste'],['OSM','https://www.openstreetmap.org/copyright']]);
}
async function rings(via){
 if(via==='M-30'){
  const d=await get('aforos-urbanos.json');
  return [2024,2025].map(y=>d.datos.filter(r=>r.anio===y&&r.via.includes(via)).map(r=>({id:r.estacion+' '+r.sentido,v:r.media,xy:[r.lat,r.lon]})));
 }
 if(via==='M-45')return Promise.all([2023,2024].map(async y=>(await get('../datos/trafico-madrid-anual/'+y+'.geojson')).features.filter(f=>f.properties.carretera===via).map(f=>({id:f.properties.estacion+' · PK '+f.properties.pk_inicio+'–'+f.properties.pk_fin,v:f.properties.imd,g:f.geometry}))));
 const meta=await get('datos/estaciones.json');
 return Promise.all((via==='M-50'?[2017,2018]:[2023,2024]).map(async y=>(await get('datos/anual/'+y+'.json')).filas.flatMap(([id,v])=>{
  const r=meta.estaciones[id];return r?.carretera===via&&Number.isFinite(r.lon)&&r.lat?[{id:id+' · PK '+r.pk,v,xy:[r.lat,r.lon]}]:[];
 })));
}
function roads(){
 const [old,now]=data.rings,urban=p.via==='M-30',year=urban?2025:p.via==="M-50"?2018:2024;
 const unique=(list,id)=>list.filter(r=>r.id===id).length===1;
 const pairs=now.map(r=>({...r,a:old.find(x=>x.id===r.id)?.v,b:r.v})).filter(r=>unique(old,r.id)&&unique(now,r.id)&&Number.isFinite(r.a)&&Number.isFinite(r.b)&&r.a+r.b>0);
 const err=contraste(pairs);if(!err)throw Error('No se han encontrado secciones comparables.');
 const cuts=urban?[5000,10000,20000,30000]:[30000,60000,100000,150000];
 bounds=L.latLngBounds([]);
 maps.forEach((_,i)=>districts(i,null,null,null,null));
 captions('Observado '+(year-1),(p.extra?'Hipótesis sobre ':'Observado ')+year+(p.extra?' · '+p.extra+' %':''));
 for(const r of pairs){
  r.sim=r.b*(1+p.extra/100);
  [r.a,r.sim].forEach((v,i)=>{
   const color=ramp(v,cuts),t=r.id+' · '+fmt(v)+' veh/día';
   if(r.g){const l=L.geoJSON(r.g,{style:{weight:6,color}}).addTo(layers[i]);tip(l,t);bounds.extend(l.getBounds())}
   else{point(i,r.xy,color,9,t);bounds.extend(r.xy)}
  });
 }
 maps.forEach((_,i)=>legend(i,['< '+fmt(cuts[0]),...cuts.map(x=>'≥ '+fmt(x))],palettes[0]));
 stats([['Secciones',err.n],['MAE · veh/día',fmt(err.mae)],['RMSE · veh/día',fmt(err.rmse)],['Sesgo · veh/día',fmt(err.sesgo)]]);
 const records=pairs.map(r=>[r.id,r.a,r.b,r.sim,r.sim-r.a]).sort((a,b)=>Math.abs(b[4])-Math.abs(a[4]));
 table(p.via+' · vehículos por día',['Sección',String(year-1),String(year),'B','B − A'],records);
 describe('La mayor diferencia absoluta está en '+records[0][0]+' ('+fmt(records[0][4])+' veh/día). No sumes secciones sucesivas. El mapa B cambia con el tráfico adicional. Las métricas se calculan siempre con los dos años observados.',
 'Prueba histórica de persistencia: se predice el segundo año con el primero. MAE = media del error absoluto, RMSE = raíz del error cuadrático medio, sesgo = media de predicción menos observación. Solo claves únicas coincidentes. No mide la precisión de una nueva infraestructura. El aumento uniforme es una sensibilidad, no una estimación causal de demanda inducida. '+(urban?'Puntos urbanos en avenida del Manzanares, por sentido. No cubren la M-30 completa.':p.via==='M-50'?'Dos estaciones de cobertura, con cero días de conteo consignados. IMD publicada en 2017–18, sin medición continua ni inferencia actual.':'IMD anual por estación o tramo. No equivale a capacidad.'),[['Estudio por vía','../?estudio=movilidad&modo=vias'],...[year-1,year].map(y=>[String(y),urban?'aforos-urbanos.json':p.via==='M-45'?'../datos/trafico-madrid-anual/'+y+'.geojson':'datos/anual/'+y+'.json'])]);
}
function snapshot(){return {caso:mode,t:document.documentElement.dataset.tema,...p,...(area.length?{area:JSON.stringify(area)}:{}),...(mode==='linea'?{paradas:stops.join(',')}:{})}}
function disable(flag){for(const id of ['save','print','share','download','mcp','svg'])$(id).disabled=flag; $('mcp').hidden=!request}
async function render(zoom=false){
 $('segments').replaceChildren();$('segments').hidden=true;
 const token=++seq;request=null;disable(true);$('status').textContent='Actualizando…';
 for(const id of ['stats','explain','table','tableTitle','method','cap0','cap1'])$(id).replaceChildren();
 document.querySelectorAll('.legend').forEach(el=>el.replaceChildren());
 layers.forEach(l=>l.clearLayers());
 try{
  p={};
  for(const [k,input] of Object.entries(fields)){
   if(!input.checkValidity()||input.value==='')throw Error('Revisa '+input.parentElement.firstChild.textContent+' ('+input.min+'–'+input.max+', paso '+input.step+').');
   p[k]=input.type==='number'||['hora','year'].includes(k)?Number(input.value):input.value;
  }
  const daysOf=k=>Promise.all(profile[k].map(n=>get('od/2025-03-'+n+'.json')));
  const payload=await Promise.all([p.perfil&&daysOf(p.perfil),p.otro&&daysOf(p.otro),p.via&&rings(p.via),mode==='sureste'&&get('sureste.json'),
   !['anillos','sureste'].includes(mode)&&get('movilidad-madrid.json'),
   ['auto','linea'].includes(mode)&&get('od/ajuste.json'),
   mode==='linea'&&get('od/rutas-od.json')]);
  if(token!==seq)return;
  [data.dias,data.otros,data.rings,data.se]=payload;
  data.zonas=payload[4]?.zonas;data.ajuste=payload[5];data.rutas=payload[6];
  bounds=L.latLngBounds(Object.values(centres));
  if(mode==='linea')line();else if(mode==='sureste')southeast();else if(mode==='anillos')roads();else zones();
  $('status').textContent='';disable(false);if(zoom)fit();
  history.replaceState(null,'','?'+new URLSearchParams(snapshot()));
 }catch(e){if(token!==seq)return;$('status').textContent=e.message;add($('status'),'button','Reintentar').onclick=()=>render(true)}
}
function open(k,init=false){
 if(!ready)return;
 drawing=false;area=[];
 if(init&&params.has('area')&&['viajes','auto','acceso'].includes(k)){
  try{const a=JSON.parse(params.get('area'));if(Array.isArray(a)&&a.length<=30&&a.every(x=>Array.isArray(x)&&x.length===2&&x.every(Number.isFinite)&&Math.abs(x[0])<85&&Math.abs(x[1])<=180))area=a}catch{}
 }
 mode=k;$('title').textContent=modes[k][1];$('intro').textContent=modes[k][2];
 for(const b of $('nav').children)b.setAttribute('aria-pressed',b.dataset.mode===k);
 settings(init);mobile(0);render(true);$('panel').open=innerWidth>940;
}
function download(name,txt,type){
 const url=URL.createObjectURL(new Blob([txt],{type})),a=document.createElement('a');a.href=url;a.download='Madrid-'+mode+'.'+name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$('save').onclick=()=>download('csv','\uFEFF'+[headers,...rows].map(r=>r.map(x=>'"'+(x==null?'':typeof x==='number'?String(x).replace('.',','):x).replaceAll('"','""')+'"').join(';')).join('\r\n'),'text/csv');
$('download').onclick=()=>download('json',JSON.stringify({parametros:snapshot(),columnas:headers,filas:rows,lectura:$('explain').textContent,fuentes:source.map(([k,u])=>[k,new URL(u,location.href).href]),mcp:request},null,2),'application/json');
async function copy(txt){try{await navigator.clipboard.writeText(txt);$('status').textContent='Copiado'}catch{prompt('Copia el contenido',txt)}}
$('svg').onclick=()=>{
 const root=document.createElementNS('http://www.w3.org/2000/svg','svg');
 const node=(type,attrs,parent=root,txt='')=>{
  const n=document.createElementNS(root.namespaceURI,type);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
  n.textContent=txt;parent.append(n);return n;
 };
 const m=maps.find(m=>m.getContainer().offsetWidth),{x:w,y:h}=m.getSize(),W=Math.max(w,450);
 root.setAttribute('viewBox','0 0 '+(2*W+36)+' '+(h+140));
 root.setAttribute('font-family','sans-serif');root.setAttribute('fill','#102b48');
 node('rect',{width:'100%',height:'100%',fill:'white'});
 node('text',{x:12,y:23,'font-size':16,'font-weight':700},root,$('title').textContent);
 const xy=a=>m.latLngToContainerPoint(a);
 const shape=a=>a[0]?.lat!==undefined?'M'+a.map(ll=>{const t=xy(ll);return t.x+','+t.y}).join('L'):a.map(shape).join(' ');
 layers.forEach((group,i)=>{
  const dx=12+i*(W+12);
  node('text',{x:dx,y:48,'font-size':14},root,$('cap'+i).textContent);
  const g=node('svg',{x:dx,y:60,width:w,height:h,overflow:'hidden'});
  node('rect',{width:w,height:h,fill:'#e8eff3'},g);
  function paint(l){
   if(l.eachLayer){l.eachLayer(paint);return}
   const o=l.options,a={stroke:o.color,'stroke-width':o.weight,'stroke-opacity':o.opacity,'fill-opacity':o.fillOpacity,fill:o.fill?o.fillColor||o.color:'none','fill-rule':'evenodd'};
   if(o.dashArray)a['stroke-dasharray']=o.dashArray;
   if(l.getLatLngs)node('path',{...a,d:shape(l.getLatLngs())},g);
   else if(l.getLatLng){
    const t=xy(l.getLatLng());
    if(l.getRadius)node('circle',{...a,cx:t.x,cy:t.y,r:l.getRadius()},g);
    else if(o.icon?.options.html){
     const v=o.icon.options.html;
     node('text',{x:t.x,y:t.y+(typeof v==='string'?4:20),'text-anchor':'middle','font-size':12,stroke:'white','stroke-width':3,'paint-order':'stroke'},g,typeof v==='string'?v:v.textContent);
    }
   }
  }
  group.eachLayer(paint);
  document.querySelectorAll('.legend')[i].querySelectorAll('span').forEach((el,k)=>{
   const x=dx+(k%4)*110,y=h+79+Math.floor(k/4)*18;
   node('rect',{x,y:y-10,width:10,height:10,fill:el.firstChild.style.backgroundColor});
   node('text',{x:x+14,y,'font-size':11},root,el.textContent);
  });
 });
 node('text',{x:12,y:h+126,'font-size':11},root,'OpenInfraES · Madrid · '+mode+' · Escenario exploratorio · CRTM / Ministerio de Transportes / Comunidad y Ayuntamiento de Madrid · © OpenStreetMap contributors');
 download('svg',new XMLSerializer().serializeToString(root),'image/svg+xml');
};
$('share').onclick=()=>copy(location.href);$('mcp').onclick=()=>copy(JSON.stringify(request));
let beforePrint=null;
function preparePrint(){
 if(beforePrint)return;
 const m=maps.find(m=>m.getContainer().offsetWidth);
 beforePrint={theme:document.documentElement.dataset.tema,panel:$('panel').open,method:$('method').parentElement.open,center:m.getCenter(),zoom:m.getZoom()};
 applyTheme('claro');$('panel').open=true;$('method').parentElement.open=true;
 document.body.classList.add('paper');
 syncing=true;maps.forEach(m=>m.invalidateSize({pan:false}));syncing=false;
 fit();
}
function restorePrint(){
 if(!beforePrint)return;
 const old=beforePrint;beforePrint=null;
 applyTheme(old.theme);$('panel').open=old.panel;$('method').parentElement.open=old.method;
 document.body.classList.remove('paper');
 syncing=true;maps.forEach(m=>{m.invalidateSize({pan:false});m.setView(old.center,old.zoom,{animate:false})});syncing=false;
}
window.addEventListener('beforeprint',preparePrint);
window.addEventListener('afterprint',restorePrint);
$('print').onclick=()=>{preparePrint();requestAnimationFrame(()=>requestAnimationFrame(()=>{window.print();restorePrint()}))};
for(const [k,[label]] of Object.entries(modes)){const b=add($('nav'),'button',label);b.dataset.mode=k;b.onclick=()=>open(k)}
disable(true);
async function start(){
 try{
  const shapes=await get('../datos/crtm-esm24.geojson');

  for(const id of ids){
   const f=shapes.features.find(x=>x.properties.zt84===id);geo[id]=f;names[id]=f.properties.nombre;
   centres[id]=L.geoJSON(f).getBounds().getCenter();
  }
  ready=true;open(mode,true);
 }catch(e){$('status').textContent='Datos de Madrid no disponibles. ';add($('status'),'button','Reintentar').onclick=start}
}
start();
})();
