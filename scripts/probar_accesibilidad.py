"""Con el servidor local de validar.yml en el puerto 8765."""
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    navegador = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for ancho in (375, 414, 768):
        pagina = navegador.new_page(viewport={"width": ancho, "height": 844}, has_touch=True)
        pagina.set_default_timeout(5000)
        pagina.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:") else r.abort())
        pagina.goto("http://127.0.0.1:8765/")
        for hoja in ("capas", "opciones", "lugares"):
            boton = pagina.locator(f'#movil-nav [data-hoja="{hoja}"]')
            boton.tap()
            assert boton.get_attribute("aria-expanded") == "true"
            assert pagina.evaluate("document.querySelector('#hud').contains(document.activeElement)")
            pagina.keyboard.press("Escape")
            assert boton.get_attribute("aria-expanded") == "false"
            assert boton.evaluate("n => n === document.activeElement")
        pagina.close()
        print("Foco y controles OK", ancho)
    navegador.close()
