(() => {
  const el = id => document.getElementById(id);
  const norm = s => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
  const nodo = (tag,text) => Object.assign(document.createElement(tag), {textContent:text});
  const selector = el("indice"), portal = el("portal"), formato = el("formato");
  let datos, pagina = 0, carga;
  const tam = 20;
  const json = async archivo => {
    const r = await fetch("indice/"+archivo+".json");
    if (!r.ok) throw Error(r.status);
    return r.json();
  };
  function energia(caja) {
    const boton = nodo("button","Consultar consumo y emisiones");
    caja.append(boton);
    boton.onclick = async () => {
      boton.disabled = true;
      try {
        const a = await json("cee");
        const select = nodo("select","");
        select.setAttribute("aria-label","Municipio del registro energético");
        const resultado = nodo("p","");
        const grupos = Object.entries(a.grupos).sort((a,b)=>a[1].nombre.localeCompare(b[1].nombre,"es"));
        for (const [k,v] of grupos) select.add(new Option(k==="total"?"Total del fichero":k==="sin_asignar"?"Sin asignar":v.nombre,k));
        select.value="total";
        select.onchange=()=>{
          const g=a.grupos[select.value];
          resultado.replaceChildren(nodo("strong",g.registros.toLocaleString("es-ES")+" registros"));
          for (const campo of ["consumo","emisiones"]) {
            resultado.append(nodo("p",campo.toUpperCase()+" · "+["A","B","C","D","E","F","G","sin_dato"].map(k=>
              (k==="sin_dato"?"Sin dato":k)+" "+(g[campo][k]||0).toLocaleString("es-ES")).join(" · ")));
          }
        };
        select.onchange();
        boton.replaceWith(select,resultado,nodo("small",a.aviso+" Solo se listan municipios con registros asignados. Recurso actualizado el "+a.fecha_recurso.slice(0,10)));
      } catch { boton.disabled=false; boton.textContent="Reintentar consulta"; }
    };
  }
  function mostrar() {
    const lista=el("externas");
    if (!datos || !selector.value) return;
    const tokens=norm(el("q").value).split(/\s+/).filter(Boolean);
    const filas=datos.fichas.filter(f=>(!portal.value||f.id.startsWith(portal.value+":"))&&
      (!formato.value||f.formatos.includes(formato.value))&&tokens.every(t=>f.buscar.includes(t)));
    const anterior=nodo("button","Anterior"), siguiente=nodo("button","Siguiente");
    anterior.disabled=!pagina;
    siguiente.disabled=(pagina+1)*tam>=filas.length;
    anterior.onclick=()=>{pagina--;mostrar()};
    siguiente.onclick=()=>{pagina++;mostrar()};
    lista.replaceChildren(nodo("p","Índice del "+datos.fecha+" · España incluye servicios internacionales con cobertura variable. Comprueba la cobertura y el periodo en cada ficha."),
      nodo("strong",filas.length+" fichas · "+filas.reduce((n,f)=>n+f.recursos,0).toLocaleString("es-ES")+" recursos · Página "+(pagina+1)+" "),anterior,siguiente);
    for(const f of filas.slice(pagina*tam,(pagina+1)*tam)){
      const caja=nodo("article",""), enlace=nodo("a",f.titulo+" ↗");
      enlace.href=f.enlace;
      caja.append(enlace,nodo("p",f.organismo+" · "+f.estado+" · "+f.recursos+" recursos · "+f.formatos.join(", ")),
        nodo("small",(f.fecha_ficha?"Ficha modificada el "+f.fecha_ficha+" · ":"")+(f.licencia||"Licencia sin declarar")+" · "+f.id));
      if(f.enlaces){
        const detalles=nodo("details","");
        detalles.append(nodo("summary","Accesos y descargas"));
        for(const [tipo,nombre,url] of f.enlaces){
          const a=nodo("a",tipo+" · "+nombre+" ↗");
          a.href=url;
          const linea=nodo("p","");
          linea.append(a);
          detalles.append(linea);
        }
        caja.append(detalles);
      }
      if(f.id==="cam:registro_certificados_eficiencia_energetica") energia(caja);
      lista.append(caja);
    }
  }
  function filtrar(){pagina=0;mostrar()}
  el("q").addEventListener("input",filtrar);
  portal.onchange=formato.onchange=filtrar;
  selector.onchange=async()=>{
    document.body.classList.toggle("modo-externo",!!selector.value);
    el("q").placeholder=selector.value?"Buscar fuentes, p. ej. certificados, ruido…":"Buscar capa, campo, organismo…";
    if(!selector.value){pinta();return}
    el("externas").textContent="Cargando fuentes…";
    try {
      if(!datos){
        carga ||= Promise.all([json("fuentes"),json("nacionales")]).then(([local,es])=>{
          for(const f of es) local.fichas.push({...f,recursos:f.enlaces.length,
            formatos:[...new Set(f.enlaces.map(e=>e[0]))]});
          return local;
        });
        datos=await carga;
        for(const f of datos.fichas) f.buscar=norm([f.id,f.titulo,f.organismo,...f.etiquetas].join(" "));
        for(const t of [...new Set(datos.fichas.flatMap(f=>f.formatos))].sort()) formato.add(new Option(t,t));
      }
      filtrar();
    } catch { carga=null; el("externas").textContent="Índice no disponible. Vuelve a seleccionar Fuentes externas para reintentar."; }
  };
  if(location.hash==="#fuentes"){selector.value="externas";selector.onchange()}
})();
