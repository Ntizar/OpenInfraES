"""Prueba opcional de integración con Playwright y Chromium desde la raíz."""
from pathlib import Path
from urllib.parse import urlparse
import os
from playwright.sync_api import sync_playwright

def probar(browser,width):
    p=browser.new_page(viewport={"width":width,"height":850})
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    failed={"datos/fuentes.json","datos/catalogo.json","datos/status.json","datos/oficial/nuclear.geojson",
            *("datos/"+x+".json" for x in ["ree_estado","esios_prevision","ree_vivo","omie_precio","entsoe_mix"])}
    def route(r):
        u=urlparse(r.request.url)
        f=u.path.strip("/") or "index.html"
        if u.hostname!="localhost":
            return r.abort()
        if f=="index.html" and Path("bloques/recarga-vehiculos/index.json").exists():
            doc=Path(f).read_text().replace('<html lang="es"', '<html data-bloques="1" lang="es"')
            return r.fulfill(body=doc,content_type="text/html; charset=utf-8")
        if f in failed:
            return r.fulfill(status=503,body="unavailable")
        if Path(f).is_file() and Path(f).resolve().is_relative_to(Path.cwd()):
            return r.fulfill(path=f,headers={"Access-Control-Allow-Origin":"*"})
        return r.fulfill(status=404,body="missing")
    p.route("**/*",route)
    p.goto("http://localhost/")
    for key in ["fuentes","proyecto","estado"]:
        p.locator("#btn-"+key).evaluate("(b)=>b.click()")
    p.wait_for_function("document.querySelectorAll('[data-reintentar-panel]').length===3",timeout=6000)
    failed.remove("datos/fuentes.json")
    failed.remove("datos/status.json")
    failed.remove("datos/catalogo.json")
    failed.remove("datos/omie_precio.json")
    p.locator("[data-reintentar-panel]").evaluate_all("(bs)=>bs.forEach(b=>b.click())")
    p.wait_for_function("""document.querySelector('#fuentes-nota').dataset.estado==='loaded' &&
        document.querySelector('#estado-catalogo').dataset.estado==='loaded' &&
        document.querySelector('#sis-nota').dataset.estado==='partial'""",timeout=6500)
    assert p.locator("#n-obj").text_content() not in ("N/D","—","…")
    for key in ["velo","velo2","velo3"]:
        p.locator("#"+key).evaluate("(e)=>e.classList.remove('on')")
    p.locator('[data-capa="nuclear"]').first.evaluate("(b)=>b.click()")
    p.wait_for_function("document.getElementById('n-nuclear').dataset.estado==='error'",timeout=5000)
    failed.clear()
    p.locator('[data-reintentar-capa="nuclear"]').first.evaluate("(b)=>b.click()",timeout=3500)
    p.wait_for_function("document.getElementById('n-nuclear').dataset.estado==='loaded' && capas.nuclear.getLayers().length>0",timeout=6000)
    p.evaluate("mapa.setView([40.4168,-3.7038],13,{animate:false}) && true")
    p.locator('[data-capa="paradas-autobus"]').first.evaluate("(b)=>b.click()")
    p.wait_for_function("document.getElementById('n-paradas-autobus').dataset.estado==='loaded'",timeout=9000)
    assert p.evaluate("conteo['paradas-autobus']>0 && PESO<=PRESUPUESTO")
    p.locator("#q").evaluate("""b=>{b.value="INE 28079";b.dispatchEvent(new Event("input"))}""")
    p.wait_for_function("document.querySelector('[data-mun=\"28079\"]')?.textContent.includes('Madrid')",timeout=6000)
    if Path("bloques/recarga-vehiculos/index.json").exists():
        for key in ["recarga-vehiculos","censo-vertidos"]:
            p.locator(f'[data-capa="{key}"]').first.evaluate("(b)=>b.click()")
            p.wait_for_function("""key=>document.getElementById('n-'+key).dataset.estado==='loaded'""",arg=key,timeout=14000)
            assert p.evaluate("""id=>{const c=CAPAS.find(c=>c.id===id);return c.__feats.length>0&&c.__feats.length<c.__idx.total}""",key)
    p.evaluate("""()=>{const c=CAPAS.find(c=>c.id==='nuclear'); abrirFicha(c.__feats[0].properties,c,[40,-3])}""")
    assert p.locator("#panel-dato-cuerpo").text_content()
    assert not errors,errors
    print(width,p.locator("#s-capas").text_content(),p.locator("#n-obj").text_content(),p.locator("#n-nuclear").text_content())
    p.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
        for width in [1360,390]:
            probar(browser,width)
        browser.close()
