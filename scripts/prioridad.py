"""Criterio común del catálogo, el visor y las herramientas del chat."""
from datetime import datetime, timezone
from urllib.parse import urlsplit


# La jerarquía del organismo por sí sola no acredita el dominio del producto.
_DOMINIOS_PRODUCTOR = {
    "IGN": {"servicios.idee.es", "serviciosgis.ign.es"},
    "Ayuntamiento de Madrid": {"sigma.madrid.es"},
    "MITECO": {"ica.miteco.es", "gis.miteco.gob.es", "sedeaplicaciones.minetur.gob.es",
               "sig.miteco.gob.es", "wmts.mapama.gob.es", "www.miteco.gob.es"},
    "Puertos del Estado": {"geoserver.puertos.es"},
    "INE": {"www.ine.es", "servicios.ine.es"},
    "IGME · QAFI": {"mapas.igme.es"},
    "Renfe": {"gtfsrt.renfe.com"},
    "Copernicus EMS": {"maps.effis.emergency.copernicus.eu"},
    "IDENA": {"idena.navarra.es"},
    "ANU RE100": {"re100.anu.edu.au", "re100.eng.anu.edu.au"},
    "AEMET": {"www.aemet.es", "opendata.aemet.es"},
    "DGT": {"nap.dgt.es"},
}


def enlace_productor(c):
    """Candidato según recibo. Una portada, derivación o intermediario no basta."""
    url = c.get("endpoint") or ""
    if not c.get("oficial") or c.get("jerarquia") != 1 or c.get("origen") in ("elaborado", "visor", "osm", "comunidad"):
        return None
    try:
        u = urlsplit(url)
        if (u.scheme == "https" and u.hostname in _DOMINIOS_PRODUCTOR.get(c.get("organismo"), ())
                and u.path.strip("/") and u.username is None and u.port in (None, 443)):
            return url
    except ValueError:
        pass
    return None


def prioridad(c):
    """Prioridad de descubrimiento. Nunca sumar ni sustituir series por parecido textual."""
    fecha = c.get("fecha_dato")
    instante = 0
    if fecha:
        try:
            d = datetime.fromisoformat(str(fecha))
            if not d.tzinfo:
                d = d.replace(tzinfo=timezone.utc)
            if d <= datetime.now(timezone.utc):
                instante = d.timestamp()
        except (ValueError, OverflowError):
            pass
    return (not bool(enlace_productor(c)), not bool(c.get("oficial")),
            bool(c.get("caducado")), not bool(instante), -instante,
            c.get("jerarquia") or 99, c.get("id", ""))
