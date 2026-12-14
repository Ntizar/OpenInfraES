#!/usr/bin/env bash
# Ejecutar TODOS los crons Hermes (vivo, diario, semanal) con este mismo envoltorio.
# La ruta debe apuntar al único checkout de trabajo. El bloqueo cubre generación,
# normalización, sellado, validación y publicación, no solamente el último paso.
set -euo pipefail
if [ "$#" -eq 0 ]; then
  echo "Uso: bash scripts/refresco_con_bloqueo.sh bash /ruta/al/cron.sh" >&2
  exit 64
fi
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
# Fuera del árbol versionado. flock se libera incluso si el proceso falla.
lock="$(git -C "$repo" rev-parse --absolute-git-dir)/openinfra-refresco.lock"
exec flock -w 7200 "$lock" "$@"
