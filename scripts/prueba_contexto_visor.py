"""Prueba de integración con el servidor real sin llamadas a modelos ni mapas externos."""
import os
import sys
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import servidor_nan as servidor
import chat_openinfra


def probar(browser, base, ancho):
    page = browser.new_page(viewport={"width":ancho, "height":840})
    page.set_default_timeout(10000)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    page.on("pageerror", lambda e: print("Error del visor", e))
    page.goto(base, wait_until="domcontentloaded")
    page.wait_for_function("window.OpenInfraES?.ia?.contexto")
    ids = page.evaluate("OpenInfraES.ia.capas().map(c=>c.id)")
    mcp = servidor.mcp_mod()
    inventario = [c["id"] for c in mcp._capas_visor()]
    assert len(set(ids)) == len(ids) == len(inventario)
    assert set(ids) == set(inventario) == set(chat_openinfra.capas())
    assert page.request.get(base+"api/mcp").json()["vistas_visor"] == len(ids)
    page.locator("#ia-btn").click()

    def preguntar(texto):
        page.locator("#ia-q").fill(texto)
        with page.expect_response(base+"api/chat") as respuesta:
            page.locator("#ia-env").click()
        assert respuesta.value.ok
        page.locator("#ia-env:enabled").wait_for()
        return respuesta.value.json()["texto"]

    assert str(len(ids)) in preguntar("¿Cuántas capas hay en el visor?")
    assert "0." in preguntar("¿Qué capas tengo activas?")
    page.evaluate("OpenInfraES.ia.encender('municipios')")
    assert "municipio" in preguntar("¿Qué capas tengo activas?").lower()
    assert "Zoom" in preguntar("¿Qué zona estoy viendo?")
    print(ancho, len(ids), "vistas. Paridad, selección y encuadre correctos")
    page.close()


if __name__ == "__main__":
    with servidor.ThreadingHTTPServer(("127.0.0.1",0), servidor.Handler) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            for ancho in [1280,390]:
                probar(browser, f"http://127.0.0.1:{http.server_port}/", ancho)
            browser.close()
        http.shutdown()
