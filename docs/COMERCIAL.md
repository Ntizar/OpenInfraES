# Preparar una oferta comercial

El código publicado conserva su [licencia MIT](../LICENSE). Se puede cobrar por el servicio. Las copias distribuidas mantienen los permisos concedidos. Antes de cambiar la licencia de versiones futuras, revisar autoría, contribuciones, bibliotecas y recursos incorporados. Mantener avisos de terceros. La copia de GitHub Pages y los forks se gestionan por separado.

## Datos

Ejecutar `python scripts/revisar_licencias.py` para obtener JSON por línea. Se pueden pasar identificadores como argumentos. Devuelve 1 si encuentra una restricción explícita, condiciones pendientes o una ficha ausente. El resultado nunca constituye autorización. Revisar también los servicios remotos que quedan fuera de datos/fuentes.json, incluidos los vectores IGN e IDEE.

En el inventario del 24 de diciembre de 2026 hay 487 fichas. Las prioridades son las siguientes.

- OpenSky usa una captura de states/all. Verificar el acuerdo escrito antes de mantener la integración operativa o vender acceso. [Condiciones](https://opensky-network.org/about/terms-of-use).
- Confirmar PISERVI con Adif, las seis fichas PHES con el titular correspondiente y las condiciones de las ocho fichas que remiten al editor. Revisar individualmente otras 32 fichas sin clasificación específica.
- El aviso actual declara el conjunto bajo ODbL. Distinguir bases independientes, derivadas y productos. Para las 18 fichas con mención a ODbL, documentar atribución, acceso a las derivadas o diferencias cuando proceda y verificar que se puedan ejercer los derechos de reutilización. [ODbL, artículos 4.3 a 4.7](https://opendatacommons.org/licenses/odbl/1-0/).
- Las otras 421 fichas requieren comprobar el título de reutilización efectivo, la fecha, la atribución y las modificaciones. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) y [Ley 37/2007](https://www.boe.es/eli/es/l/2007/11/16/37/con).
- Para cada producto guardar una lista expresa de fuentes aprobadas, evidencia fechada y modalidades permitidas. Excluir las demás del paquete, índices, exportaciones, chat y MCP. Comprobar también términos de teselas y cuotas de API.

## Acceso exclusivo mediante pasarela

El modo público sigue activo por defecto. El control de origen es opcional y no incorpora cuentas ni facturación.

1. Preparar en pruebas una pasarela HTTPS con identificación de usuarios, límite de solicitudes y volumen por cuenta, y cabeceras de origen protegidas. La pasarela debe eliminar cualquier X-OpenInfra-Proxy del cliente e inyectar una clave aleatoria de al menos 32 bytes desde un gestor de secretos. Nunca incluirla en JavaScript, registros ni URLs.
2. Configurar el mismo secreto en OPENINFRA_CLAVE_PROXY y activar OPENINFRA_PRIVADO=1 en el servidor Nan detrás de la pasarela. Sin clave válida se deniega todo, incluidas las comprobaciones de salud. Adaptarlas antes del cambio. Purgar cachés previas y desactivar caché compartida.
3. Probar acceso directo denegado y acceso autenticado al visor, archivos, API y MCP. Ejecutar `python -m unittest discover -s tests -p test_acceso_nan.py`. Probar rotación de claves. La vuelta a OPENINFRA_PRIVADO=0 vuelve a abrir el servicio.
4. Si se decide cerrar GitHub, verificar primero el despliegue autenticado de Nan y los trabajos programados. Retirar la copia de Pages y revisar artefactos publicados y referencias externas. Mantener accesibles las entregas obligatorias por licencia.

Un navegador autorizado recibe los objetos visibles y el código cliente. Para proteger análisis propios, ejecutarlos en servidor y entregar sólo resultados, con cuotas y registros de consumo. El modo privado no impide copiar material ya entregado.
