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

CMD ["npm", "run", "start:prod"]
