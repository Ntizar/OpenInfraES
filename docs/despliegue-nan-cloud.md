# Despliegue en NaN CLOUD

OpenInfraES corre también como app propia en **NaN CLOUD**, además de GitHub Pages.

| | |
|---|---|
| URL | https://openinfraes-ntizar-ntizar.apps.nan.builders |
| Repo / rama | `Ntizar/OpenInfraES` · `main` |
| Build | `Dockerfile` (python:3.12-slim, sin dependencias) |
| Puerto | `3000` (`CONTAINER PORT`) |
| Auto-deploy | al hacer push a `main` |
| Persistencia | `/data`, 5 GiB |
| Medido | 251 GB de RAM, ~560 GB libres (28-nov-2026) |

## Por qué existe

GitHub Pages es estático: no puede tener backend. Esta app sí, y además tiene una RAM que en la
VM (3,9 GB, sin swap) es impensable. Aquí caben los 169 feeds del NAP en memoria y el índice de
horas de salida reales, que en el repo de Pages serían 100-200 MB de basura.

## Cómo está montado

- `servidor_nan.py` — servidor con la biblioteca estándar: sirve el sitio y una pequeña API.
  **Sin dependencias a propósito**: el build no puede fallar por un `pip install` caído.
- `.dockerignore` — fuera `.git` y temporales (el repo son 614 MB sin `.git`).
- `Dockerfile` — copia el repo, arranca en el 3000 y trae healthcheck contra `/api/salud`.

## Lo que hay que respetar

- **Range/206 no es opcional.** Los PMTiles piden trozos del fichero; sin `206` el mapa sale en
  blanco. `python3 -m http.server` no sirve para probar esto. Está implementado en
  `sirve_fichero()`; se prueba con `curl -H "Range: bytes=0-1023" -D -`.
- **`/data` es el único sitio que sobrevive a un reinicio.** Lo que se descargue ahí se queda;
  lo demás se pierde en cada despliegue.
- **El puerto es 3000.** Si se cambia en el código hay que cambiarlo también en NaN CLOUD.

## API

| Endpoint | Qué hace |
|---|---|
| `/api/salud` | estado, RAM y disco disponibles, índices presentes en `/data` |
| `/api/horarios?cid=896` | descarga el índice de horarios desde `ntizar.github.io/gtfs-espana` si falta y lo cachea en `/data` y en memoria |

## Comprobar tras un push

```bash
curl -s https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud
curl -s -o /dev/null -D - -H "Range: bytes=0-2047" \
  https://openinfraes-ntizar-ntizar.apps.nan.builders/transporte/ruta.js | head -4
```

El build tarda 1-3 minutos; durante ese rato la URL devuelve `no available server` o `503`.

## Variables de entorno (chat)

El chat necesita la clave del modelo. Se pone en NaN CLOUD, en las variables de entorno de la app:

| Variable | Valor |
|---|---|
| `NAN_API_KEY` | clave de `api.nan.builders` (la misma que usa Hermes) |
| `OPENINFRA_MODEL` | Modelo del chat. Por defecto `qwen4-35b-a3b`. Tiene prioridad sobre `NAN_MODELO`. |
| `NAN_MODELO` | Alternativa si no se define `OPENINFRA_MODEL`. |
| `NAN_API_URL` | opcional, por defecto `https://api.nan.builders/v1/chat/completions` |

Alternativa sin panel: dejar la clave en `/data/nan.key` (volumen persistente, permisos 600).

**La clave nunca va al repo ni al navegador.** El frontend llama a `/api/chat`; es el servidor el
que habla con el modelo.

## Actualización en caliente desde la versión 1.7

El flujo `.github/workflows/refresco.yml` usa el código de `main`, recupera la publicación anterior y procesa las fuentes. El paso final genera un único `vivo.zip` en la rama [datos-vivos](https://github.com/Ntizar/OpenInfraES/tree/datos-vivos). El árbol de cada commit contiene exclusivamente ese paquete. El envío es por avance rápido y se rechaza si otro escritor ha cambiado la rama. El flujo no publica el directorio de trabajo ni las claves.

El servidor comprueba la rama cada dos minutos mediante una petición condicional. Valida la lista cerrada de 102 rutas o el formato anterior de 46 rutas, la suma SHA-256 de cada fichero, el tamaño, el formato y las estructuras básicas. La integridad depende de los permisos de escritura del repositorio y del transporte HTTPS. La descarga puede tardar en aparecer por la caché de GitHub.

La copia aceptada se conserva en `/data/publicaciones/vivo.zip`. Cada petición mantiene la misma revisión durante toda su vida. Un paquete corrupto o más antiguo no sustituye al anterior. En arranque se intenta recuperar la última copia y se utiliza la imagen si falta. Se puede desactivar el canal con `OPENINFRA_VIVOS=0` al arrancar. Para recuperar un dato anterior, corrige el capturador y vuelve a publicar un paquete con nueva fecha desde Actions.

### Comprobación

En [salud](https://openinfraes-ntizar-ntizar.apps.nan.builders/api/salud), revisa `publicacion.origen`, `revision`, `fecha`, `comprobado` y `error`. Las fechas del canal son segundos UTC desde la época Unix. La cabecera `X-OpenInfraES-Datos` de los ficheros del visor indica la revisión activa. La fecha de cada fuente se consulta por separado. El monitor comprueba el canal y las respuestas del MCP. La prueba `python -m unittest scripts.test_canal` simula un cambio de revisión durante una lectura y la recuperación tras un fallo.

### Alcance y publicadores externos

El cambio cubre el flujo de GitHub Actions y la aplicación en NaN Cloud. GitHub Pages continúa sirviendo la instantánea de la rama de código. Los índices precargados del planificador pueden conservar horarios hasta la siguiente inicialización. El proceso externo `openinfra-vivo` sigue enviando cambios a `main`. Sus ficheros exclusivos, como las posiciones GTFS-RT y los sismos, siguen dependiendo de esa vía. Para retirar esos despliegues se necesita cambiar el publicador en la VM o el disparador en NaN Cloud. No se debe desactivar esa tarea hasta tener verificada una fuente alternativa para sus ficheros.
