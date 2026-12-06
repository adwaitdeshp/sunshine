# Sunshine Kundli: one container serving the Next.js site and the FastAPI engine.
# The browser only talks to Next (port $PORT); Next forwards /api/* to FastAPI
# on 127.0.0.1:8000 inside the container, so there is one public address and no CORS.
# Created by Adwait Deshpande.

# ---- 1. Build the website ----
FROM node:22-slim AS web
WORKDIR /web
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm build \
 && cp -r .next/static .next/standalone/.next/static \
 && if [ -d public ]; then cp -r public .next/standalone/public; fi

# ---- 2. Build Python packages (pyswisseph compiles C; the full image has gcc) ----
FROM python:3.13 AS py
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r /tmp/requirements.txt

# ---- 3. Runtime image ----
FROM python:3.13-slim
# Pango (+HarfBuzz, fontconfig) lets WeasyPrint lay out the PDF report with correct
# Indic text shaping. The fonts themselves are bundled in backend/app/pdf/fonts.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 \
 && rm -rf /var/lib/apt/lists/*
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY --from=py /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels \
 && useradd --create-home --uid 1000 sunshine
WORKDIR /app
COPY --chown=sunshine backend/ /app/backend/
COPY --from=web --chown=sunshine /web/.next/standalone/ /app/web/
COPY --chown=sunshine deploy/start.sh /app/start.sh
COPY --chown=sunshine NOTICE README.md /app/
USER sunshine
ENV PORT=10000 \
    HOSTNAME=0.0.0.0 \
    NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PYTHONUNBUFFERED=1
EXPOSE 10000
CMD ["sh", "/app/start.sh"]
