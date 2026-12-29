// Paneles del visor clásico. Las dependencias del mapa se consultan al abrir.
const panelesVisor = (() => {
  async function limitado(fn, ms=15000, anterior) {
    const control=new AbortController();
    const cancelar=()=>control.abort();
    if(anterior?.aborted) cancelar();
    anterior?.addEventListener("abort",cancelar,{once:true});
    const timer=setTimeout(cancelar,ms);
    try { return await fn(control.signal); }
    catch(e){
      if(control.signal.aborted&&!anterior?.aborted)throw Error("Tiempo de espera agotado");
      throw e;
    } finally {
      clearTimeout(timer);
      anterior?.removeEventListener("abort",cancelar);
    }
  }
  function json(url){
    return limitado(async signal=>{
      const r=await fetch(url,{signal,cache:"no-cache"});
      if(!r.ok)throw Error("HTTP "+r.status);
      const data=await r.json();
      if(!data||typeof data!=="object")throw Error("Formato no válido");
      return data;
    });
  }
  function iniciar(el,mensaje){
    el.dataset.estado="loading";
    el.setAttribute("role","status");
    el.setAttribute("aria-busy","true");
    el.textContent=mensaje;
  }
  function terminar(el,estado,mensaje,reintentar){
    el.dataset.estado=estado;
    el.setAttribute("aria-busy","false");
    if(mensaje)el.textContent=mensaje;
    if(reintentar){
      const b=document.createElement("button");
      b.type="button";b.className="chip";b.dataset.reintentarPanel="";
      b.textContent="Reintentar";b.onclick=reintentar;
      b.style.minHeight="40px";
      el.append(" ",b);
    }
  }
  return {limitado,json,iniciar,terminar};
})();

async function abrirFuentes(){
  const nota=$("#fuentes-nota");
  if(nota.dataset.estado==="loading")return;
  panelesVisor.iniciar(nota,"Consultando fuentes…");
  try{
    const [f,c]=await Promise.all([metadatos("fuentes"),metadatos("catalogo").catch(()=>null)]);
    FUENTES=f;
    if(c)window.CATALOGO=c;
    pintarFuentes();
    if(!Object.keys(f.capas).length)panelesVisor.terminar(nota,"empty","Sin fuentes publicadas.",abrirFuentes);
    else if(!c)panelesVisor.terminar(nota,"partial","Fuentes disponibles. Falta el contraste de licencias.",abrirFuentes);
    else panelesVisor.terminar(nota,"loaded");
  }catch(e){
    panelesVisor.terminar(nota,"error","No se pudieron leer las fuentes. "+e.message,abrirFuentes);
  }
}

async function pintarProyecto(){
  const nota=$("#estado-catalogo");
  if(nota.dataset.estado==="loading")return;
  $("#n-capas").textContent=nf(CAPAS.length);
  panelesVisor.iniciar(nota,"Comprobando inventario…");
  try{
    const [s,cat]=await Promise.all([metadatos("status").catch(()=>null),metadatos("catalogo").catch(()=>null)]);
    if(!s&&!cat)throw Error("Sin respuesta");
    const registros=Object.values(cat?.capas||{});
    const orgs=[...new Set(registros.map(x=>x.organismo).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"es"));
    const unicas=cat?capasUnicas(cat.capas):[];
    const n=cat?registros.length:s.entradas;
    const total=cat?unicas.reduce((a,x)=>a+(x.v.features||0),0):s.objetos;
    const faltan=cat?unicas.filter(x=>x.v.features==null).length:s.sin_recuento;
    $("#n-catalogo").textContent=nf(n);
    $("#n-obj").textContent=nf(total);
    $("#n-org").textContent=nf(cat?orgs.length:s.organismos);
    $("#organismos").replaceChildren(...orgs.map(o=>{
      const chip=document.createElement("span");chip.className="org";chip.textContent=o;return chip;
    }));
    const msg="Catálogo del "+(cat?.generado||s.generado).slice(0,10)+". Los objetos se cuentan una vez por fuente sin alias. "+faltan+" entradas sin recuento. El visor incluye vistas y servicios externos.";
    panelesVisor.terminar(nota,cat?"loaded":"partial",msg+(cat?"":" Falta el detalle de organismos."),cat?null:pintarProyecto);
  }catch(e){
    for(const id of ["n-catalogo","n-obj","n-org"])$("#"+id).textContent="N/D";
    panelesVisor.terminar(nota,"error","Inventario temporalmente no disponible.",pintarProyecto);
  }
}

