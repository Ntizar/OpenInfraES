---
titulo: Informe de condicionantes — producto (HTML)
fecha: 2026-12-28
---

# Informe de condicionantes

Superficie de producto sobre `es.punto.resumen`: un punto y un radio → HTML con cita, licencia y edad por línea, y un bloque explícito de lo que no cubre.

```bash
python scripts/informe_condicionantes.py --lat 41.3446 --lon -0.6682 --radio 1.5 \
    --nombre "FV rural · Belchite (Zaragoza)" --slug 01_fv_belchite
python scripts/informe_condicionantes.py --casos      # las tres muestras de informes/
```

## Reglas

- **Licencias:** el informe **no** lee capas cuya licencia evaluada no sea «si». El MCP las sigue sirviendo porque el visor y el chat son informativos (`_exigible`, decisión del 21/12/2026); el informe se vende y filtra en `filtrar_por_licencia()`. Si se excluye alguna, sale contado en la cabecera.
- **Sin LLM:** plantilla + datos. Mismo punto y misma fecha → mismo HTML.
- **Nada se pinta como cero:** las capas sin dato en el radio no aparecen; lo que el catálogo no puede responder va en «Lo que este informe no cubre» con su motivo.
- **No es un documento oficial:** así lo dice la cabecera de cada informe y el pie de la portada; no hay firma de técnico competente.
- **`noindex` por defecto** en las muestras (`--indexable` lo quita cuando David apruebe la publicación).

## Muestras y portada

`informes/index.html` (portada, precios de lanzamiento y «lo que no cubre») y los tres casos: `01_fv_belchite`, `02_urbano_medina`, `03_evacuacion_caceres`.
