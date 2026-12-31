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
  async function huella(fc,soloGeometria=false,admitirNulos=false){
    if(fc?.type!=="FeatureCollection"||!Array.isArray(fc.features)||!fc.features.length||
       fc.exceededTransferLimit||fc.properties?.exceededTransferLimit||
       Number(fc.numberMatched)>fc.features.length||fc.links?.some(l=>l.rel==="next")) return null;
    const rows=[];
    for(const f of fc.features){
      if(f?.type!=="Feature")return null;
      if(!(admitirNulos&&(f.geometry===null||f.geometry?.coordinates?.length===0))&&(!f.geometry?.type||!(f.geometry.coordinates?.length||f.geometry.geometries?.length)))return null;
      rows.push(JSON.stringify(canon(soloGeometria?f.geometry:f)));
    }
    return digest([canon(fc.crs??"CRS84"),rows.sort()]);
  }

  // Solo guarda huellas de respuestas completas de la principal en esta sesión.
  function lector(descargar,ttl=30*60*1000){
    const pruebas=new Map();
    return async function consultar(urls,contexto,signal){
      const [principal,...otras]=[...new Set(urls.filter(Boolean))];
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
        if(signal.aborted||!otras.length||!prueba||
           Date.now()-prueba.fecha>=ttl||error.name==="LimiteVista")throw error;
        let fallo=error;
        for(const alternativa of otras){
          signal.throwIfAborted();
          try{
            const copia=await pedir(alternativa);
            if(await huella(copia)!==prueba.hash)throw Error("La fuente alternativa difiere de la principal");
            signal.throwIfAborted();
            if(Date.now()-prueba.fecha>=ttl)throw error;
            return {...copia,source:alternativa,respaldo:true};
          }catch(e){fallo=e;}
        }
        throw fallo;
      }
      pruebas.delete(clave);
      if(otras.length && globalThis.crypto?.subtle){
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
  // Copias independientes del objeto que Leaflet puede mutar. Solo en memoria.
  function memoria(max=6*1024*1024,ttl=300000){
    const entradas=new Map();
    let peso=0;
    function borrar(k){
      if(entradas.has(k)){peso-=entradas.get(k).peso;entradas.delete(k);}
    }
    return async function cargar(k,obtener,signal,avisar){
      let texto;
      try{
        texto=await obtener();
        signal.throwIfAborted();
      }catch(e){
        const prev=entradas.get(k);
        if(signal.aborted||e.name==="AbortError"||!prev||Date.now()-prev.fecha>=ttl)throw e;
        avisar(prev.fecha);
        return prev.texto;
      }
      borrar(k);
      const n=2*texto.length;
      if(n>0&&n<=max){
        while(peso+n>max||entradas.size>=128)borrar(entradas.keys().next().value);
        entradas.set(k,{texto,peso:n,fecha:Date.now()});peso+=n;
      }
      return texto;
    };
  }
  const conCopia=memoria();
  // Conserva una imagen ya decodificada por URL exacta. Nunca solicita una tesela extra.
  const previas=new Map();
  function teselas(layer,avisar){
    if(!layer.createTile||!layer.getTileUrl||typeof document==="undefined")return;
    const crear=layer.createTile;
    layer.createTile=function(coords,done){
      const url=this.getTileUrl(coords);
      const div=document.createElement("div");
      const img=crear.call(this,coords,(error,tile)=>{
        if(error){
          const prev=previas.get(url);
          if(prev&&Date.now()-prev.fecha<120000){
            const canvas=document.createElement("canvas");
            canvas.width=prev.canvas.width;canvas.height=prev.canvas.height;
            const ctx=canvas.getContext("2d");
            if(ctx){
              ctx.drawImage(prev.canvas,0,0);
              canvas.style.cssText="width:100%;height:100%";
              div.replaceChildren(canvas);
              avisar(prev.fecha);
              return done(null,div);
            }
          }
        }else if(tile.naturalWidth&&tile.naturalHeight&&tile.naturalWidth*tile.naturalHeight<=65536){
          try{
            const canvas=document.createElement("canvas");
            canvas.width=tile.naturalWidth;canvas.height=tile.naturalHeight;
            canvas.getContext("2d").drawImage(tile,0,0);
            previas.delete(url);
            if(previas.size>=24)previas.delete(previas.keys().next().value);
            previas.set(url,{canvas,fecha:Date.now()});
          }catch{/* La tesela original sigue disponible. */}
        }
        done(error,div);
      });
      img.style.cssText+=";width:100%;height:100%;display:block";
      div.append(img);
      return div;
    };
  }
  async function sustituir(archivo,grupos,descargar,signal){
    if(!globalThis.crypto?.subtle)return null;
    const grupo=grupos.find(g=>g.archivos.includes(archivo));
    if(!grupo)return null;
    for(const ruta of grupo.archivos){
      if(ruta===archivo||!/^datos\/[\w/-]+\.geojson$/.test(ruta))continue;
      signal.throwIfAborted();
      try{
        const texto=await descargar(ruta);
        if(await huella(JSON.parse(texto))===grupo.hash){
          signal.throwIfAborted();
          return {texto,ruta};
        }
      }catch(e){if(signal.aborted)throw e;}
    }
    return null;
  }
  const api={huella,lector,memoria,conCopia,teselas,sustituir};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.identidadCapas=api;
})(globalThis);
