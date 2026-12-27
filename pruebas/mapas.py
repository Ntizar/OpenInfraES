"""Prueba del visor servido por HTTP con Chromium y Leaflet opcionalmente local."""
import os
from sys import argv
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for ancho, alto in [(390,820),(820,390),(844,390),(896,414),(932,430),(1366,820)]:
        mobile = ancho <= 820 or (ancho <= 1024 and alto <= 500)
        p = browser.new_page(viewport={"width":ancho,"height":alto},has_touch=mobile,is_mobile=mobile)
        p.set_default_timeout(12000)
        errores = []
        p.on("pageerror", lambda e: errores.append(str(e)))
        if os.getenv("LEAFLET_LOCAL"):
            p.route("**/leaflet.js",lambda r:r.fulfill(path=os.environ["LEAFLET_LOCAL"], content_type="application/javascript",headers={"access-control-allow-origin":"*"}))
            css=os.path.splitext(os.environ["LEAFLET_LOCAL"])[0]+".css"
            if os.path.exists(css): p.route("**/leaflet.css",lambda r:r.fulfill(path=css,content_type="text/css",headers={"access-control-allow-origin":"*"}))
            p.route("https://www.ign.es/**",lambda r:r.abort())
        p.goto((argv[1] if len(argv)>1 else 'http://127.0.0.1:8765')+'/#c=solar-28079-2026',wait_until='domcontentloaded')
        p.wait_for_function('datos["solar-28079-2026"]?.length>0')
        assert p.evaluate('mapa.getZoom() >= 15 && CAPAS.every(c=>controles.has(c.id))')
        assert not p.locator('#kpis').count()
        def click(s):
            el=p.locator(s)
            el.tap() if mobile else el.click()
        if mobile:
            click('[data-hoja=capas]')
        click('#ver-activas')
        assert p.locator('#lista-activa button').count()==1
        if mobile:
            p.wait_for_timeout(300)
            def estado():
                return p.evaluate('()=>[visualViewport.scale,scrollY,mapa.getZoom(),mapa.getCenter().lat,mapa.getCenter().lng,document.querySelector("#hud").getBoundingClientRect().top]')
            posicion=estado()
            box=p.locator('#hud').bounding_box()
            ses=p.context.new_cdp_session(p)
            for i in range(10):
                pts=[dict(x=ancho/2+sign*(22+7*i),y=box['y']+box['height']*.5,id=sign+2) for sign in [-1,1]]
                ses.send('Input.dispatchTouchEvent',dict(type='touchStart' if not i else 'touchMove',touchPoints=pts))
            ses.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
            p.wait_for_timeout(300)
            assert estado()==posicion
            ses.detach()
            before=p.evaluate('mapa.getZoom()')
            click('#asa-hud')
            click('#cerrar-hoja')
            click('[data-hoja=capas]')
            assert p.evaluate('mapa.getZoom()')==before
        if mobile:
            click('#recuperar-leyenda')
            click('#leyenda-x')
            click('[data-hoja=capas]')
        click('[data-quitar=solar-28079-2026]')
        assert p.locator('#vaciar').is_disabled()
        click('#ver-territorio')
        p.wait_for_function("document.querySelector('#prov-atlas').options.length>1")
        p.select_option('#prov-atlas','28')
        p.wait_for_selector('#territorial [data-fila=solar-28079-2026]')
        click('#ver-catalogo')
        p.evaluate('ponerCapa("corredores-bus",true)')
        p.wait_for_function("datos['corredores-bus']?.length===542 && document.querySelector('#bus-anexo').options.length===33")
        p.select_option('#bus-anexo','C01')
        p.select_option('#bus-ruta',index=1)
        p.wait_for_function("datos['corredores-bus'].length===1 && document.querySelector('#bus-parada').options.length>1")
        click('#ver-activas')
        click('#vaciar')
        if mobile:
            click('#volver-mapa')
            click('[data-hoja=opciones]')
        click('#btn-dgc')
        click('[aria-label="Cerrar tráfico"]')
        assert not errores,errores
        print(ancho, 'OK',flush=True)
        p.close()
    browser.close()
