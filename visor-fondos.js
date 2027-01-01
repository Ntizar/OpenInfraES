// El visor conserva el estado de URL. Cada mapa posee sus propias capas.
function crearFondos(mapa, L) {
  // Mantener los mismos controles y su estado al girar el dispositivo.
  const compacto = matchMedia("(max-width:820px), (max-width:1024px) and (max-height:500px)");
  const pie = document.getElementById("pie");
  function situarPie() {
    document.getElementById(compacto.matches ? "acciones" : "controles-mapa").append(pie);
  }
  situarPie();
  compacto.addEventListener("change", situarPie);
  const IGN = (c, f) => "https://www.ign.es/wmts/ign-base?request=GetTile&service=WMTS&version=1.0.0&layer=" +
    c + "&style=default&tilematrixset=GoogleMapsCompatible&tilematrix={z}&tilerow={y}&tilecol={x}&format=" + f;
  const BASES_PNOA = "https://www.ign.es/wmts/pnoa-ma?layer=OI.OrthoimageCoverage&style=default" +
    "&tilematrixset=EPSG:3857&Service=WMTS&Request=GetTile&Version=1.0.0&Format=image/jpeg" +
    "&TileMatrix={z}&TileCol={x}&TileRow={y}";
  function fondoIGN(servicio, capa) {
    return "https://www.ign.es/wmts/" + servicio + "?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=" +
      capa + "&STYLE=default&FORMAT=image/jpeg&TILEMATRIXSET=GoogleMapsCompatible&TILEMATRIX={z}&TILECOL={x}&TILEROW={y}";
  }
  const BASES = {
    lineas: ["IGN líneas", IGN("IGNBaseTodo-nofondo", "image/png")],
    orto: ["IGN ortofoto (PNOA)", BASES_PNOA],
    mtn: ["Mapa Topográfico Nacional", fondoIGN("mapa-raster","MTN")],
    mtn50: ["MTN50 · primera edición", fondoIGN("primera-edicion-mtn","mtn50-edicion1")],
    mtn25: ["MTN25 · primera edición", fondoIGN("primera-edicion-mtn","mtn25-edicion1")],
    catastrones: ["Catastrones históricos", fondoIGN("primera-edicion-mtn","catastrones")]
  };

  let capaBase = null;
  function ponerBase(k) {
    if (!Object.hasOwn(BASES, k)) k = "lineas";
    sel.value = k;
    if (capaBase && document.documentElement.dataset.base === k) return;
    const [, url] = BASES[k];
    if (capaBase) mapa.removeLayer(capaBase);
    capaBase = L.tileLayer(url, {
      attribution: "© IGN · CC BY 4.0 · datos: REE / MITMA / MITECO / CSN / CORES / Enagás",
      maxNativeZoom: ["mtn50","mtn25","catastrones","mtn"].includes(k) ? 16 : 18, maxZoom: 19,
      updateWhenZooming: true, keepBuffer: 4
    }).addTo(mapa);
    capaBase.bringToBack();
    document.documentElement.dataset.base = k;
  }

  const sel = document.getElementById("base");
  Object.entries(BASES).forEach(([k, v]) => {
    const o = document.createElement("option");
    o.value = k; o.textContent = v[0]; if (k === "lineas") o.selected = true;
    sel.appendChild(o);
  });
  const vuelos = new Map([
    ["AMS_1956-1957","Americano · 1956–1957"],
    ["Interministerial_1973-1986","Interministerial · 1973–1986"],
    ["Nacional_1981-1986","Nacional · 1981–1986"],
    ["OLISTAT","OLISTAT · 1997–1998"], ["SIGPAC","SIGPAC · 1997–2003"],
    ...Array.from({length:21},(_,i)=>["PNOA"+(2004+i),"PNOA · "+(2004+i)])
  ]);
  const vuelo = document.getElementById("vuelo"), corte = document.getElementById("corte");
  const comparar = document.getElementById("comparar-vuelo");
  let vueloActivo = null;
  for (const [id,label] of vuelos) vuelo.add(new Option(label,id));
  function recortarVuelo() {
    if (!vueloActivo) return;
    const origen = mapa.containerPointToLayerPoint([0,0]);
    const tam = mapa.getSize(), x = origen.x, y = origen.y;
    const fin = Math.round(tam.x*Number(corte.value)/100);
    const pane = mapa.getPane("vueloPane");
    pane.style.clipPath = `polygon(${x}px ${y}px,${x+fin}px ${y}px,${x+fin}px ${y+tam.y}px,${x}px ${y+tam.y}px)`;
    comparar.style.left = fin+"px";
    corte.setAttribute("aria-valuetext",corte.value+"% histórico");
  }
  function ponerVuelo(id) {
    if (vueloActivo) mapa.removeLayer(vueloActivo);
    vueloActivo = null;
    vuelo.value = vuelos.has(id) ? id : "";
    comparar.hidden = !vuelo.value;
    if (!vuelo.value) return;
    sel.value = "orto";
    ponerBase("orto");
    const pane = mapa.getPane("vueloPane") || mapa.createPane("vueloPane");
    pane.style.zIndex = 280;
    pane.style.pointerEvents = "none";
    comparar.querySelector("span").textContent = vuelos.get(id);
    vueloActivo = L.tileLayer.wms("https://www.ign.es/wms/pnoa-historico",{
      pane:"vueloPane",layers:id,format:"image/png",transparent:false,version:"1.1.1",
      crs:L.CRS.EPSG4326,uppercase:true,maxZoom:19,updateWhenZooming:false,
      attribution:"PNOA histórico © IGN · CC BY 4.0"
    });
    const actual = vueloActivo;
    actual.on("tileerror",()=>{if (actual===vueloActivo) comparar.querySelector("span").textContent="Error de carga · "+vuelos.get(id);});
    recortarVuelo();
    actual.addTo(mapa);
  }
  mapa.on("move resize zoomend",recortarVuelo);
  corte.oninput = recortarVuelo;
  vuelo.onchange = () => ponerVuelo(vuelo.value);
  comparar.querySelector("button").onclick = () => ponerVuelo("");
  sel.addEventListener("change", e => {ponerVuelo(""); ponerBase(e.target.value);});

  ponerBase("lineas");
  return { BASES, sel, vuelo, corte, ponerBase, ponerVuelo };
}
