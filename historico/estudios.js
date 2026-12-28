// Adaptador de las vistas especializadas. No lee ni escribe preferencias globales.
(() => {
  const root = document.documentElement;
  const theme = new URLSearchParams(location.search).get("t");
  root.dataset.tema = theme === "claro" ? "claro" : "oscuro";
  const base = new URL("../", document.currentScript.src);
  const visor = new URL(base);
  visor.searchParams.set("estudio", "movilidad");
  visor.searchParams.set("t", root.dataset.tema);
  const back = document.createElement("a");
  back.className = "volver-visor";
  back.href = visor.href;
  back.textContent = "← OpenInfraES · Estudios de movilidad";
  document.body.prepend(back);
  for (const a of document.querySelectorAll("a[href]")) {
    const url = new URL(a.href);
    if (url.origin === base.origin && url.pathname.startsWith(base.pathname+"historico/") && url.pathname.endsWith(".html")) {
      url.searchParams.set("t", root.dataset.tema);
      a.href = url.href;
    }
  }

  const vista = location.pathname.match(/\/evaluacion\/(observatorio|series)\.html$/);
  if (!vista || !/^https?:$/.test(location.protocol) || location.hostname.endsWith(".github.io")) return;
  const dir = new URL("datos/observatorio/", base);
  async function leer(nombre) {
    const r = await fetch(new URL(nombre + ".json", dir), {cache: "no-cache"});
    if (!r.ok) throw Error("Sin publicación");
    return r.json();
  }
  async function resumen() {
    const estado = await leer("estado");
    const panel = document.createElement("details");
    const label = document.createElement("summary");
    label.textContent = estado.coincide ? "Corte histórico verificado" : "Corte histórico local";
    panel.append(label);
    const enlace = document.createElement("a");
    enlace.href = new URL(vista[1] + ".json", dir);
    enlace.download = vista[1] + ".json";
    enlace.textContent = "Descargar el corte histórico en JSON";
    panel.append(enlace);
    document.querySelector("h1").after(panel);
    if (!estado.ine) return;
    const d = await leer("ine");
    const mes = valor => valor.slice(5) + "/" + valor.slice(0,4);
    const fmt = n => n.toLocaleString("es-ES");
    label.textContent += " · Viajeros INE de " + mes(d.mes) + " · Ver comparación mensual";
    const p = document.createElement("p");
    p.textContent = "España · " + fmt(d.filas[0][2]) + " viajeros. Comparación independiente de los escenarios históricos. Última comprobación del INE el " + new Date(d.comprobado*1000).toLocaleDateString("es-ES") + ".";
    const selector = document.createElement("select");
    selector.setAttribute("aria-label", "Serie mensual del INE");
    d.filas.forEach(([t, e], i) => selector.add(new Option(t + " · " + e, i)));
    selector.style.maxWidth = "100%";
    const valor = document.createElement("p");
    const fuente = document.createElement("a");
    fuente.textContent = "Fuente INE · CSV";
    selector.onchange = () => {
      const [t, , actual, antes] = d.filas[selector.selectedIndex];
      valor.textContent = mes(d.mes) + " · " + fmt(actual) + " viajeros frente a " + fmt(antes) + " en " + mes(d.anterior) + ".";
      fuente.href = d.fuentes[t].url;
    };
    panel.append(p, selector, valor, fuente);
    selector.onchange();
  }
  resumen().catch(() => {}); // Sin servidor, las dos vistas siguen usando su copia integrada.
})();
