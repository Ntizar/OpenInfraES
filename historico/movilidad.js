// Estudio independiente por territorio. Los períodos y unidades pertenecen a cada indicador.
(() => {
  const madrid = { nombre:"Comunidad de Madrid", datos:"historico/movilidad-madrid.json?v=3",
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
#mov-chart{display:flex;margin-top:8px;font-size:11px;font-variant-numeric:tabular-nums;gap:2px}
#mov-chart span{text-align:center;flex:1}
#mov-chart i{display:block;width:60%;margin:4px auto;background:var(--cian);border-radius:3px 3px 0 0}
#mov-grid footer{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
#mov-grid #mov-open{background:var(--cian);color:#00141d;font-weight:650}
#mov-msg{padding:18px}
@media(max-width:720px){#mov-grid{grid-template-columns:100%;padding:12px;gap:12px}#mov-map{height:220px}#estudio-movilidad{width:100vw;max-height:96dvh}#mov-chart{font-size:10px}#mov-grid section:first-child details{display:none}}
</style>
<header><div><h2 id="mov-title">Estudios de movilidad</h2><small id="mov-area"></small></div><button id="mov-close" aria-label="Cerrar estudio" autofocus>×</button></header>
<div id="mov-msg" role="status">Cargando zonas y series…</div>
<div id="mov-grid" hidden>
<section>
<label>Indicador del mapa<select id="mov-metric">
<option>Transporte público · 2018 (%)</option><option>Viajes internos · 2018 (%)</option>
<option>Saldo de viajes · 2024</option><option>Cambio de población · 2018–24 (%)</option>
<option>Cambio de IMD media · 2018–24 (%)</option></select></label>
<div id="mov-map" aria-label="Selecciona una zona del mapa"></div>
<div id="mov-key"></div>
<footer><button id="mov-open">Ver zona en el visor</button><button id="mov-reset">Toda la región</button></footer>
</section>
<section>
<label>Zona de estudio<select id="mov-zone"></select></label>
<div id="mov-data" aria-live="polite"></div>
<div id="mov-road"><h3>Tráfico · vehículos/día</h3><select id="mov-station" aria-label="Estación de aforo"></select>
<div id="mov-chart"></div><small id="mov-delta"></small></div>
<footer><button id="mov-csv">Descargar CSV de la zona</button></footer>
<details><summary>Fuentes y método</summary>
<p>Powered by CRTM · datos explotados. <a href="https://datos.comunidad.madrid/dataset/resultados-edm2018" target="_blank" rel="noopener">EDM 2018</a>. Viajes en día laborable por origen ponderados con ELE_G_POND_ESC2. Transporte público regional por modo principal (códigos 1 a 6). Se muestran destinos externos a la zona dentro de la región con al menos diez registros. Las estimaciones tienen incertidumbre muestral.</p>
<p><a href="https://crtm.es/media/b3djxhie/memoria-de-los-resultados-esm24.pdf" target="_blank" rel="noopener">ESM 2024 · tabla 29</a>. La generación se asocia al domicilio en viajes basados en casa. No equivale al origen físico de 2018. Saldo = atraídos menos generados.</p>
<p><a href="https://www.ine.es/jaxiT3/Tabla.htm?t=2881" target="_blank" rel="noopener">INE · población municipal</a> en municipios. <a href="https://datos.madrid.es/dataset/300557-0-poblacion-distrito-barrio" target="_blank" rel="noopener">Ayuntamiento de Madrid · padrón a 1 de enero</a> (CC BY 4.0), suma de barrios por distrito. Comunidad de Madrid · DGC, red autonómica. IMD media simple de estaciones con la misma carretera, código y PK durante siete años en la zona y posición estable (menos de 0,001° respecto a 2024). No mide viajeros ni tráfico total.</p></details>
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
    [d=>d.media.length?cambio(d.media[0],d.media.at(-1)):null,[-10,0,10,20]]
  ];
  let map, group, zones, years, selected, loading=false;
  const zone=el("zone"), metric=el("metric"), station=el("station");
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
  function chart(){
    const d=zones[selected], values=station.selectedIndex>0?d.estaciones[station.selectedIndex-1][3]:d.media;
    const c=el("chart");c.replaceChildren();
    if(!values.length)return;
    const max=Math.max(...values);
    values.forEach((v,i)=>{
      const node=add(c,"span",fmt(Math.round(v)));
      const bar=add(node,"i","");bar.style.height=60*v/max+"px";bar.style.marginTop=4+60*(1-v/max)+"px";
      node.append(years[i]);
    });
    el("delta").textContent="Variación "+years[0]+"–"+years.at(-1)+" · "+pct(cambio(values[0],values.at(-1)));
  }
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
    el("road").hidden=!d.estaciones.length;
    if(!d.estaciones.length)add(root,"p","Sin aforo autonómico comparable en esta zona.");
    station.replaceChildren(new Option("Media de estaciones · "+d.estaciones.length,""));
    d.estaciones.forEach(([via,cod,km])=>station.add(new Option(via+" · PK "+String(km).replace(".",",")+" · "+cod)));
    chart();paint();
  }
  function fit(){map.fitBounds(group.getBounds(),{padding:[5,5],animate:false});}
  zone.onchange=()=>{show(zone.value);map.fitBounds(zones[selected].layer.getBounds(),{maxZoom:12});};
  station.onchange=chart;metric.onchange=paint;
  el("reset").onclick=fit;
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
    for(const [via,cod,km,serie] of d.estaciones)serie.forEach((v,i)=>push(years[i],"IMD",v,"vehículos/día",via+" PK "+km+" · "+cod));
    descargar("movilidad-"+selected+".csv","\ufeff"+rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(";")).join("\r\n"),"text/csv");
  };
  async function load(region){
    const fetchJSON=async url=>{const r=await fetch(url);if(!r.ok)throw Error(r.status);return r.json();};
    const [pack,geo]=await Promise.all([fetchJSON(region.datos),fetchJSON(region.limites)]);
    zones=pack.zonas;years=pack.anios;
    for(const f of geo.features){
      const d=zones[f.properties[region.campo]];
      d.p=f.properties;
      d.media=d.estaciones.length?years.map((_,i)=>d.estaciones.reduce((s,e)=>s+e[3][i],0)/d.estaciones.length):[];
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
    if(map && dialog.open){map.invalidateSize();fit();}
  };
  if(new URLSearchParams(location.search).get("estudio")==="movilidad")
    document.getElementById("btn-movilidad").click();
})();
