// Identidad conservadora de GeoJSON. Nunca redondear para autorizar un respaldo.
(function(root){
  function canon(v){
    if(Array.isArray(v)) return v.map(canon);
    if(v && typeof v==="object") return Object.fromEntries(Object.keys(v).sort().map(k=>[k,canon(v[k])]));
    if(typeof v==="number"&&!Number.isFinite(v)) throw Error("Número inválido");
    return v;
  }
  async function digest(value){
    const bytes=new TextEncoder().encode(JSON.stringify(value));
    const hash=await globalThis.crypto.subtle.digest("SHA-256",bytes);
    return Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,"0")).join("");
  }
  async function huella(fc,soloGeometria=false){
    if(fc?.type!=="FeatureCollection"||!Array.isArray(fc.features)||!fc.features.length||
       fc.exceededTransferLimit||fc.properties?.exceededTransferLimit||
       Number(fc.numberMatched)>fc.features.length||fc.links?.some(l=>l.rel==="next")) return null;
    const rows=[];
    for(const f of fc.features){
      if(f?.type!=="Feature"||!f.geometry?.type||!(f.geometry.coordinates?.length||f.geometry.geometries?.length))return null;
      rows.push(JSON.stringify(canon(soloGeometria?f.geometry:f)));
    }
    return digest([canon(fc.crs??"CRS84"),rows.sort()]);
  }

  // Solo guarda huellas de respuestas completas de la principal en esta sesión.
  function lector(descargar,ttl=30*60*1000){
    const pruebas=new Map();
    return async function consultar(urls,contexto,signal){
      const [principal,alternativa]=urls;
      const clave=JSON.stringify([principal,canon(contexto)]);
      const pedir=async url=>{
        const fc=await descargar(url,contexto,signal);
        signal.throwIfAborted();
        return fc;
      };
      let data;
      try{ data=await pedir(principal); }
      catch(error){
        const prueba=pruebas.get(clave);
        if(signal.aborted||!alternativa||alternativa===principal||!prueba||
           Date.now()-prueba.fecha>=ttl||error.name==="LimiteVista")throw error;
        const copia=await pedir(alternativa);
        if(await huella(copia)!==prueba.hash)throw Error("La fuente alternativa difiere de la principal");
        signal.throwIfAborted();
        return {...copia,source:alternativa,respaldo:true};
      }
      pruebas.delete(clave);
      if(alternativa && globalThis.crypto?.subtle){
        const hash=await huella(data);
        signal.throwIfAborted();
        if(hash){
          if(pruebas.size>=64)pruebas.delete(pruebas.keys().next().value);
          pruebas.set(clave,{hash,fecha:Date.now()});
        }
      }
      return data;
    };
  }
  const api={huella,lector};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.identidadCapas=api;
})(globalThis);