async function pintarSis(){
  const nota=$("#sis-nota");
  if(nota.dataset.estado==="loading")return;
  panelesVisor.iniciar(nota,"Consultando generación, precios y previsión…");
  $("#sis-barras").replaceChildren();
  try{
    const ids=["ree_estado","esios_prevision","ree_vivo","omie_precio","entsoe_mix"];
    const labels=["generación diaria","previsión","medidas REE","precio OMIE","mix ENTSO-E"];
    const datos=await Promise.all(ids.map(id=>panelesVisor.json("datos/"+id+".json?v="+VER_DATOS).catch(()=>null)));
    const [d,p,v,o,m]=datos;
    const ok=[d?.series?.generacion?.length,Object.keys(p?.series||{}).length,Object.keys(v?.series||{}).length,o?.horas?.length,m?.tecnologias];
    const missing=labels.filter((_,i)=>!ok[i]);
    if(!ok.slice(0,4).some(Boolean)){
      panelesVisor.terminar(nota,datos.some(Boolean)?"empty":"error","Sin series eléctricas disponibles.",pintarSis);
      return;
    }
    renderEnergia(...datos.map((x,i)=>ok[i]?x:null));
    if(missing.length)panelesVisor.terminar(nota,"partial","Datos parciales. Sin datos de "+missing.join(", ")+".",pintarSis);
    else panelesVisor.terminar(nota,"loaded");
  }catch(e){
    panelesVisor.terminar(nota,"error","No se pudo interpretar la información eléctrica.",pintarSis);
    console.warn("Energía",e);
  }
}

