// Estudio independiente por territorio. Los períodos y unidades pertenecen a cada indicador.
(() => {
  const madrid = { nombre:"Comunidad de Madrid", datos:"historico/movilidad-madrid.json?v=4",
    limites:"datos/crtm-esm24.geojson", campo:"zt84", capa:"crtm-esm24", inicio:"28074" };
  const dialog = document.createElement("dialog");
  dialog.id="estudio-movilidad";
  dialog.setAttribute("aria-labelledby","mov-title");
  dialog.innerHTML = `
<style>
#estudio-movilidad{width:min(960px,96vw);max-width:100%;max-height:92dvh;background:var(--panel-solido);color:var(--tinta);border:1px solid var(--borde);padding:0;border-radius:16px;overscroll-behavior:contain;font:14px/1.45 system-ui;margin:auto;overflow:auto}
#estudio-movilidad::backdrop{background:#010810ba}
#estudio-movilidad header{display:flex;align-items:center;justify-content:space-between;background:var(--panel-solido);padding:10px 18px;position:sticky;top:0;z-index:1100;border-bottom:1px solid var(--borde)}
#estudio-movilidad h2{font-size:19px;margin:0}
#estudio-movilidad :is(small,label,summary){color:var(--suave);font-size:13px}
#estudio-movilidad :is(button:not(.leaflet-control button),select){border-radius:8px;min-height:44px;background:var(--fondo);border:1px solid var(--borde);color:var(--tinta);font:inherit;padding:6px 10px;cursor:pointer}
#estudio-movilidad select{width:100%;margin:4px 0;font-size:16px!important}
#estudio-movilidad :is(button,a,summary){color:var(--cian)}
#estudio-movilidad #mov-close{font-size:26px;width:44px;color:var(--cian);padding:0}
#mov-grid{display:grid;grid-template-columns:1fr 1.1fr;gap:20px;padding:16px 20px}
#mov-grid[hidden]{display:none}
#mov-grid section{min-width:0}
#mov-map{height:325px;background:var(--fondo);border-radius:10px;margin:8px 0;isolation:isolate}
#mov-grid h3{margin:12px 0 6px;font-size:15px}
#mov-grid .pair{display:flex;justify-content:space-between;gap:10px;padding:5px 0;border-bottom:1px solid var(--borde)}
#mov-grid strong{color:var(--cian);font-variant-numeric:tabular-nums;white-space:nowrap}
#mov-key{display:flex;gap:8px;flex-wrap:wrap;font-size:12px}
#mov-key i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:4px}
#mov-grid summary{cursor:pointer;list-style:none;padding:10px 0;display:flex;justify-content:space-between}
#mov-grid summary::-webkit-details-marker{display:none}
#mov-grid summary:after{content:"＋";color:var(--cian)}
#mov-grid details[open] summary:after{content:"−"}
#mov-grid footer{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
#mov-grid #mov-open{background:var(--cian);color:#00141d;font-weight:650}
#mov-msg{padding:18px}
@media(max-width:720px){#mov-grid{grid-template-columns:100%;padding:12px;gap:12px}#mov-map{height:220px}#estudio-movilidad{width:100vw;max-height:96dvh}#mov-grid section:first-child details{display:none}}
</style>
<header><div><h2 id="mov-title">Estudios de movilidad</h2><small id="mov-area"></small></div><button id="mov-close" aria-label="Cerrar estudio" autofocus>×</button></header>
<div id="mov-msg" role="status">Cargando zonas y series…</div>
<div id="mov-grid" hidden>
<section>
<label>Indicador del mapa<select id="mov-metric">
<option>Transporte público · 2018 (%)</option><option>Viajes internos · 2018 (%)</option>
<option>Saldo de viajes · 2024</option><option>Cambio de población · 2018–24 (%)</option>
<option value="vias">Tráfico por vía · IMD y aforos</option></select></label>
<div id="mov-roadControls" hidden>
<label>Red<select id="mov-network"><option value="estatal">Estatal · estaciones</option><option value="tramos">Madrid · tramos autonómicos</option><option value="puntos">Madrid · estaciones autonómicas</option><option value="urbana">Madrid capital · calles por sentido</option></select></label>
<label>Año<select id="mov-year"></select></label>
<label>Carretera o calle<select id="mov-road"></select></label>
<label>Tramo o punto de aforo<select id="mov-point"></select></label>
<small>© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> · En naranja, sección seleccionada</small>
</div>
<div id="mov-map" aria-label="Selecciona una zona del mapa"></div>
<div id="mov-key"></div>
<footer><button id="mov-open">Ver zona en el visor</button><button id="mov-reset">Restablecer vista</button></footer>
</section>
<section>
<div id="mov-zones"><label>Zona de estudio<select id="mov-zone"></select></label>
<div id="mov-data" aria-live="polite"></div>
<footer><button id="mov-csv">Descargar CSV de la zona</button></footer>
<details><summary>Fuentes y método</summary>
<p>Powered by CRTM · datos explotados. <a href="https://datos.comunidad.madrid/dataset/resultados-edm2018" target="_blank" rel="noopener">EDM 2018</a>. Viajes en día laborable por origen ponderados con ELE_G_POND_ESC2. Transporte público regional por modo principal (códigos 1 a 6). Se muestran destinos externos a la zona dentro de la región con al menos diez registros. Las estimaciones tienen incertidumbre muestral.</p>
<p><a href="https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf" target="_blank" rel="noopener">ESM 2024 · tabla 29</a>. La generación se asocia al domicilio en viajes basados en casa. No equivale al origen físico de 2018. Saldo = atraídos menos generados.</p>
<p><a href="https://www.ine.es/jaxiT3/Tabla.htm?t=2881" target="_blank" rel="noopener">INE · población municipal</a> en municipios. <a href="https://datos.madrid.es/dataset/300557-0-poblacion-distrito-barrio" target="_blank" rel="noopener">Ayuntamiento de Madrid · padrón a 1 de enero</a> (CC BY 4.0), suma de barrios por distrito.</p></details></div>
<div id="mov-roadInfo" hidden><button id="mov-export">CSV de la vía</button><div id="mov-detail" aria-live="polite"></div></div>
</section></div>`;
  document.body.append(dialog);
  const el = id => dialog.querySelector("#mov-"+id);
  const fmt = n => n.toLocaleString("es-ES",{useGrouping:"always",maximumFractionDigits:1});
  const cambio = (a,b) => a>0 ? (b/a-1)*100 : null;
  const pct = n => n==null ? "Sin dato" : fmt(n)+" %";
  const add = (parent,tag,text) => {
    const node=document.createElement(tag); node.textContent=text; parent.append(node);return node;
  };
  const colors=["#174a83","#137da7","#1fc9ce","#f3bb55","#ed704d"];
  const metrics=[
    [d=>100*d.tp/d.viajes,[10,20,30,40]],
    [d=>100*d.internos/d.viajes,[20,40,60,80]],
    [d=>d.p.saldo,[-50000,-10000,10000,50000]],
    [d=>cambio(d.p2018,d.p2024),[0,5,10,20]],
  ];
  let map, group, zones, selected, loading=false;
  const zone=el("zone"), metric=el("metric");
  function paint(){
    const [value,limits]=metrics[metric.selectedIndex];
    const key=el("key");key.replaceChildren();
    const label=(n,i)=>i===0?"< "+fmt(limits[0]):i===4?"≥ "+fmt(limits[3]):fmt(limits[i-1])+" a < "+fmt(n);
    [...colors,"#596576"].forEach((color,i)=>{
      const item=add(key,"span","");add(item,"i","").style.background=color;
      item.append(i===5?"Sin dato":label(limits[i],i));
    });
    for(const [id,d] of Object.entries(zones)){
      const n=value(d), active=id===selected;
      d.layer.setStyle({fillColor:Number.isFinite(n)?colors[limits.filter(t=>t<=n).length]:"#596576",
        fillOpacity:.91,weight:active?3:.7,color:active?"#fff":"#101d2a"});
      d.layer.unbindTooltip();
      const tip=document.createElement("span");
      tip.textContent=d.p.nombre+" · "+(Number.isFinite(n)?fmt(n)+(metric.selectedIndex===2?" viajes":" %"):"Sin dato");
      d.layer.bindTooltip(tip,{sticky:true});
    }
    zones[selected].layer.bringToFront();
  }
  const network=el("network"),year=el("year"),road=el("road"),point=el("point");
  let features=[], roadsLayer, tiles, epoch=0;
  const inRoads=()=>metric.value==="vias";
  const get=async path=>{
    const r=await fetch(path);
    if(!r.ok)throw Error(path);
    return r.json();
  };
  const pk=n=>n==null?"sin PK":String(n).replace(".",",");
  const desc=f=>f.perfil?f.estacion+" · "+f.sentido:
    (f.geometry.type==="Point"?"PK "+pk(f.km):"PK "+pk(f.pk_inicio)+" – "+pk(f.pk_fin))+" · "+f.estacion;
  async function roadRows(net,y){
      let rows;
      if(net==="estatal"){
        const [meta,data]=await Promise.all([get("historico/datos/estaciones.json"),get("historico/datos/anual/"+y+".json")]);
        rows=data.filas.map(([id,imd,ligeros,pesados])=>{
          const p=meta.estaciones[id];
          if(!p?.carretera||!Number.isFinite(p.lat)||!Number.isFinite(p.lon)||!p.lat)return null;
          return {via:p.carretera,estacion:id,km:p.pk,imd,pesados,geometry:{type:"Point",coordinates:[p.lon,p.lat]}};
        }).filter(Boolean);
      }else if(net==="urbana"){
        rows=(await get("historico/aforos-urbanos.json")).datos.filter(d=>d.anio===y)
          .map(d=>({...d,geometry:{type:"Point",coordinates:[d.lon,d.lat]}}));
      }else{
        const folder=net==="tramos"?"trafico-madrid-anual":"trafico-madrid-estaciones-anual";
        rows=(await get("datos/"+folder+"/"+y+".geojson")).features.map(f=>({...f.properties,via:f.properties.carretera,geometry:f.geometry}));
      }
      return rows;
  }
  async function roads(){
    const token=++epoch;
    const on=inRoads();
    el("area").textContent=on?"Aforos por vía y sección":madrid.nombre+" · Powered by CRTM";
    if(roadsLayer)map.removeLayer(roadsLayer);
    el("roadControls").hidden=el("roadInfo").hidden=!on;
    for(const id of ["zones","key","open"])el(id).hidden=on;
    if(!on){
      if(tiles)map.removeLayer(tiles);
      group.addTo(map);paint();fit();return;
    }
    map.removeLayer(group);
    if(!tiles)tiles=L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{maxZoom:19});
    tiles.addTo(map);
    const net=network.value;
    const prev=road.value;
    const previous=current[+point.value];
    current=[];
    const years=net==="urbana"?[2025,2024]:[2024,2023,2022,2021,2020,2019,2018];
    const y=years.includes(+year.value)?+year.value:years[0];
    year.replaceChildren(...years.map(a=>new Option(a,a)));year.value=y;
    features=[];road.replaceChildren();point.replaceChildren();
    el("detail").textContent="Cargando aforos…";el("export").disabled=true;
    try{
      const rows=await roadRows(net,y);
      if(token!==epoch)return;
      features=rows.filter(f=>f.via&&Number.isFinite(f.imd??f.media));
      const names=[...new Set(features.map(f=>f.via))].sort((a,b)=>a.localeCompare(b,"es",{numeric:true}));
      if(!names.length)throw Error("Sin aforos");
      road.replaceChildren(...names.map(v=>new Option(v,v)));
      const preferred=net==="urbana"?"Calle San Cipriano":net==="estatal"?"A-3":"M-45";
      road.value=names.includes(prev)?prev:names.includes(preferred)?preferred:names[0];
      drawRoad(previous);
    }catch(e){if(token===epoch)el("detail").textContent="Sin datos disponibles. Cambia de año o red para reintentar.";}
  }
  let current=[];
  function drawRoad(previous){
    if(!features.length)return;
    if(roadsLayer)map.removeLayer(roadsLayer);
    current=features.filter(f=>f.via===road.value).sort((a,b)=>(a.km??0)-(b.km??0));
    if(network.value==="tramos")current.sort((a,b)=>a.pk_inicio-b.pk_inicio);
    point.replaceChildren(...current.map((f,i)=>new Option(desc(f),i)));
    const index=previous?current.findIndex(f=>f.via===previous.via&&desc(f)===desc(previous)):-1;
    if(index>=0)point.value=index;
    roadsLayer=L.featureGroup().addTo(map);
    current.forEach((f,i)=>{
      const layer=L.geoJSON({type:"Feature",properties:{},geometry:f.geometry},{
        pointToLayer:(_,p)=>L.circleMarker(p,{radius:7,fillOpacity:1})
      }).addTo(roadsLayer);
      const tip=document.createElement("span");
      tip.textContent=f.via+" · "+desc(f)+" · "+fmt(f.imd??f.media)+" veh/día";
      layer.bindTooltip(tip);
      layer.on("click",()=>{point.value=i;detail(false);});
    });
    el("export").disabled=false;
    detail(false);map.fitBounds(roadsLayer.getBounds(),{maxZoom:15,padding:[18,18]});
  }
  function detail(zoom){
    const f=current[+point.value],root=el("detail");
    root.replaceChildren();
    roadsLayer.getLayers().forEach((l,i)=>{
      const active=i===+point.value;
      l.setStyle({color:active?"#e04f00":"#14539b",weight:active?6:3,fillColor:active?"#ff8319":"#2676bc"});
      if(active){l.bringToFront();if(zoom)map.fitBounds(l.getBounds(),{maxZoom:16,padding:[18,18]});}
    });
    add(root,"h3",f.via+" · "+year.value);
    add(root,"div",desc(f));
    add(root,"h3",fmt(f.imd??f.media)+" veh/día");
    const history=add(root,"button","Comparar años en esta sección");
    history.type="button";
    const results=add(root,"div","");
    history.onclick=async()=>{
      history.disabled=true;results.textContent="Buscando la misma sección…";
      const net=network.value;
      const years=Array.from(year.options,o=>+o.value);
      const data=await Promise.all(years.map(async y=>{
        try{
          const group=(await roadRows(net,y)).filter(r=>r.via===f.via&&desc(r)===desc(f));
          if(group.length!==1)return "Sin sección única";
          const a=group[0],value=a.imd??a.media;
          if(!Number.isFinite(value))return "Sin dato";
          if(f.geometry.type==="Point"){
            const [x,y]=f.geometry.coordinates,[u,v]=a.geometry.coordinates;
            if(Math.hypot(x-u,y-v)>=.001)return "Posición distinta";
          }
          return fmt(value)+(a.dias?" · "+a.dias+" días":"");
        }catch{return "Error de carga";}
      }));
      results.replaceChildren();
      data.forEach((v,i)=>add(results,"div",years[i]+" · "+v));
      add(results,"small","Misma vía, código y PK, extremos o sentido. La ubicación estatal es la del catálogo actual. Comprobar cambios de calzada.");
      history.disabled=false;
    };
    if(f.perfil){
      add(root,"p","Media en este sentido · "+f.dias+" días válidos. Se excluyen días incompletos o con medio día entero a cero. No es una IMD oficial.");
      const max=Math.max(...f.perfil);
      add(root,"strong","Hora de mayor media · "+(f.perfil.indexOf(max)+1)+"ª · "+fmt(max)+" veh/h");
      f.perfil.forEach((n,i)=>{
        const line=add(root,"div","");line.className="pair";
        add(line,"span",String(i).padStart(2,"0")+"–"+String(i+1).padStart(2,"0"));
        const bar=add(line,"i","");bar.style.cssText="margin-right:auto;background:#2783be;width:"+50*n/max+"%";
        add(line,"strong",fmt(n));
      });
      add(root,"small","Ayuntamiento de Madrid · CC BY 4.0 · franjas 1 a 24 en orden de publicación.");
    }else{
      add(root,"p",network.value==="estatal"?"DGC estatal · IMD de estación. Posición y PK de catálogo. Los puntos sin coordenadas se consultan en aforos históricos.":"Comunidad de Madrid · DGC · IMD de "+(network.value==="tramos"?"tramo":"estación"));
      if(f.pesados_pct!=null)add(root,"div","Pesados · "+pct(f.pesados_pct));
      if(f.pesados!=null)add(root,"div","Pesados · "+fmt(f.pesados)+" veh/día");
      add(root,"small","No sumar estaciones consecutivas. Cada sección mide el tráfico que pasa por ella.");
    }
  }
  el("export").onclick=()=>{
    const rows=[["red","año","vía","estación","pk_ini","pk_fin","sentido","IMD","media_observada","días","lat","lon",...Array.from({length:24},(_,i)=>"H"+(i+1))]];
    for(const f of current){
      const xy=f.geometry.type==="Point"?f.geometry.coordinates:[];
      rows.push([network.value,year.value,f.via,f.estacion,f.pk_inicio??(xy.length?f.km:null),f.pk_fin,f.sentido,f.imd,f.media,f.dias,xy[1],xy[0],...(f.perfil||Array(24).fill(""))]);
    }
    descargar("aforos-"+road.value+"-"+year.value+".csv","\ufeff"+rows.map(r=>r.map(v=>'"'+String(v??"").replaceAll('"','""')+'"').join(";")).join("\r\n"),"text/csv");
  };
  network.onchange=year.onchange=roads;road.onchange=()=>drawRoad();point.onchange=()=>detail(true);
  function show(id){
    selected=zone.value=id;
    const d=zones[id], p=d.p, root=el("data");
    root.replaceChildren();
    const row=(name,value)=>{
      const n=add(root,"div","");n.className="pair";add(n,"span",name);add(n,"strong",value);
    };
    add(root,"h3","EDM 2018 · día laborable");
    row("Viajes con origen aquí",fmt(d.viajes));
    row("En transporte público",fmt(d.tp)+" · "+pct(100*d.tp/d.viajes));
    for(const [m,v] of Object.entries(d.modos||{}).sort((a,b)=>b[1]-a[1]))row(m,fmt(v));
    add(root,"small","Modo prioritario por origen, mínimo 10 encuestas por modo. No son validaciones ni viajeros únicos.");
    row("Dentro de la zona",pct(100*d.internos/d.viajes));
    add(root,"small","Estimación basada en "+fmt(d.n)+" viajes encuestados.");
    add(root,"h3","Principales destinos fuera de la zona");
    const top=Object.entries(d.destinos).sort((a,b)=>b[1]-a[1]).slice(0,3);
    for(const [k,n] of top)row(zones[k].p.nombre,fmt(n));
    if(!top.length)add(root,"small","Muestra insuficiente.");
    add(root,"h3","ESM 2024 · viajes diarios");
    row("Generados / atraídos",fmt(p.generados)+" / "+fmt(p.atraidos));
    row("Saldo",fmt(p.saldo));
    add(root,"small","La generación por domicilio no equivale a las salidas de 2018.");
    add(root,"h3","Población · 2018 → 2024");
    if(d.p2018 && d.p2024)row(fmt(d.p2018)+" → "+fmt(d.p2024),pct(cambio(d.p2018,d.p2024)));
    else add(root,"small","Sin serie municipal equivalente para esta delimitación.");
    if(d.padron){
      row("Habitantes · enero 2026",fmt(d.padron[2026]));
      const serie=add(root,"details","");
      add(serie,"summary","Padrón anual del distrito");
      for(const [y,n] of Object.entries(d.padron))add(serie,"div",y+" · "+fmt(n));
    }
    if(d.barrios){
      const section=add(root,"details","");
      add(section,"summary","Población por barrio · 2018–2026");
      const pick=add(section,"select","");
      pick.setAttribute("aria-label","Barrio del distrito");
      pick.style.maxWidth="100%";
      for(const [k,b] of Object.entries(d.barrios))pick.add(new Option(b.nombre,k));
      const series=add(section,"div","");
      pick.onchange=()=>{
        series.replaceChildren();
        const years=d.barrios[pick.value].serie;
        for(const [y,n] of Object.entries(years)){
          const line=add(series,"div","");line.className="pair";
          add(line,"span",y);add(line,"strong",fmt(n)+" hab.");
        }
        if(years[2025] && years[2026])add(series,"small","Cambio anual · "+pct(cambio(years[2025],years[2026])));
      };
      pick.onchange();
      const households=d.hogares2025;
      add(root,"h3","Hogares · enero 2025");
      row("Hogares del distrito",fmt(households.total));
      row("Personas por hogar",households.media.toLocaleString("es-ES"));
      const sizes=add(root,"details","");
      add(sizes,"summary","Hogares por tamaño");
      households.por_tamano.forEach((v,i)=>add(sizes,"div",["1 persona","2 personas","3 personas","4 personas","5 o más"][i]+" · "+fmt(v)));
      const source=add(sizes,"a","Ayuntamiento de Madrid · CC BY 4.0");
      source.href="https://datos.madrid.es/dataset/300438-0-hogares-tamano";source.target="_blank";source.rel="noopener";
    }
    const car=d.coche||{};
    if(car.conductores!=null){
      add(root,"h3","Coche · EDM 2018");
      row("Viajes como conductor",fmt(car.conductores));
      if(car.externos!=null)row("A otras zonas de la región",fmt(car.externos));
      const od=add(root,"details","");
      add(od,"summary","Destinos en coche como conductor");
      const pairs=Object.entries(car).filter(([id])=>zones[id]).sort((a,b)=>b[1]-a[1]);
      for(const [id,n] of pairs)add(od,"div",zones[id].p.nombre+" · "+fmt(n));
      add(od,"small","Estimaciones en laborable con al menos diez casos por par. Los destinos omitidos no equivalen a cero.");
    }
    const panel=add(root,"details","");
    add(panel,"summary","Simular nuevas viviendas");
    add(panel,"small","Hipótesis editables · día laborable. Se aplica el reparto por origen de 2018 a los viajes de nuevos residentes. Sin asignación a vías o estaciones.");
    const fields=[["Viviendas ocupadas",1000,0,1000000,1],["Personas por hogar",2.6,0.1,20,.01],["Viajes por persona",2.7,0,20,.1],["Transporte público (%)",Math.round(1000*d.tp/d.viajes)/10,0,100,.1]];
    const inputs=fields.map(([name,v,min,max,step])=>{
      const label=add(panel,"label",name); label.className="pair";
      const i=add(label,"input","");Object.assign(i,{type:"number",required:true,min,max,step,value:v});
      i.style.width="6em";return i;
    });
    if(d.hogares2025){
      const use=add(panel,"button","Usar media del distrito de 2025");
      use.type="button";use.onclick=()=>{inputs[1].value=d.hogares2025.media;update();};
    }
    const output=add(panel,"div",""); output.setAttribute("aria-live","polite");
    function update(){
      output.replaceChildren();
      if(inputs.some(i=>!i.validity.valid)){output.textContent="Revisa los valores del escenario.";return;}
      const [h,o,t,q]=inputs.map(i=>i.valueAsNumber);
      const tp=h*o*t*q/100;
      const line=(name,v)=>add(output,"div",name+" · "+fmt(Math.round(v)));
      line("Nuevos habitantes",h*o);line("Viajes/día",h*o*t);line("En transporte público",tp);
      if(d.tp)for(const [m,n] of Object.entries(d.modos||{}))line(m,tp*n/d.tp);
      add(output,"small","Desglose parcial según la muestra disponible. El resto de viajes incluye caminar, bici y vehículo privado.");
    }
    panel.oninput=update;update();
    paint();
  }
  function fit(){map.fitBounds(group.getBounds(),{padding:[5,5],animate:false});}
  zone.onchange=()=>{show(zone.value);map.fitBounds(zones[selected].layer.getBounds(),{maxZoom:12});};
  metric.onchange=roads;
  el("reset").onclick=()=>inRoads()?drawRoadIfReady():fit();
  function drawRoadIfReady(){if(features.length)drawRoad();}

  el("close").onclick=()=>dialog.close();
  el("open").onclick=()=>{
    dialog.close();plegarHud(false);
    ponerCapa(madrid.capa,true);
    mapa.fitBounds(zones[selected].layer.getBounds(),{maxZoom:13,animate:false});
  };
  el("csv").onclick=()=>{
    const d=zones[selected], p=d.p;
    const rows=[["zona","año","indicador","detalle","valor","unidad"]];
    const push=(year,key,n,unit="viajes/día",extra="")=>rows.push([selected,year,key,extra,n,unit]);
    for(const k of ["viajes","tp","internos"])push(2018,"EDM "+k,d[k]);
    for(const [k,n] of Object.entries(d.destinos))push(2018,"EDM destino",n,"viajes/día",zones[k].p.nombre);
    for(const k of ["generados","atraidos","saldo"])push(2024,"ESM "+k,p[k]);
    for(const [code,b] of Object.entries(d.barrios||{}))for(const [year,n] of Object.entries(b.serie))push(year,"Padrón de barrio",n,"habitantes",code+" "+b.nombre);
    if(d.hogares2025){
      push(2025,"Hogares",d.hogares2025.total,"hogares");
      push(2025,"Media del distrito",d.hogares2025.media,"personas/hogar");
      d.hogares2025.por_tamano.forEach((n,i)=>push(2025,"Tamaño",n,"hogares",i===4?"5+":String(i+1)));
    }
    for(const [k,n] of Object.entries(d.coche||{}))push(2018,"EDM coche",n,"viajes/día",zones[k]?"Conductor a "+zones[k].p.nombre:({personas:"Personas en coche",conductores:"Como conductor",externos:"Conductor a otra zona regional"})[k]);
    for(const [m,v] of Object.entries(d.modos||{}))push(2018,"EDM modo prioritario",v,"viajes/día",m);
    if(d.padron)for(const [y,n] of Object.entries(d.padron))push(y,"Padrón Ayuntamiento de Madrid",n,"habitantes");
    else for(const y of [2018,2024])if(d["p"+y]!=null)push(y,"INE",d["p"+y],"habitantes");
    descargar("movilidad-"+selected+".csv","\ufeff"+rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(";")).join("\r\n"),"text/csv");
  };
  async function load(region){
    const fetchJSON=async url=>{const r=await fetch(url);if(!r.ok)throw Error(r.status);return r.json();};
    const [pack,geo]=await Promise.all([fetchJSON(region.datos),fetchJSON(region.limites)]);
    zones=pack.zonas;
    for(const f of geo.features){
      const d=zones[f.properties[region.campo]];
      d.p=f.properties;
    }
    el("grid").hidden=false;
    map=L.map(el("map"),{attributionControl:false,scrollWheelZoom:false,zoomSnap:.25});
    group=L.geoJSON(geo,{onEachFeature(f,layer){
      const id=f.properties[region.campo];
      zones[id].layer=layer;layer.on("click",()=>show(id));
    }}).addTo(map);
    zone.replaceChildren();
    Object.entries(zones).sort((a,b)=>a[1].p.nombre.localeCompare(b[1].p.nombre,"es"))
      .forEach(([id,d])=>zone.add(new Option(d.p.nombre,id)));
    show(region.inicio);
    el("msg").hidden=true;
  }
  document.getElementById("btn-movilidad").onclick=async()=>{
    dialog.showModal();
    if(loading)return;
    el("area").textContent=madrid.nombre+" · Powered by CRTM";
    if(!map){
      loading=true;el("msg").textContent="Cargando zonas y series…";
      try{await load(madrid);}
      catch(e){
        map?.remove();map=null;el("grid").hidden=true;
        el("msg").textContent="No se ha podido cargar el estudio. Cierra y vuelve a abrir para reintentar.";
        console.error(e);
      }finally{loading=false;}
    }
    if(map && dialog.open){map.invalidateSize();
      if(new URLSearchParams(location.search).get("modo")==="vias")metric.value="vias";
      if(inRoads())await roads();else fit();}
  };
  if(new URLSearchParams(location.search).get("estudio")==="movilidad")
    document.getElementById("btn-movilidad").click();
})();
