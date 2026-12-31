/* Progreso común. Solo se indica porcentaje si el tamaño corresponde al flujo leído. */
window.cargaVisor = (() => {
  const panel = document.getElementById("carga-visor");
  const titulo = panel.querySelector("strong"), detalle = panel.querySelector("small");
  const barra = panel.querySelector("progress");
  const activas = new Set(), observadas = new WeakSet();
  let ocultar, fallos = 0, hechas = 0, cuadro, ultimoFallo;
  const kb = bytes => (bytes / 1024).toLocaleString("es-ES", {maximumFractionDigits: 0}) + " kB";
  function pintar() {
    cuadro = null;
    const [t] = activas;
    if (!t) return;
    panel.hidden = false;
    panel.dataset.estado = "cargando";
    titulo.textContent = t.nombre;
    const extra = activas.size > 1 ? " · " + (activas.size - 1) + " más" : "";
    const fraccion = t.total && t.leidos <= t.total ? t.leidos / t.total : null;
    if (fraccion == null) barra.removeAttribute("value");
    else barra.value = fraccion;
    detalle.textContent = (t.texto || (t.leidos ? kb(t.leidos) +
      (fraccion == null ? "" : " · " + Math.floor(100 * fraccion) + " %") : "Cargando…")) + extra;
  }
  function refrescar() {
    cuadro ||= requestAnimationFrame(pintar);
  }
  function empezar(nombre) {
    clearTimeout(ocultar);
    if (!activas.size) { fallos = 0; hechas = 0; }
    const t = {nombre, leidos: 0, total: 0};
    activas.add(t);
    refrescar();
    t.fin = (estado = "ok") => {
      if (!activas.delete(t)) return;
      if (estado === "error") { fallos++; ultimoFallo = nombre; }
      if (estado === "ok") hechas++;
      if (activas.size) { refrescar(); return; }
      if (!fallos && !hechas) { panel.hidden = true; return; }
      panel.hidden = false;
      panel.dataset.estado = fallos ? "error" : "listo";
      titulo.textContent = fallos ? "Carga incompleta" : "Carga terminada";
      detalle.textContent = fallos ? (fallos + (fallos === 1 ? " fallo" : " fallos") + " · " + ultimoFallo)
        : (hechas === 1 ? t.nombre : hechas + " descargas");
      barra.value = 1;
      ocultar = setTimeout(() => { panel.hidden = true; }, fallos ? 4800 : 1600);
    };
    return t;
  }
  async function texto(url, tarea, signal) {
    const r = await fetch(url, {signal});
    if (!r.ok) throw Error(r.status);
    if (!r.body?.getReader) return r.text();
    tarea.total = r.headers.get("content-encoding") ? 0 : Number(r.headers.get("content-length"));
    const lector = r.body.getReader(), decoder = new TextDecoder();
    let contenido = "";
    for (;;) {
      const {done, value} = await lector.read();
      if (done) break;
      tarea.leidos += value.byteLength;
      contenido += decoder.decode(value, {stream:true});
      refrescar();
    }
    tarea.texto = "Procesando · " + kb(tarea.leidos);
    refrescar();
    return contenido + decoder.decode();
  }
  async function seguir(nombre, fn) {
    const t = empezar(nombre);
    try { return await fn(t); }
    catch (e) { t.fin(e.name === "AbortError" ? "cancelada" : "error"); throw e; }
    finally { t.fin(); }
  }
  function teselas(capa, nombre) {
    if (observadas.has(capa)) return;
    observadas.add(capa);
    let t, errores, limite;
    function terminar(estado){
      clearTimeout(limite);
      t?.fin(estado);
      t=null;
    }
    capa.on("loading", () => { t ||= empezar(nombre); errores = 0;
      clearTimeout(limite);
      limite=setTimeout(()=>terminar("error"),60000); });
    capa.on("tileloadstart", () => { if (t) { t.total++; refrescar(); } });
    capa.on("tileerror", () => { if (t) errores++; });
    capa.on("tileload", () => {
      if (!t) return;
      t.leidos++;
      t.texto = t.leidos + " de " + t.total + " teselas";
      refrescar();
    });
    capa.on("load", () => { terminar(errores ? "error" : "ok"); });
    capa.on("remove", () => { terminar("cancelada"); });
  }
  return {seguir, texto, teselas};
})();
