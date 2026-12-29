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
  const metodos={
    "observatorio.html":"Eficiencia del transporte público. Corte municipal de 2023 y datos de distintas administraciones. Las diferencias de gasto por habitante también reflejan población atendida y alcance de cada servicio.",
    "series.html":"Series oficiales. Liquidaciones de Hacienda de 2022–24 y series de viajeros del INE con cobertura propia. Compara el mismo periodo y perímetro y distingue falta de datos de un cero.",
    "atlas-ferroviario.html":"Acceso ferroviario. Población municipal de 2023 y escenarios de acceso a paradas Renfe. El resultado depende del punto representativo y de la red utilizada. No mide viajeros captados.",
    "acceso-ferroviario.html":"Población municipal peninsular de 2023. El cambio simula abrir o cerrar una parada. La parada más cercana puede no ser la más conveniente por destino u horario.",
    "puerta-a-puerta.html":"Tren y coche autónomo eléctrico. Comparación de tiempos y costes por persona con supuestos editables. Ocupación, accesos, espera y precio alteran el resultado. No hay observaciones de demanda del servicio hipotético."
  };
  const texto=metodos[location.pathname.split("/").pop()];
  if(texto){
    const ficha=document.createElement("details");
    const title=document.createElement("summary");
    title.textContent="Datos, método y margen de error";
    ficha.append(title,document.createTextNode(texto+" Sin porcentaje de error verificado para este resultado. Los escenarios no son intervalos de confianza."));
    const heading=document.querySelector("main h1, article h1");
    (heading||back).after(ficha);
  }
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
