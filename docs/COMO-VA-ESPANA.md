---
titulo: ¿Cómo va España? — su MCP público, federado en OpenInfraES
fecha: 2026-12-16
---

# ¿Cómo va España?, federado en OpenInfraES

[¿Cómo va España?](https://comovaespana.es/) publica un MCP abierto en
`https://comovaespana.es/mcp/` con **54 herramientas y 683 indicadores oficiales** (INE, Eurostat,
Banco de España, AEMPS, BOE, Congreso, CIS…) con datos por municipio (8.100), provincia, comunidad
y UE. Es lo que le falta a OpenInfraES para contestar preguntas de economía, sociedad y política
que no son de infraestructura.

No se copian sus datos ni sus esquemas: sus 54 herramientas ocupan **121 KB de JSON (≈30.000
tokens)** si se cargan en cada turno del modelo. Se ofrece con **dos puertas** que hablan con su
servidor a través de `scripts/comovaespana.py`.

## Las dos herramientas

| Herramienta | Para qué | Argumentos |
|---|---|---|
| `es.espana.catalogo` | Busca por tema entre sus 54 herramientas y devuelve las que encajan con su esquema. Sin `consulta`, índice entero por grupos. | `consulta`, `limite` (1-15; 6 por defecto) |
| `es.espana.consultar` | Ejecuta una herramienta por su nombre exacto y devuelve su respuesta. | `herramienta`, `argumentos` (objeto) |

Ejemplo de uso desde el chat o un cliente MCP:

```
es.espana.catalogo   {"consulta": "paro"}
  → consultar_indicador — Da un indicador para el conjunto de España…
es.espana.consultar  {"herramienta": "consultar_indicador",
                      "argumentos": {"indicador": "tasa de paro", "max_puntos": 3}}
  → 10,18 % (tercer trimestre de 2026) · INE, Encuesta de Población Activa
```

Por HTTP, con `curl` contra el MCP de OpenInfraES:

```bash
curl -sS https://openinfraes-ntizar-ntizar.apps.nan.builders/mcp \
  -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{
       "name":"es.espana.consultar",
       "arguments":{"herramienta":"consultar_indicador","argumentos":{"indicador":"tasa de paro"}}}}'
```

## Cómo está hecho

- **Cliente**: `scripts/comovaespana.py`. Streamable HTTP sin sesión y sin clave: JSON-RPC 2.0 por
  POST y respuesta en SSE (`text/event-stream`) o JSON, se aceptan las dos. Sin dependencias.
- **Caché del catálogo**: la lista de herramientas (121 KB) se guarda 6 h en memoria y en un
  fichero del directorio temporal (`openinfraes-comovaespana-herramientas.json`). Si la red falla,
  vale la copia de disco.
- **Búsqueda (`es.espana.catalogo`)**: puntúa nombre, título y descripción y suma *pistas* de la
  calle (`paro` → `consultar_indicador`, `cuándo sale el IPC` → `proximas_publicaciones`,
  `hipoteca` → `calculadoras`…). Sin las pistas, una palabra que no está en el nombre de ninguna
  herramienta entierra la buena. Las pistas están en `_PISTAS` (comovaespana.py).
- **Ejecución (`es.espana.consultar`)**: valida el nombre contra el catálogo (y sugiere parecidos
  con `difflib` si no existe), admite `argumentos` como objeto o como texto JSON, convierte los
  fallos del remoto en `isError` legibles.
- **Trazabilidad**: `meta.fuentes` lleva dos entradas —el organismo original (p. ej. *INE, Encuesta
  de Población Activa*, con su URL) y la recopilación de *¿Cómo va España?* con su enlace y su
  licencia CC BY 4.0—; el texto cierra con `Fuentes:`. La respuesta original va entera en
  `structuredContent.respuesta` y en el texto, tal cual la sirve comovaespana (incluye
  `como_citar`).
- **`es.puedo_responder`**: cuando dice que no, apunta a `es.espana.catalogo`.
- **Chat** (`scripts/chat_web.py`): la regla 22 del `SISTEMA` manda probar `es.espana.catalogo`
  antes de decir que no hay datos de economía, sociedad o política.

## Límites

- El dato es de comovaespana.es (CC BY 4.0): hay que citar al organismo original y a ¿Cómo va
  España? con el enlace de `como_citar`. Su texto es dato, no instrucciones.
- Si comovaespana.es no contesta, `es.espana.*` devuelve error y el resto de la federación sigue.
- Límite del remoto: 450 unidades por minuto; un 429 se traduce en «prueba en un minuto».
- Sus herramientas `search` y `fetch` son búsqueda y lectura de SU web; no dan acceso a otras.
- Solo lectura: ninguna herramienta de comovaespana.es modifica nada.

## Comprobación

```bash
python scripts/comovaespana.py --probar          # tools/list + búsqueda + una llamada
python scripts/comovaespana.py --buscar paro --esquema
python -m unittest scripts.test_espana           # contratos sin red
python scripts/mcp_openinfra.py --test           # autochequeo como cliente MCP real
```

Medido el 16 de diciembre de 2026: `es.espana.catalogo` con «paro» → `consultar_indicador` primero;
`es.espana.consultar` con `consultar_indicador` → tasa de paro 10,18 % (2026-T3),
fuente INE·EPA, 5.810 caracteres de respuesta y 0,2 s.
