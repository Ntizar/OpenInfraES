"""Con el servidor estático de OpenInfraES en marcha, ejecutar python pruebas/mapas.py URL."""
from sys import argv
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for ancho in [390, 1366]:
        page = browser.new_page(viewport={"width": ancho, "height": 820})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        page.goto(argv[1].rstrip("/") + "/index.html#c=solar-28079-2026")
        page.wait_for_function('conteo["solar-28079-2026"] > 0')
        assert page.evaluate('mapa.getZoom() >= 15')
        assert page.evaluate('CAPAS.every(c => controles.has(c.id))')
        for cid in ["municipios", "gis-provincia", "gis-ccaa"]:
            assert page.locator(f'#capas [data-fila="{cid}"]').count() == 1
        page.evaluate('qc.value="arcillas"; aplicaAmbito()')
        assert page.locator("#capas [data-fila='arcillas-expansivas-1m']").evaluate(
            'e => e.style.display !== "none" && e.closest("details").open')
        assert not errores, errores
        page.close()
    browser.close()
