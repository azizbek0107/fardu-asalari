# Render: one service = built web app + API + background jobs. Build context: repository root.
FROM node:24-alpine AS web
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS build
WORKDIR /src
COPY backend/pyproject.toml ./
COPY backend/app ./app
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    UPLOAD_DIR=/data/uploads STATIC_DIR=/srv/web RUN_JOBS_IN_PROCESS=true PORT=10000
RUN useradd --system --uid 10001 --create-home asalari \
    && mkdir -p /data/uploads && chown -R asalari /data
COPY --from=build /install /usr/local
WORKDIR /srv
COPY --chown=asalari backend/alembic.ini ./
COPY --chown=asalari backend/alembic ./alembic
COPY --chown=asalari backend/app ./app
COPY --chown=asalari --from=web /src/dist ./web
COPY --chown=asalari deploy/render/start.sh ./start.sh
USER asalari
EXPOSE 10000
CMD ["sh", "start.sh"]
