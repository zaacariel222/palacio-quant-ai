# Frontend (TanStack Start) servido pela VPS, sem a hospedagem do Lovable.
# Contexto do build: ./fonte (código do frontend no commit aprovado) e ./l5e (modelos 3D do Muse, mapeados por mapear_modelos.py).
FROM oven/bun:1.2-debian AS build
WORKDIR /app
COPY fonte/package.json fonte/bun.lock ./
RUN bun install --frozen-lockfile
COPY fonte/ ./
# Os 65 modelos que o Lovable servia em /__l5e/assets-v1/<id>/<arquivo> entram em public/ ANTES do build,
# para o servidor Nitro conhecê-los (ele só serve arquivos públicos presentes no build).
COPY l5e/ public/__l5e/assets-v1/
ARG VITE_PALACIO_INFRA=EXTERNAL_API
ARG VITE_PALACIO_API_URL
ARG VITE_PALACIO_SUPABASE_URL
ARG VITE_PALACIO_SUPABASE_PUBLISHABLE_KEY
ENV NITRO_PRESET=node-server
RUN test -n "$VITE_PALACIO_API_URL" && bun run build

FROM node:22-slim
WORKDIR /app
COPY --from=build --chown=node:node /app/.output ./
USER node
ENV HOST=0.0.0.0 PORT=3000 NODE_ENV=production
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD node -e "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "server/index.mjs"]
