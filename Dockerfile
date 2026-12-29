FROM python:3.12-slim

# Google OR-Tools para planificación de flotas. Mantener la instalación en caché.
RUN python -m pip install --no-cache-dir --only-binary=:all: ortools==9.15.6755
WORKDIR /app
COPY . /app

ENV OPENINFRAES_GTFS=/opt/indices-gtfs
ENV PORT=3000 \
    DATOS=/data \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN mkdir -p /data && python scripts/preparar_imagen.py && python scripts/reparto_ortools.py && python -m unittest scripts.test_contratos scripts.test_canal scripts.test_capas_atlas
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=4s --start-period=15s --retries=3 \
  CMD python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3000/health',timeout=3)"

CMD ["python3", "servidor_nan.py"]
