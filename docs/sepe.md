---
titulo: SEPE — paro registrado y contratos por municipio
fecha: 2026-12-16
ambito: economia
estado: publicado
---

# SEPE por municipio

Dos capas municipales con el mismo patrón (CSV `;` en latin-1, código de municipio de 5
dígitos, valor **«<5» = secreto estadístico** que se deja sin dato y nunca se pone como 0):

| Capa | Qué mide | Cuándo | Script |
|---|---|---|---|
| `paro-registrado` | parados del último mes publicado | mensual | `scripts/sepe_paro.py` |
| `contratos-registrados` | contratos firmados en el año completo | anual | `scripts/sepe_contratos.py` |

## Contratos registrados (anual, añadido 16-dic-2026)

```text
https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/
    Contratos_por_municipios_<año>_csv.csv
```

9,6 MB por año (97.620 filas = 8.135 municipios × 12 meses). **Una fila por mes y municipio**, no
por sexo: el desglose de sexo, tipo de contrato y sector va en columnas (son 19 columnas desde
`Código mes` hasta `Contratos Servicios`).

- Campo `contratos`: suma de los 12 meses de `Total Contratos`.
- Campo `contratos_meses`: cuántos de los 12 meses traen número. **Si son menos de 12, la cifra
  es el mínimo conocido** («<5» aparece en el 23 % de las filas del total) y el chat responde
  «al menos N contratos». Con `contratos = 0` y meses sin dato, el campo no se publica (el año
  real es desconocido, 0–4 por mes callado).
- Campo `contratos_1000_hab`: sobre la población del padrón. Se dispara en municipios pequeños
  con sede de empresa que contrata fuera del término (La Acebeda, 70 hab y 4.036 contratos).
- Solo se publican municipios con algún mes con dato: 8.127 puntos, 15.592.710 contratos (mismo
  orden que el total nacional del SEPE). 3.595 municipios tienen el año entero.
- El año que se publica es el **último completo**: el CSV del año en curso llega a medias (en
  dic-2026, 2026 tenía 11 meses).
- Los desgloses por sexo/tipo/sector no se publican: en 2025 solo 314 municipios tienen los 12
  meses completos en el bloque de indefinidos y 379 en el de sector, así que el % indefinidos sería
  una cifra sectorial disfrazada de municipal.

```bash
python scripts/sepe_contratos.py               # descarga a ~/.cache/openinfraes-sepe y aplica
python scripts/sepe_contratos.py --solo-capas  # sin tocar municipios.geojson
```

Enriquece `municipios.geojson` con `contratos`, `contratos_meses` y `anyo_contratos`. Al cron
semanal va al final, detrás de deuda_municipal.py (los cinco enriquecedores comparten la clave
`enriquecido` de `municipios_recibo.json`).
