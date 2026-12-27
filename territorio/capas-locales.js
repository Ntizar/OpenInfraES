// La cobertura administrativa se declara por código, nunca se deduce del título.
const capasLocales = (() => {
  const zonas = [
    {provincia:"28", municipio:"28079", nombre:"Madrid · municipio", ids:[
      "solar-28079-2026","madrid-semaforos","ciclismo-madrid","madrid-distritos",
      "madrid-barrios","madrid-cuadricula"
    ]},
    {provincia:"28", nombre:"Comunidad de Madrid", ids:[
      "madrid-tasacion","madrid-dgt","madrid-vivienda","madrid-afiliacion",
      "madrid-dea","madrid-educacion","nap-lineas-metro","nap-metro",
      "ganado-pac-madrid","clases-agrologicas-madrid","vegetacion-madrid-1998",
      "calidad-paisaje-madrid","fragilidad-paisaje-madrid","parque-forestal-madrid",
      "cultivos-pac-madrid"
    ]}
  ];
  function registrar(capas) {
    capas.push({
      id:"solar-28079-2026",grupo:"Energía",label:"Paneles solares en cubiertas · 2026",
      tipo:"poligono",on:false,carpeta:"territorio/28079-solar-2026",
      zoomMin:15,zoomMax:19,ocultaHasta:15,peso:1,opacidad:.78,color:"#eab308",
      popupTitulo:"TIPOLOGIA",colorCampo:"TIPOLOGIA",
      colores:{"Fotovoltaica":"#2563eb","Térmica":"#e34b31","Solar sin distinguir":"#eab308"},
      campos:["TIPOLOGIA","AREA","ID","ORIGEN","FECHA_ALTA","FUENTE"],
      etiquetas:{TIPOLOGIA:"Tipo de captación",AREA:"Área publicada (m²)",ID:"Identificador municipal",
        ORIGEN:"Método",FECHA_ALTA:"Campaña",FUENTE:"Imagen de origen"},
      nota:"Madrid capital · polígonos detectados sobre cubiertas. La superficie no indica potencia instalada.",
      fuenteAtlas:{organismo:"Ayuntamiento de Madrid",origen_txt:"Geoportal · SHP",origen_detalle:"EPSG:25830 a WGS84 · 16 zonas",fuente:"Ayuntamiento de Madrid · Geoportal",actualizado:"2026-03-30",
        licencia:"CC BY 4.0",features:22331,metodo:"Restitución semiautomática",
        url:"https://geoportal.madrid.es/IDEAM_WBGEOPORTAL/dataset.iam?id=SPA_28079_PANELES_SOLARES_2026"}
    });
    for(const zona of zonas) for(const c of capas) if(zona.ids.includes(c.id)){
      c.temaLocal=c.grupo;
      c.grupo="Territorio";
      c.provinciaLocal=zona.provincia;
      c.municipioLocal=zona.municipio;
    }
  }
  function organizar(panel,controles,almacen,informar) {
    const grupo=panel.querySelector('[data-grupo="Territorio"]');
    const secciones=zonas.map(zona=>{
      const bloque=document.createElement("details");
      bloque.className="capas-locales";
      bloque.open=!!zona.municipio;
      const titulo=document.createElement("summary");
      titulo.textContent=zona.nombre+" · "+zona.ids.length+" capas";
      bloque.append(titulo);
      for(const id of zona.ids){
        const fila=controles.get(id)?.closest(".fila");
        if(!fila) continue;
        fila.querySelector(".inf").onclick=e=>{e.preventDefault();informar(id)};
        bloque.append(fila);
        if(id==="solar-28079-2026"){
          const nota=document.createElement("small");
          nota.textContent="22.331 polígonos · 290 fotovoltaicos, 6 térmicos y 22.035 sin distinguir. Desde zoom 15. ";
          const a=document.createElement("a");
          a.href="https://geoportal.madrid.es/fsdescargas/IDEAM_WBGEOPORTAL/SATELITE/PANELES_SOLARES/PR_2026/Paneles_Solares_2026.zip";
          a.textContent="SHP municipal ↓";nota.append(a);bloque.append(nota);
        }
      }
      almacen.append(bloque);
      return {zona,bloque};
    });
    if (grupo && !grupo.querySelector(".fila")) grupo.remove();
    return codigo=>{
      for(const {zona,bloque} of secciones){
        const destino=zona.provincia===codigo?document.getElementById("territorial"):almacen;
        destino.append(bloque);
      }
    };
  }
  async function leerParte(response){
    if(!response.ok) throw Error(response.status);
    const bytes=new Uint8Array(await response.arrayBuffer());
    // Algunos servidores ya descomprimen el contenido en la respuesta HTTP.
    if(bytes[0]!==31||bytes[1]!==139) return new TextDecoder().decode(bytes);
    return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
  }
  return {registrar,organizar,leerParte};
})();
