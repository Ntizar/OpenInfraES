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
})();
