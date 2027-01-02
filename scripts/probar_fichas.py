"""Prueba con Chromium sobre el visor servido localmente."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

base = os.getenv("OPENINFRA_URL", "http://127.0.0.1:8765/")
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for ancho in (390, 820, 1440):
        pagina = browser.new_page(viewport={"width": ancho, "height": 850})
        pagina.set_default_timeout(12000)
        errores, peticiones = [], []
        pagina.on("pageerror", lambda e: errores.append(str(e)))
        pagina.on("request", lambda r: peticiones.append(r.url))
        if os.getenv("LEAFLET_LOCAL"):
            pagina.route("**/leaflet.js", lambda r: r.fulfill(
                path=os.environ["LEAFLET_LOCAL"], content_type="application/javascript",
                headers={"access-control-allow-origin": "*"}))
        pagina.goto(base, wait_until="domcontentloaded")
        pagina.wait_for_function("window.CATALOGO && typeof FUENTES !== 'undefined' && FUENTES")
        # Una apertura limpia solo pide indicadores sin geometría. Forzar una red lenta
        # permite observar progreso real y apagar la capa antes de que termine el JSON.
        pagina.wait_for_function("window.__KPI && window.__cortes")
        assert not any(any(nombre in u for nombre in (
            "/datos/municipios_recibo.json", "/datos/cp_municipios.json", "/datos/fusion.json",
            "/datos/aemet_zonas.geojson", "/datos/clima_provincias.geojson")) for u in peticiones)
        pagina.evaluate("""async () => {
          const check = (v, msg) => {if (!v) throw Error(msg)};
          const indicador = document.getElementById("carga-visor");
          const pausa = () => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(ok)));
          const original = window.fetch;
          let enviar, intentos = 0;
          window.fetch = async (url, opts) => {
            if (!String(url).includes("aemet_zonas.geojson")) return original(url, opts);
            intentos++;
            if (intentos === 2) return new Response("", {status:503});
            if (intentos > 2) return original(url, opts);
            const cuerpo = new ReadableStream({start(control) {
              enviar = control;
              opts.signal.addEventListener("abort", () => control.error(opts.signal.reason));
            }});
            return new Response(cuerpo,{headers:{"Content-Length":"100"}});
          };
          try {
            ponerCapa("aemet-zonas", true);
            await pausa();
            enviar.enqueue(new Uint8Array(50));
            await pausa();
            check(!indicador.hidden && indicador.querySelector("progress").value === .5, "Progreso");
            check(indicador.getBoundingClientRect().right <= innerWidth, "Indicador fuera de pantalla");
            ponerCapa("aemet-zonas", false);
            await pausa();
            check(!datos["aemet-zonas"] && indicador.hidden, "Cancelar descarga");
            ponerCapa("aemet-zonas", true);
            // Tras un 503 se consulta el manifiesto de copias antes de declarar el fallo.
            const hasta = performance.now() + 7500;
            while (indicador.dataset.estado !== "error" && performance.now() < hasta) await pausa();
            check(indicador.dataset.estado === "error", "Mostrar error");
            ponerCapa("aemet-zonas", false);
            ponerCapa("aemet-zonas", true);
          } finally { window.fetch = original; }
        }""")
        pagina.wait_for_function("Array.isArray(datos['aemet-zonas']) && document.getElementById('carga-visor').dataset.estado==='listo'")
        pagina.evaluate("ponerCapa('aemet-zonas',false)")
        pagina.evaluate("""async () => {
          const check=(v,m)=>{if(!v)throw Error(m)};
          const espera=async f=>{for(let i=0;i<200;i++){if(f())return;await new Promise(r=>setTimeout(r,40))}throw Error("Tiempo de espera")};
          const id='crtm-esm24';
          const anterior=mapa.getCenter(), zoom=mapa.getZoom();
          check(CAPAS.every(c=>document.querySelector('[data-capa="'+c.id+'"]')), 'Control perdido');
          check(ponerCapa(id,true),'ESM24');
          await espera(()=>elementos[id].length===84);
          for(const k of ['generados','ratio_ga','validas','error_pct','realizacion_pct','saldo','atraidos']){
            document.querySelector('[data-metrica="'+k+'"]').click();
            check(new Set(elementos[id].map(l=>l.options.fillColor)).size>1,k);
          }
          const zona=elementos[id].find(l=>l.feature.properties.zt84==="7901");
          zona.fire("click",{latlng:zona.getCenter()});
          check(document.querySelector("#panel-dato-cuerpo").innerText.includes("713.204"), "Centro");
          document.getElementById("panel-dato-x").click();
          ponerCapa(id,false);
          mapa.setView(anterior,zoom,{animate:false});
          const cat=CAPAS.find(c=>c.id==="catastro-parcelas");
          const q=new URL(consultaWMS(cat,L.latLng(40.416,-3.703),16)).searchParams;
          check(q.get("CRS")==="EPSG:3857" && q.get("I")==="128" && Number(q.get("BBOX").split(",")[0]) < -400000,"Catastro en metros");
          const piloto={tipo:"punto",id:"prtr-emisiones-electricas"};
          lecturaMapa.tratar(piloto,[]);
          check(colorDe(piloto,{co2_ton:0})!==colorDe(piloto,{co2_ton:null}),"cero y nulo");
          check(colorDe({colorCampo:"nivel",colores:{0:"#123456"}},{nivel:0})==="#123456","categoría cero");
        }""")
        assert pagina.evaluate("async () => (await OpenInfraES.cpAsync('03300'))[0].municipio") == "Orihuela"
        assert sum('/datos/cp_municipios.json' in u for u in peticiones) == 1
        pagina.evaluate("""async () => {
          const check=(ok,id)=>{ if(!ok) throw Error('Contrato de capa: '+id) };
          check(new Set(CAPAS.map(c=>c.id)).size===CAPAS.length,'duplicados');
          for(const c of CAPAS){
            if(c.tipo==='wms' && c.servicioArcgis){
              const u=new URL(consultaArcgis(c,mapa.getCenter(),8));
              check(c.url && Number.isInteger(c.arcgisCapa) && u.pathname.endsWith('/identify') &&
                    u.searchParams.get('layers')==='all:'+c.arcgisCapa,c.id);
            } else if(c.tipo==='wms'){
              check(c.url && c.wmsCapa && consultaWMS(c,mapa.getCenter(),8).includes('GetFeatureInfo'),c.id);
            } else if(c.tipo!=='tm' && c.tipo!=='xyz'){   // tm y xyz son imágenes: sin color propio
              check(c.colorPorEscala || c.colorCampo || (c.color && c.leyendaSimple),c.id);
            }
          }
          const plantas=(await (await fetch('datos/plantas.geojson')).json()).features;
          for(const c of CAPAS.filter(c=>c.fuenteBase==='plantas'||c.id==='suelos-espana')){
            const filas=c.filtro ? plantas.filter(c.filtro) : (await (await fetch(c.fichero)).json()).features;
            const prev=datos[c.id];
            datos[c.id]=filas;
            check(filas.length && bloqueLeyenda(c) && bloqueResumen(c.id).includes('class="dist"'),c.id);
            if(c.id==='suelos-espana') check(filas.every(f=>c.colores[f.properties.orden_suelo]),c.id);
            abrirFicha(filas[0].properties,c,mapa.getCenter());
            const panel=document.querySelector('#panel-dato');
            check(!panel.hidden && panel.innerText.includes(filas[0].properties[c.popupTitulo]),c.id);
            document.querySelector('#panel-dato-x').click();
            datos[c.id]=prev;
          }
          INFO_CAPA=null;
        }""")
        pagina.evaluate("""async () => {
          const c=CAPAS.find(x=>x.id==='miteco-agua-iasup-fosforo-total-2024');
          const f=(await (await fetch(c.fichero)).json()).features.find(x=>x.properties.cod_estacion==='045040100');
          const p={...f.properties,url:'https://example.org/?a=1&b=2',link:'javascript:alert(1)'};
          for(let i=0;i<35;i++)p['atributo'+i]=i;
          abrirFicha(p,c,[42.121,2.75749]);
        }""")
        pagina.locator("[data-original] summary").click()
        assert "atributo34" in pagina.locator("[data-original] pre").inner_text()
        pagina.locator("[data-serie] summary").click()
        pagina.wait_for_function("document.querySelector('[data-serie] div').textContent.includes('0.0058')")
        assert pagina.locator('#panel-dato-cuerpo a[href^="javascript:"]').count() == 0
        assert pagina.locator('#panel-dato-cuerpo a[href^="https://example.org"]').first.get_attribute("href").endswith("&b=2")
        with pagina.expect_download() as descarga:
            pagina.locator("#pd-json").click()
        d = json.loads(Path(descarga.value.path()).read_bytes())
        assert d["historico"]["valores"]["2024"] == d["propiedades"]["promediode"]
        assert d["coordenadas"] == [2.75749, 42.121] and d["fuente"] and d["catalogo"]
        n = sum("/datos/fuentes.json" in u for u in peticiones)
        assert n == 1, n
        assert sum("/datos/catalogo.json" in u for u in peticiones) == 1
        # La primera apertura no descarga el atlas ni las tablas de contexto.
        pagina.evaluate("""abrirFicha({cod_ine:'28079',nombre:'Madrid'},
          CAPAS.find(c=>c.id==='municipios'),[40,-3])""")
        assert not any('/indice/territorios' in u or '/indice/cee.json' in u or
                       '/datos/ine/municipios.json' in u for u in peticiones)
        pagina.locator('[data-territorio]>summary').click()
        selector = pagina.locator('[data-territorio] select')
        for value in ('distrito/01','barrio/011','municipio/28079'):
            selector.select_option(value)
        pagina.locator('[data-territorio] details summary').first.click()
        pagina.locator('[data-territorio] details .pd-k').first.wait_for()
        assert sum('/indice/territorios.json' in u for u in peticiones)==1
        assert sum('/indice/cee.json' in u for u in peticiones)==1
        assert pagina.locator('[data-territorio]').evaluate('x=>x.scrollWidth<=x.clientWidth')
        assert not any('/indice/catastro.json' in u for u in peticiones)
        pagina.locator('[data-territorio] details summary').last.click()
        zips=pagina.locator('[data-territorio] a[href$=".zip"]')
        zips.first.wait_for()
        assert zips.count()==3 and all('28900' in a.get_attribute('href') for a in zips.all())
        for key in ('local','ine','gis'):
            pagina.locator('[data-ampliar="'+key+'"] summary').click()
            pagina.locator('[data-ampliar="'+key+'"] .pd-sec').first.wait_for()
        pagina.reload(wait_until="domcontentloaded")
        pagina.wait_for_function("typeof abrirMadrid==='function' && document.querySelector('#territorial')")
        pagina.evaluate("""async () => {
          if(document.querySelector('#capas [data-grupo="Cantabria"], #capas [data-fila="cantabria-municipios"]'))
            throw Error('Cantabria duplicada en temas');
          if(!controles.has('cantabria-municipios')) throw Error('Falta compatibilidad municipal');
          abrirMadrid();
        }""")
        pagina.wait_for_function("Array.from(document.querySelector('#prov-atlas').options).some(o=>o.value==='39')")
        pagina.locator('#prov-atlas').select_option('39')
        limite = pagina.locator('#territorial [data-fila="cantabria"]')
        limite.wait_for(state='visible')
        assert '102' in pagina.locator('#prov-atlas option:checked').text_content()
        pagina.locator('#prov-atlas').select_option('28')
        limite.wait_for(state='detached')
        pagina.goto(base+"catalogo.html#fuentes")
        pagina.locator('#portal').select_option('es')
        pagina.locator('#q').fill('catastro edificios')
        pagina.locator('#externas article details summary').click()
        assert pagina.locator('#externas article details a').count()>=2
        pagina.goto(base+"estado.html")
        pagina.wait_for_function("document.querySelector('#aviso').textContent.startsWith('Diagnóstico')")
        pagina.locator("#buscar").fill("aforos")
        pagina.locator('#lista a[href$="capa=aforos"]').click()
        pagina.locator("#ficha h2").wait_for()
        assert "Fuente original" in pagina.locator("#ficha").inner_text()
        assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
        pagina.locator("#ficha button").click()
        pagina.locator("#buscar").fill("zz_sin_resultados_zz")
        assert pagina.locator("#lista a").count() == 0
        assert not errores, errores
        print(ancho, "OK", n, "petición a fuentes.json")
        pagina.close()
    # Repetir la misma vista con el servidor de imágenes caído. Sin peticiones externas.
    prueba = browser.new_page()
    prueba.set_default_timeout(12000)
    prueba.goto("about:blank")
    prueba.set_content('<div id="mapa-prueba" style="width:160px;height:160px"></div>')
    prueba.add_script_tag(path=str(Path(__file__).resolve().parents[1] / "vendor/leaflet-1.9.4/leaflet.js"))
    prueba.add_script_tag(path=str(Path(__file__).resolve().parents[1] / "identidad-capas.js"))
    ruta = "https://teselas.invalid/**"
    for wms in (True, False):
        for caida in (False, True):
            prueba.route(ruta, lambda r: r.abort() if caida else r.fulfill(
                content_type="image/svg+xml",
                body='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="green"/></svg>'))
            resultado = prueba.evaluate("""async wms=>{
                window.mapaPrueba??=L.map('mapa-prueba',{zoomAnimation:false,fadeAnimation:false}).setView([40,-3],8);
                const layer=wms?L.tileLayer.wms('https://teselas.invalid/wms',{layers:'map'}):L.tileLayer('https://teselas.invalid/{z}/{x}/{y}');
                let total=0,fallos=0,copias=0;
                identidadCapas.teselas(layer,()=>copias++);
                layer.on('tileload',()=>total++).on('tileerror',()=>fallos++);
                await new Promise((ok,fail)=>{
                    setTimeout(()=>fail(Error("Tiempo de teselas agotado")),8000);
                    layer.once('load',ok).addTo(mapaPrueba);
                });
                layer.remove();
                return [total,fallos,copias];
            }""", wms)
            prueba.unroute(ruta)
            total, fallos, copias = resultado
            assert total and not fallos and copias == (total if caida else 0), resultado
    prueba.close()
    print("Respaldo de teselas WMS y XYZ en Chromium OK")
    panel = browser.new_page(viewport={"width":390,"height":850})
    panel.goto(base,wait_until="domcontentloaded")
    panel.wait_for_function("typeof ponerCapa==='function' && typeof mapa!=='undefined'")
    panel.evaluate("""()=>{
      mapa.setView([40.42,-3.69],10,{animate:false});
      ponerCapa("ceee-energia",true);
    }""")
    panel.wait_for_function("datos['ceee-energia']?.some(f=>f.properties.cod_ine==='28079' && f.properties.validos>0)", timeout=30000)
    panel.evaluate("()=>{ponerCapa('ceee-energia',false);ponerCapa('egms-ortho',true)}")
    panel.locator('[aria-label="CSV Ortho"]').set_input_files({
        "name":"demo.csv","mimeType":"text/csv","buffer":bytes([10]).join([b"latitude,longitude,mean_velocity",b"40.41,-3.7,-3.5",b"40.42,-3.71,2.1"])})
    panel.wait_for_function("""()=>document.querySelector('[aria-label="CSV Ortho"]').parentElement.querySelector('[role=status]').textContent.includes('puntos en vista')""",timeout=10000)
    medidas=panel.evaluate("""()=>{let puntos=0;mapa.eachLayer(l=>{if(l instanceof L.CircleMarker && String(l.getPopup()?.getContent()).startsWith('EGMS'))puntos++});
      return [conteo['egms-ortho'],puntos,document.querySelector('[aria-label="CSV Ortho"]').parentElement.querySelector('[role=status]').textContent,document.getElementById('n-egms-ortho').textContent]}""")
    print("EGMS",medidas,flush=True)
    assert medidas==[2,2,"2 puntos en vista","2"],medidas
    panel.locator('[aria-label="Cerrar EGMS"]').click()
    panel.evaluate("()=>ponerCapa('mds50',true)")
    panel.locator('[aria-label="Cerrar y quitar hoja"]').click(timeout=10000)
    panel.close()
    print("Madrid, EGMS y MDS50 OK")
    browser.close()
