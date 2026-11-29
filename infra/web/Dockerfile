# Kiko web (owner: Zeynep, integration; app code: Zilan, apps/web). Build context: repo root.
# Stage 1 builds the React app against the REAL API on the same origin (nginx proxies /api).
FROM node:22-alpine AS build
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund --loglevel=error
COPY apps/web/ ./
# Student "sentence starter" help (K-026 b, Zilan). On for the demo (Semra, E2E 29.11); to hide it set
# VITE_STARTER_HELP=false in .env and rebuild (`docker compose up --build -d web`).
ARG VITE_STARTER_HELP=true
ENV VITE_STARTER_HELP=${VITE_STARTER_HELP} \
    VITE_USE_MOCK=false \
    VITE_API_BASE_URL= \
    VITE_CHAT_TIMEOUT_MS=25000
RUN npm run build

# Stage 2 serves the static build; /api/ goes to the api service (no CORS needed).
FROM nginx:1.27-alpine
COPY infra/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD wget -qO- http://127.0.0.1/healthz >/dev/null || exit 1
