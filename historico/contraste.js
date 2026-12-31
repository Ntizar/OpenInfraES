window.contrasteMadrid=function(metric){
  function put(parent,tag,text){
    const node=document.createElement(tag);
    node.textContent=text;
    parent.append(node);
    return node;
  }
  function section(parent,title){
    const d=put(parent,"details","");
    put(d,"summary",title);
    return d;
  }
  const fmt=n=>n==null?"sin medir":n.toLocaleString("es-ES",{maximumFractionDigits:2});
  const container=document.createElement("div");
  container.id="mov-contraste";
  metric.parentNode.after(container);
  const info=section(container,"Datos, método y margen de error");
  const description=put(info,"p","");
  const sources=[
    "Encuesta domiciliaria CRTM 2018. Viajes expandidos en transporte público sobre viajes totales por zona de origen. Es una estimación de encuesta.",
    "Encuesta domiciliaria CRTM 2018. Porcentaje de viajes con origen y destino en la misma zona. El tamaño de la zona condiciona la comparación.",
    "ESM CRTM 2024, tabla 29. Saldo de atraídos menos generados. En viajes basados en casa la generación se atribuye al domicilio.",
    "INE municipal y padrón de Madrid por distrito. Variación porcentual de 2018 a 2024 sobre la cifra inicial. No mide viajes ni población flotante.",
    "Telefonía de Transportes, 18–24 de marzo de 2025. Viajes estimados entre distritos de Madrid capital, todos los modos. El perfil laborable promedia martes a jueves. EMT usa calendario base de 2026–27. Un hueco puede deberse a falta de datos.",
    "Sureste de Madrid. IMD 2018–24 en secciones de carretera y escenarios de vivienda, ocupación, reparto y rutas. Los intervalos son variaciones de supuestos. La carga futura y la saturación no están validadas.",
    "Aforos municipales, estatales y autonómicos por estación o tramo, año y red elegidos. La IMD se expresa en vehículos/día. Comprueba sentido, periodo y cobertura antes de comparar.",
    "EDM 2018. El vehículo estaba disponible para ese viaje. La ficha estima incertidumbre muestral de la cuota de TP por hogares. La adopción del coche autónomo es hipotética."
  ];
  function update(){
    description.textContent=sources[metric.selectedIndex]+" Error específico de este indicador sin cuantificar.";
  }
  metric.addEventListener("change",update);update();
  put(info,"p","WAPE (%) = 100 × suma de errores absolutos / suma observada. MAE = media del error absoluto en la unidad original. Diferencia entre cuotas en puntos porcentuales. Sin validar significa que falta una comparación adecuada.");
  put(info,"p","Una semana no representa todo el año. El error de una prueba de tráfico o demanda no se traslada a una línea nueva.");
  put(info,"a","Fuentes, versiones y reproducción ↗").href="https://github.com/Ntizar/OpenInfraES/tree/main/scripts/espacial";
  const checks=section(container,"Validación · tiempos y aforos por estación");
  const content=put(checks,"div","");
  async function call(args){
    const resp=await fetch("mcp",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"tools/call",params:{name:"es.movilidad.contraste",arguments:args}})});
    if(!resp.ok)throw Error("No se pudo consultar la fuente.");
    const {result:r}=await resp.json();
    if(r.isError)throw Error(r.content[0].text);
    return r.structuredContent||r.structuredData;
  }
  checks.ontoggle=async()=>{
    if(!checks.open||content.childElementCount)return;
    content.textContent="Calculando…";
    try{
      const data=await call({});
      const m=data.modal;
      content.replaceChildren();
      put(content,"h4","Madrid · encuesta domiciliaria 2018");
      put(content,"p",fmt(m.viajes)+" viajes entre distritos con duración declarada. Entrenamiento y prueba separados por hogar. El tiempo incluye el viaje completo declarado por la persona.");
      m.tiempos.forEach((v,i)=>put(content,"p",(i?"Transporte público":"Conductor")+" · "+fmt(v.mae)+" min de error medio absoluto · WAPE "+fmt(v.wape)+" % · "+fmt(v.n)+" viajes de prueba."));
      put(content,"p","Cuota de conductor entre conductor y transporte público · error de "+fmt(m.mae_pp)+" puntos frente a "+fmt(m.base_pp)+" con cuota fija. "+m.pares+" pares con 10 o más viajes de prueba. No estima la respuesta a una apertura.");
      put(content,"h4","Tráfico de referencia · WAPE "+fmt(data.wape)+" %");
      put(content,"p","Aforos municipales de Madrid, 08–09 h en ambos sentidos. Se ajusta la escala de cada estación el 18–20 de marzo de 2025 y se comprueba el 21–24. Coincidencia por nombre de vía. No valida el tramo recorrido ni los coches retirados.");
      for(const row of data.estaciones){
        const d=section(content,row.estacion+" · "+row.via+" · "+fmt(row.wape)+" %");
        put(d,"p","WAPE al repetir la media de ajuste · "+fmt(row.base)+" %. Observados frente a estimados en vehículos/h.");
        row.real.forEach((n,i)=>put(d,"p",["Viernes","Sábado","Domingo","Lunes"][i]+" · "+fmt(n)+" frente a "+fmt(row.modelo[i])));
      }
    }catch(e){content.textContent=e.message;}
  };
  const event=section(container,"Las Tablas · tráfico antes y después");
  const results=put(event,"div","");
  event.ontoggle=async()=>{
    if(!event.open||results.childElementCount)return;
    results.textContent="Consultando aforos…";
    try{
      const data=await call({evento:"SE833"});
      results.replaceChildren();
      put(results,"h4","SE833 · cambio mediano ajustado "+fmt(data.mediana_pct)+" %");
      put(results,"p","Apertura el 16 de octubre de 2024. Intensidad de 08 a 09 h en "+data.puntos.length+" puntos urbanos a 250 m o menos de las paradas de referencia. Se comparan 10 días de lunes a viernes del 2 al 15 con sus equivalentes del 16 al 29.");
      put(results,"p","Cada punto se compara con los 10 de intensidad previa más parecida entre "+fmt(data.controles)+" controles a 1,5–5 km. Los cambios pueden incluir obras, desvíos y otras causas. No se pueden sumar detectores ni atribuir el cambio a la línea.");
      put(results,"p","Prueba sin apertura · cambio absoluto mediano de "+fmt(data.ruido_pct)+" % al comparar las dos semanas anteriores. Mide variación previa, no un margen de confianza.");
      const pick=select("Punto y sentido",data.puntos.map(x=>x.id+" · "+x.nombre),results);
      const detail=put(results,"p","");
      pick.onchange=()=>{
        const x=data.puntos[+pick.value];
        detail.textContent=x.nombre+" · a "+x.metros+" m. Antes "+fmt(x.antes)+" y después "+fmt(x.despues)+" veh/h. Controles "+fmt(x.control_pct)+" %. Cambio ajustado "+fmt(x.diferencia)+" veh/h ("+fmt(x.diferencia_pct)+" %). Prueba previa "+fmt(x.placebo_pct)+" %.";
      };
      pick.onchange();
      put(results,"a","Datos por punto y fuentes municipales ↗").href="historico/espacial/evento833.json";
    }catch(e){results.textContent=e.message;}
  };
  const old=section(container,"Horario histórico · 159 y E5");
  put(old,"p","Archivo CRTM de 31/03/2023. Oferta programada con excepciones de calendario. Sin registros de paso real. BR1 y SE833 no aparecen en esta edición.");
  const grid=put(old,"div","");grid.className="lab-grid";
  function select(text,items,where=grid){
    const s=put(put(where,"label",text),"select","");
    items.forEach((x,i)=>s.add(new Option(x,i)));
    return s;
  }
  const line=select("Línea",["159","E5"]);
  const date=put(put(grid,"label","Día de servicio"),"input","");
  date.type="date";date.min="2023-03-30";date.max="2024-03-29";date.value="2023-11-14";
  const hour=select("Hora de salida",Array.from({length:24},(_,i)=>i+":00"));hour.value=8;
  const dir=select("Sentido",["0","1"]);
  const result=put(old,"div","");
  let token=0,map;
  async function render(){
    const id=++token;
    if(map){map.remove();map=null;}
    result.textContent="Consultando calendario…";
    try{
      const r=await call({fecha:date.value,linea:line.value==="0"?"159":"E5",hora:+hour.value,sentido:+dir.value});
      if(id!==token)return;
      result.replaceChildren();
      put(result,"p",r.aviso);
      if(!r.salidas.length){put(result,"p","Sin salidas programadas en esta hora.");return;}
      put(result,"h4",r.salidas.length+" salidas · "+r.salidas.join(" · "));
      put(result,"p","Primera expedición · "+r.primera[0][0]+" → "+r.primera.at(-1)[0]);
      const canvas=put(result,"div","");canvas.className="acceso-mapa";
      map=L.map(canvas,{scrollWheelZoom:false,zoomSnap:.25});
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
      const path=L.polyline(r.traza,{color:"#005caa",weight:5}).addTo(map);
      map.fitBounds(path.getBounds(),{padding:[12,12]});
      const stops=section(result,r.primera.length+" paradas · salida programada");
      r.primera.forEach(([name,a,b])=>put(stops,"p",b+" · "+name));
    }catch(e){if(id===token)result.textContent=e.message;}
  }
  old.ontoggle=()=>{if(old.open)render();};grid.onchange=render;
  const focus=new URLSearchParams(location.search).get("contraste");
  return ()=>{
    update();
    if(focus){
      const selected=focus==="gtfs"?old:focus==="se833"?event:checks;
      selected.open=true;requestAnimationFrame(()=>selected.scrollIntoView({block:"start"}));
    }
  };
};
