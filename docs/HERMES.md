# Operación sin modelos

Usar un checkout limpio y aislado con Python 3.12 y Git. Revisar primero crontab -l y el programador de Hermes. GitHub ya ejecuta refresco.yml a :07 UTC cada hora, el día 3 a las 05:23 y el 5 a las 04:13. No duplicar descargas. La rama datos-vivos contiene el ZIP y su manifiesto, nunca se fusiona.

Para revisar diariamente un checkout mantenido en ~/OpenInfraES, instalar una sola entrada en crontab con el usuario propietario. El bloqueo es el mismo que deben usar los demás procesos. El log queda en el home. Configurar el monitor del host para alertar por salida distinta de cero y rotar el log.

```cron
37 6 * * * cd "$HOME/OpenInfraES" && bash scripts/refresco_con_bloqueo.sh bash -ec 'python3 scripts/huellas.py --resumen && python3 scripts/series_lagos.py --check && python3 scripts/estado.py' >>"$HOME/openinfra-estado.log" 2>&1
```

La hora es la del host. El diagnóstico local cambia ESTADO.json. Publicarlo por PR solo con la revisión de datos correspondiente. Validar.yml también conserva el diagnóstico de cada ejecución que alcance ese paso.

## Secuencia de un actualizador

Dentro del mismo bloqueo y checkout temporal, restaurar el paquete anterior con canal_datos.py restaurar. Crear un directorio con mktemp -d y guardar la ruta en TMP. Ejecutar antes de descargar y después de restaurar

```bash
python3 scripts/prevalidar.py "$TMP/recibos.json" --inicio
```

Ejecutar solo los conectores necesarios. Conservar su salida y código de retorno. Para nuevas parejas GeoJSON usar scripts/publicar_geojson.py. Tras regenerar derivados, ejecutar con set -e

```bash
python3 scripts/prevalidar.py "$TMP/recibos.json"
python3 scripts/huellas.py --sellar
python3 scripts/huellas.py --resumen
python3 scripts/series_lagos.py --check
python3 scripts/validar.py
python3 -m unittest discover -s scripts
python3 scripts/estado.py
```

Si falla, conservar los logs y el paquete anterior, comparar el recibo y las propiedades con la descarga original y repetir el conector en aislamiento. No cambiar una huella para convertir el fallo en éxito. La prevalidación detecta discrepancias y ciertos errores de forma, no acredita por sí sola el origen. El flujo de publicación está en .github/workflows/refresco.yml. Revisar [NaN](despliegue-nan-cloud.md) y /api/salud después de publicar.
