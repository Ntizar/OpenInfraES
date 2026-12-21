# Licencias: qué se puede reutilizar y qué no

Cada capa tiene **una licencia con tres estados** en `datos/catalogo.json`
(`licencia.estado`), y el MCP la aplica. **La licencia no decide si una capa existe en el
catálogo ni su clasificación temática.** El descubrimiento incluye todas las fichas;
el acceso a los datos y la redistribución son operaciones distintas:

| Estado | Significado | Qué hace el MCP |
|---|---|---|
| `si` | Reutilización permitida con atribución (Ley 37/2007, CC BY, ODbL, dominio público…) | Se sirve sin aviso. Cita la fuente y la licencia con `es.datos.fuente` |
| `pendiente` | Condiciones sin evaluar: el organismo no publica términos claros | Se sirve **con aviso** (`meta.aviso`, y «AVISO:» al principio de la respuesta): *«licencia sin evaluar — cita la fuente y no reutilices el dato sin comprobar sus términos»* |
| `no` | El aviso legal del organismo **prohíbe la reutilización** (hoy, solo REE §5) | **La ficha sí aparece por defecto en `es.capa.lista`**, con `acceso_datos: restringido` y enlace a términos. Las operaciones de datos mantienen la restricción. Solo se oculta si el cliente pide `incluir_vetadas: false`; `es.datos.salud` la identifica en `licenciaVetada` |

## Capas con licencia `no` (10)

Actualizado el 21-dic-2026 con `python3 scripts/catalogo.py`:

`electricidad-interconexiones`, `gen-bombeo`, `gen-ciclos`, `gen-cogeneracion`, `gen-eolica`,
`gen-fv`, `gen-termosolar`, `generacion-electrica-provincia`, `interelec`, `plantas`.

Son datos de **Red Eléctrica**: su aviso legal §5 permite mostrarlos «**con fines informativos y
no comerciales**» en una web propia, pero prohíbe su reproducción, reutilización y difusión sin
autorización escrita. Por eso el visor los **pinta** (uso informativo, no comercial, con cita) y el
MCP, que entrega los datos en bruto a terceros para que los reutilicen, **no los sirve**.
Si REE responde concediendo reutilización, se cambia `"REE": ("no", …)` en `scripts/catalogo.py`
a `"si"` con su nombre y URL, y la capa vuelve a quedar servida sin tocar nada más.

## Capas con licencia `pendiente` (7)

`phes`, `phes-inf`, `phes-presa`, `phes-protegidos`, `phes-sup`, `phes-tunel` (ANU, modelo
PHES_Searching: el código es GPL-3.0 pero el dataset no publica términos) y
`piservi-instalaciones` (Adif: sin cláusula de reutilización publicada; los datos son de
publicación obligatoria por la Directiva (UE) 2012/34). Se sirven con aviso mientras se confirma
con el organismo; si confirma reutilización o la prohíbe, se mueve el estado y se vuelve a generar
el catálogo.

## Cómo se consulta

```bash
# Ficha de una capa: organismo, licencia (estado, nombre, URL), fechas
curl -s http://127.0.0.1:8077/mcp -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.datos.fuente","arguments":{"capa":"phes"}}}'

# Salud: cuántas caducadas, pendientes y vetadas, con sus ids
curl -s http://127.0.0.1:8077/mcp -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"es.datos.salud","arguments":{}}}'
```

En las respuestas normales, cada capa citada sale con su licencia en `meta.fuentes[]` y en la línea
de fuentes del texto.

## Cómo se declara una licencia nueva

En `scripts/catalogo.py`, diccionario `LICENCIA`, por **organismo tal como aparece en
`organismo`** (o por capa, en `CAMBIOS`, cuando dentro del mismo organismo hay productos con
términos distintos, como `IGME` y `IGME · QAFI`). Regla de decisión:

1. Términos publicados que permiten reutilización con atribución → `si` con el nombre y la URL.
2. El organismo no publica términos o publica una tabla que no se puede usar → `pendiente`
   (explícito y con motivo; se sirve con aviso).
3. El aviso legal prohíbe la reutilización → `no`. No se reinterpreta: un «uso informativo
   permitido» no es una licencia abierta.

Después: `python3 scripts/catalogo.py && python3 scripts/cifras.py && python3 scripts/validar.py`.
