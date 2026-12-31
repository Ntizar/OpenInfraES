// Une valores al código INE de las geometrías existentes. Nunca agrega dos veces una provincia.
function registrarSeriesTerritoriales(lista){
  const escalas={
    registros:[25,100,500,2000],porcentaje:[30,45,60,75],
    personas:[500,2500,10000,50000],superficie:[0.5,2,10,50]
  };
  const corteMadrid="Corte de 2026. Se asignaron 136.394 registros a 177 municipios y quedaron 12.487 sin asignar. Datos del registro de la Comunidad de Madrid. Cada fila es un registro, no una vivienda única. Las letras E, F y G se dividen por el total de letras válidas de cada indicador. No mide consumos reales.";
  const baseCE="https://datos.comunidad.madrid/dataset/registro_certificados_eficiencia_energetica";
  const capas=[
    ["ceee-2026","Certificados registrados · Madrid 2026","CEEE-2026","registros","registros","certificados"],
    ["ceee-energia","Energía primaria no renovable · E–G · Madrid 2026","CEEE-2026","energia_pct_efg","porcentaje","%"],
    ["ceee-co2","Emisiones de CO₂ · E–G · Madrid 2026","CEEE-2026","co2_pct_efg","porcentaje","%"]
  ];
  capas.push(["ghsl-pop-2020","Población estimada · GHSL 2020","POP-2020",null,"personas","hab"],
    ["ghsl-pop-2030","Población proyectada · GHSL 2030","POP-2030",null,"personas","hab"]);
  for(const [id,label,archivo,campo,escala,unidad] of capas){
    const madrid=archivo.startsWith("CEEE"),pop=archivo.startsWith("POP");
    const cortes=escalas[escala];
    const nombres=cortes.map(v=>"< "+v.toLocaleString("es-ES")+" "+unidad).concat("≥ "+cortes.at(-1).toLocaleString("es-ES")+" "+unidad);
    const colores=Object.fromEntries(nombres.map((x,i)=>[x,["#88c9dd","#298fb5","#6654b1","#dc702e","#b51d48"][i]]));
    colores["Sin dato"]="#8291a3";
    const nota=madrid?corteMadrid:"GHSL R2023A · "+(archivo.endsWith("2030")?"Proyección 2030":"Estimación 2020")+". Suma de celdas de 100 m (copia derivada de Source Cooperative, nlebovits, error de compresión máximo de 0,01 hab/celda) ponderadas por la fracción dentro del municipio. La distribución intramunicipal y los bordes son aproximados. "+(pop?"No equivale al padrón.":"Huella edificada en km², no superficie de plantas.");
    const url=madrid?baseCE:"https://human-settlement.emergency.copernicus.eu/download.php?ds="+(pop?"pop":"bu");
    lista.push({id,label,grupo:madrid?"Vivienda":pop?"Demografía":"Ocupación del suelo",
      subgrupo:madrid?"Certificación energética":pop?"Población y estructura demográfica":"Cobertura y uso del suelo",
      tipo:"poligono",on:false,color:"#298fb5",colorCampo:"tramo",colores,peso:1,opacidad:.7,
      zoomMin:7,ocultaHasta:7,carpeta:"datos/municipios",nota,popupTitulo:"nombre",
      campos:["valor","cod_ine",...(escala==="porcentaje"?["validos","efg"]:[])],
      etiquetas:{valor:label+" ("+unidad+")",cod_ine:"Código INE",validos:"Calificaciones válidas",efg:"Registros E–G"},
      fuenteAtlas:{fuente:nota,url},serieMunicipal:archivo,soloMadrid:madrid,zonaCM:madrid?"comunidad":null,
      unirMunicipio(f,datos){
        const {cod_ine,nombre}=f.properties,r=datos[String(cod_ine).padStart(5,"0")];
        const raw=madrid?r?.[campo]:r;
        const valor=Number.isFinite(raw)?(pop?Math.round(raw):escala==="superficie"?Number((raw/1e6).toFixed(3)):raw):null;
        let i=cortes.findIndex(v=>valor<v);
        const p={nombre,cod_ine,valor:valor??"Sin dato",tramo:valor==null?"Sin dato":nombres[i<0?4:i]};
        if(escala==="porcentaje"&&r){
          const k=campo.split("_")[0];
          p.validos=r[k+"_validos"]||0;p.efg=r[k+"_efg"]||0;
        }
        return {...f,properties:p};
      }
    });
  }
}

