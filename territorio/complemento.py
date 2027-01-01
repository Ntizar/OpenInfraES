"""Reproduce los dos campos municipales del corte de España Viva citado en la tabla."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

REV = "08aa98402b014e730f9d816425bdbd524e1e4d71"
URL = f"https://raw.githubusercontent.com/ManuFrauca/espana-viva/{REV}/public/data/municipios-extra.json"
SHA = "99122ce102bd59e10f45c60e2b37c25015be7ec32072286aa3252a0f047f1f2b"


def generar(raw):
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Revisar procedencia, ejercicio y cobertura antes de sustituir la tabla")
    data = json.loads(raw)
    indices = [data["fields"].index(k) for k in ("budgetEur", "altitudeM")]
    filas = {k: [row[i] for i in indices] for k, row in data["rows"].items()}
    tabla = dict(origen=URL, sha256=SHA, fuente="Hacienda CONPREL 2026 y © IGN vía España Viva",
                 campos=["presupuesto_inicial_2026_eur", "altitud_capital_m"], filas=filas)
    Path(__file__).with_name("complemento.json").write_text(
        json.dumps(tabla, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    with urlopen(URL, timeout=30) as response:
        generar(response.read())
