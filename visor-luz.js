// Posición solar aproximada, modelo armónico de NOAA. No simula nubosidad ni relieve.
(() => {
  const rad = Math.PI / 180;
  function alturaSolar(fecha) {
    const anio = fecha.getUTCFullYear();
    const enero = Date.UTC(anio, 0, 1);
    const g = 2 * Math.PI * (fecha - enero - 43200000) / (Date.UTC(anio + 1, 0, 1) - enero);
    const { sin, cos, asin } = Math;
    const d = .006918 - .399912*cos(g) + .070257*sin(g) - .006758*cos(2*g)
      + .000907*sin(2*g) - .002697*cos(3*g) + .00148*sin(3*g);
    const minutos = 229.18*(.000075 + .001868*cos(g) - .032077*sin(g)
      - .014615*cos(2*g) - .040849*sin(2*g));
    const angulo = (fecha.getUTCHours()*60 + fecha.getUTCMinutes() + minutos)/4 - 180;
    return (lat, lon) => asin(sin(lat*rad)*sin(d) + cos(lat*rad)*cos(d)*cos((angulo+lon)*rad))/rad;
  }
  if (typeof document === "undefined") {
    module.exports = alturaSolar;
    return;
  }
  const clima = document.querySelector('#capas [data-fila="clima-provincias"]')?.closest('.grupo')
    || document.querySelector('#capas [data-grupo="Clima"]');
  if (!clima) return;
  const panel = document.createElement("details");
  panel.id = "luz-solar";
  panel.innerHTML = `<summary>☀ Luz solar</summary>
    <output></output>
    <input type="range" min="0" max="1430" step="10" aria-label="Hora solar simulada en UTC">
    <button type="button">Volver a ahora</button>
    <small>Hora UTC · Ángulo del Sol en el centro del mapa. Naranja al amanecer y al atardecer, azul de noche. Estimación sin nubes ni relieve.</small>`;
  clima.querySelector('.grupo-t').after(panel);
  const hora = panel.querySelector("input");
  const ahora = panel.querySelector("button");
  const dato = panel.querySelector("output");
  let altura, fecha, fijo = false, reloj, cuadro;
  const luz = L.gridLayer({ pane: "luzPane", zIndex: 250, keepBuffer: 0, className: "luz-mapa" });
  luz.createTile = ({x,y,z}) => {
    const tile = document.createElement("canvas");
    const n = tile.width = tile.height = 64;
    const ctx = tile.getContext("2d");
    const img = ctx.createImageData(n,n);
    const mundo = 2 ** z;
    for (let j=0; j<n; j++) {
      const lat = Math.atan(Math.sinh(Math.PI*(1-2*(y+(j+.5)/n)/mundo)))/rad;
      for (let i=0; i<n; i++) {
        const a = altura(lat,360*(x+(i+.5)/n)/mundo-180);
        const borde = Math.max(0,1-Math.abs(a)/3);
        const noche = Math.max(0,Math.min(1,-a/9));
        const k = 4*(j*n+i);
        img.data[k] = 18+237*borde;
        img.data[k+1] = 42+94*borde;
        img.data[k+2] = 114-80*borde;
        img.data[k+3] = 128*noche+110*borde;
      }
    }
    ctx.putImageData(img,0,0);
    return tile;
  };
  function mostrar() {
    const {lat,lng} = mapa.getCenter();
    const a = altura(lat,lng);
    dato.textContent = fecha.toISOString().slice(11,16)+" UTC · "+a.toFixed(1)+"° · "+
      (a>=0 ? "Día" : a>=-6 ? "Crepúsculo" : "Noche");
    hora.setAttribute("aria-valuetext",dato.textContent);
  }
  function pintar() {
    if (!panel.open) return;
    fecha = new Date();
    if (fijo) fecha.setUTCHours(0,Number(hora.value),0,0);
    else hora.value = fecha.getUTCHours()*60+fecha.getUTCMinutes();
    ahora.disabled = !fijo;
    altura = alturaSolar(fecha);
    mostrar();
    if (mapa.hasLayer(luz)) luz.redraw();
    else {
      const pane = mapa.getPane("luzPane") || mapa.createPane("luzPane");
      pane.style.zIndex = 285;
      pane.style.pointerEvents = "none";
      luz.addTo(mapa);
    }
  }
  hora.oninput = () => {
    fijo = true;
    cancelAnimationFrame(cuadro);
    cuadro = requestAnimationFrame(pintar);
  };
  ahora.onclick = () => { fijo = false; pintar(); };
  panel.ontoggle = () => {
    clearInterval(reloj);
    mapa.off("moveend",mostrar);
    fijo = false;
    if (!panel.open) {
      cancelAnimationFrame(cuadro);
      mapa.removeLayer(luz);
      return;
    }
    pintar();
    panel.scrollIntoView({block:"nearest"});
    mapa.on("moveend",mostrar);
    reloj = setInterval(() => { if (!fijo && !document.hidden) pintar(); },60000);
  };
})();