function pintarFuentes() {
  const tabla = $("#fuentes-tabla");
  if (!FUENTES) { $("#fuentes-nota").textContent = "No se pudo cargar datos/fuentes.json."; return; }
  const orden = new Map((window.CATALOGO?.orden_prioridad || []).map((id, i) => [id, i]));
  const directas = new Set(window.CATALOGO?.con_enlace_productor || []);
  const filas = [...CAPAS].sort((a,b) => (orden.get(a.id) ?? Infinity) - (orden.get(b.id) ?? Infinity)).map(c => {
    const f = c.fuenteAtlas || FUENTES.capas[c.fuenteBase || c.id] || {};
    const n = c.provinciaLocal && c.carpeta ? f.features : conteo[c.id] ?? f.features;
    const lic=window.CATALOGO?.capas?.[c.fuenteBase||c.id]?.licencia;
    const aviso=lic?.estado==="no"?"Solo informativo · no redistribuir":lic?.estado==="si"?"":"Reutilización pendiente de verificar";
    const act = f.fecha_dato || f.actualizado || "—";
    return `<tr class="fila-f" data-f="${esc(c.id)}"><td><b>${esc(c.label)}</b><br><span class="lic">${esc(c.grupo)}</span></td>
      <td><b>${esc(f.organismo || f.fuente || "—")}</b>${
        (f.publica_via && !String(f.organismo || "").includes(String(f.publica_via)))
          ? `<br><span class="lic">vía ${esc(String(f.publica_via).slice(0, 30))}</span>` : ""}</td>
      <td><b>${esc(f.origen_txt || "—")}</b><br><span class="lic">${esc(f.origen_detalle || "")}</span></td>
      <td>${esc(act)}</td>
      <td>${aviso?"<strong>"+aviso+"</strong><br>":""}<span class="lic">${esc(f.licencia || "—")}</span></td>
      <td class="c">${n != null ? n.toLocaleString("es-ES") : "—"}</td></tr>`;
  }).join("");
  tabla.innerHTML = filas;
  // al pinchar una fila se despliega la cadena de procedencia
  tabla.querySelectorAll("tr.fila-f").forEach(tr => {
    tr.addEventListener("click", () => {
      const id = tr.dataset.f;
      const sig = tr.nextElementSibling;
      if (sig && sig.classList.contains("det")) { sig.remove(); return; }
      const f = CAPAS.find(c=>c.id===id)?.fuenteAtlas || FUENTES.capas[id] || {};
      const cd = f.cadena || {};
      const fila = document.createElement("tr");
      fila.className = "det";
      fila.innerHTML = "<td colspan='6'><div class='cadena'>" +
        "<b>Produce el dato:</b> " + esc(cd.productor || f.organismo || "Sin confirmar") + "<br>" +
        "<b>Lo publica:</b> " + esc(cd.publica || f.editor || f.fuente || "—") + "<br>" +
        "<b>Lo descarga:</b> " + esc(cd.consume || "OpenInfraES") + "<br>" +
        "<b>Cómo llega:</b> " + esc(f.origen_detalle || f.metodo || "—") +
        (f.metodo && f.origen_detalle && f.metodo !== f.origen_detalle ? " · " + esc(f.metodo) : "") + "<br>" +
        "<span class='fl'>Fecha del dato:</span> " + esc(f.fecha_dato || f.actualizado || "no la declara") +
        " · <span class='fl'>publicación:</span> " + esc(f.fecha_publicacion || "—") +
        " · <span class='fl'>descarga:</span> " + esc(f.fecha_descarga || f.descargado || "—") +
        (cd.nota ? "<span class='nota'>" + esc(cd.nota) + "</span>" : "") +
        "</div></td>";
      const detalleFuente = document.createElement("a");
      detalleFuente.href = "estado.html?capa=" + encodeURIComponent(id);
      detalleFuente.textContent = "Consultar vigencia, licencia y recibo";
      fila.querySelector(".cadena").append(document.createElement("br"), detalleFuente);
      if (/^https?:\/\//i.test(f.url || "")) {
        const enlace = document.createElement("a");
        enlace.href = f.url;
        enlace.target = "_blank";
        enlace.rel = "noopener noreferrer";
        enlace.textContent = directas.has(id) ? "Abrir servicio del productor" : "Abrir fuente declarada · origen directo sin confirmar";
        fila.querySelector(".cadena").append(document.createElement("br"), enlace);
      }
      tr.after(fila);
    });
  });
  $("#fuentes-nota").innerHTML =
    `Generado el <b>${esc(FUENTES.generado)}</b> desde los recibos de descarga. ` +
    `La columna «Actualizado» es la fecha que declara el editor del dato (no la de descarga). ` +
    `Las capas de OpenStreetMap no declaran fecha: se descargaron el ${esc(FUENTES.generado)}.` +
    (FUENTES.simplificacion ? ` Geometrías simplificadas a 0,0008° (~89 m) para el visor.` : "");
}

