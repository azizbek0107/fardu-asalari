FROM python:3.12-slim AS build
WORKDIR /src
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UPLOAD_DIR=/data/uploads
RUN useradd --system --uid 10001 --create-home asalari \
    && mkdir -p /data/uploads && chown -R asalari /data
COPY --from=build /install /usr/local
WORKDIR /srv
COPY --chown=asalari alembic.ini ./
COPY --chown=asalari alembic ./alembic
COPY --chown=asalari app ./app
USER asalari
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health/ready', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--no-server-header"]
