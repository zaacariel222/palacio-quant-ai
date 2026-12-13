# Site do PALÁCIO QUANT AI (frontend do Lovable) rodando no próprio servidor, em Node.
# O código vem do repositório do frontend (contexto "frontend", ver docker-compose.yml); nada dele é alterado.
# Só endereços públicos entram aqui: nenhuma chave secreta vai para o site.

FROM node:22-bookworm-slim AS build
WORKDIR /app
RUN npm install -g bun@1.2.23 && npm cache clean --force
COPY --from=frontend . .
# O .env do repositório aponta para o projeto antigo do Lovable; os valores abaixo têm prioridade sobre ele.
RUN rm -f .env.local .env.production.local && bun install --frozen-lockfile

ARG VITE_PALACIO_API_URL
# Opcionais: vazias, o site usa o Supabase oficial embutido no código (src/services/supabase.ts).
ARG VITE_PALACIO_SUPABASE_URL
ARG VITE_PALACIO_SUPABASE_PUBLISHABLE_KEY
ARG LOVABLE_ASSETS_ORIGIN=https://palacio-quant-ai.lovable.app
RUN case "$VITE_PALACIO_API_URL" in https://*) ;; *) echo "VITE_PALACIO_API_URL precisa ser https://..." >&2; exit 1;; esac \
 && case "$VITE_PALACIO_SUPABASE_URL" in ""|https://*) ;; *) echo "VITE_PALACIO_SUPABASE_URL precisa ser https://..." >&2; exit 1;; esac \
 && case "$VITE_PALACIO_SUPABASE_PUBLISHABLE_KEY" in sb_secret_*|*service_role*) echo "use a chave PUBLICÁVEL, nunca a secreta" >&2; exit 1;; esac
# Antes do build: o servidor só entrega arquivos que já estavam em public/ quando o site foi montado.
COPY fetch-assets.mjs /tmp/fetch-assets.mjs
RUN node /tmp/fetch-assets.mjs src public "$LOVABLE_ASSETS_ORIGIN"
ENV NITRO_PRESET=node-server
RUN npx vite build

FROM node:22-bookworm-slim
WORKDIR /app
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /app/.output ./.output
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD node -e "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", ".output/server/index.mjs"]
