---
titulo: Hacienda — deuda viva de los ayuntamientos
fecha: 2026-12-16
ambito: economia
estado: publicado
---

# Ministerio de Hacienda — deuda viva de las entidades locales

## Qué es

La Secretaría General de Financiación Autonómica y Local publica cada ejercicio la **deuda viva
de todas las entidades locales a 31 de diciembre**, en miles de euros, en Excel. Es la respuesta
oficial a «¿cuánto debe mi ayuntamiento?»: no hay que estimar nada.

Página de referencia:

<https://www.hacienda.gob.es/es-ES/CDI/Paginas/SistemasFinanciacionDeuda/InformacionEELLs/DeudaViva.aspx>

Tres libros por ejercicio: `deuda-viva-ayuntamientos-<año>12.xlsx` (los municipios),
`resumen-deuda-viva-de-las-entidades-locales-a-31-12-<año>.xlsx` (por CCAA y provincia) y el de
otras entidades. El útil es el primero: **una fila por ayuntamiento**, con `Código Provincia`
(2 dígitos) + `Código Municipio` (3) = **código INE de 5 dígitos**:

```text
https://www.hacienda.gob.es/cdi/sist%20financiacion%20y%20deuda/informaceells/<año>/
    deuda-viva-ayuntamientos-<año>12.xlsx
```

Detalle que muerde: la URL lleva `%20` en la ruta (un espacio en el nombre real de la carpeta
del portal). Con `%` dentro de una cadena que se formatea con `%`/`format()`, Python revienta:
se construye con `{a}` y `.format(a=anyo)`. Y el ejercicio más nuevo se publica **al año
siguiente**; cuando el año en curso aún no tiene libro, la URL da 404 y se usa el anterior.

## Lo que se publica en el visor

Capa **`deuda-municipal`** — «Deuda viva municipal (Hacienda 2025)», grupo *Demografía*,
subgrupo *Perfil municipal · Economía*:

| Campo | Qué es |
|---|---|
| `deuda_viva` | € a 31/12 (el libro da miles de €; se pasa a €) |
| `deuda_hab` | € por habitante (población del padrón de la capa municipal) |
| `pct_var_deuda` | variación % frente al ejercicio anterior (solo si había deuda > 0) |
| `anyo_deuda` | ejercicio de la foto (2025) |

- 8.128 puntos, uno por municipio en el centro del bbox (la posición solo sirve para dibujar).
- **El cero es un dato**: 5.241 de 8.128 ayuntamientos no tenían deuda viva a 31/12/2025.
- Cuadre nacional: 16.215 M€ en los 8.132 ayuntamientos del libro (16.218 en el total oficial,
  la diferencia es de filas sin ayuntamiento).

```bash
python scripts/deuda_municipal.py               # descarga, capa, recibo y municipios.geojson
python scripts/deuda_municipal.py --solo-capas  # sin tocar municipios.geojson
```

Guarda en caché `~/.cache/openinfraes-hacienda/deuda_ayto_<año>.xlsx` (0,7 MB por ejercicio).
Se añade al cron semanal después de `dgt_municipal.py` (los cuatro enriquecedores comparten la
clave `enriquecido` de `municipios_recibo.json` y este añade sus campos sin borrar los demás).

## Trampas

- **No es la deuda de la diputación ni de la mancomunidad**: es la del ayuntamiento. Un municipio
  con 0 €/hab puede estar recibiendo servicios de una diputación endeudada.
- El libro manda `Código Municipio` con ceros a la izquierda en texto cuando `001`; hay que
  `zfill(3)` (y `zfill(2)` en la provincia, que a veces pierde el cero por leerse como número).
- `Deuda viva` viene con decimales de milisegundo (724,46876 miles €): se guarda en € enteros.
- El nombre del municipio trae relleno de espacios a la derecha (`'Abla      '`): `.strip()`.
- Licencia: reutilización amparada por la Ley 37/2007; consta como `MINHAP` en `LICENCIA` de
  `scripts/catalogo.py` (si no, sale «pendiente de licencia»). El año va en `actualizado` como
  texto (`"2025"`), no como fecha: una fecha de 31/12 lo deja «caducado» por el TTL.
