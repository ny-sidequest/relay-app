# ---- build the web app ----
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- runtime ----
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/relay ./relay
COPY seed ./seed
COPY docs/teacher_agent_prompt.md ./docs/teacher_agent_prompt.md
COPY --from=web /web/dist ./web
ENV RELAY_SEED_DIR=/app/seed RELAY_WEB_DIR=/app/web RELAY_DATA_DIR=/app/data RELAY_DOCS_DIR=/app/docs
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:3000/api/health')"
CMD ["uvicorn", "relay.main:app", "--host", "0.0.0.0", "--port", "3000"]