function renderEnergia(d,p,v,omie,mix){
    let h = "";

    /* --- EN VIVO: UNA fuente (ESIOS·REE), UN instante ---
       Antes se mezclaban tres relojes: ESIOS a 5 min para demanda, CO₂, fronteras y bombeo, y
       ENTSO-E A75 a 15 min —con 30-40 min de retraso— para el mix. La misma tecnología salía con
       dos porcentajes (cuota del instante arriba, cuota del día abajo) y la suma de tecnologías
       se quedaba 7 GW corta, porque a ESIOS solo se le pedían 6 series. ESIOS abre las trece
       tecnologías T.Real en el mismo minuto: el panel entero va con ella y con su hora. */
    if (v && v.series) {
      const COLMIX = { eolica: "#22d3ee", solar_fv: "#fbbf24", solar_ter: "#f59e0b",
                       hidro: "#3b82f6", ciclo: "#a855f7", nuclear: "#ef4444",
                       cogen_residuos: "#f97316", carbon: "#78716c", turbina_vapor: "#fb7185",
                       turbina_gas: "#fdba74", diesel: "#eab308", termica_renovable: "#84cc16",
                       auxiliar: "#64748b" };
      const est = v.estado || {};
      const gen = Object.entries(v.series)
        .filter(([, x]) => x.grupo === "generacion" && (x.valor || 0) > 0.5);
      const tot = gen.reduce((a, [, x]) => a + (x.valor || 0), 0);
      const horaGen = gen.length ? (gen[0][1].hora || "") : "";
      const fuenteMix = "ESIOS · 5 min" + (horaGen ? " · " + horaGen : "");
      // la demanda solo es «ahora» si el dato es de ahora: si viene heredada del último día
      // bueno, se dice la fecha y la hora en vez de presumir de presente
      const serD = v.series.demanda;
      const demVieja = !!(serD && serD.heredado);
      const edadD = (serD && serD.edad_min != null) ? serD.edad_min : null;
      const demAtrasada = demVieja || (edadD != null && edadD > 30);
      const horaD = (serD ? (serD.hora || "") : "") +
                    (demVieja && v.fecha ? " · " + v.fecha
                     : (edadD != null && edadD > 30 ? " · hace " + Math.round(edadD) + " min" : ""));
      h += '<div class="sis-cab"><span class="tot">' + nf(Math.round(est.demanda || 0)) + '</span>' +
           '<span class="uni">MW de demanda ' + (demAtrasada ? '· último dato' : 'ahora') + '</span>' +
           '<span class="dia">' + horaD + '</span></div>';
      if (gen.length && tot > 0) {
        h += '<div class="cabecera"><span class="n">Generando ahora · ' + fuenteMix + '</span><span class="track"></span>' +
             '<span class="v">MW</span><span class="p">%</span></div>';
        gen.sort((a, b) => b[1].valor - a[1].valor).forEach(([k, x]) => {
          const pct = 100 * x.valor / tot;
          h += '<div class="barra"><span class="n">' + x.etiqueta + '</span>' +
               '<span class="track"><span class="b" style="width:' + Math.max(0.6, pct) +
               '%;background:' + (COLMIX[k] || "#22d3ee") + '"></span></span>' +
               '<span class="v">' + nf(Math.round(x.valor)) + '</span>' +
               '<span class="p">' + pct.toFixed(1) + '%</span></div>';
        });
      }
      if (tot > 0) {
        // con las trece series de ESIOS todo va al mismo minuto, así que la resta sí significa algo.
        // Si el minuto no coincide (o el dato es heredado), se dan las dos horas y no se resta.
        const mismoInstante = !demAtrasada && !!horaGen && !!serD && serD.hora === horaGen;
        const dif = Math.round(tot - (est.demanda || 0));
        h += '<div class="nota-pie">' + nf(Math.round(tot)) + ' MW suman las tecnologías' +
             (horaGen ? ' a las ' + horaGen : '') + ' · demanda ' +
             nf(Math.round(est.demanda || 0)) + ' MW' + (serD && serD.hora ? ' a las ' + serD.hora : '') +
             '. ' +
             (mismoInstante
               ? 'Generación − demanda = ' + (dif >= 0 ? '+' : '−') + nf(Math.abs(dif)) +
                 ' MW: es la exportación neta descontando pérdidas y autoconsumo.'
               : 'Minutos distintos: no se restan.') + '</div>';
      }
      // una linea: emisiones, intercambios netos, bombeo — los tres del mismo minuto que el mix
      // la magnitud de ESIOS es tCO₂/MW, que integrada una hora es tCO₂/MWh: se dice la
      // intensidad, no una potencia disfrazada de emisiones
      const horaCo2 = (v.series.co2 && v.series.co2.hora) || "";
      const co2 = est.co2 != null ? Number(est.co2).toFixed(3).replace(".", ",") + " t CO₂/MWh" : "—";
      // 2043 es el saldo neto que publica ESIOS, con signo: negativo = España exporta. Es la
      // misma cifra que la suma de las cuatro fronteras, sin convenios que interpretar.
      const ints = ["francia", "portugal", "marruecos", "andorra"].map(p2 => {
        const e = est["exp_" + p2] || 0, i = est["imp_" + p2] || 0;
        return [p2, Math.round(e - i)];
      }).filter(x => x[1] !== 0);
      const netoInt = est.intercambios != null ? Math.round(Number(est.intercambios))
                     : ints.reduce((a, x) => a + x[1], 0);
      // ESIOS da el consumo de bombeo en NEGATIVO: restarlo lo sumaba y publicaba 1.767 MW de
      // bombeo donde había 1.597 consumiendo. Se suman los dos con su signo.
      const netoBombeo = (est.bombeo_turb || 0) + (est.bombeo_cons || 0);
      h += '<div class="sis-sec">' + (demAtrasada ? 'Último dato' : 'Ahora mismo') + '</div><div class="vivo-fila">' +
           '<span><b>' + co2 + '</b><i>intensidad del mix' + (horaCo2 ? ' · ' + horaCo2 : '') + '</i></span>' +
           '<span><b>' + (netoInt >= 0 ? "+" : "−") + nf(Math.abs(netoInt)) +
           ' MW</b><i>saldo internacional · negativo = exporta</i></span>' +
           '<span><b>' + (netoBombeo >= 0 ? "+" : "−") + nf(Math.abs(Math.round(netoBombeo))) +
           ' MW</b><i>bombeo neto · negativo = consume</i></span>' +
           '</div>';
      // El desglose por frontera NO se pinta aquí: esas series (2068-2076) son el programa P48, no
      // la medida real, y su suma (-2.438 MW) no casa con el saldo real de 2043 (-1.999 MW). Dos
      // cifras del mismo concepto en la misma tarjeta es exactamente lo que había que quitar.
      if (demAtrasada) {
        h += '<div class="nota-pie">Sin actualizar: ESIOS no devolvió dato fresco (desde el ' +
             '2026-11-23 da 403 sin clave). Último dato bueno: ' +
             (serD && serD.heredado_de ? serD.heredado_de
              : ((v.fecha || "") + ' ' + (serD ? serD.hora : ''))) + '.</div>';
      }
      // El mix de ENTSO-E ya no se pinta aquí: era la segunda ventana del mismo dato (GWh del día
      // frente a MW del instante) y el origen de los dos porcentajes. La ficha de planta lo sigue
      // usando para estimar la producción de una instalación concreta.
    }
      if (mix && mix.tecnologias) window.__mixEntsoe = mix;
      if (omie && omie.horas) {
        h += '<div class="sis-sec">Precio del mercado diario · ' + omie.fecha + '</div>';
        h += '<div class="vivo-fila">' +
             '<span><b>' + omie.media.toFixed(1) + '</b><i>media €/MWh</i></span>' +
             '<span><b>' + omie.min.toFixed(1) + '</b><i>mín · ' + esc(omie.hora_min) + '</i></span>' +
             '<span><b>' + omie.max.toFixed(1) + '</b><i>máx · ' + esc(omie.hora_max) + '</i></span>' +
             '</div>';
        h += '<div class="nota-pie">OMIE, mercado mayorista. No es el precio final del ' +
             'consumidor: faltan peajes, cargos e impuestos.</div>';
      }
      h += '<div class="sis-sec">Generación del último día completo (MWh)</div>';

    if (d && d.series && d.series.generacion) {
      const gen = d.series.generacion;
      const total = (gen.find(x => x.titulo.toLowerCase().startsWith("generación total")) || {}).valor || 0;
      const filas = gen.filter(x => !x.titulo.toLowerCase().startsWith("generación total"))
        .sort((a, b) => b.valor - a.valor);
      h += '<div class="sis-cab"><span class="tot">' + nf(total) + '</span>' +
           '<span class="uni">MWh generados</span><span class="dia">' + esc(d.fecha) + '</span></div>' +
           '<div class="cabecera"><span class="n">Tecnología</span><span class="track"></span>' +
           '<span class="v">MWh</span><span class="p">%</span></div>';
      filas.forEach(x => {
        const pct = total ? (100 * x.valor / total) : 0;
        const neg = x.valor < 0;
        h += '<div class="barra"><span class="n">' + esc(x.titulo) + '</span>' +
             '<span class="track"><span class="b" style="width:' + Math.max(neg ? 0.4 : 0.6, Math.abs(pct)) +
             '%;background:' + (neg ? "#4a5c70" : colorSeguro(x.color, "#22d3ee")) + '"></span></span>' +
             '<span class="v">' + nf(Math.round(x.valor)) + '</span>' +
             '<span class="p">' + (neg ? "—" : pct.toFixed(1) + "%") + '</span></div>';
      });
      if (filas.some(x => x.valor < 0)) {
        h += '<div class="nota-pie">Carbón en negativo es consumo propio de las centrales: ' +
             'la generación neta puede ser menor que cero cuando el grupo está arrancando.</div>';
      }
    } else {
      h += '<div class="barra">No se pudo cargar la generación del día.</div>';
    }

    if (p && p.series) {
      h += '<div class="sis-sec">Previsión (ESIOS)</div><div class="prev">';
      const series = [["prevision_demanda", "Demanda prevista", "MW"],
                      ["prevision_eolica", "Eólica prevista", "MW"]];
      // ESIOS devuelve TRES días (288 cuartos). Cortar por la cola enseñaba mañana sin decirlo:
      // se agrupa por día y se enseña hoy (lo que queda) o, si ya no queda, el día siguiente,
      // con la fecha en el título.
      const hoyISO = new Date().toLocaleDateString("sv-SE");
      series.forEach(([clave, titulo, uni]) => {
        const ss = p.series[clave];
        if (!ss || !ss.valores || !ss.valores.length) return;
        const porDia = {};
        ss.valores.forEach(v => {
          const d = (v.t || "").slice(0, 10);
          if (d) (porDia[d] = porDia[d] || []).push(v);
        });
        const dias = Object.keys(porDia).sort();
        const dia = dias.includes(hoyISO) ? hoyISO : dias[dias.length - 1];
        let vals = (porDia[dia] || []).slice();
        if (dia === hoyISO) {
          const ahora = new Date().toTimeString().slice(0, 5);
          const restantes = vals.filter(v => (v.t || "").slice(11, 16) >= ahora);
          if (restantes.length >= 4) vals = restantes;
        }
        if (!vals.length) return;
        const max = Math.max(...vals.map(v => v.v || 0), 1);
        const pico = vals.reduce((a, v) => ((v.v || 0) > (a.v || 0) ? v : a), vals[0]);
        const barras = vals.map(v =>
          '<i style="height:' + Math.max(2, ((v.v || 0) / max) * 52) + 'px" title="' +
          esc((v.t || "").slice(11, 16)) + " · " + nf(v.v) + " " + uni + '"></i>').join("");
        const ultimo = vals[vals.length - 1];
        const ini = (vals[0].t || "").slice(11, 16), fin = (ultimo.t || "").slice(11, 16);
        h += '<div class="caja"><div class="t">' + titulo + ' · ' +
             dia.slice(8) + '/' + dia.slice(5, 7) + '</div>' +
             '<div class="spark">' + barras + '</div>' +
             '<div class="rango"><span>' + ini + '</span><span>máx ' + nf(Math.round(pico.v || 0)) +
             (pico.t ? ' a las ' + pico.t.slice(11, 16) : '') + '</span><span>' + fin + '</span></div>' +
             '<div class="m">' + nf(ultimo.v) + ' <small>' + uni + ' · ' + fin + '</small></div></div>';
      });
      h += "</div>";
    }
    $("#sis-barras").innerHTML = h;
    prepararEnergia();
    $("#sis-nota").innerHTML = "Toca una tecnología subrayada para ver sus instalaciones. Desliza la previsión para consultar cada hora.<br><b>En vivo</b>: ESIOS·REE con clave (desde el 23-11-2026 da 403 sin ella), 5 min, " +
      "todas las series en el mismo minuto. " +
      "<b>Del día</b>: REE apidatos (agregado diario). " +
      "<b>Mix del día</b>: ENTSO-E A75, cuartos completados. " +
      "<b>Previsión</b>: ESIOS 460 y 541. Por planta requiere ENTSO-E.";
}
function prepararEnergia() {
  const cont = $("#sis-barras"), filtro = $("#tec"), orden = $("#orden-energia");
  const filas = [...cont.querySelectorAll(".barra")].filter(f => f.querySelector(".n"));
  const bloques = [];
  for (const f of filas) {
    if (!f.previousElementSibling?.classList.contains("barra")) bloques.push([]);
    bloques.at(-1).push(f);
    const nombre = sinTildes(f.querySelector(".n").textContent);
    const capa = nombre.includes("eolica") ? "eolicos" : nombre.includes("solar") ? "solares" :
      nombre.includes("nuclear") ? "nuclear" : nombre.includes("hidraulica") ? "hidro" :
      nombre.includes("ciclo combinado") ? "gasgen" : null;
    if (!capa) continue;
    f.dataset.mapa = capa;
    f.tabIndex = 0;
    f.setAttribute("role","button");
    f.title = "Mostrar en el mapa · " + CAPAS.find(c => c.id === capa).label;
    f.onclick = () => {
      $("#cerrar-sis").click();
      plegarHud(false);
      ponerCapa(capa,true);
    };
    f.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f.click(); } };
  }
  let alfabetico = false;
  orden.textContent = "Ordenar A–Z";
  orden.onclick = () => {
    alfabetico = !alfabetico;
    orden.textContent = alfabetico ? "Mayor generación" : "Ordenar A–Z";
    for (const grupo of bloques) {
      const ancla = grupo[0].parentNode;
      const fin = [...ancla.children].filter(x => grupo.includes(x)).at(-1).nextSibling;
      const lista = alfabetico ? [...grupo].sort((a,b) => a.textContent.localeCompare(b.textContent,"es")) : grupo;
      for (const f of lista) ancla.insertBefore(f,fin);
    }
  };
  filtro.oninput = () => filas.forEach(f => f.hidden = !sinTildes(f.querySelector(".n").textContent).includes(sinTildes(filtro.value)));
  filtro.oninput();
  cont.querySelectorAll(".spark").forEach(g => {
    const puntos = [...g.children];
    const deslizador = document.createElement("input");
    deslizador.type = "range";
    deslizador.min = 0;
    deslizador.max = deslizador.value = puntos.length - 1;
    deslizador.style.width = "100%";
    deslizador.setAttribute("aria-label",g.parentElement.querySelector(".t").textContent);
    deslizador.oninput = () => {
      puntos.forEach((p,i) => p.classList.toggle("elegida",i === +deslizador.value));
      const texto = puntos[deslizador.value].title;
      g.parentElement.querySelector(".m").textContent = texto;
      deslizador.setAttribute("aria-valuetext",texto);
    };
    puntos.forEach((p,i) => p.onclick = () => { deslizador.value = i; deslizador.oninput(); });
    g.after(deslizador);
  });
}
