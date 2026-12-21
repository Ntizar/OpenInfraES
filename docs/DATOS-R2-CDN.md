# Plano de datos: publicación verificable en R2

## Estado y alcance

El publicador está implementado en `scripts/publicar_r2.py` y el workflow manual en
`.github/workflows/publicar-r2.yml`. **Preparar no es desplegar R2**: la activación requiere
credenciales, bucket, dominio propio y comprobaciones de red satisfactorias. El visor, MCP,
`canal_datos.py` y los refrescos actuales conservan su origen y su respaldo.

Esta primera entrega es un **espejo de ficheros de capas con licencia autorizada**, no una
migración completa de `datos/`. Parte de `datos/capas.json` y contrasta cada fichero con todas
sus fichas en `datos/catalogo.json`. Solo se permiten JSON/GeoJSON versionados con licencia
`si` en todas las vistas del mismo fichero. `no`, `pendiente` y desconocida quedan fuera.
No se publican cachés, claves, bases internas, trozos, resúmenes ni otros ficheros encontrados
por un recorrido indiscriminado. Las exclusiones constan en el manifiesto.

El manifiesto incorpora rutas, bytes, SHA-256, tipo MIME, ids de las capas, fuente, organismo,
licencia con sus términos, fecha del dato y fecha de descarga. Una fecha desconocida queda
`null`. El SHA del contenido y de sus metadatos identifica la release de forma determinista.
Cambiar la licencia también cambia la revisión; una huella acredita integridad, no veracidad.

## Ejecutar hoy sin R2

Desde la raíz, usando una salida fuera del repo:

```bash
python3 -m unittest discover -s scripts -p 'test_publicar_r2.py' -v
python3 scripts/validar.py
python3 scripts/publicar_r2.py preparar --salida "$HOME/manifest-openinfraes.json"
```

En GitHub Actions: **Publicar espejo de datos en R2 → Run workflow → publicar: false**.
Produce un artefacto descargable con el manifiesto del commit ejecutado. Los tests de S3
usan un doble de prueba y NO acreditan que se haya desplegado en Cloudflare.

## Habilitar R2 (bloqueante antes de publicar)

1. Bucket dedicado, almacenamiento **Standard**, con presupuesto y uso total de la cuenta
   revisados. No se crea ni se activa facturación desde el script.
2. Credencial S3 de objetos, limitada al bucket. Guardar en **GitHub Actions secrets**, nunca
   en el repo, chat, logs ni documentos:
   `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`.
   No configurar caducidad accidentalmente corta; sí rotación controlada.
3. Dominio propio en la misma cuenta de Cloudflare, conectado desde **R2 → Settings → Custom
   Domains** y con estado Active. No basta un CNAME creado a mano. Guardar su URL HTTPS como
   variable de Actions `R2_PUBLIC_URL`. No se presupone la propiedad de `openinfraes.es`.
4. Política CORS de lectura para `https://ntizar.github.io` y el origen real de la app NaN.
   Permitir GET y HEAD; permitir Range y exponer ETag, Content-Length y Content-Range cuando
   se incorporen formatos de acceso por rangos. No publicar credenciales en el navegador.
5. Regla de caché para `/release/*`: elegible para caché incluso en JSON/GeoJSON, respetando
   `Cache-Control: public, max-age=31536000, immutable`. `/latest/*` debe evitar la caché.
   **`r2.dev` es de desarrollo: no tiene las capacidades de caché del dominio propio.**

## Publicación y fallos

Workflow **solo manual**, un publicador a la vez y solo desde `main`. Orden:

1. Tests y validador real de datos. Cualquier rojo impide subir.
2. Manifiesto reproducible y comprobación de árbol sin cambios versionados.
3. Inventario del bucket: aborta si la ocupación actual más la release completa supera
   **8 GB decimales**. Es conservador (puede contar objetos ya presentes dos veces) y no
   sustituye un límite de cuenta ni una alarma de gasto.
4. Subida a `release/<revision>/datos/...`, con creación condicional: no sobreescribe releases.
5. GET de todos los objetos desde S3: bytes, SHA-256, MIME y caché. Un conflicto de objeto solo
   se acepta si el contenido existente coincide exactamente.
6. Subida y relectura de `release/<revision>/manifest.json`.
7. GET de todos los datos desde el dominio público: mismos hashes, CORS y caché inmutable;
   relectura del manifiesto público. Esto prueba servicio HTTP, no un HIT en todos los PoP.
8. Actualización final de `latest/manifest.json` (puntero con SHA del manifiesto), `no-store`,
   y relectura por S3. Una subida o una comprobación previa fallida no mueve latest.

El script no borra objetos ni purga historia. Las subidas interrumpidas pueden dejar objetos
huérfanos, pero nunca una release parcialmente activada. La retención es una decisión pendiente:
**no prometer URLs citables perpetuas y a la vez borrar automáticamente releases antiguas**.
Antes de programar publicaciones frecuentes: retención, alertas de operaciones y deduplicación
por contenido para evitar copiar todo el almacén cada hora.

## Volumen persistente y cambio de lectores: todavía no activados por este trabajo

Que `/api/salud` muestre `publicaciones` y una copia de `vivo.zip` prueba uso de disco, **no** que
el montaje sobreviva a la sustitución del contenedor. Tampoco `MemTotal` ni el disco del host
prueban la RAM asignada, la cuota del volumen o su tamaño contratado. Para cerrar esta fase:

- confirmar el volumen, montaje `/data`, tamaño y coste en el panel del proveedor;
- escribir un marcador, reiniciar/sustituir el contenedor de forma controlada y releerlo;
- ensayar arranque con caché vacía, descarga, hashes y conservación del último paquete bueno;
- cambiar lectores solo después de tener un espejo completo de sus dependencias, incluidas
  las capas troceadas y el canal vivo. Un espejo parcial NO puede sustituir `datos/`.

Hasta entonces la imagen conserva los datos, el canal vivo actual funciona y no se quitan
ficheros de `main`. El cambio de lectores, volumen y crons necesita diff y aprobación explícita.

## Coste y correcciones de la propuesta inicial

La propuesta inicial tenía afirmaciones no acreditadas que aquí se retiran: no está probada
la cuota de 250 GB de RAM ni el volumen de 5 GiB; no se garantiza un deploy en segundos, una
imagen de 60 MB o coste cero. Quitar datos del árbol actual **no reduce el historial de `.git`**;
reescribir historia sería otra operación, separada y con aprobación.

La documentación oficial indica 10 GB-mes, 1 millón de operaciones clase A y 10 millones de
clase B en la capa gratuita, compartidos por cuenta. El egreso gratuito no elimina el coste
por peticiones o almacenamiento. Anuncia tarifa Standard de 0,0185 USD/GB-mes desde enero de
2027 (transición de suscripciones existentes en marzo); consultar la tarifa vigente antes
de activar facturación. El tope del script no garantiza una factura cero.

Fuentes:
- <https://developers.cloudflare.com/r2/pricing/>
- <https://developers.cloudflare.com/r2/buckets/public-buckets/>

## Después: interoperabilidad, no etiquetas sin validar

R2 mejora la distribución; no convierte por sí solo el proyecto en estándar. Las siguientes
puertas son metadatos Dataset/DCAT con validación, contrato y deprecación de API, procedencia
reproducible, benchmarks públicos y adopción externa. STAC solo donde el tipo de activo y su
modelo espaciotemporal encajen; no se declara compatibilidad por poner un JSON. DOI cuando haya
un snapshot con licencia, retención y archivo duradero aprobados, no antes.
