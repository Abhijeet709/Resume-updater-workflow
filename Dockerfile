# syntax=docker/dockerfile:1

# ---- Frontend build ----
FROM node:22-alpine AS frontend-build
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- All-in-one runtime: API + built frontend on :8000 ----
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install .

COPY --from=frontend-build /frontend/dist /app/frontend/dist
COPY docker/start.sh /app/docker/start.sh
RUN chmod +x /app/docker/start.sh \
    && mkdir -p /app/output

EXPOSE 8000
CMD ["/app/docker/start.sh"]
