# web — pnpm 워크스페이스에서 프론트를 빌드하고 Nginx 가 정적 파일 + API 라우팅을 맡는다. (빌드 컨텍스트: 저장소 루트)
FROM node:22-alpine AS build
RUN corepack enable
WORKDIR /src
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY packages packages
COPY frontend/package.json frontend/package.json
RUN pnpm install --frozen-lockfile --filter @duckchive/web...
COPY frontend frontend
RUN pnpm --filter @duckchive/web build

FROM nginx:1.29-alpine
COPY docker/nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/frontend/dist /usr/share/nginx/html
EXPOSE 80
