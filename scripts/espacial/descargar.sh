#!/bin/bash
set -eu
dir=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1";cd "$1"
get(){ curl --retry 3 -fsSL "$2" -o "$1.part" && mv "$1.part" "$1"; }
arc=https://www.arcgis.com/sharing/rest/content/items
get m.pbf https://download.geofabrik.de/europe/spain/madrid-latest.osm.pbf &
get b.zip "$arc/868df0e58fca47e79b942902dffd7da0/data" &
get c.zip "$arc/1a25440bf66f499bae2657ec7fb40144/data" &
get l.zip "$arc/aaed26cc0ff64b0c947ac0bc3e033196/data" &
get barrios.json https://openinfraes-ntizar-ntizar.apps.nan.builders/datos/madrid-barrios.geojson &
get metro.json 'https://services5.arcgis.com/UxADft6QPcvFyDU1/arcgis/rest/services/M4_Red/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson' &
get emt.zip 'https://datos.emtmadrid.es/dataset/29b27217-429f-44a0-a90a-2db7f13529b6/resource/2cb506b7-d236-4ef2-8c4a-71ccd5bfa9a3/download/2019_2025_dem_linea_franja.zip' &
wait
for f in m.pbf b.zip c.zip l.zip barrios.json metro.json emt.zip;do test -s "$f";done
python "$dir/oferta.py" &
pid=$!
python "$dir/red.py"
python "$dir/accesos.py"
wait "$pid"
OPENBLAS_NUM_THREADS=1 python "$dir/modelo.py"
