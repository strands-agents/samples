FROM node:22-bookworm-slim AS build

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

COPY tsconfig.json tsconfig.build.json ./
COPY src ./src
RUN npm run compile

FROM node:22-bookworm-slim AS runtime

ENV HOST=0.0.0.0
ENV PORT=8000
ENV NODE_ENV=production

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY --from=build /app/dist ./dist
COPY web ./web
RUN mkdir -p /app/.workshop-sessions \
  && chown -R node:node /app/.workshop-sessions

EXPOSE 8000 8080
USER node

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:' + (process.env.PORT || '8000') + '/health').then(async (response) => { const body = await response.json(); if (!response.ok || body.status !== 'ok') process.exit(1); }).catch(() => process.exit(1))"

CMD ["npm", "run", "start:prod"]
