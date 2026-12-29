// Experimento independiente de los filtros del mapa de distritos.
window.crearEspacial = function () {
  const box=document.createElement("details");
  box.id="mov-espacial";
  box.hidden=true;
  const put=(tag,text,parent=box)=>{
    const node=document.createElement(tag);
    node.textContent=text;
    parent.append(node);
    return node;
  };
  put("summary","Acceso a pie y demanda EMT · piloto");
  put("p","Madrid · 08–09 h · ambos sentidos. Prueba fija del 18 al 20 de marzo de 2025, independiente del mapa de distritos. Oferta de referencia de diciembre de 2026.");
  const line=put("select","",put("label","Línea"));
  const bars=put("div","");
  const note=put("p","");
  const panel=put("div","");
  const limit=put("select","",put("label","Distancia máxima andando",panel));
  for (const n of [400,600,800]) limit.add(new Option(n+" m",n));
  limit.value="800";
  const total=put("p","",panel);
  const canvas=put("div","",panel);
  canvas.className="acceso-mapa";
  put("p","Puntos blancos · paradas de ambos sentidos. Azul hasta 400 m, naranja de 401 a 800 m. Toca una celda de 250 m para ver su distancia. El selector solo cambia la cobertura.",panel);
  const validation=put("p","");
  const method=put("details","");
  put("summary","Cómo interpretar la prueba",method);
  put("p","EMT publica demanda por línea y hora. La base usa salidas y paradas. El modelo espacial añade población, viajes de telefonía redistribuidos por edificios y distancia, tiempo y alternativas. Se reserva cada línea al estimarla. El error agregado divide la suma de errores absolutos por la demanda total.",method);
  put("p","Los viajes internos empiezan y terminan en el mismo distrito. La alternativa ferroviaria indica cercanía a una misma línea en ambos extremos. Son proporciones del potencial estimado a 800 m. No identifican pasajeros, horarios compatibles ni coches retirados.",method);
  const link=put("a","Datos y pruebas de todas las líneas (JSON)",method);
  link.href="historico/espacial/resumen.json";
  const status=put("p","");
  status.setAttribute("role","status");
  const fmt=n=>n.toLocaleString("es-ES",{maximumFractionDigits:1});
  let db,map,layer,request=0;
  async function get(name){
    const res=await fetch("historico/espacial/"+name+".json");
    if(!res.ok) throw Error(res.status);
    return res.json();
  }
  async function render(){
    const token=++request;
    status.textContent="Cargando…";
    try{
      if(!db){
        const data=await get("resumen");
        if(token!==request)return;
        db=data;
        const others=Object.keys(db.lineas).filter(c=>!db.reserva.includes(c));
        for(const c of [...db.reserva,...others.sort((a,b)=>db.lineas[a].nombre.localeCompare(db.lineas[b].nombre,"es",{numeric:true}))]){
          line.add(new Option((db.reserva.includes(c)?"Mapa · ":"")+db.lineas[c].nombre,c));
        }
        const {simple,espacial}=db.pruebas;
        validation.textContent="Error agregado · base → espacial. Validación cruzada ("+simple.cruzada.n+" líneas) "+fmt(simple.cruzada.wape)+" % → "+fmt(espacial.cruzada.wape)+" %. Cuatro mapas reservados "+fmt(simple.reservadas.wape)+" % → "+fmt(espacial.reservadas.wape)+" %.";
      }
      const code=line.value,r=db.lineas[code];
      bars.replaceChildren();
      for(const [label,key] of [["EMT","real"],["Base","simple"],["Espacial","espacial"]]){
        const row=put("div",label,bars);
        row.className="acceso-barra";
        const bar=put("progress","",row);
        bar.max=Math.max(1,r.real,r.simple,r.espacial);
        bar.value=r[key];
        bar.setAttribute("aria-label",label);
        put("b",fmt(r[key]),row);
      }
      note.textContent="Viajes/h · diferencia espacial frente a EMT "+(r.espacial>=r.real?"+":"")+fmt(r.espacial-r.real)+". Del potencial estimado, "+fmt(r.internos)+" % son internos y "+fmt(r.tren)+" % tienen alternativa ferroviaria cercana.";
      note.textContent+=" Error absoluto espacial frente a EMT · "+(r.real>0?fmt(100*Math.abs(r.espacial-r.real)/r.real)+" %":"sin denominador")+".";
      panel.hidden=!db.reserva.includes(code);
      if(panel.hidden){status.textContent="Mapa disponible en las cuatro primeras líneas.";return;}
      if(layer)layer.clearLayers();
      total.textContent="";
      const data=await get(code);
      if(token!==request)return;
      if(!map){
        map=L.map(canvas,{preferCanvas:true,scrollWheelZoom:false});
        L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
        layer=L.featureGroup().addTo(map);
        new ResizeObserver(()=>map.invalidateSize()).observe(canvas);
      }
      const cells=new Map();
      for(const [a,b,c,d,m,p] of data.celdas){
        if(m>Number(limit.value))continue;
        const key=a+","+b;
        const cell=cells.get(key)||{bounds:[[a,b],[c,d]],m,p:0};
        cell.p+=p;cells.set(key,cell);
      }
      let people=0;
      for(const {bounds,m,p} of cells.values()){
        people+=p;
        L.rectangle(bounds,{color:m<=400?"#0068bf":"#cc5600",weight:1,fillOpacity:.49})
          .bindPopup(m+" m · "+fmt(Math.round(p))+" residentes estimados").addTo(layer);
      }
      for(const [name,a,b] of data.paradas.flat()){
        const label=document.createElement("span");label.textContent=name;
        L.circleMarker([a,b],{radius:4,color:"#102638",weight:2,fillColor:"#fff",fillOpacity:1}).bindPopup(label).addTo(layer);
      }
      total.textContent=fmt(Math.round(people))+" residentes estimados a ≤ "+limit.value+" m de alguna parada.";
      map.invalidateSize().fitBounds(layer.getBounds(),{padding:[8,8],animate:false});
      status.textContent="";
    }catch(e){status.textContent="No se pudo cargar el piloto. Cierra y vuelve a abrir este apartado.";}
  }
  line.onchange=limit.onchange=render;
  box.ontoggle=()=>{if(box.open)render();};
  return box;
};
