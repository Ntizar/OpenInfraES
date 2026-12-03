# Fusión y procedencia

El visor tiene capas de fuentes distintas que describen **el mismo objeto**: la misma masa de
agua, el mismo tramo de costa, la misma estación, el mismo municipio. No se borra ninguna capa
ni se inventa un valor único: se agrupan en **familias** y cada valor conserva su fuente, su
fecha y su licencia.

## Regla

1. **Una capa = una fuente y un método.** El recibo (`datos/<capa>_recibo.json`) declara
   `fuente`, `url`, `fecha`, `licencia`, `metodo`, `features`, `bytes` y `bbox`. Sin recibo, la
   capa no se publica.
2. **El mismo objeto puede estar en varias capas.** No es un duplicado: son atributos distintos
   del mismo objeto (riesgo, estado, concentración, escenario). Se agrupan, no se suman.
3. **Cada valor conserva su procedencia.** La ficha del dato muestra la fuente, la fecha y la
   licencia de la capa; el bloque «Misma entidad en otras capas» lista las demás capas de la
   familia con su fuente y su fecha.
4. **Duplicado exacto = misma geometría y mismo título.** Se marca en
   `datos/fusion.json → duplicados_exactos` y el validador avisa. No se publica un duplicado
   exacto como si fuera una capa nueva.

## Cómo se detecta una familia

`scripts/fusion.py` agrupa por dos vías, y une los grupos:

- **Misma geometría:** mismo número de objetos (±2 %) y misma bbox (±0,05°). Es el caso de las
  variantes de una misma zona (q100/q500, Lden/Ln, 2020/2022).
- **Mismo tema:** las tres primeras palabras significativas del título. Es el caso de la misma
  variable en distintas demarcaciones o años.

El resultado está en `datos/fusion.json`:

```json
{
  "total_capas": 257,
  "total_familias": 40,
  "capas_en_familia": 120,
  "duplicados_exactos": [],
  "familias": [
    {"id": "f001", "entidad": "Riesgo de inundación",
     "capas": [{"id": "...", "label": "...", "n": 6256, "fuente": "MITECO · GeoServidor OGC API",
                "fecha": "2026-12-03", "licencia": "Reutilización Ley 37/2007 con atribución",
                "url": "..."}]}
  ]
}
```

## Cómo se añade una capa

1. Descargar con recibo: `python3 scripts/miteco_catalogo.py` (o el generador de la fuente).
2. Insertar en el visor: `python3 scripts/insertar_capas.py`.
3. Regenerar fichas y catálogo: `fuentes_visor.py`, `catalogo.py`.
4. Recalcular familias: `python3 scripts/fusion.py`.
5. Validar: `python3 scripts/validar.py`.

## Límite honesto

Esto agrupa **capas**, no resuelve una tabla única de entidades con todos los atributos. Para las
familias que ya tienen tabla canónica se usa `scripts/store.py` (una fila por entidad, un
atributo por fuente y fecha). Extenderlo a las 257 capas exige mapear entidad y clave en cada
fuente; es el siguiente paso, no algo que se pueda fingir en una tarde.

## Dónde se ve en el visor

- **Ficha del dato:** pie con fuente, licencia, origen y fecha de la capa.
- **Bloque «Misma entidad en otras capas»:** las otras capas de la familia, con fuente y fecha.
- **Catálogo:** `datos/catalogo.json` declara TTL, licencia y jerarquía de cada capa.
