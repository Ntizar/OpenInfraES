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
get 202503ccr.csv 'https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/d6884388-90e8-4040-8013-7f4a1c01e0e3/download/202503ccr.csv'
get 202511ccr.csv 'https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/faa37246-a5cb-4a63-9f23-58d9022e8349/download/202511ccr.csv'
get autobusesemt2023.zip 'https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/08d0919f-76cc-4392-932b-7df8547e2a99/download/autobusesemt2023.zip'
get autobusesemt2024.zip 'https://datos.emtmadrid.es/dataset/03c64a21-3ee8-461a-9f9a-cb4c727a41be/resource/c2ba0dbc-067d-4d69-9190-0d3f2d4d64c0/download/autobusesemt2024.zip'
python "$dir/historia.py"
