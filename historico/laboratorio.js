window.laboratorioMadrid=function(names,geo){
  const box=document.createElement("details");
  box.id="mov-lab";
  box.hidden=true;
  function put(parent,tag,text){
    const x=document.createElement(tag);
    x.textContent=text;
    parent.append(x);
    return x;
  }
  const fmt=x=>x.toLocaleString("es-ES",{maximumFractionDigits:1});
  const section=(parent,title)=>{
    const node=put(parent,"details","");
    put(node,"summary",title);
    return node;
  };
  function choose(node,label,items){
    const select=put(put(node,"label",label),"select","");
    for(const [key,value] of items)select.add(new Option(value,key));
    return select;
  }
  function bar(node,key,val,max){
    const r=put(node,"div",key);
    r.className="lab-row";
    const p=put(r,"progress","");
    p.max=Math.max(max,1);p.value=val;p.setAttribute("aria-label",key);
    put(r,"b",fmt(val));
  }
  put(box,"summary","Laboratorio · oferta real y nuevas líneas");
  const mode=choose(box,"Análisis",[[0,"Buscar corredores"],[1,"Oferta real y aperturas"]]);
  const form=put(box,"div","");
  put(form,"p","Escenario por hora en ambos sentidos. Usa filtros propios, independientes del mapa de distritos.");
  const grid=put(form,"div","");
  grid.className="lab-grid";
  const profile=choose(grid,"Marzo 2025",[["laborable","Mar–jue"],["martes","Mar 18"],["miercoles","Mié 19"],["jueves","Jue 20"],["viernes","Vie 21"],["sabado","Sáb 22"],["domingo","Dom 23"],["lunes","Lun 24"]]);
  const hour=choose(grid,"Hora",Array.from({length:24},(_,i)=>[i,i+":00"]));
  hour.value="8";
  const opts=names.map((n,i)=>[7901+i,n]);
  const start=choose(grid,"Origen",[["","Todos"],...opts]);
  const end=choose(grid,"Destino",[["","Todos"],...opts]);
  const fleet=choose(grid,"Máximo de buses",[4,6,8,10,12,16,24,40].map(n=>[n,n]));
  fleet.value="8";
  const cover=choose(grid,"Cobertura supuesta",[10,20,30,40,60,80,100].map(n=>[n,n+" %"]));
  cover.value="30";
  const target=choose(form,"Priorizar",[["coches","Cambio desde el coche"],["viajeros","Viajes captados"],["eficiencia","Viajes por bus"]]);
  const direct=choose(form,"Servicio EMT de referencia",[["","Todos los corredores"],["1","Sin EMT directa en ambos sentidos"]]);
  const model=choose(form,"Modelo de tiempos y elección",[["0","Supuestos de referencia"],["1","Ajuste puerta a puerta · EDM 2018"]]);
  const history=put(box,"div","");
  history.hidden=true;
  const line=choose(history,"Línea EMT",[["BR1","BR1 · Valdebebas"],["SE833","SE833 · Las Tablas"],["159","159 · El Cañaveral"],["E5","E5 · El Cañaveral"]]);
  const result=put(box,"div","");
  result.setAttribute("aria-live","polite");
  let job=0,controller,map;
  function observed(r){
    put(result,"h3",r.nombre);
    put(result,"p","Viajes por hora · media de 08 a 09 h en 2025. En servicio indica autobuses distintos durante la franja.");
    const max=Math.max(...r.marzo,...r.noviembre);
    for(const [key,label] of [["marzo","18–20 marzo"],["noviembre","11–13 y 18–20 noviembre"]]){
      const [real,buses,base,mix]=r[key];
      put(result,"h4",label+" · "+fmt(buses)+" buses en servicio");
      put(result,"p","Error absoluto del modelo mixto frente a EMT · "+(r.error_mixto_pct[key]==null?"sin denominador":fmt(r.error_mixto_pct[key])+" %"));
      bar(result,"EMT",real,max);bar(result,"Solo flota",base,max);bar(result,"Mixto",mix,max);
    }
    const week=section(result,"Semana del 18 al 24 de marzo");
    for(const [day,row] of Object.entries(r.semana)){
      if(row)bar(week,day+" · "+row[1]+" bus",row[0],Math.max(...Object.values(r.semana).map(x=>x?.[0]||0)));
      else put(week,"p",day+" · sin dato conjunto");
    }
    const e=r.evento;
    if(e){
      put(result,"h4","Primera demanda a las 8 · "+e.inicio);
      put(result,"p",e.dias.length+" parejas de laborables separados 28 días. Nueva línea · "+fmt(e.nueva[0])+" viajes/h con "+fmt(e.nueva[1])+" buses.");
      put(result,"p","Líneas vecinas · "+fmt(e.antes[0])+" → "+fmt(e.despues[0])+" viajes/h. Flota · "+fmt(e.antes[1])+" → "+fmt(e.despues[1])+".");
      put(result,"p","Cambio en vecinas ajustado por "+e.controles+" líneas de control · "+fmt(e.cambio)+" viajes/h. No identifica trasvases ni efectos causales.");
      const list=section(result,"Líneas vecinas y control");
      for(const name of e.vecinas)put(list,"p",name);
      put(list,"p","Sin solape a 400 m · "+fmt(e.controlAntes[0])+" → "+fmt(e.controlDespues[0])+" viajes/h. Se aplica esa variación proporcional a las vecinas como referencia.");
    }
    put(result,"p","Error agregado de noviembre en 192 líneas · "+fmt(r.pruebas.flota.noviembre.cruzada.wape)+" % solo flota y "+fmt(r.pruebas.mixto.noviembre.cruzada.wape)+" % con geografía de referencia posterior.");
  }
  function show(r){
    const b=r.seleccion;
    put(result,"p",r.evaluados+" corredores viables · estimaciones exploratorias");
    put(result,"h3",b.origen+" ↔ "+b.destino);
    put(result,"p",b.flota+" buses · cada "+b.intervalo+" min · "+fmt(b.km)+" km aproximados por sentido");
    bar(result,"Viajes/h",b.viajeros,b.viajeros);
    bar(result,"Desde coche",b.coches,b.viajeros);
    const canvas=put(result,"div","");
    canvas.className="acceso-mapa";
    map=L.map(canvas,{scrollWheelZoom:false,zoomSnap:.25});
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
    const layers=b.ids.map((id,i)=>{
      const feature=geo.features.find(f=>f.properties.zt84===String(7901+id));
      const color=i?"#b64c00":"#0062ae";
      return L.geoJSON(feature,{style:{weight:2,fillOpacity:.27,color}}).bindTooltip(names[id]).addTo(map);
    });
    map.fitBounds(L.featureGroup(layers).getBounds(),{padding:[8,8],animate:false});
    put(result,"p","Telefonía · todos los modos. Azul, desde "+b.origen+" · "+fmt(b.sentidos[0].viajes)+" viajes/h. Naranja, desde "+b.destino+" · "+fmt(b.sentidos[1].viajes)+" viajes/h. Se muestran distritos, sin trazado de línea.");
    put(result,"p",r.aviso+" Error de captación y reducción de tráfico sin validar.");
    if(r.calibrar){
      const m=r.validacion;
      put(result,"h4","Ajuste por hogar · EDM 2018");
      put(result,"p","Error medio de cuota de conductor entre conductor y TP · "+fmt(m.mae_pp)+" puntos en "+m.pares+" pares. Error absoluto medio en minutos · "+fmt(m.tiempos[0].mae)+" conductor y "+fmt(m.tiempos[1].mae)+" TP.");
      b.sentidos.forEach((s,i)=>put(result,"p","Desde "+(i?b.destino:b.origen)+" · "+fmt(s.minutos_edm[0])+" min en coche y "+fmt(s.minutos_edm[1])+" en TP. Cuota condicional de conductor "+fmt(100*s.cuota_condicional)+" %."));
      put(result,"p","Se estiman tiempos declarados por par y franja. Se conserva el conjunto conductor + TP y se reparte según la cuota ajustada. La encuesta es laborable. Su aplicación en fin de semana es una extrapolación.");
    }
    const top=section(result,"Comparar corredores");
    top.open=false;
    for(const x of r.ranking){
      const metric={viajeros:" viajes/h",coches:" desde coche/h",eficiencia:" viajes/h por bus"}[r.objetivo];
      const btn=put(top,"button",x.origen+" ↔ "+x.destino+" · "+fmt(x[r.objetivo])+metric);
      btn.type="button";
      btn.onclick=()=>{start.value=7901+x.ids[0];end.value=7901+x.ids[1];refresh();box.scrollIntoView();};
    }
    const reset=put(top,"button","Volver a todos los distritos");
    reset.type="button";
    reset.onclick=()=>{start.value=end.value="";refresh();};
    const freq=section(result,"Comparar intervalos viables");
    for(const x of b.opciones)put(freq,"p",x.intervalo+" min · "+x.flota+" buses · "+fmt(x.viajeros)+" viajes/h · "+fmt(x.coches)+" desde coche/h");
    const modal=section(result,"Oferta y reparto modal supuesto");
    b.sentidos.forEach((s,i)=>{
      put(modal,"h4","Desde "+(i?b.destino:b.origen)+" · "+fmt(s.viajes)+" viajes/h");
      put(modal,"p",s.emt+" expediciones EMT directas de referencia. Ferrocarril común en los distritos · "+(s.tren.join(", ")||"sin coincidencias")+".");
      for(const [k,n] of Object.entries(s.modos))bar(modal,k,n,s.viajes);
    });
    const trips=section(result,"Posibles cadenas de tres viajes");
    put(trips,"p","Salida de "+b.origen+" a las "+r.hora+" h hacia "+b.destino+", cuatro horas después a una tercera zona y regreso siete horas después de la salida. Máximos compatibles por separado, sin sumar.");
    if(!r.cadenas.length)put(trips,"p","Sin secuencia completa. Prueba antes de las 17 h.");
    for(const [name,v] of r.cadenas)put(trips,"p",name+" · hasta "+fmt(v));
    const roads=section(result,"Vías y aforos de referencia");
    put(roads,"p","Coches/h potenciales por vía según rutas OSM. Un vehículo puede pasar por varias vías. No sumar.");
    for(const [name,v] of r.vias)put(roads,"p",name+" · "+fmt(v));
    put(roads,"h4","Aforos 2025 por nombre de vía · vehículos/día");
    if(!r.aforos.length)put(roads,"p","Sin coincidencias de nombre en los aforos municipales.");
    for(const a of r.aforos)put(roads,"p",a.via+" · "+a.estacion+" "+a.sentido+" · "+(a.media==null?"sin dato":fmt(a.media)));
    put(roads,"p","La coincidencia de nombre no confirma el tramo.");
    const assumptions=section(result,"Supuestos del cálculo");
    put(assumptions,"p","Distancia entre centros de población × 1,3. Bus a 20 km/h, 70 plazas, 10 min de acceso, espera de medio intervalo. Se comparan 5, 10, 15, 20 y 30 min. Las cuotas de conductor y transporte público se apoyan en la encuesta de 2018. El desglose modal y el cambio de modo son hipótesis.");
  }
  async function refresh(){
    const id=++job;
    controller?.abort();controller=new AbortController();
    const historical=mode.value==="1";
    form.hidden=historical;history.hidden=!historical;
    end.disabled=!start.value;
    if(!start.value)end.value="";
    const args=historical?{linea:line.value}:{perfil:profile.value,hora:+hour.value,max_buses:+fleet.value,cobertura:+cover.value,objetivo:target.value,sin_directo:!!direct.value,calibrar:model.value==="1"};
    if(!historical&&start.value)args.origen=start.value;
    if(!historical&&end.value)args.destino=end.value;
    if(map){map.remove();map=null;}
    result.textContent="Calculando…";
    try{
      const response=await fetch("mcp",{method:"POST",signal:controller.signal,headers:{"Content-Type":"application/json"},body:JSON.stringify({id,jsonrpc:"2.0",method:"tools/call",params:{name:"es.movilidad.laboratorio",arguments:args}})});
      const {result:r}=await response.json();
      if(job!==id)return;
      if(r.isError){result.textContent=r.content[0].text;return;}
      const data=r.structuredContent||r.structuredData;
      result.replaceChildren();
      if(historical)observed(data);else show(data);
      put(result,"a","Fuentes, método y limitaciones").href="https://github.com/Ntizar/OpenInfraES/tree/main/scripts/espacial";
      const save=put(result,"button","Exportar análisis JSON");
      save.onclick=()=>{
        const a=document.createElement("a");
        a.href=URL.createObjectURL(new Blob([JSON.stringify({args,data},null,2)],{type:"application/json"}));
        a.download="movilidad-madrid.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
      };
    }catch(e){if(id===job)result.textContent="No se pudo consultar el laboratorio. Reintenta al cambiar el filtro.";}
  }
  fetch("historico/espacial/historia.json").then(r=>r.json()).then(db=>{
    const names=Object.values(db.lineas).map(x=>x.nombre).sort((a,b)=>a.localeCompare(b,"es",{numeric:true}));
    for(const name of names){
      const key=name.split(" · ")[0];
      if(!Array.from(line.options).some(o=>o.value===key))line.add(new Option(name,key));
    }
  }).catch(()=>{});
  box.onchange=refresh;
  box.ontoggle=()=>{if(box.open)refresh();};
  return box;
};
