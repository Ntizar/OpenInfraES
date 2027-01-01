"""Actualización independiente por fuente en el volumen DATOS de NaN."""

import logging
import os
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone

from . import proyectos_boe as boe, proyectos_placsp as placsp
from .consulta_proyectos import conectar, guardar


def actualizar(origen, hoy):
    with closing(conectar()) as db:
        control = db.execute(
            "SELECT dia FROM control WHERE origen=?", (origen,)
        ).fetchone()
        if control and control[0] >= hoy.isoformat():
            return
        if origen == "boe":
            inicio = (
                datetime.fromisoformat(control[0]).date()
                if control
                else hoy - timedelta(days=1)
            )
            for i in range(min(7, (hoy - inicio).days)):
                dia = inicio + timedelta(days=i)
                filas = list(boe.leer(dia.isoformat())) if dia.weekday() != 6 else []
                with db:
                    guardar(db, "radar", filas)
                    db.execute(
                        "INSERT OR REPLACE INTO control VALUES(?,?)",
                        (origen, (dia + timedelta(days=1)).isoformat()),
                    )
            return
        datos = {}
        hasta = (hoy - timedelta(days=2)).isoformat()
        if control:
            hasta = min(hasta, control[0])
        paginas = max(1, int(os.getenv("PROYECTOS_PAGINAS", "8")))
        placsp.importar(origen, datos, paginas, hasta)
        with db:
            guardar(db, "placsp", datos.values())
            db.execute(
                "INSERT OR REPLACE INTO control VALUES(?,?)", (origen, hoy.isoformat())
            )


def bucle():
    while True:
        ahora = datetime.now(timezone.utc)
        if (ahora.hour, ahora.minute) >= (6, 35):
            for origen in ("boe", *placsp.FEEDS):
                try:
                    actualizar(origen, ahora.date())
                except Exception:
                    logging.exception("Proyectos: fallo de actualización %s", origen)
        time.sleep(900)


if __name__ == "__main__":
    if not os.getenv("DATOS"):
        raise SystemExit("Indica DATOS para conservar el histórico")
    for canal in ("boe", *placsp.FEEDS):
        actualizar(canal, datetime.now(timezone.utc).date())
