"""Oferta programada por parada y día de servicio de un único ZIP GTFS."""
import csv
import io
import sys
import zipfile
from collections import Counter
from datetime import date


def calcular(zip_path, dia):
    fecha = date.fromisoformat(dia)
    d = fecha.strftime("%Y%m%d")
    weekday = "monday tuesday wednesday thursday friday saturday sunday".split()[fecha.weekday()]
    with zipfile.ZipFile(zip_path) as z:
        def rows(name):
            with z.open(name + ".txt") as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))

        names = z.namelist()
        if "frequencies.txt" in names and any(rows("frequencies")):
            raise ValueError("Frecuencias sin expandir. No se publican estimaciones.")
        active = set()
        if "calendar.txt" in names:
            active = {r["service_id"] for r in rows("calendar")
                      if r["start_date"] <= d <= r["end_date"] and r[weekday] == "1"}
        elif "calendar_dates.txt" not in names:
            raise ValueError("Falta calendario")
        if "calendar_dates.txt" in names:
            for r in rows("calendar_dates"):
                if r["date"] == d:
                    {"1": active.add, "2": active.discard}[r["exception_type"]](r["service_id"])
        trips = {}
        for r in rows("trips"):
            if r["trip_id"] in trips:
                raise ValueError("trip_id duplicado")
            trips[r["trip_id"]] = r["service_id"] in active
        counts = Counter()
        for r in rows("stop_times"):
            if trips[r["trip_id"]] and r.get("pickup_type", "") in ("", "0"):
                counts[r["stop_id"]] += 1
        return counts


if __name__ == "__main__":
    result = calcular(*sys.argv[1:])
    out = csv.writer(sys.stdout)
    out.writerow(["dia_servicio", "stop_id", "pasos_subida_regular"])
    for stop, n in sorted(result.items()):
        out.writerow([sys.argv[2], stop, n])