// Ortho CSV. Solo se retienen coordenadas y velocidad en memoria.
function leerOrtho(texto){
  const lineas=texto.trim().split(/\r?\n/);
  const sep=lineas[0].includes(";")?";":lineas[0].includes("\t")?"\t":",";
  const limpiar=v=>v.trim().replace(/^"|"$/g,"");
  const cab=lineas.shift().split(sep).map(v=>limpiar(v).toLowerCase());
  const idx=["latitude","longitude","mean_velocity"].map(k=>cab.indexOf(k));
  if(idx.includes(-1))throw Error("El CSV debe contener latitude, longitude y mean_velocity.");
  const filas=[];
  for(const linea of lineas){
    const c=linea.split(sep);
    const [lat,lon,v]=idx.map(i=>{
      const valor=limpiar(c[i]||"").replace(",",".");
      return valor?Number(valor):NaN;
    });
    if(Number.isFinite(v)&&v!==-9999&&lat>=27&&lat<=45&&lon>=-19&&lon<=5)filas.push([lat,lon,v]);
  }
  if(!filas.length)throw Error("No hay puntos válidos en la extensión de España.");
  return filas;
}
function registrarOrtho(lista){
  const url="https://egms.land.copernicus.eu/";
  const c={id:"egms-ortho",grupo:"Geología",subgrupo:"Movimientos del terreno",tipo:"vector-local",
    label:"EGMS Ortho · velocidad del terreno (CSV local)",on:false,color:"#1979bc",url,
    nota:"Movimiento en mm/año. Elige la componente indicada en el archivo. Una tendencia aislada no demuestra daño estructural.",
    atribucion:"Copernicus Land Monitoring Service · EGMS"};
  lista.push(c);
  let filas=[],panel,estado,eje,capa,version=0;
  function pintar(){
    if(!c.__encendida||!filas.length)return;
    const caja=mapa.getBounds(), visibles=filas.filter(([y,x])=>caja.contains([y,x]));
    capa.clearLayers();
    const paso=Math.max(1,Math.ceil(visibles.length/5000));
    for(let i=0;i<visibles.length;i+=paso){
      const [lat,lon,v]=visibles[i];
      L.circleMarker([lat,lon],{radius:4,stroke:true,weight:.6,color:"#223142",fillOpacity:.9,
        fillColor:v< -2?"#ec6540":v>2?"#239fdd":"#c3cdd5"})
        .bindPopup("EGMS · "+eje.value+"<br>"+v.toFixed(2)+" mm/año<br>"+lat.toFixed(5)+", "+lon.toFixed(5)).addTo(capa);
    }
    estado.textContent=visibles.length.toLocaleString("es-ES")+" puntos en vista"+(paso>1?" · muestra de 1 cada "+paso:"");
    const el=document.getElementById("n-"+c.id);
    conteo[c.id]=filas.length;
    if(el)el.textContent=filas.length.toLocaleString("es-ES");
  }
  c.mostrarHoja=on=>{
    if(!on){
      version++;conteo[c.id]=0;mapa.off("moveend",pintar);capa?.remove();panel?.remove();
      filas=[];capa=panel=null;
      const el=document.getElementById("n-"+c.id);if(el)el.textContent="";
      return;
    }
    if(panel)return;
    panel=L.control({position:"bottomleft"});
    const div=L.DomUtil.create("div","leaflet-bar");
    div.style.cssText="background:#14263c;color:#fff;padding:10px;width:min(270px,72vw);font:13px/1.45 system-ui";
    div.innerHTML='<button style="float:right;min-width:36px;min-height:36px" aria-label="Cerrar EGMS">×</button><b>EGMS Ortho</b><br><a target="_blank" rel="noopener" style="color:#76c6ff" href="'+url+'">Descargar CSV en Copernicus ↗</a><p>Descomprime el ZIP y selecciona la componente del fichero.</p><select aria-label="Componente del movimiento"><option>Vertical</option><option>Este-oeste</option></select><input aria-label="CSV Ortho" type="file" accept=".csv" style="width:100%"><div role="status">CSV hasta 64 MiB. Lectura local.</div>';
    L.DomEvent.disableClickPropagation(div);L.DomEvent.disableScrollPropagation(div);
    panel.onAdd=()=>div;panel.addTo(mapa);
    div.querySelector("button").onclick=()=>ponerCapa(c.id,false);
    estado=div.querySelector("[role=status]");eje=div.querySelector("select");eje.onchange=pintar;
    capa=L.layerGroup().addTo(mapa);mapa.on("moveend",pintar);
    div.querySelector("input").onchange=async e=>{
      const f=e.target.files[0];if(!f)return;
      filas=[];capa.clearLayers();conteo[c.id]=0;const cuenta=document.getElementById("n-"+c.id);if(cuenta)cuenta.textContent="";
      const turno=++version;
      try{
        if(f.size>64*1024*1024)throw Error("El fichero supera 64 MiB. Recorta la zona en EGMS.");
        const t=await f.text();if(turno!==version)return;
        filas=leerOrtho(t);
        const b=L.latLngBounds([]);for(const [y,x] of filas)b.extend([y,x]);
        mapa.fitBounds(b,{maxZoom:16,animate:false});pintar();
      }catch(err){if(turno===version)estado.textContent=err.message;}
    };
  };
}
if(typeof module!=="undefined")module.exports={leerOrtho};
