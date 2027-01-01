"""Con el servidor local de validar.yml. No depende de teselas externas."""
import os
from playwright.sync_api import sync_playwright

url = os.getenv("URL_VISOR", "http://127.0.0.1:8765/") + "#z=6&lat=40&lng=-3&vuelo=PNOA2017&corte=37"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    for width in (390, 1280):
        page = browser.new_page(viewport={"width": width, "height": 844})
        page.set_default_timeout(5000)
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1:") else r.abort())
        page.goto(url)
        if width == 390:
            page.locator('#movil-nav [data-hoja="opciones"]').click()
        assert page.locator("#base").input_value() == "orto"
        assert page.locator("#vuelo").input_value() == "PNOA2017"
        assert page.locator("#corte").input_value() == "37"
        assert page.locator(".luz-mapa").count() == 0
        panel = page.locator("#luz-solar")
        panel.locator("summary").click()
        page.wait_for_selector(".luz-mapa canvas", state="attached")
        for minutes, phase in [(0, "Noche"), (720, "Día")]:
            panel.locator("input").fill(str(minutes))
            page.wait_for_function("s => document.querySelector('#luz-solar output').textContent.endsWith(s)", arg=phase)
        panel.locator("button").click()
        panel.locator("summary").click()
        page.wait_for_selector(".luz-mapa", state="detached")
        page.locator("#base").select_option("mtn")
        assert page.locator("#vuelo").input_value() == ""
        page.set_viewport_size({"width": 1024 if width == 390 else 390, "height": 844})
        target = "#controles-mapa" if width == 390 else "#acciones"
        page.wait_for_selector(target + " #base", state="attached")
        assert page.locator("#base").input_value() == "mtn"
        page.close()
        print("Fondos y luz solar OK", width)
    browser.close()
