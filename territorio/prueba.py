"""Prueba opcional de navegador con Playwright y Chromium."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from functools import partial
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch()
    for width in (390, 1280):
        page = browser.new_page(viewport={"width": width, "height": 860})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{server.server_port}/territorio/")
        page.wait_for_function("document.querySelector('#level').value === 'municipios'")
        assert page.locator("path").count() == 179
        page.fill("#query", "alcala de henares")
        page.click("td button")
        assert "28005" in page.inner_text("#detail")
        page.select_option("#level", "distritos")
        assert page.locator("path").count() == 21
        assert page.locator("#metric option").count() == 29
        page.select_option("#metric", "28M · PP")
        page.fill("#query", "centro")
        assert "32,56" in page.inner_text("#rows")
        page.select_option("#level", "barrios")
        assert page.locator("path").count() == 131
        assert page.locator("#metric option").count() == 6
        page.fill("#query", "berruguete")
        page.click("td button")
        print(page.inner_text("#detail"))
        assert "Berruguete" in page.inner_text("#detail")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with page.expect_download() as download:
            page.click("#csv")
        assert len(download.value.path().read_text().splitlines()) == 132
        page.click("#national")
        page.wait_for_function("document.querySelector('#level').options.length===22")
        page.select_option("#level", "base-06")
        assert page.locator("path").count() > 90
        assert page.locator("#metric option").count() == 13
        assert not errors, errors
    browser.close()
    server.shutdown()
