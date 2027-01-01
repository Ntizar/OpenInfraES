"""Prueba repetible de carga y descarga contra el servidor local de validar.yml."""
import json
import os
from time import perf_counter
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for ancho in (390, 1280):
        pagina = browser.new_page(viewport={"width": ancho, "height": 844})
        errores = []
        pagina.on("pageerror", lambda e: errores.append(str(e)))
        pagina.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:") else r.abort())
        pagina.goto("http://127.0.0.1:8765/#z=8&lat=40&lng=-3")
        inicio = pagina.evaluate("[PESO,INDICE.length]")
        for capa in ("karst-1m", "arcillas-expansivas-1m", "suelos-espana"):
            muestras = []
            for _ in range(3):
                t = perf_counter()
                pagina.evaluate("id=>ponerCapa(id,true)", capa)
                pagina.wait_for_function("id=>datos[id]?.length>0 && !CAPAS.find(c=>c.id===id).__cargando",
                                         arg=capa, timeout=30000)
                muestras.append(round((perf_counter()-t)*1000))
                pagina.evaluate("id=>ponerCapa(id,false)", capa)
                pagina.wait_for_function("id=>!datos[id] && !PESO_CAPA[id]", arg=capa, timeout=5000)
                assert pagina.evaluate("[PESO,INDICE.length]") == inicio, (ancho,capa)
            print(json.dumps(dict(ancho=ancho, capa=capa, ms_hasta_datos=muestras)))
        assert not errores, errores
        pagina.close()
    browser.close()
