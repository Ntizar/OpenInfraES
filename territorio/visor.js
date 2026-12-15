// Adaptación del perfil municipal al registro de capas del visor principal.
function pct(x,y){return y?100*x/y:null}
function iniciarTerritorio(){
 const box=document.createElement('details')
 box.id='territorial'
 box.className='grupo'
 box.innerHTML=`<summary class="carpeta">Indicadores territoriales <small class="cuenta"></small></summary>
 <section id="selector-atlas">
 <select id="prov-atlas" aria-label="Provincia"></select>
 <select id="nivel-atlas" aria-label="Ámbito"></select>
 <input id="filtro-atlas" type="search" aria-label="Filtrar indicadores" placeholder="Población, empleo, elecciones…">
 <select id="variable-atlas" aria-label="Indicador"></select>
 <button class="chip" id="anadir-atlas" disabled>Añadir al mapa</button>
 <button class="chip" id="csv-atlas" disabled>Descargar tabla CSV</button>
 <div id="nota-atlas" role="status"></div>
 <div id="zonas-atlas"></div></section>`
 panel.prepend(box)
 const prov=$('#prov-atlas'),nivel=$('#nivel-atlas'),filtro=$('#filtro-atlas'),variable=$('#variable-atlas')
 const add=$('#anadir-atlas'),csv=$('#csv-atlas'),nota=$('#nota-atlas'),zonas=$('#zonas-atlas')
 let catalogo,actual,turno=0
 const cargar=async ruta=>{
   const r=await fetch(ruta+'?v='+VER_DATOS)
   if(!r.ok)throw Error(ruta)
   return r.json()
 }
 function lista(){
   return catalogo ||= cargar('territorio/provincias.json').catch(e=>{catalogo=null;throw e})
 }
 const cache=new Map()
 function obtener(code,n){
   const key=code+n
   if(!cache.has(key)){
    if(cache.size>=4)cache.delete(cache.keys().next().value)
    cache.set(key,crear(code,n).catch(e=>{cache.delete(key);throw e}))
   }
   return cache.get(key)
 }
 async function crear(code,n){
   const p=(await lista()).provincias.find(x=>x.codigo===code)
   if(!p||!['municipio','distrito','barrio'].includes(n)||(code!=='28'&&n!=='municipio'))throw Error('Ámbito inválido')
   const local=n!=='municipio',scope=local?'Madrid · '+n:p.nombre
   const file=local?'datos/madrid-'+basesAtlas[n]+'.geojson':p.geometria.replace(/^\.\.\//,'')
   const metrics=new Map(),rows={}
   function incluir(name,unit,note,group,fn){
     if(!metrics.has(name))metrics.set(name,{name,unit,note,group,fn})
   }
   if(!local){
     const [tabla,votos]=await Promise.all([cargar('territorio/'+p.fichero),code==='28'?cargar('territorio/13-28m.json'):null])
     const geo={features:Object.keys(tabla.filas).map(codigo=>({properties:{codigo}}))}
     const mm=municipales({clave:'codigo',municipios:p.municipios},geo,tabla,votos)
     for(const {properties:r} of geo.features)rows[r.codigo]=r
     for(const [name,[unit,get,note,group]] of Object.entries(mm))incluir(name,unit,note,group,r=>get(r,r.e))
   }else{
     const gj=await leerPoligonosAtlas({fichero:file})
     for(const {properties:r} of gj.features)rows[r.codigo]={...r}
     for(const y of [2025,2024,2023])incluir('Siniestros '+y,'Casos','Policía Municipal de Madrid','Seguridad vial',r=>r[y===2025?'siniestros':'siniestros_'+y])
     incluir('Variación 2023–25','%','Base 2023','Seguridad vial',r=>pct(r.siniestros-r.siniestros_2023,r.siniestros_2023))
     for(const k of ['peaton','bicicleta'])incluir(k==='peaton'?'Con peatón 2025':'Con bicicleta 2025','%','Sobre siniestros registrados','Seguridad vial',r=>pct(r['con_'+k],r.siniestros))
     if(n==='distrito'){
       const v=await cargar('territorio/28m.json')
       for(const r of Object.values(rows))r.e=v[r.codigo]
       const electoral=(name,unit,get)=>incluir('28M · '+name,unit,'RTVE / Interior · Municipales 2023','Elecciones 28M',r=>get(r.e))
       electoral('Participación','%',e=>pct(e.emitidos,e.emitidos+e.abstenciones))
       electoral('Margen de victoria','pp',e=>{const [a,b]=Object.values(e.votos).sort((a,b)=>b-a);return pct(a-b,e.emitidos-e.nulos)})
       for(const k of Object.keys(v['01'].votos))electoral(k,'%',e=>pct(e.votos[k],e.emitidos-e.nulos))
     }
   }
   if(code==='28'){
     const a=await atlasMadrid()
     for(const [k,m] of Object.entries(a.meta))if(m.escalas.includes(n)){
       const name=metrics.has(m.nombre)?m.nombre+' · Atlas':m.nombre
       incluir(name,m.unidad,m.fuente||'Atlas de Madrid','Atlas de Madrid',r=>a.datos[n][r.codigo]?.[k])
       metrics.get(name).source=m.url||'datos/atlas_madrid.json'
     }
   }
   for(const m of metrics.values()){
     let hash=2166136261
     for(const ch of m.name)hash=Math.imul(hash^ch.charCodeAt(0),16777619)
     m.id='terr-'+code+'-'+n+'-'+(hash>>>0).toString(36)
   }
   return {p,n,scope,file,metrics,rows,local}
 }
 function registrar(a,m){
   const rows={}
   for(const [codigo,r] of Object.entries(a.rows)){
     const v=m.fn(r)
     rows[codigo]={nombre:r.nombre,indicador:Number.isFinite(v)?v:null}
   }
   const k='indicador'
   const meta={nombre:a.scope+' · '+m.name,unidad:m.unit,escalas:[a.n],url:new URL(m.source||(m.group==='Elecciones 28M'?(a.local?'territorio/28m.json':'territorio/13-28m.json'):a.local?a.file:'territorio/'+a.p.fichero),location.href).href}
   return registrarIndicador({datos:{[a.n]:rows},meta:{[k]:meta}},a.n,k,{id:m.id,file:a.file,note:m.note})
 }
 function tabla(){
   const m=actual?.metrics.get(variable.value)
   zonas.replaceChildren()
   add.disabled=!m
   if(!m){nota.textContent='Sin coincidencias';return}
   nota.textContent=m.note||''
   const fragment=document.createDocumentFragment()
   const fmt=new Intl.NumberFormat('es-ES',{maximumFractionDigits:2})
   for(const r of Object.values(actual.rows).sort((a,b)=>(m.fn(b)??-Infinity)-(m.fn(a)??-Infinity))){
     const v=m.fn(r),b=document.createElement('button')
     b.type='button';b.textContent=r.nombre+' · '+(Number.isFinite(v)?fmt.format(v)+' '+m.unit:'Sin dato')
     b.onclick=()=>activar(r.codigo)
     fragment.append(b)
   }
   zonas.append(fragment)
 }
 function opciones(){
   if(!actual)return
   const q=sinTildes(filtro.value).trim().split(/\s+/),groups=new Map()
   variable.replaceChildren()
   for(const m of actual.metrics.values()){
     if(!q.every(t=>sinTildes(m.group+' '+m.name).includes(t)))continue
     if(!groups.has(m.group)){
       const g=document.createElement('optgroup');g.label=m.group;groups.set(m.group,g);variable.append(g)
     }
     groups.get(m.group).append(new Option(m.name+' · '+m.unit,m.name))
   }
   tabla()
 }
 async function cambiar(){
   const seq=++turno
   actual=null;csv.disabled=add.disabled=true;variable.replaceChildren();zonas.replaceChildren()
   nota.textContent='Cargando indicadores…'
   try{
     const a=await obtener(prov.value,nivel.value)
     if(seq!==turno)return
     actual=a;csv.disabled=false;opciones()
   }catch(e){if(seq===turno)nota.textContent='No se pudo cargar. Vuelve a abrir el panel para reintentar.'}
 }
 function niveles(){
   nivel.replaceChildren(new Option('Municipios','municipio'))
   if(prov.value==='28')nivel.append(new Option('Distritos de Madrid','distrito'),new Option('Barrios de Madrid','barrio'))
   cambiar()
 }
 async function abrir(code){
   if(!prov.options.length){
     nota.textContent='Cargando provincias…'
     try{
       const cat=await lista()
       if(!prov.options.length)for(const [ccaa,grupo] of agruparProvincias(cat)){
         const g=document.createElement('optgroup');g.label=ccaa
         for(const p of grupo.provincias)g.append(new Option(p.nombre+' · '+p.municipios,p.codigo))
         prov.append(g)
       }
       const center=mapa.getCenter()
       const enZona=cat.provincias.filter(({bbox:[x,y,u,v]})=>center.lng>=x&&center.lng<=u&&center.lat>=y&&center.lat<=v)
       prov.value=code||(mapa.getZoom()>=8&&enZona.length===1?enZona[0].codigo:'28')
     }catch(e){nota.textContent='No se pudo cargar el catálogo. Cierra y abre para reintentar.';return}
   }
   if(code)prov.value=code
   if(code||!actual)niveles()
 }
 async function activar(codigo){
   const a=actual,m=a?.metrics.get(variable.value)
   if(!m)return
   const seq=turno
   try{
     const gj=await leerPoligonosAtlas({fichero:a.file})
     if(seq!==turno||variable.value!==m.name)return
     const f=codigo&&gj.features.find(f=>(a.local?String(f.properties.codigo):String(f.properties.cod_ine).padStart(5,'0'))===codigo)
     const [x,y,u,v]=a.p.bbox
     const bounds=f?L.geoJSON(f).getBounds():a.local?[[40.30,-3.89],[40.65,-3.51]]:[[y,x],[v,u]]
     const id=registrar(a,m)
     mapa.fitBounds(bounds,{animate:false,padding:[18,18]})
     ponerCapa(id,true)
     nota.textContent='Capa activa · '+m.name+' · '+(m.note||'')
     if(matchMedia('(max-width:820px)').matches)plegarHud(false)
   }catch(e){console.error(e);nota.textContent='No se pudo dibujar la capa. Pulsa para reintentar.'}
 }
 csv.onclick=()=>{
   const a=actual,mm=[...a.metrics.values()]
   const rows=[['codigo','zona',...mm.map(m=>m.name+' ('+m.unit+')')],...Object.values(a.rows).map(r=>[r.codigo,r.nombre,...mm.map(m=>m.fn(r))])]
   descargar('openinfraes-'+a.p.codigo+'-'+a.n+'.csv','\ufeff'+rows.map(row=>row.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(';')).join('\r\n'),'text/csv')
 }
 prov.onchange=niveles;nivel.onchange=cambiar;variable.onchange=tabla;filtro.oninput=opciones
 add.onclick=()=>activar()
 box.ontoggle=()=>{if(box.open&&!actual&&!prov.options.length)abrir();else if(box.open&&!actual)cambiar()}
 return {madrid(){abrirMesa(false);box.open=true;filtro.value='';abrir('28');panel.scrollTop=0},
 async restaurar(id){
   const [,code,n]=id.split('-'),a=await obtener(code,n)
   const m=[...a.metrics.values()].find(m=>m.id===id)
   if(m)registrar(a,m)
 }}
}
