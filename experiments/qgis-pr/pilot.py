"""Cribado local de parcelas para aparcamientos disuasorios en Madrid."""
import argparse
import math
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from qgis.core import (QgsApplication, QgsFeature, QgsField, QgsSpatialIndex,
                       QgsVectorFileWriter, QgsVectorLayer, QgsWkbTypes)
from qgis.PyQt.QtCore import QVariant, QMetaType


def inputs(layer, kind):
    if (not layer.isValid() or layer.crs().authid() != "EPSG:25830"
            or layer.geometryType() != kind or "id" not in layer.fields().names()):
        raise ValueError("Se requiere geometría correcta, id y EPSG:25830")
    seen = set()
    for f in layer.getFeatures():
        geom = f.geometry()
        if (f.isUnsetValue(layer.fields().indexOf("id")) or f["id"] == QVariant()
                or not str(f["id"]).strip() or str(f["id"]) in seen
                or geom.isEmpty() or not geom.isGeosValid()):
            raise ValueError("Identificador o geometría inválidos")
        seen.add(str(f["id"]))
        yield f
    if not seen:
        raise ValueError("Capa vacía")


def screen(plots, stops, radius):
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError("Radio inválido")
    index = QgsSpatialIndex()
    points = {}
    for f in inputs(stops, QgsWkbTypes.PointGeometry):
        index.addFeature(f)
        points[f.id()] = (f.geometry(), str(f["id"]))
    out = QgsVectorLayer("MultiPolygon?crs=EPSG:25830", "cribado", "memory")
    provider = out.dataProvider()
    fields = [("parcela", QMetaType.Type.QString), ("estacion", QMetaType.Type.QString),
              ("dist_m", QMetaType.Type.Double), ("area_m2", QMetaType.Type.Double),
              ("radio_m", QMetaType.Type.Double), ("estado", QMetaType.Type.QString)]
    if not provider.addAttributes([QgsField(k, v) for k, v in fields]):
        raise RuntimeError("Esquema inválido")
    out.updateFields()
    for f in inputs(plots, QgsWkbTypes.PolygonGeometry):
        geom = f.geometry()
        geom.convertToMultiType()
        box = geom.boundingBox()
        box.grow(radius)
        nearby = []
        for i in index.intersects(box):
            point, name = points[i]
            d = geom.distance(point)
            if d < 0 or not math.isfinite(d):
                raise ValueError("Distancia inválida")
            if d <= radius:
                nearby.append((d, name))
        dist, station = min(nearby, default=(None, None))
        row = QgsFeature(out.fields())
        row.setGeometry(geom)
        row.setAttributes([str(f["id"]), station, dist, geom.area(), radius,
                           "revisar" if nearby else "fuera_radio"])
        if not provider.addFeature(row):
            raise RuntimeError("Error al añadir parcela")
    out.updateExtents()
    return out


def export(layer, path):
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "GPKG"
    options.layerName = "cribado"
    import tempfile
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        target = Path(tmp) / "result.gpkg"
        result = QgsVectorFileWriter.writeAsVectorFormatV3(
            layer, str(target), layer.transformContext(), options)
        if result[0] != QgsVectorFileWriter.NoError:
            raise RuntimeError(str(result))
        os.link(target, path)  # nunca sustituir un resultado previo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parcelas")
    parser.add_argument("estaciones")
    parser.add_argument("salida", type=Path)
    parser.add_argument("--radio", type=float, required=True)
    args = parser.parse_args()
    if args.salida.suffix != ".gpkg":
        parser.error("Se requiere salida .gpkg")
    export(screen(QgsVectorLayer(args.parcelas, "parcelas", "ogr"),
                  QgsVectorLayer(args.estaciones, "estaciones", "ogr"),
                  args.radio), args.salida)


if __name__ == "__main__":
    app = QgsApplication([], False)
    app.initQgis()
    try:
        main()
    finally:
        app.exitQgis()
